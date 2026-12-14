#!/bin/bash
# Give each Reel its own opening clip (reels/<R>/cover.mp4) so the question screen never freezes.
#
# Why: without a cover the builder plays scene 1 blurred under the question for the whole intro
# (0 -> 3.627 s, 109 frames), but 01.mp4 is fitted to scene 1's 2.633 s slot (82 frames), so the
# last frame held for ~0.9 s (found 2026-12-14 with ffmpeg freezedetect on every preview).
# Fix: scene 1's raw Flow clip slowed with RIFE to the intro length (+0.1 s margin), then blurred
# with the builder's own _blurred() so it looks exactly like the old intro. A cover is not blurred
# again by the builder. No Real-ESRGAN: the blur hides resolution, a plain upscale is enough.
#   bash softspots/explore/2026-12-13-bestie/make_covers.sh [REELS...]   (default: B..I)
set -euo pipefail
B=/home/lm1/BibleVerseDaily/softspots/explore/2026-12-13-bestie
A=/home/lm1/BibleVerseDaily/architecture
PY=~/rifeenv/bin/python
INTRO=3.627
REELS=("$@"); [ ${#REELS[@]} -eq 0 ] && REELS=(B C D E F G H I)
stretch=$(awk "BEGIN{printf \"%.4f\", ($INTRO + 0.1) / 2.95}")
frames=$(awk "BEGIN{printf \"%d\", ($INTRO + 0.1) * 30 + 1}")
mkdir -p "$B/work"
for r in "${REELS[@]}"; do
  mid="$B/work/${r}1.cover.mp4"; out="$B/reels/$r/cover.mp4"
  $PY "$A/rife_slowmo.py" "$B/clips/${r}1.mp4" "$mid" --stretch "$stretch" --frames "$frames" --fps 30
  (cd /home/lm1/BibleVerseDaily && python3 - "$mid" "$out" "$frames" <<'EOF'
import subprocess, sys
from pathlib import Path
from softspots.frames import WIDTH, HEIGHT, FPS, video_frames
from softspots.reel import _blurred
src, out, count = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                        "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", str(out)],
                       stdin=subprocess.PIPE)
for frame in video_frames(src, count):
    enc.stdin.write(_blurred(frame).tobytes())
enc.stdin.close()
if enc.wait():
    sys.exit("encode failed")
EOF
  )
  echo "$r cover -> $out ($(ffprobe -v error -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$out") frames)"
done
