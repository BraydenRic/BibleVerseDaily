"""Per-frame camera distance to the mechanism and lid angle, for the distance-driven audio mix.

    blender.exe -b musicbox_scene.blend --python export_listener.py -- <out.csv>
"""
import math
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
mech = bpy.data.objects["Cylinder Rotor"]
lid = bpy.data.objects["Lid Hinge"]
fps = sc.render.fps
with open(out, "w") as f:
    f.write("t,distance_m,lid_open\n")
    for frame in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(frame)
        d = (sc.camera.matrix_world.translation - mech.matrix_world.translation).length
        lid_open = min(1.0, abs(lid.rotation_euler[0]) / math.radians(105))
        f.write(f"{(frame - 1) / fps:.4f},{d:.5f},{lid_open:.4f}\n")
print("listener exported", out)
