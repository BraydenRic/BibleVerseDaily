"""Render full-resolution stills of a photoreal course at chosen frames, for checks
BEFORE a full render (user rule 2026-12-12: perfect on stills, render once).
    blender.exe -b course_photo.blend --python marble/closeup_stills.py -- <out_dir> name:frame [name:frame ...]
"""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cycles_gpu  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]
sc = bpy.context.scene
cycles_gpu.enable(sc)
for item in args[1:]:
    name, f = item.split(":")
    sc.frame_set(int(f))
    sc.render.filepath = os.path.join(out, f"cu_{name}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("still", name, f, round(time.time() - t, 1), "s")
