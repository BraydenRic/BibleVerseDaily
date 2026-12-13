#!/usr/bin/env bash
# Overnight render queue that does NOT depend on the Claude session (user, 2026-12-13: "make sure
# the other one starts after our first render even if this session goes cold"). Start it detached:
#     setsid -f bash marble/overnight_queue.sh > /tmp/overnight_queue.log 2>&1
# Jobs, in order: the Sweden music box (resume if its render stopped), its distance-mixed audio +
# encode; then the Last Christmas marble render + encode. Finished MP4s go to Downloads. Each render
# is resumable (render_frames.py skips finished PNGs); empty placeholder PNGs left by a killed
# render are deleted first so they get re-rendered. Never starts Blender while another blender.exe
# runs (the current render, or the user's own Blender).
set -u
cd "$(dirname "$0")"
MARBLE="$PWD"
B="/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
# Windows tools by full path, run from a Windows folder: in this WSL setup they are not on PATH and
# from a \\wsl.localhost cwd they print nothing (tested 2026-12-13: tasklist then reported no
# blender.exe while a render was running, which would have started a second render on top of it)
WIN=/mnt/c/Windows/System32
win_env() { wslpath "$(cd /mnt/c && "$WIN/cmd.exe" /c "echo %$1%" 2>/dev/null | tr -d '\r')"; }
TEMP_DIR="$(win_env TEMP)"
DOWNLOADS="$(win_env USERPROFILE)/Downloads"
PY="$HOME/rifeenv/bin/python"
STATUS="$MARBLE/overnight_status.txt"            # git-ignored; read in the morning
say() { echo "$(date '+%F %T') $*" | tee -a "$STATUS"; }

blender_running() { (cd /mnt/c && "$WIN/tasklist.exe" /FI "IMAGENAME eq blender.exe" 2>/dev/null) | grep -qi "blender.exe"; }
done_frames() { find "$1" -maxdepth 1 -name 'f_*.png' -size +0 | wc -l; }

render_until_done() {   # <blend> <frames dir> <expected frame count>
  local blend="$1" frames="$2" want="$3" tries=0
  mkdir -p "$frames"
  while [ "$(done_frames "$frames")" -lt "$want" ]; do
    if blender_running; then sleep 60; continue; fi
    tries=$((tries + 1))
    if [ "$tries" -gt 5 ]; then say "GAVE UP on $blend after 5 attempts ($(done_frames "$frames")/$want)"; return 1; fi
    find "$frames" -maxdepth 1 -name 'f_*.png' -size 0 -delete
    say "render $(basename "$blend"): starting/resuming at $(done_frames "$frames")/$want"
    "$B" -b "$(wslpath -w "$blend")" --python "$(wslpath -w "$MARBLE/render_frames.py")" -- "$(wslpath -w "$frames")" \
      >> "$frames.log" 2>&1
  done
  say "render $(basename "$blend"): complete ($want frames)"
}

# 1) Sweden music box
MB_FRAMES="$TEMP_DIR/musicbox_frames"
render_until_done "$MARBLE/musicbox/scene/musicbox_final.blend" "$MB_FRAMES" 1383 && {
  "$PY" "$MARBLE/musicbox/scene/distance_mix.py" "$MARBLE/musicbox/sweden_musicbox_calm_pad.mp3" \
    "$MARBLE/musicbox/scene/listener.csv" "$MARBLE/musicbox/scene/sweden_final_audio.wav" >> "$STATUS" 2>&1
  if "$MARBLE/encode_frames.sh" "$MB_FRAMES" "$MARBLE/musicbox/scene/sweden_final_audio.wav" 60 \
       "$MARBLE/musicbox/scene/musicbox_sweden_final.mp4" >> "$STATUS" 2>&1; then
    cp "$MARBLE/musicbox/scene/musicbox_sweden_final.mp4" "$DOWNLOADS/MUSIC BOX - Sweden FINAL.mp4"
    say "Sweden music box: encoded -> Downloads"
  else
    say "Sweden music box: ENCODE FAILED"
  fi
}

# 2) Last Christmas marble
LC_FRAMES="$TEMP_DIR/lastchristmas_frames"
render_until_done "$MARBLE/lastchristmas-final/course_photo.blend" "$LC_FRAMES" 2049 && {
  if "$MARBLE/encode_frames.sh" "$LC_FRAMES" "$MARBLE/lastchristmas-final/melody.wav" 60 \
       "$MARBLE/lastchristmas-final/lastchristmas_final.mp4" >> "$STATUS" 2>&1; then
    cp "$MARBLE/lastchristmas-final/lastchristmas_final.mp4" "$DOWNLOADS/MARBLE - Last Christmas FINAL.mp4"
    say "Last Christmas: encoded -> Downloads"
  else
    say "Last Christmas: ENCODE FAILED"
  fi
}
say "overnight queue finished"
