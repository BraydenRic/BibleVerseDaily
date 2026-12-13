"""Marble arrangement for any song from a Hooktheory TheoryTab (2026-12-12).

Generalises snowman/instrument_arrangement.py (v2 kit) so a new song needs no
copied script. Reads <song_dir>/<song_dir name>.raw.json (old or new TheoryTab
format, via musicbox/preview_songs.load), then writes into <song_dir>:

- arrangement.mid   one channel per instrument + the soft pad (channel 5)
- melody.mid        one note per hit (what Marble Studio builds the course from)
- instruments.json  instrument per hit (read by add_instruments.py)

Then render the sound the user approved for Snowman (real glock + marimba,
soundfont rest, levelled) with:
    ~/rifeenv/bin/python marble/mix_hits.py <song_dir>/arrangement.mid <song_dir>/melody_mix.wav 1=glock 2=marimba

    ~/rifeenv/bin/python marble/song_arrangement.py marble/pompeii [first_beat last_beat] [--groove] [--repeat=N] [--bed=none|pad|xmas|beat]
"""
import json
import sys
from pathlib import Path

import mido

sys.path.insert(0, str(Path(__file__).parent / "musicbox"))
from preview_songs import in_range, load  # noqa: E402  (same TheoryTab parser as the music-box previews)

TICKS = 480
# v2 kit order and GM programs, as approved on Snowman (channel, program, octave shift)
INSTR = {"musicbox": (0, 10, 0), "glock": (1, 9, 0), "marimba": (2, 12, 0),
         "piano": (3, 0, 0), "steelpan": (4, 114, 0), "crystal": (6, 8, 0)}
ORDER = ["musicbox", "glock", "marimba", "piano", "steelpan", "crystal"]
# hits per instrument: spread evenly so all six play (Snowman's fixed 12 left
# Pompeii's crystal silent with 55-66 hits)
CH_PAD, PAD_PROGRAM, PAD_VEL = 5, 49, 20     # string pad, velocity 20 (user: background was "overpowering")
# --groove (user on the first Pompeii preview: "doesn't sound that good"): Pompeii's identity is
# its tom-heavy beat, which melody hits alone lose. Drums on GM channel 9 + a pulsing eighth-note
# bass (channel 7); mix_hits.py keeps both under the instruments like the pad.
CH_BASS, BASS_PROGRAM, CH_DRUMS = 7, 38, 9
# --bed=none|pad|xmas (user on Last Christmas, 2026-12-13: "I don't really like the soft background
# music … I don't think it fits"): xmas = electric-piano chords (GM 4, the song's own 80s keys)
# on the bed channel 7 + soft sleigh bells (GM drum key 83) in eighths on channel 9
EPIANO, JINGLE = 4, 83
# --bed=beat (user, 2026-12-13: "make the background like the underlying beat of the actual song and
# make it less noticeable"): an 80s drum-machine pulse in the song's style (Hooktheory has no drum
# data, so not its exact programming): kick 1+3, soft snare 2+4, synth bass on the chord root
# every beat (hi-hat and sleigh bells removed at the user's request)
SNARE, HIHAT = 38, 42
KICK, CLAP, LOW_TOM, MID_TOM = 36, 39, 41, 45
MIN_GAP_S = 0.10            # closer notes merge into one. Was 0.13: that dropped 11 of Pompeii's 66
                            # notes (its 0.118 s sixteenth pickups) and broke the melody; keep them
                            # and let the course use quick double bounces there


