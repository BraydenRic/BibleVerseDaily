#!/bin/bash
# Fit each Flow clip (720x1280, 24 fps, ~3.03 s) to its slot in the Soft Spots template and upscale it:
#   slots on "Let Go" (softspots/account.json hit_seconds): 2.633 3.125 3.304 3.208 2.628 3.135 s
#   RIFE to 30 fps for every clip (smooth in-betweens), slowed only when the slot is longer than the clip
#   then Real-ESRGAN to 1440x2560 (architecture/sr_upscale.py), the max-quality default.
# GPU work: run only when the tree render has finished (marble/render_job_status.txt "encoded ->").
#   bash softspots/explore/2026-12-13-bestie/process_clips.sh [KEYS...]   (default: all 48)
set -euo pipefail
B=/home/lm1/BibleVerseDaily/softspots/explore/2026-12-13-bestie
A=/home/lm1/BibleVerseDaily/architecture
PY=~/rifeenv/bin/python
SLOTS=(2.633 3.125 3.304 3.208 2.628 3.135)
KEYS=("$@")
if [ ${#KEYS[@]} -eq 0 ]; then for r in B C D E F G H I; do for i in 1 2 3 4 5 6; do KEYS+=("$r$i"); done; done; fi
mkdir -p "$B/work"
for k in "${KEYS[@]}"; do
  r=${k:0:1}; i=${k:1:1}; slot=${SLOTS[$((i-1))]}
  out="$B/reels/$r/0$i.mp4"
  [ -s "$out" ] && { echo "skip $k (done)"; continue; }
  src="$B/clips/$k.mp4"; mid="$B/work/$k.fit.mp4"
  # RIFE for every clip: it also turns 24 fps into smooth 30 fps; it only slows clips whose slot is longer
  stretch=$(awk "BEGIN{s=($slot + 0.1) / 2.95; if (s < 1) s = 1; printf \"%.4f\", s}")
  frames=$(awk "BEGIN{printf \"%d\", ($slot + 0.1) * 30 + 1}")
  $PY "$A/rife_slowmo.py" "$src" "$mid" --stretch "$stretch" --frames "$frames" --fps 30
  $PY "$A/sr_upscale.py" "$mid" "$out" --size 1440x2560
  echo "$k -> $out ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out") s, slot $slot)"
done
