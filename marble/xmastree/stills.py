"""Check stills of a scene before any video render (2026-12-13 rule: perfect it on stills first).

    blender.exe -b <scene.blend> --python stills.py -- <out_dir> <percent> <samples> <frame,frame,...>
"""
import os
import sys

import bpy

sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu  # noqa: E402

out, pct, spp, frames = sys.argv[sys.argv.index("--") + 1:][:4]
sc = bpy.context.scene
cycles_gpu.enable(sc)
sc.render.resolution_percentage = int(pct)
sc.cycles.samples = int(spp)
r = sc.render
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
for f in frames.split(","):
    sc.frame_set(int(f))
    r.filepath = os.path.join(out, f"s_{int(f):04d}.png")
    bpy.ops.render.render(write_still=True)
    print("still", f, flush=True)
