#!/usr/bin/env bash
set -eu
TAG="${1:?tag}" SCALE="${2:?scale}" SPP="${3:?spp}" FRAMES="${4:?frames}"
WIN_BASE="C:\\Users\\brays\\AppData\\Local\\Temp\\constellation"
MNT_BASE="/mnt/c/Users/brays/AppData/Local/Temp/constellation"
mkdir -p "$MNT_BASE/$TAG"
cp -u ~/88lab/constellation/sim.npz "$MNT_BASE/sim.npz"
cp -f /home/lm1/BibleVerseDaily/88chimes/lab/constellation/scene.py "$MNT_BASE/scene.py"
[ -f "$MNT_BASE/studio_small_09_2k.exr" ] || cp -f /home/lm1/hdri/ph/studio_small_09_2k.exr "$MNT_BASE/studio_small_09_2k.exr"
cd /mnt/c
"/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" \
    -b --factory-startup --python-exit-code 1 \
    -P "$WIN_BASE\\scene.py" -- \
    "$WIN_BASE\\sim.npz" "$WIN_BASE\\$TAG" "$SCALE" "$SPP" "$FRAMES" 2>&1 | grep -vE "^(Fra:|Saved|$| Time)"