def main() -> None:
    song_dir = Path(sys.argv[1])
    args = [a for a in sys.argv[2:] if not a.startswith("--")]
    groove = "--groove" in sys.argv
    bed = next((a.split("=")[1] for a in sys.argv if a.startswith("--bed=")), "pad")
    first = float(args[0]) if args else None
    last = float(args[1]) if len(args) > 1 else None
    song = load_from(song_dir)
    beat_s = 60 / song["bpm"]
    repeat = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--repeat=")), 1))
    if repeat > 1:                                       # e.g. a 16 s chorus played twice for a ~31 s Reel
        bar = song["beats_per_bar"]
        end = max(s + d for s, d, _ in song["melody"])
        length = bar * -(-end // bar)                    # round the section up to whole bars
        song["melody"] = [(s + k * length, d, n) for k in range(repeat) for s, d, n in song["melody"]]
        song["chords"] = [(s + k * length, d, t) for k in range(repeat) for s, d, t in song["chords"]]

    notes = [n for n in song["melody"] if (first is None or n[0] >= first) and (last is None or n[0] <= last)]
    hits = []
    for start, dur, pitch in notes:
        if hits and (start - hits[-1][0]) * beat_s < MIN_GAP_S:
            continue                                      # too fast to bounce: keep the earlier hit
        hits.append((start, dur, pitch))
    t0 = hits[0][0]

    phrase = -(-len(hits) // len(ORDER))                 # ceil: every instrument gets a turn
    band, marble, assign = [], [], []
    for i, (start, dur, pitch) in enumerate(hits):
        name = ORDER[min(i // phrase, len(ORDER) - 1)]
        channel, _, shift = INSTR[name]
        on = round((start - t0) * TICKS)
        off = on + round(max(dur, 1.0) * TICKS) - 2
        band += [(on, "note_on", channel, pitch + shift, 100), (off, "note_off", channel, pitch + shift, 0)]
        marble += [(on, "note_on", 0, pitch, 100), (on + TICKS // 2, "note_off", 0, pitch, 0)]
        assign.append(name)
    end_beat = hits[-1][0] + 2
    for start, dur, tones in (song["chords"] if bed == "pad" else []):
        if start + dur < t0 or start > end_beat:
            continue
        on = max(0, round((start - t0) * TICKS))
        off = round((min(start + dur, end_beat) - t0) * TICKS) - 4
        for pitch in (min(in_range(tones[0], 48, 59)), min(in_range(tones[1], 55, 66)), min(in_range(tones[2], 55, 66))):
            band += [(on, "note_on", CH_PAD, pitch, PAD_VEL), (off, "note_off", CH_PAD, pitch, 0)]

    programs = [(c, p) for c, p, _ in INSTR.values()] + [(CH_PAD, PAD_PROGRAM)]
    if bed == "beat":
        programs.append((CH_BASS, BASS_PROGRAM))
        bar = song["beats_per_bar"]
        beat = 0.0
        while beat < end_beat - t0:
            pos = beat % bar
            # lighter (user on C: "a bit too overpowering"): no hi-hat, soft snare; no sleigh bells
            # either (user on D: "I don't know if I like that … shaking instrument")
            notes_here = []
            if pos in (0, 2):
                notes_here.append((KICK, 90))
            if pos in (1, 3):
                notes_here.append((SNARE, 60))
            on = round(beat * TICKS)
            for note, velocity in notes_here:
                band += [(on, "note_on", CH_DRUMS, note, velocity), (on + TICKS // 4, "note_off", CH_DRUMS, note, 0)]
            beat += 0.5
        for start, dur, tones in song["chords"]:
            if start + dur < t0 or start > end_beat:
                continue
            root = min(in_range(tones[0], 36, 47))
            t = max(start, t0)
            while t < min(start + dur, end_beat) - 1e-6:
                on = round((t - t0) * TICKS)
                band += [(on, "note_on", CH_BASS, root, 92), (on + TICKS - 40, "note_off", CH_BASS, root, 0)]
                t += 1.0
    if bed == "xmas":
        programs.append((CH_BASS, EPIANO))
        for start, dur, tones in song["chords"]:
            if start + dur < t0 or start > end_beat:
                continue
            on = max(0, round((start - t0) * TICKS))
            off = round((min(start + dur, end_beat) - t0) * TICKS) - 10
            for pitch in (min(in_range(tones[0], 48, 59)), min(in_range(tones[1], 55, 66)),
                          min(in_range(tones[2], 55, 66)), min(in_range(tones[0], 60, 71))):
                band += [(on, "note_on", CH_BASS, pitch, 70), (off, "note_off", CH_BASS, pitch, 0)]
        beat = 0.0
        while beat < end_beat - t0:
            accent = 80 if beat % 1 == 0 else 52            # on-beats a touch louder, like a shaken bell
            on = round(beat * TICKS)
            band += [(on, "note_on", CH_DRUMS, JINGLE, accent), (on + TICKS // 4, "note_off", CH_DRUMS, JINGLE, 0)]
            beat += 0.5
    if groove:
        programs.append((CH_BASS, BASS_PROGRAM))
        bar = song["beats_per_bar"]
        beat = 0.0
        while beat < end_beat - t0:
            pos = beat % bar
            hits_here = [(LOW_TOM, 70)]                    # toms on every eighth: the driving pulse
            if pos in (0, 2):
                hits_here.append((KICK, 100))
            if pos in (1, 3):
                hits_here.append((CLAP, 85))
            if pos in (1.5, 3.5):
                hits_here.append((MID_TOM, 80))
            on = round(beat * TICKS)
            for note, velocity in hits_here:
                band += [(on, "note_on", CH_DRUMS, note, velocity), (on + TICKS // 4, "note_off", CH_DRUMS, note, 0)]
            beat += 0.5
        for start, dur, tones in song["chords"]:
            if start + dur < t0 or start > end_beat:
                continue
            root = min(in_range(tones[0], 33, 44))
            t = max(start, t0)
            while t < min(start + dur, end_beat) - 1e-6:
                on = round((t - t0) * TICKS)
                band += [(on, "note_on", CH_BASS, root, 90), (on + TICKS // 2 - 20, "note_off", CH_BASS, root, 0)]
                t += 0.5

    tempo = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song["bpm"]), time=0)])
    full = mido.MidiFile(ticks_per_beat=TICKS)
    full.tracks += [tempo, track("Band", band, programs)]
    full.save(song_dir / "arrangement.mid")
    solo = mido.MidiFile(ticks_per_beat=TICKS)
    solo.tracks += [tempo.copy(), track("Marble", marble, [(0, 13)])]
    solo.save(song_dir / "melody.mid")
    json.dump({"instruments": assign, "eighth": beat_s / 2}, open(song_dir / "instruments.json", "w"), indent=1)
    counts = {k: assign.count(k) for k in ORDER}
    print(f"{song['song']}: {len(hits)} hits ({len(notes) - len(hits)} merged), "
          f"{(hits[-1][0] - t0) * beat_s:.1f} s, {song['bpm']} bpm; per instrument {counts}")


def load_from(song_dir: Path) -> dict:
    """preview_songs.load reads <HERE>/<name>.raw.json; point it at this folder."""
    import preview_songs
    preview_songs.HERE = song_dir
    return load(song_dir.name)


def track(name: str, events: list, programs: list) -> mido.MidiTrack:
    t = mido.MidiTrack([mido.MetaMessage("track_name", name=name, time=0)])
    for channel, program in programs:
        t.append(mido.Message("program_change", channel=channel, program=program, time=0))
    now = 0
    for tick, kind, channel, note, velocity in sorted(events, key=lambda e: (e[0], e[1] == "note_on")):
        t.append(mido.Message(kind, channel=channel, note=note, velocity=velocity, time=tick - now))
        now = tick
    return t


if __name__ == "__main__":
    main()
