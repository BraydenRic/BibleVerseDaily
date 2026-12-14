#!/bin/bash
# Overnight chain (2026-12-14): wait for the tree render to finish (GPU), then upscale/fit all 48 clips
# and build the 8 Soft Spots preview Reels (song mixed in). Nothing is posted or scheduled.
#   setsid -f bash softspots/explore/2026-12-13-bestie/after_render.sh > .../after_render.log 2>&1 < /dev/null
cd /home/lm1/BibleVerseDaily
B=softspots/explore/2026-12-13-bestie
LOG=$B/after_render.status
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
say "waiting for the tree render"
# the LAST line only, and the tree's own file name: the status file still holds older jobs' lines
# (the first launch matched the Carol job's "encoded ->" and started at once; stopped within 15 s)
until tail -1 marble/render_job_status.txt | grep -qE "encoded -> Downloads/XMAS TREE BELLS|ENCODE FAILED|GAVE UP on tree2"; do sleep 60; done
if ! tail -1 marble/render_job_status.txt | grep -q "XMAS TREE BELLS"; then say "tree render did not encode: $(tail -1 marble/render_job_status.txt)"; exit 1; fi
say "tree render: $(tail -1 marble/render_job_status.txt)"
sleep 30   # let the encode's ffmpeg release everything
say "processing clips"
if bash $B/process_clips.sh >> $B/after_render.log 2>&1; then say "clips done"; else say "CLIPS FAILED (see after_render.log)"; exit 1; fi
for r in B C D E F G H I; do
  if python -m softspots preview $B/reels/$r >> $B/after_render.log 2>&1; then say "preview $r built"; else say "PREVIEW $r FAILED"; fi
done
say "all done"
