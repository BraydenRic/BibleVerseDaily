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
GRAVITY = float(argv[2]) if len(argv) > 2 else None      # slower songs: lower gravity = keys closer together
CAM_DISTANCE = float(argv[3]) if len(argv) > 3 else None
CAM_TILT = float(argv[4]) if len(argv) > 4 else None     # degrees; looking down shows instrument tops

# empty scene: drop the default cube / light, keep the scene itself
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

scene = bpy.context.scene
r = scene.render
# 1440x2560: Instagram keeps 1440p (same as our other accounts)
r.resolution_x, r.resolution_y, r.resolution_percentage = 1440, 2560, 100
scene.mms.frame_rate = fps_id          # its update callback sets the scene fps and records the choice
print("fps:", r.fps, r.fps_base)

if GRAVITY:
    scene.mms.gravity = GRAVITY
midi = os.path.join(song_dir, "melody.mid")
res = bpy.ops.mms.generate_course(filepath=midi)
print("generate:", res, "frames", scene.frame_start, scene.frame_end)
if CAM_DISTANCE:
    scene.mms.cam_distance = CAM_DISTANCE
if CAM_TILT is not None:
    import math
    scene.mms.cam_tilt = math.radians(CAM_TILT)
# --- look: pastel wall + candy keys (free edition: wall colour, key colours by hand)
WALL = (0.93, 0.86, 1.00, 1.0)            # bright lilac (the HDRI greys it, so start brighter)
PALETTE = [(1.00, 0.22, 0.40), (0.18, 0.55, 1.00), (1.00, 0.62, 0.08),
           (0.16, 0.82, 0.50), (0.58, 0.28, 1.00), (1.00, 0.38, 0.72)]   # candy, saturated
wall_ob = bpy.data.objects.get("MMS_Wall") or next((o for o in bpy.data.objects if "wall" in o.name.lower()), None)
painted = 0
if wall_ob is not None:
    for m in wall_ob.data.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Base Color"].default_value = WALL
                    painted += 1
keys = sorted((o for o in bpy.data.objects if "MMS_KeyColor" in o.keys()), key=lambda o: o.name)
for i, k in enumerate(keys):
    c = PALETTE[i % len(PALETTE)]
    k["MMS_KeyColor"] = (c[0], c[1], c[2], 1.0)
    k.color = (c[0], c[1], c[2], 1.0)
    k.update_tag()
print("wall materials painted:", painted, "wall:", wall_ob and wall_ob.name, "keys coloured:", len(keys))
# --- smoother, cleaner render
ee = scene.eevee
ee.taa_render_samples = 128
r.use_motion_blur = True
r.motion_blur_shutter = 0.2          # the moving camera smeared background details at 0.5
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = 0.45        # the HDRI wall reads dusty at 0
try:
    scene.view_settings.look = "AgX - Punchy"
except TypeError:
    print("looks:", [l for l in ("AgX - Punchy", "Punchy")])
seq = scene.sequence_editor
print("song strips:", [(s.name, s.frame_start) for s in (seq.strips_all if seq else [])])
out = os.path.join(song_dir, "course.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out, "objects", len(bpy.data.objects))
