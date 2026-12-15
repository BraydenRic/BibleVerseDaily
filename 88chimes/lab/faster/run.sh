#!/bin/bash
# bash run.sh <out subfolder> <percent> <samples> <frames>    (frames go to Windows Temp\faster\<sub>)
B="/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"; W=/mnt/c/Users/brays/AppData/Local/Temp/faster
mkdir -p "$W/$1"; cd /mnt/c
"$B" -b --factory-startup --python "$(wslpath -w /home/lm1/BibleVerseDaily/88chimes/lab/faster/scene.py)" -- "$(wslpath -w $W/m.npz)" "$(wslpath -w $W/$1)" "$2" "$3" "$4" 2>&1 | grep -vE "^(Fra:|Saved|$| Time)"
