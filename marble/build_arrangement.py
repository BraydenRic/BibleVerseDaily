"""Build a multi-instrument MIDI arrangement from Hooktheory data.

Why: test 1 was a lone bell melody; the user wants "all the different
instruments" (the iconic hook, chords, bass, beat). Track 0 is the LEAD the
marble plays (intro hook, then the chorus melody); the rest is accompaniment
heard under it. GM programs so fluidsynth + a GM soundfont renders it.
Usage: python3 marble/build_arrangement.py <dir with arrangement.json> <chorus notes.json>
"""
import json
import sys
from pathlib import Path

import mido

TICKS = 480
DEG = {"1": 0, "2": 2, "3": 4, "4": 5, "5": 7, "6": 9, "7": 11}
TONIC = 61                     # Db4
INTRO_BEATS = 16               # how much of the intro to keep before the chorus

# chord voicings, semitones above the chord root (root given as a scale degree 1..7)
VOICING = {9: [0, 4, 7, 11, 14],          # maj9
           "6": [0, 4, 7, 9],              # add6
           "m7i1": [-9, -5, -2, 0]}        # iii7 first inversion (Ab C Eb F over F root)
STAB = [0.0, 0.75, 1.5, 2.0, 2.75, 3.5]   # 3-3-2 rhythm in beats within each 4-beat bar... 
STAB = [0.0, 0.75, 1.5]                    # tresillo per 2 beats (Hooktheory's intro stabs)


def pitch(sd, octave, base=TONIC):
    return base + DEG[str(sd)] + 12 * octave


def add(track_events, ch, start_beat, dur_beats, note, vel):
    a = round(start_beat * TICKS)
    b = a + max(1, round(dur_beats * TICKS) - 2)
    track_events.append((a, "note_on", ch, note, vel))
    track_events.append((b, "note_off", ch, note, 0))


def to_track(name, program, ch, events):
    t = mido.MidiTrack()
    t.append(mido.MetaMessage("track_name", name=name, time=0))
    if program is not None:
        t.append(mido.Message("program_change", channel=ch, program=program, time=0))
    now = 0
    for tick, kind, c, note, vel in sorted(events, key=lambda e: (e[0], e[1] == "note_on")):
        t.append(mido.Message(kind, channel=c, note=note, velocity=vel, time=tick - now))
        now = tick
    return t


def main(folder, chorus_path):
    arr = json.load(open(Path(folder) / "arrangement.json"))
    chorus = json.load(open(chorus_path))
    lead, chords, bass, drums = [], [], [], []
    # --- lead: intro hook (beats < INTRO_BEATS+1), then the chorus melody shifted after it
    for sd, beat, octv, dur in arr["intro_notes"]:
        if beat < INTRO_BEATS + 1:
            add(lead, 0, beat - 1, dur, pitch(sd, octv - 1), 110)     # hook an octave lower than written
    for sd, beat, octv, dur in chorus["notes"]:
        add(lead, 0, INTRO_BEATS + beat - 1, dur, pitch(sd, octv), 112)
    total = INTRO_BEATS + 32
    # --- chord stabs in the tresillo rhythm over the whole piece
    plan = [(r, t, b - 1, d) for r, t, b, d in arr["intro_chords"] if b <= INTRO_BEATS]
    plan += [(r, t, INTRO_BEATS + b - 1, d) for r, t, b, d in arr["chorus_chords"]]
    for root, typ, start, dur in plan:
        base = pitch(root, -1)                              # chord root around Db3..C4
        key = typ if typ in VOICING else int(typ)
        for bar in range(int(dur // 2)):
            for off in STAB:
                for iv in VOICING[key]:
                    add(chords, 1, start + bar * 2 + off, 0.4, base + iv, 70)
        # bass: root on the same tresillo, two octaves down
        for bar in range(int(dur // 2)):
            for off in STAB:
                add(bass, 2, start + bar * 2 + off, 0.45 if off < 1.5 else 0.4, base - 12, 95)
    # --- drums (GM ch 10 = index 9): dembow, kick on every beat, snare on the "and-a"
    for beat in range(total):
        add(drums, 9, beat, 0.2, 36, 92)                   # kick
        if beat % 2 == 1:
            pass
        for off in (0.75,):
            add(drums, 9, beat + off, 0.2, 38 if beat % 2 == 0 else 39, 64)   # snare / clap
        add(drums, 9, beat + 0.5, 0.1, 42, 38)             # closed hat
    mid = mido.MidiFile(ticks_per_beat=TICKS)
    tempo = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(arr["bpm"]), time=0),
                            mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0)])
    mid.tracks.append(tempo)
    mid.tracks.append(to_track("Lead (marble)", 56, 0, lead))      # 56 = trumpet
    mid.tracks.append(to_track("Chords", 4, 1, chords))            # 4 = electric piano
    mid.tracks.append(to_track("Bass", 38, 2, bass))               # 38 = synth bass
    mid.tracks.append(to_track("Drums", None, 9, drums))
    out = Path(folder) / "arrangement.mid"
    mid.save(out)
    # the marble's own MIDI: lead only (Marble Studio plays one part)
    solo = mido.MidiFile(ticks_per_beat=TICKS)
    solo.tracks.append(tempo.copy())
    # In the intro the hook alone is too sparse for a satisfying run (one hit per 2 beats),
    # so the marble also strikes the chord stabs (audible in the mix) until the chorus.
    marble = list(lead)
    hook_ticks = {e[0] for e in lead if e[1] == "note_on"}
    top = {}
    for tick, kind, ch, note, vel in chords:
        if kind == "note_on" and tick < INTRO_BEATS * TICKS:
            top[tick] = max(top.get(tick, 0), note)
    for tick, note in top.items():
        if all(abs(tick - h) > TICKS // 8 for h in hook_ticks):
            marble.append((tick, "note_on", 0, note + 12, 100))
            marble.append((tick + TICKS // 3, "note_off", 0, note + 12, 0))
    solo.tracks.append(to_track("Marble", 56, 0, marble))
    solo.save(Path(folder) / "melody.mid")
    print(out, f"{mid.length:.2f} s; lead notes {len(lead)//2}; marble hits {len(marble)//2}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
