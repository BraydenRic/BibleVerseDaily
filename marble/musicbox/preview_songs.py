"""Music-box previews of candidate songs, so the user can pick by ear (2026-12-12).

Reads Hooktheory TheoryTab JSON (`<name>.raw.json`, both the old
"jsonData.notes/beat" format and the newer "score.sections[].notes/startTick"
one), writes a two-channel MIDI (melody + a light root/fifth bass from the
chords, both GM program 10 "Music Box", the sound the user picked as "A"),
renders it with fluidsynth + MuseScore_General.sf2 and levels it to -16 LUFS.

    ~/rifeenv/bin/python marble/musicbox/preview_songs.py sweden wethands december
      -> marble/musicbox/<name>_musicbox.mp3  (git-ignored)

Hooktheory melodies are user transcriptions; check them by ear (the user
does, memory rule: Claude cannot hear).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import mido

HERE = Path(__file__).parent
HOME = Path.home()
SF2 = HOME / "sf2/msg/MuseScore_General.sf2"
FLUID = HOME / "fsenv/bin/fluidsynth"
TICKS = 480
MUSIC_BOX = 10                      # GM program 11 (0-based 10)
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10],
          "phrygian": [0, 1, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10],
          "mixolydian": [0, 2, 4, 5, 7, 9, 10], "lydian": [0, 2, 4, 6, 7, 9, 11],
          "harmonicMinor": [0, 2, 3, 5, 7, 8, 11]}
PITCH_CLASS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MELODY_TONIC_FLOOR = 72             # tonic of octave 0 sits in C5..B5 before centring
MELODY_CENTRE = 79                  # melody median moved by octaves to about G5 (music-box sweet spot)
BASS_LOW, BASS_HIGH = 45, 59        # bass notes folded into A2..B3, well under the melody


def tonic_midi(name: str) -> int:
    pc = PITCH_CLASS[name[0]] + (1 if "#" in name else -1 if "b" in name[1:] else 0)
    return MELODY_TONIC_FLOOR + pc % 12


def degree_semitones(sd: str, scale: list[int]) -> int:
    """Hooktheory scale degree ('5', '#4', 'b7') -> semitones above the tonic."""
    shift = sd.count("#") - sd.count("b")
    degree = int(sd.strip("#b"))
    return scale[(degree - 1) % 7] + 12 * ((degree - 1) // 7) + shift


def load(name: str) -> dict:
    """Normalise both TheoryTab formats to beats (0-based) and MIDI notes."""
    raw = json.loads((HERE / f"{name}.raw.json").read_text())
    data = json.loads(raw["jsonData"]) if isinstance(raw["jsonData"], str) else raw["jsonData"]
    if "notes" in data:                                   # old format, beats start at 1
        keys = [(k["beat"] - 1, k["scale"], k["tonic"]) for k in data["keys"]]
        bpm = data["tempos"][0]["bpm"]
        notes = [(n["beat"] - 1, n["duration"], n["sd"], n["octave"]) for n in data["notes"] if not n.get("isRest")]
        chords = [(c["beat"] - 1, c["duration"], c["root"]) for c in data.get("chords", []) if not c.get("isRest")]
        beats_per_bar = data["meters"][0]["numBeats"]
    else:                                                 # newer format, ticks at ppqn
        ppqn, section = data["ppqn"], data["score"]["sections"][0]
        keys = [(k["startTick"] / ppqn, k["scale"], k["tonic"]) for k in section["keys"]]
        bpm = section["tempos"][0]["bpm"]
        notes = [(n["startTick"] / ppqn, n["durationTicks"] / ppqn, n["sd"], n["octave"])
                 for n in section["notes"] if not n.get("isRest")]
        chords = [(c["startTick"] / ppqn, c["durationTicks"] / ppqn, c["root"])
                  for c in section.get("chords", []) if not c.get("isRest")]
        beats_per_bar = section["meters"][0]["numBeats"]
    keys = sorted(keys, key=lambda k: k[0])

    def key_at(beat: float):
        """(scale, tonic MIDI) in force at a beat: TheoryTabs can change key mid-section."""
        current = keys[0]
        for k in keys:
            if k[0] <= beat + 1e-6:
                current = k
        return SCALES.get(current[1], SCALES["major"]), tonic_midi(current[2])

    melody = []
    for start, dur, sd, octave in notes:
        scale, tonic = key_at(start)
        melody.append((start, dur, tonic + degree_semitones(sd, scale) + 12 * octave))
    pitches = sorted(n for _, _, n in melody)
    shift = 12 * round((MELODY_CENTRE - pitches[len(pitches) // 2]) / 12)
    melody = [(start, dur, note + shift) for start, dur, note in melody]

    def fold_bass(note: int) -> int:
        while note > BASS_HIGH:
            note -= 12
        while note < BASS_LOW:
            note += 12
        return note

    bass = []
    for start, dur, root in chords:
        scale, tonic = key_at(start)
        root_note = fold_bass(tonic + degree_semitones(str(root), scale))
        fifth = fold_bass(tonic + degree_semitones(str(root + 4), scale))
        bass.append((start, min(dur, 1.5), root_note))
        if dur >= 2:                                       # music-box style: root, then the fifth halfway
            bass.append((start + dur / 2, min(dur / 2, 1.5), fifth))
    return {"song": raw.get("song", name), "bpm": bpm, "melody": melody, "bass": bass,
            "beats_per_bar": beats_per_bar}


def write_midi(song: dict, path: Path) -> None:
    mid = mido.MidiFile(ticks_per_beat=TICKS)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    events = [(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song["bpm"])))]
    events += [(0, mido.Message("program_change", channel=ch, program=MUSIC_BOX)) for ch in (0, 1)]
    lead_in = TICKS                                        # one silent beat before the first note
    for channel, velocity, part in ((0, 100, song["melody"]), (1, 62, song["bass"])):
        for start, dur, note in part:
            on = lead_in + round(start * TICKS)
            events.append((on, mido.Message("note_on", channel=channel, note=note, velocity=velocity)))
            events.append((on + max(1, round(dur * TICKS)), mido.Message("note_off", channel=channel, note=note)))
    events.sort(key=lambda e: (e[0], e[1].type == "note_on"))
    now = 0
    for tick, msg in events:
        track.append(msg.copy(time=tick - now))
        now = tick
    track.append(mido.MetaMessage("end_of_track", time=TICKS * 4))
    mid.save(path)


def render(name: str) -> Path:
    song = load(name)
    out = HERE / f"{name}_musicbox.mp3"
    with tempfile.TemporaryDirectory() as tmp:
        mid, wav = Path(tmp) / "song.mid", Path(tmp) / "song.wav"
        write_midi(song, mid)
        subprocess.run([str(FLUID), "-ni", "-g", "0.7", "-r", "48000", "-F", str(wav), str(SF2), str(mid)],
                       check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "48000", "-b:a", "192k", str(out)], check=True)
    seconds = (max(s + d for s, d, _ in song["melody"]) + 1) * 60 / song["bpm"]
    print(f"{song['song']}: {len(song['melody'])} notes, {song['bpm']} bpm, ~{seconds:.0f} s -> {out.name}")
    return out


if __name__ == "__main__":
    for song_name in sys.argv[1:]:
        render(song_name)
