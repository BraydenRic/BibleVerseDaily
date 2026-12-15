#!/bin/bash
# bash run.sh <out_dir_name> <percent> <samples> <frames>   (data in the scratchpad, frames in Windows Temp)
D=${BELL_DATA:-/tmp/claude-1000/s/024195683417/scratchpad/bell}
export SHAKE_FROM=643 WSLENV=SHAKE_FROM
"/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b --python "$(wslpath -w "$(dirname "$(realpath "$0")")/render.py")" -- \
  "$(wslpath -w "$D")" 'C:\Users\brays\AppData\Local\Temp\bell_demo\'"$1" "$2" "$3" "$4"
