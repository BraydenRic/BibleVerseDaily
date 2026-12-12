"""Pick the lyric lines (from lrclib, a public lyrics database) that match the
words Whisper heard in our section; write lyrics.local.json. Prints only counts
and a match score, never the lyrics (they stay in git-ignored local files).

    python3 marble/snowman/pick_lyrics.py
"""
import difflib
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
entry = json.load(open(HERE / "lrclib.local.json"))[0]
lines = [l.strip() for l in entry["plainLyrics"].splitlines() if l.strip()]
heard = [w["w"] for w in json.load(open(HERE / "words.local.json"))["words"]]
norm = lambda s: re.sub(r"[^a-z ]", "", s.lower()).split()
target = norm(" ".join(heard))
best = (0.0, 0, 0)
for s in range(len(lines)):
    for e in range(s + 1, min(len(lines), s + 16) + 1):
        cand = norm(" ".join(lines[s:e]))
        score = difflib.SequenceMatcher(a=cand, b=target, autojunk=False).ratio()
        if score > best[0]:
            best = (score, s, e)
score, s, e = best
json.dump({"lines": lines[s:e], "source": f"lrclib.net id {entry['id']}"}, open(HERE / "lyrics.local.json", "w"))
print(f"picked lines {s}-{e - 1} ({e - s} lines) of {len(lines)}, word match {score:.2f}")
