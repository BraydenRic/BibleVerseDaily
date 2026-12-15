#!/bin/bash
# frames + rule text + sound -> mp4 (verifies exact contiguous frames):
#   bash assemble.sh <frames_dir> <rule.png> <bell.wav> <out.mp4> <expected_frames>
set -euo pipefail
EXP=${5:-0}
if [ "$EXP" -gt 0 ]; then
  GOT=$(find "$1" -maxdepth 1 -name 'f_*.png' -size +0c | wc -l)
  if [ "$GOT" -ne "$EXP" ]; then
    echo "ERROR: expected $EXP non-empty frames in $1, found $GOT" >&2
    exit 1
  fi
fi
ffmpeg -v error -y -framerate 60 -i "$1/f_%04d.png" -i "$2" -i "$3" -filter_complex "[0][1]overlay=format=auto,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 15 -maxrate 22M -bufsize 11M -profile:v high -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$4"
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact=p=0 "$4"
