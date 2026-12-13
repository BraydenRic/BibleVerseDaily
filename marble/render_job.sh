#!/usr/bin/env bash
# One final render, detached from the Claude session (same safeguards as overnight_queue.sh):
# waits while any blender.exe runs, resumes a stopped render (empty placeholder PNGs deleted),
# encodes with the audio once every frame exists, copies the MP4 to Downloads.
#   setsid -f bash marble/render_job.sh <blend> <frames dir name in Windows TEMP> <frame count> \
#       <audio.wav> <out.mp4> "<Downloads file name>" > <log> 2>&1 < /dev/null
# Status lines go to marble/render_job_status.txt (git-ignored).
set -u
cd "$(dirname "$0")"
MARBLE="$PWD"
BLEND="$1"; FRAMES_NAME="$2"; WANT="$3"; AUDIO="$4"; OUT="$5"; DL_NAME="$6"
B="/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
WIN=/mnt/c/Windows/System32                     # full paths, run from /mnt/c (see overnight_queue.sh)
win_env() { wslpath "$(cd /mnt/c && "$WIN/cmd.exe" /c "echo %$1%" 2>/dev/null | tr -d '\r')"; }
FRAMES="$(win_env TEMP)/$FRAMES_NAME"
DOWNLOADS="$(win_env USERPROFILE)/Downloads"
STATUS="$MARBLE/render_job_status.txt"
say() { echo "$(date '+%F %T') $*" | tee -a "$STATUS"; }
blender_running() { (cd /mnt/c && "$WIN/tasklist.exe" /FI "IMAGENAME eq blender.exe" 2>/dev/null) | grep -qi "blender.exe"; }
done_frames() { find "$FRAMES" -maxdepth 1 -name 'f_*.png' -size +0 | wc -l; }

mkdir -p "$FRAMES"
tries=0
while [ "$(done_frames)" -lt "$WANT" ]; do
  if blender_running; then sleep 60; continue; fi
  tries=$((tries + 1))
  if [ "$tries" -gt 5 ]; then say "GAVE UP on $(basename "$BLEND") after 5 attempts ($(done_frames)/$WANT)"; exit 1; fi
  find "$FRAMES" -maxdepth 1 -name 'f_*.png' -size 0 -delete
  say "render $(basename "$BLEND"): starting/resuming at $(done_frames)/$WANT"
  "$B" -b "$(wslpath -w "$BLEND")" --python "$(wslpath -w "$MARBLE/render_frames.py")" -- "$(wslpath -w "$FRAMES")" \
    >> "$FRAMES.log" 2>&1
done
say "render $(basename "$BLEND"): complete ($WANT frames)"
if "$MARBLE/encode_frames.sh" "$FRAMES" "$AUDIO" 60 "$OUT" >> "$STATUS" 2>&1; then
  cp "$OUT" "$DOWNLOADS/$DL_NAME"
  say "encoded -> Downloads/$DL_NAME"
else
  say "ENCODE FAILED"
fi
