#!/bin/bash
# bash run.sh <out subfolder> <percent> <samples> <frames>
B="/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
W=/mnt/c/Users/brays/AppData/Local/Temp/gravity
mkdir -p "$W/$1"
cp -u "$HOME/88lab/gravity/sim.npz" "$W/sim.npz"
cd /mnt/c
"$B" -b --factory-startup --python "$(wslpath -w /home/lm1/BibleVerseDaily/88chimes/lab/gravity/scene.py)" -- \
  "$(wslpath -w "$W/sim.npz")" "$(wslpath -w "$W/$1")" "$2" "$3" "$4" 2>&1 | grep -vE "^(Fra:|Saved|$| Time)"
