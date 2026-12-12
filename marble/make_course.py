"""Run inside Blender (background): build a Marble Studio course from a MIDI.

    blender.exe -b --factory-startup? no: user prefs needed for the add-on, so
    blender.exe -b --python marble/make_course.py -- <song_dir> [fps_id] [seed]

Writes <song_dir>/course.blend. Marble Studio picks up <name>.wav next to the
MIDI automatically. Vertical 1080x1920 for Reels.
"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
song_dir = argv[0]
fps_id = argv[1] if len(argv) > 1 else "FPS_30"

# empty scene: drop the default cube / light, keep the scene itself
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

scene = bpy.context.scene
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
scene.mms.frame_rate = fps_id          # its update callback sets the scene fps and records the choice
print("fps:", r.fps, r.fps_base)

midi = os.path.join(song_dir, "melody.mid")
res = bpy.ops.mms.generate_course(filepath=midi)
print("generate:", res, "frames", scene.frame_start, scene.frame_end)
out = os.path.join(song_dir, "course.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out, "objects", len(bpy.data.objects))
