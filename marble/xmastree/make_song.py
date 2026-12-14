"""Notes + audio for the Christmas-tree marble demo (2026-12-13, user idea: "a marble that drops
down around a Christmas tree in a circle and hits the branches and that makes the notes").

    ~/rifeenv/bin/python marble/xmastree/make_song.py jingle  -> jingle_notes.json, jingle.wav

"Jingle Bells" (Pierpont, 1857, public domain), chorus line 1, C major, 120 bpm, one lead-in
second. Sound: celesta with a soft glockenspiel an octave up (fluidsynth + MuseScore_General).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import mido

HERE = Path(__file__).parent
SF2 = Path.home() / "sf2/msg/MuseScore_General.sf2"
FLUID = Path.home() / "fsenv/bin/fluidsynth"
LEAD_S = 1.0
SONGS = {   # (beat, beats long, midi[, velocity])
    # tree v2 (2026-12-13, after the user rejected demo 1): chorus line 1 + the closing line
    # ("... one-horse open sleigh", ending G G F D C) so it lands on the home note. The 4-beat "way"
    # would be a 2 s gap = a 2 m hop for the ball, so the bell is struck again softly halfway
    # (same pitch, velocity 62): the longest gap is 1 s.
    "jingle2": {"bpm": 120, "lead": 2.0, "notes": [(0, 1, 76), (1, 1, 76), (2, 2, 76), (4, 1, 76), (5, 1, 76), (6, 2, 76),
                                      (8, 1, 76), (9, 1, 79), (10, 1.5, 72), (11.5, 0.5, 74), (12, 2, 76),
                                      (14, 2, 76, 62),
                                      (16, 1, 77), (17, 1, 77), (18, 1.5, 77), (19.5, 0.5, 77),
                                      (20, 1, 77), (21, 1, 76), (22, 1, 76), (23, 0.5, 76), (23.5, 0.5, 76),
                                      (24, 1, 79), (25, 1, 79), (26, 1, 77), (27, 1, 74), (28, 4, 72)]},
    "jingle": {"bpm": 120, "notes": [(0, 1, 76), (1, 1, 76), (2, 2, 76), (4, 1, 76), (5, 1, 76), (6, 2, 76),
                                     (8, 1, 76), (9, 1, 79), (10, 1.5, 72), (11.5, 0.5, 74), (12, 4, 76)]},
}


def main(name):
    song = SONGS[name]
    beat = 60 / song["bpm"]
    lead = song.get("lead", LEAD_S)     # v2: 2 s to show the tree and the ball on the star first
    notes = [{"t": round(lead + n[0] * beat, 4), "dur": n[1] * beat, "midi": n[2], "vel": n[3] if len(n) > 3 else 105}
             for n in song["notes"]]
    (HERE / f"{name}_notes.json").write_text(json.dumps({"song": name, "bpm": song["bpm"], "notes": notes}, indent=1))
    mid = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    ev = [(0, mido.Message("program_change", channel=0, program=8)),      # celesta
          (0, mido.Message("program_change", channel=1, program=9))]      # glockenspiel
    for n in notes:
        on = round(n["t"] / beat * 480)
        off = on + round(max(n["dur"], 1.0) / beat * 480)
        ev += [(on, mido.Message("note_on", channel=0, note=n["midi"], velocity=n["vel"])),
               (off, mido.Message("note_off", channel=0, note=n["midi"])),
               (on, mido.Message("note_on", channel=1, note=n["midi"] + 12, velocity=round(45 * n["vel"] / 105))),
               (off, mido.Message("note_off", channel=1, note=n["midi"] + 12))]
    ev.sort(key=lambda e: (e[0], e[1].type == "note_on"))
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song["bpm"])))
    now = 0
    for tick, msg in ev:
        tr.append(msg.copy(time=tick - now))
        now = tick
    tr.append(mido.MetaMessage("end_of_track", time=480 * 4))
    with tempfile.TemporaryDirectory() as tmp:
        m, w = Path(tmp) / "s.mid", Path(tmp) / "s.wav"
        mid.save(m)
        subprocess.run([str(FLUID), "-ni", "-g", "0.7", "-r", "48000", "-F", str(w), str(SF2), str(m)], check=True,
                       capture_output=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                        str(HERE / f"{name}.wav")], check=True)
    print(f"{name}: {len(notes)} notes, last at {notes[-1]['t']} s -> {name}_notes.json, {name}.wav")


if __name__ == "__main__":
    main(sys.argv[1])
