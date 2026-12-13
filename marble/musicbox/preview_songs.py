"""Music-box previews of candidate songs, so the user can pick by ear (2026-12-12).

Reads Hooktheory TheoryTab JSON (`<name>.raw.json`, both the old
"jsonData.notes/beat" format and the newer "score.sections[].notes/startTick"
one), writes a two-channel MIDI (melody + a light root/fifth bass from the
chords, both GM program 10 "Music Box", the sound the user picked as "A"),
renders it with fluidsynth + MuseScore_General.sf2 and levels it to -16 LUFS.

    ~/rifeenv/bin/python marble/musicbox/preview_songs.py sweden wethands december
      [--sparse | --calm | --rich [--light]] [--bells] [--pad] [--notes]  (fuller large-box arrangement; antique "bells in sight")
      -> marble/musicbox/<name>_musicbox[_rich][_bells].mp3  (git-ignored)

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
    chord_tones = []                                       # (start, dur, [root, third, fifth] pitch classes)
    for start, dur, root in chords:
        scale, tonic = key_at(start)
        chord_tones.append((start, dur, [(tonic + degree_semitones(str(root + step), scale)) % 12 for step in (0, 2, 4)]))
    return {"song": raw.get("song", name), "bpm": bpm, "melody": melody, "bass": bass,
            "chords": chord_tones, "beats_per_bar": beats_per_bar}


TINKLE_BELL = 112                   # GM "Tinkle Bell": stands in for antique "bells in sight"
WARM_PAD = 89                       # GM "Pad 2 (warm)": the soft bed under the box (like Snowman's pad)
PAD_VELOCITY = 20                   # measured: velocity 34 sat only 8.6 dB under the box; 20 -> 17.4 dB under (Snowman: 20 dB)


def in_range(pitch_class: int, low: int, high: int) -> list[int]:
    return [n for n in range(low, high + 1) if n % 12 == pitch_class]


def chord_at(song: dict, beat: float):
    for start, dur, tones in song["chords"]:
        if start <= beat + 1e-6 < start + dur:
            return tones
    return None


def arrange(song: dict, rich: bool, bells: bool, pad: bool = False, light: bool = False, calm: bool = False,
            sparse: bool = False) -> list[dict]:
    """Parts as {channel, program, notes: [(start, dur, midi, velocity)]}.

    plain: melody + root/fifth bass (an 18-note box). rich (user, 2026-12-12:
    "adding some different sounding notes … additional notes"): what a large
    antique box plays instead: a third/sixth under long melody notes, quick
    repeats on long notes (a comb can't sustain), broken chords in eighths
    under the tune. bells: a small bell on each bar's first chord ("bells in
    sight" boxes strike visible bells with bee-shaped hammers)."""
    # light (user, 2026-12-12: "too many instruments in the background?"): measured
    # the full rich+bells+pad backing only 1.4 dB under Sweden's 20-note melody;
    # light halves the broken chords and softens everything under the tune.
    vel = ({"bass": 54, "broken": 36, "harmony": 46, "repeat": 50, "repeat_floor": 36, "bell": 34} if light else
           {"bass": 64, "broken": 46, "harmony": 66, "repeat": 72, "repeat_floor": 46, "bell": 58})
    melody = [(s, d, n, 100) for s, d, n in song["melody"]]
    parts = [{"channel": 0, "program": MUSIC_BOX, "notes": melody}]
    if sparse:
        # sparse (user, 2026-12-13, Carol of the Bells demo: "too many beats … it doesn't even sound
        # like the Christmas song"): calm's rolled chord on every chord change added 196 notes under
        # Carol's 87-note eighth-note tune. Just the melody and one soft bass note per chord.
        parts.append({"channel": 1, "program": MUSIC_BOX,
                      "notes": [(start, min(dur, 3.0), max(in_range(tones[0], 45, 59)), 50)
                                for start, dur, tones in song["chords"]]})
    elif calm:
        # calm (user, 2026-12-12, on 1e: "not that noticeable that it's a Minecraft song … some of
        # the notes that are hitting faster"): no fast notes at all. Melody, a soft bass note and a
        # gently rolled chord (40 ms between notes) on each chord change, like the original's
        # slow held chords; a sixth/third under only the longest melody notes.
        backing = []
        for start, dur, tones in song["chords"]:
            root, third, fifth = tones
            backing.append((start, min(dur, 3.0), max(in_range(root, 45, 59)), 56))
            rolled = [min(in_range(fifth, 55, 66)), min(in_range(root, 60, 71)), min(in_range(third, 60, 71))]
            for k, n in enumerate(rolled):
                backing.append((start + k * 0.04 * song["bpm"] / 60, min(dur, 3.0), n, 38))
        for start, dur, note in song["melody"]:
            tones = chord_at(song, start)
            if dur >= 2 and tones:
                under = [n for pc in tones for n in in_range(pc, note - 9, note - 3)]
                if under:
                    backing.append((start, min(dur, 2.0), max(under), 42))
        parts.append({"channel": 1, "program": MUSIC_BOX, "notes": backing})
    elif not rich:
        parts.append({"channel": 1, "program": MUSIC_BOX, "notes": [(s, d, n, 62) for s, d, n in song["bass"]]})
    else:
        repeats, harmony = [], []
        for start, dur, note in song["melody"]:
            if dur >= (2.5 if light else 1.5):             # tremolo-like re-strikes, fading (light: longest notes only)
                t, v = start + 0.5, vel["repeat"]
                while t < start + dur - 0.2:
                    repeats.append((t, 0.5, note, v))
                    t, v = t + 0.5, max(vel["repeat_floor"], v - 8)
            tones = chord_at(song, start)
            if dur >= 1 and tones:                         # nearest chord tone 3-9 semitones under the tune
                under = [n for pc in tones for n in in_range(pc, note - 9, note - 3)]
                if under:
                    harmony.append((start, min(dur, 1.5), max(under), vel["harmony"]))
        accompaniment = []
        span = max(s + d for s, d, _ in song["melody"]) - min(s for s, _, _ in song["melody"])
        busy_melody = len(song["melody"]) / span > 1.2     # tune already has its own broken chords (Wet Hands)
        step = 0.5 if song["bpm"] < 110 else 1.0           # fast songs (December waltz, 138) get one note per beat
        if light:
            step *= 2
        for start, dur, tones in song["chords"]:
            root, third, fifth = tones
            bass = max(in_range(root, 45, 59))
            accompaniment.append((start, min(dur, 1.5), bass, vel["bass"]))
            pattern = [min(in_range(fifth, 55, 66)), min(in_range(root, 60, 71)),
                       min(in_range(third, 60, 71)), min(in_range(root, 60, 71))]
            t, i = start + step, 0
            while not busy_melody and t < start + dur - 1e-6:
                accompaniment.append((t, step, pattern[i % len(pattern)], vel["broken"]))
                t, i = t + step, i + 1
        parts += [{"channel": 1, "program": MUSIC_BOX, "notes": accompaniment},
                  {"channel": 2, "program": MUSIC_BOX, "notes": harmony + repeats}]
    if bells:
        bar = song["beats_per_bar"]
        rings = [(start, 1.5, min(in_range(tones[0], 84, 95)), vel["bell"])
                 for start, dur, tones in song["chords"] if abs(start / bar - round(start / bar)) < 1e-6]
        parts.append({"channel": 3, "program": TINKLE_BELL, "notes": rings})
    if pad:                                                # user 2026-12-12: "a background like we do with Snowman"
        held = [(start, dur, n, PAD_VELOCITY) for start, dur, tones in song["chords"]
                for n in (min(in_range(tones[0], 48, 59)), min(in_range(tones[1], 55, 66)), min(in_range(tones[2], 55, 66)))]
        parts.append({"channel": 4, "program": WARM_PAD, "notes": held})
    return parts


def write_midi(song: dict, parts: list[dict], path: Path) -> None:
    mid = mido.MidiFile(ticks_per_beat=TICKS)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    events = [(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song["bpm"])))]
    events += [(0, mido.Message("program_change", channel=part["channel"], program=part["program"])) for part in parts]
    lead_in = TICKS                                        # one silent beat before the first note
    for part in parts:
        for start, dur, note, velocity in part["notes"]:
            on = lead_in + round(start * TICKS)
            events.append((on, mido.Message("note_on", channel=part["channel"], note=note, velocity=velocity)))
            events.append((on + max(1, round(dur * TICKS)), mido.Message("note_off", channel=part["channel"], note=note)))
    events.sort(key=lambda e: (e[0], e[1].type == "note_on"))
    now = 0
    for tick, msg in events:
        track.append(msg.copy(time=tick - now))
        now = tick
    track.append(mido.MetaMessage("end_of_track", time=TICKS * 4))
    mid.save(path)


