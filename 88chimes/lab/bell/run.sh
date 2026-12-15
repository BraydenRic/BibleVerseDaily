#!/bin/bash
# bash run.sh <out_dir_name> <percent> <samples> <frames>   (copies data to local Windows Temp for fast mmap)
D=${BELL_DATA:-$HOME/88lab/bell}
W=/mnt/c/Users/brays/AppData/Local/Temp/bell_v2
mkdir -p "$W/data" "$W/$1"
cp -u "$D/verts.npy" "$D/faces.npy" "$D/ball.npy" "$D/drops.npy" "$D/digits.ttf" "$W/data/"
cd /mnt/c
"/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --factory-startup --python "$(wslpath -w /home/lm1/BibleVerseDaily/88chimes/lab/bell/render.py)" -- \
  'C:\Users\brays\AppData\Local\Temp\bell_v2\data' 'C:\Users\brays\AppData\Local\Temp\bell_v2\'"$1" "$2" "$3" "$4" 2>&1 | grep -vE "^(Fra:|Saved|$| Time)"
