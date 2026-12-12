"""Hits, audio and karaoke lyrics for the real-vocals Snowman marble video.

Inputs (made earlier):
- ig_audio/s12.m4a: Instagram original-sound upload "Snowman" (60 s, original
  speed, the whole chorus); the section starts at 25.0 s of it.
- vocal_notes.json: every sung note (marble/vocal_notes.py on the Demucs stem).
- words.local.json: Whisper large-v3 word timestamps on the vocal stem; optional
  lyrics.local.json to correct the wording (both kept out of git: lyrics are
  copyrighted text, and Claude must not type them out).

Outputs:
- hits.json: hit times (video seconds) + pitch + which ones are chimney
  teleports (the marble hides through the longest held notes),
- song.wav: the real song section + a soft bell on every hit (the "beats"),
- lyrics.ass: karaoke subtitles (Nunito Heavy), each word filling as it's sung.

    python3 marble/snowman/vocal_hits.py
"""
import difflib
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SECTION_START = 25.0          # s12.m4a time where section.wav (and vocal_notes) begin
VIDEO_START = 0.66            # section time at video t=0: just before "I want you to know"
FIRST_NOTE = 1.2              # ignore the tail of the previous line before this (section time)
MERGE_GAP = 0.12              # notes closer than this join the previous hit
TELEPORTS = 3                 # the longest gaps become chimney teleports
RATE = 48000

vn = json.load(open(HERE / "vocal_notes.json"))
notes = [n for n in vn["notes"] if n["t"] >= FIRST_NOTE]
hits = []
for n in notes:
    if hits and n["t"] - hits[-1]["t"] < MERGE_GAP:
        continue
    hits.append({"t": round(n["t"] - VIDEO_START, 3), "midi": n["midi"]})
gaps = sorted(range(len(hits) - 1), key=lambda i: hits[i + 1]["t"] - hits[i]["t"], reverse=True)
teleport_at = []
for i in gaps:                              # longest gaps first, at least 4 notes apart, not at the ends
    if 2 < i < len(hits) - 3 and all(abs(i - j) >= 4 for j in teleport_at):
        teleport_at.append(i)
    if len(teleport_at) == TELEPORTS:
        break
teleport_at.sort()
for i in teleport_at:
    hits[i]["teleport"] = True
json.dump({"hits": hits, "song_start": SECTION_START + VIDEO_START}, open(HERE / "hits.json", "w"), indent=1)

# --- audio: the real section + quiet bells on the hits ---------------------
raw = HERE / "song_raw.wav"
end = hits[-1]["t"] + 2.2
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(SECTION_START + VIDEO_START), "-t", str(end),
                "-i", str(HERE / "ig_audio/s12.m4a"), "-ar", str(RATE), "-ac", "2", str(raw)], check=True)
with wave.open(str(raw)) as w:
    song = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(np.float32) / 32768


def bell(freq, seconds=0.9):
    t = np.arange(int(seconds * RATE)) / RATE
    out = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / d)
              for r, a, d in ((1, 1.0, 0.5), (2.0, 0.3, 0.25), (4.07, 0.08, 0.12)))
    return out * np.minimum(1, t / 0.003)


bells = np.zeros(len(song), np.float32)
for h in hits:
    m = h["midi"]
    while m < 72:                           # up into the music-box register so it rings above the voice
        m += 12
    tone = bell(440 * 2 ** ((m - 69) / 12))
    i = int(h["t"] * RATE)
    bells[i:i + len(tone)] += tone[: len(bells) - i]
bells *= 0.16 / max(1e-6, np.abs(bells).max())
mix = song + bells[:, None]
mix *= 0.95 / np.abs(mix).max()
with wave.open(str(HERE / "song_mix_raw.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(HERE / "song_mix_raw.wav"), "-af", "loudnorm=I=-14:TP=-1.5",
                "-ar", str(RATE), str(HERE / "song.wav")], check=True)
raw.unlink()
(HERE / "song_mix_raw.wav").unlink()

# --- karaoke lyrics: correct words, timed by Whisper's words ----------------
# words come from the recording itself (Whisper large-v3 on the vocal stem, words.local.json);
# an optional lyrics.local.json {"lines": [...]} pasted by the user overrides the wording.
heard = json.load(open(HERE / "words.local.json"))["words"]
if (HERE / "lyrics.local.json").exists():
    lines = json.load(open(HERE / "lyrics.local.json"))["lines"]
else:
    lines, cur = [], []
    for k, w in enumerate(heard):
        cur.append(w["w"])
        gap = heard[k + 1]["t0"] - w["t1"] if k + 1 < len(heard) else 9
        if gap > 0.45 or len(cur) >= 7:
            lines.append(" ".join(cur))
            cur = []
    if cur:
        lines.append(" ".join(cur))
want = [w for line in lines for w in line.split()]
norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
sm = difflib.SequenceMatcher(a=[norm(w) for w in want], b=[norm(w["w"]) for w in heard], autojunk=False)
t0 = [None] * len(want)
for a, b, size in sm.get_matching_blocks():
    for k in range(size):
        t0[a + k] = heard[b + k]["t0"]
# fill unmatched words by interpolating between matched neighbours
known = [i for i, t in enumerate(t0) if t is not None]
for i in range(len(want)):
    if t0[i] is None:
        lo = max([k for k in known if k < i], default=None)
        hi = min([k for k in known if k > i], default=None)
        if lo is not None and hi is not None:
            t0[i] = t0[lo] + (t0[hi] - t0[lo]) * (i - lo) / (hi - lo)
        else:
            t0[i] = t0[lo] + 0.3 * (i - lo) if lo is not None else 0.0
# snap each word to the first sung note at/after its Whisper start (exact onset)
note_times = [n["t"] for n in vn["notes"]]
t0 = [min((nt for nt in note_times if nt >= t - 0.12), default=t) for t in t0]
t0 = [t - VIDEO_START for t in t0]


def ts(sec):
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int(sec % 3600 // 60):02d}:{sec % 60:05.2f}"


ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
       "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
       "MarginR, MarginV, Encoding",
       # sung words fill warm white over soft lilac; dark navy outline + soft shadow
       "Style: Karaoke,Nunito Heavy,74,&H00F2F8FF,&H80E8C8D8,&H00402018,&H64200A08,0,0,0,0,100,100,1,0,1,4,3,8,60,60,250,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
i = 0
for li, line in enumerate(lines):
    n = len(line.split())
    starts = t0[i:i + n]
    nxt = t0[i + n] if i + n < len(t0) else starts[-1] + 1.6
    line_end = min(nxt - 0.27, starts[-1] + 2.2)      # gone before the next line fades in (no stacking)
    show_from = starts[0] - 0.25
    parts = []
    for k, word in enumerate(line.split()):
        end_k = starts[k + 1] if k + 1 < n else line_end
        dur_cs = max(1, round((end_k - starts[k]) * 100))
        parts.append(f"{{\\kf{dur_cs}}}{word} ")
    lead = max(0, round((starts[0] - show_from) * 100))
    text = f"{{\\fad(120,160)\\k{lead}}}" + "".join(parts).rstrip()
    ass.append(f"Dialogue: 0,{ts(show_from)},{ts(line_end)},Karaoke,,0,0,0,,{text}")
    i += n
(HERE / "lyrics.ass").write_text("\n".join(ass) + "\n")
print(f"{len(hits)} hits (from {len(notes)} notes), teleports at {teleport_at}, "
      f"last hit {hits[-1]['t']:.2f} s; {len(lines)} lyric lines")
