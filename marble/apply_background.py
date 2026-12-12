"""Run inside Blender on a course .blend: apply a background preset and save.
    blender.exe -b course.blend --python marble/apply_background.py -- <preset> <out.blend>
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
import backgrounds  # noqa: E402

preset, out = sys.argv[sys.argv.index("--") + 1:][:2]
backgrounds.apply(bpy.context.scene, preset)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("background", preset, "->", out)
