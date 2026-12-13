#!/usr/bin/env bash
# Join a finished PNG frame sequence (render_frames.py) with the audio into the
# upload MP4: x264 crf 16 slow, yuv420p, AAC 256k, faststart. Checks first that no
# frame is missing or empty (a stopped render leaves an empty placeholder).
#   marble/encode_frames.sh <frames_dir (WSL path)> <audio.wav> <fps> <out.mp4>
set -euo pipefail
DIR="$1"; AUDIO="$2"; FPS="$3"; OUT="$4"
first=$(ls "$DIR" | grep -E '^f_[0-9]+\.png$' | sort | head -1)
n=$(ls "$DIR" | grep -cE '^f_[0-9]+\.png$')
empty=$(find "$DIR" -name 'f_*.png' -size 0 | wc -l)
start=$((10#$(echo "$first" | grep -oE '[0-9]+')))
last=$((10#$(ls "$DIR" | grep -E '^f_[0-9]+\.png$' | sort | tail -1 | grep -oE '[0-9]+')))
echo "frames $start-$last: $n files, $empty empty"
if [ "$empty" -gt 0 ] || [ "$n" -ne $((last - start + 1)) ]; then
  echo "NOT COMPLETE: resume the render first"; exit 1
fi
digits=$(echo "$first" | grep -oE '[0-9]+' | tr -d '\n' | wc -c)
ffmpeg -v error -y -framerate "$FPS" -start_number "$start" -i "$DIR/f_%0${digits}d.png" -i "$AUDIO" \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 16 -profile:v high -pix_fmt yuv420p \
  -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
ffprobe -v error -show_entries format=duration,bit_rate -of csv=p=0 "$OUT"
