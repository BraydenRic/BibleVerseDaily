#!/bin/bash
# frames + rule text + sound -> preview mp4:  bash assemble.sh <frames_dir> <rule.png> <bell.wav> <out.mp4>
set -euo pipefail
ffmpeg -v error -y -framerate 60 -i "$1/f_%04d.png" -i "$2" -i "$3" -filter_complex "[0][1]overlay=format=auto,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 15 -maxrate 22M -bufsize 11M -profile:v high -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$4"
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact=p=0 "$4"