def render(name: str, rich: bool = False, bells: bool = False, pad: bool = False, light: bool = False,
           calm: bool = False, write_notes: bool = False, sparse: bool = False) -> Path:
    song = load(name)
    suffix = ("_sparse" if sparse else "") + ("_calm" if calm and not sparse else "") + ("_rich" if rich else "") + ("_light" if light else "") + ("_bells" if bells else "") + ("_pad" if pad else "")
    out = HERE / f"{name}_musicbox{suffix}.mp3"
    parts = arrange(song, rich, bells, pad, light, calm, sparse)
    with tempfile.TemporaryDirectory() as tmp:
        mid, wav = Path(tmp) / "song.mid", Path(tmp) / "song.wav"
        write_midi(song, parts, mid)
        subprocess.run([str(FLUID), "-ni", "-g", "0.7", "-r", "48000", "-F", str(wav), str(SF2), str(mid)],
                       check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "48000", "-b:a", "192k", str(out)], check=True)
    if write_notes:                                         # pin/tooth timings for scene/build_scene.py
        beat_s = 60 / song["bpm"]
        plucked = [(start, note, velocity, part["channel"] == 0) for part in parts if part["channel"] in (0, 1, 2)
                   for start, _dur, note, velocity in part["notes"]]
        notes = [{"t": round((1 + start) * beat_s, 4), "midi": note, "vel": velocity, "melody": melody}
                 for start, note, velocity, melody in sorted(plucked)]
        notes_path = HERE / "scene" / f"{name}_notes.json"
        notes_path.write_text(json.dumps({"song": f"{song['song']}{suffix}", "bpm": song["bpm"], "lead_in_s": beat_s,
                                          "notes": notes, "pitches": sorted({n["midi"] for n in notes})}, indent=1))
        print(f"  {len(notes)} plucked notes, {len({n['midi'] for n in notes})} pitches -> scene/{notes_path.name}")
    seconds = (max(s + d for s, d, _ in song["melody"]) + 1) * 60 / song["bpm"]
    print(f"{song['song']}{suffix}: {sum(len(p['notes']) for p in parts)} notes in {len(parts)} parts, {song['bpm']} bpm, ~{seconds:.0f} s -> {out.name}")
    return out


if __name__ == "__main__":
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    for song_name in [a for a in sys.argv[1:] if not a.startswith("--")]:
        render(song_name, rich="--rich" in flags, bells="--bells" in flags, pad="--pad" in flags, light="--light" in flags,
               calm="--calm" in flags, write_notes="--notes" in flags, sparse="--sparse" in flags)
