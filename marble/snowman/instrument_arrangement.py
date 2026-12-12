"""Snowman, no vocals (the proven marble format): the chorus melody played hit by
hit on the instrument the marble lands on, over a soft string pad.

User (2026-12-12): back to the proven format without lyrics, but with "the
different instrument things like we talked about". Each phrase gets its own
instrument, and every hit SOUNDS like the object it lands on.

Writes, next to this file in ../snowman-inst/:
- melody.mid: one note per hit (what Marble Studio plays),
- instruments.json: the instrument for each hit (read by add_instruments.py),
- melody.wav: the arrangement rendered with FluidR3_GM (Marble Studio imports it).

    python3 marble/snowman/instrument_arrangement.py
"""
import json
import subprocess
from pathlib import Path

import mido

HERE = Path(__file__).parent
import sys
KIT = sys.argv[1] if len(sys.argv) > 1 else "v1"          # v2 = the detailed kit (2026-12-12 evening)
OUT = HERE.parent / ("snowman-inst2" if KIT == "v2" else "snowman-inst")
OUT.mkdir(exist_ok=True)
SPEC = json.load(open(HERE / "hooktheory.json"))
DOTTED_Q_BPM = 66                       # a touch slower than Hooktheory's 70: closer to the record
EIGHTH = 60.0 / (DOTTED_Q_BPM * 3)
FIRST, LAST = 6, 107                    # "Don't cry…" through the famous middle (~31 s)
TICKS = 480                             # per eighth note
TONIC = 61
DEG = {"1": 0, "2": 2, "3": 4, "4": 5, "5": 7, "6": 9, "7": 11, "#5": 8}
# instrument per phrase: (name, MIDI channel, GM program, octave shift)
INSTR = {
    "xylophone": (0, 13, 12),
    "glassbell": (1, 8, 12),            # celesta
    "handbell": (2, 14, 12),            # tubular bells
    "pianokeys": (3, 0, 12),
    "trumpet": (4, 56, 0),
}
ORDER = ["xylophone", "glassbell", "handbell", "pianokeys", "trumpet", "xylophone", "glassbell", "handbell"]
PAD_VEL = 46
if KIT == "v2":
    # v2 kit (build_instruments_v2.py): every piece is bar-shaped; gentle Christmas
    # timbres for Snowman. GM: music box 10, glockenspiel 9, marimba 12, piano 0,
    # steel drums 114, celesta 8.
    INSTR = {
        "musicbox": (0, 10, 12),
        "glock": (1, 9, 12),
        "marimba": (2, 12, 12),
        "piano": (3, 0, 12),
        "steelpan": (4, 114, 12),
        "crystal": (6, 8, 12),           # channel 5 is the pad
    }
    ORDER = ["musicbox", "glock", "marimba", "piano", "steelpan", "crystal", "musicbox", "glock"]
    # user (2026-12-12): "the background noise is a little bit overpowering … needs
    # to be a little quieter" -> the pad drops from velocity 46 to 20 (about -9 dB more)
    PAD_VEL = 20
PHRASE = 12                             # hits per instrument before it changes
SF2 = Path.home() / "sf2/x/usr/share/sounds/sf2/FluidR3_GM.sf2"
FLUID = Path.home() / "fsenv/bin/fluidsynth"

events, marble, assign = [], [], []
hits = [n for n in SPEC["notes"] if FIRST <= n[1] <= LAST]
for i, (sd, beat, octave, dur) in enumerate(hits):
    name = ORDER[min(i // PHRASE, len(ORDER) - 1)]
    ch, prog, shift = INSTR[name]
    pitch = TONIC + DEG[sd] + 12 * octave + shift
    a = round((beat - FIRST) * TICKS)
    b = a + round(max(dur, 1.0) * TICKS) - 2
    events += [(a, "note_on", ch, pitch, 100), (b, "note_off", ch, pitch, 0)]
    marble += [(a, "note_on", 0, pitch, 100), (a + TICKS // 2, "note_off", 0, pitch, 0)]
    assign.append(name)
# soft string pad on the chords (applied chords: 5 = V of the root degree's chord)
CH_PAD = 5
for root, typ, beat, dur, inv, applied, adds in SPEC["chords_root_type_beat_dur_inv_applied_adds"]:
    if not FIRST <= beat <= LAST:
        continue
    deg_pc = DEG[str(root)]
    pc = (deg_pc + 7) % 12 if applied == 5 else deg_pc           # V/x: a fifth above x
    minor = (not applied) and root in (2, 3, 6)
    triad = [0, 3 if minor else 4, 7] + ([11 if root in (1, 4) else 10] if typ == 7 else [])
    base = TONIC - 12 + pc
    a = round((beat - FIRST) * TICKS)
    for iv in triad:
        events += [(a, "note_on", CH_PAD, base + iv, PAD_VEL), (a + dur * TICKS - 4, "note_off", CH_PAD, base + iv, 0)]


def track(name, evs, programs):
    t = mido.MidiTrack([mido.MetaMessage("track_name", name=name, time=0)])
    for ch, prog in programs:
        t.append(mido.Message("program_change", channel=ch, program=prog, time=0))
    now = 0
    for tick, kind, ch, note, vel in sorted(evs, key=lambda e: (e[0], e[1] == "note_on")):
        t.append(mido.Message(kind, channel=ch, note=note, velocity=vel, time=tick - now))
        now = tick
    return t


tempo = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=round(EIGHTH * 1_000_000), time=0)])
full = mido.MidiFile(ticks_per_beat=TICKS)
full.tracks += [tempo, track("Band", events, [(c, p) for c, p, _ in INSTR.values()] + [(CH_PAD, 49)])]
full.save(OUT / "arrangement.mid")
solo = mido.MidiFile(ticks_per_beat=TICKS)
solo.tracks += [tempo.copy(), track("Marble", marble, [(0, 13)])]
solo.save(OUT / "melody.mid")
json.dump({"instruments": assign, "eighth": EIGHTH}, open(OUT / "instruments.json", "w"), indent=1)
raw = OUT / "raw.wav"
subprocess.run([str(FLUID), "-ni", "-g", "0.8", "-r", "48000", "-F", str(raw), str(SF2), str(OUT / "arrangement.mid")],
               check=True, capture_output=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000",
                str(OUT / "melody.wav")], check=True)
raw.unlink()
counts = {k: assign.count(k) for k in INSTR}
print(f"{len(hits)} hits, {len(hits) * 0 + (hits[-1][1] - FIRST) * EIGHTH:.1f} s; per instrument {counts}")
