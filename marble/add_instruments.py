"""Run inside Blender on a Marble Studio course: replace every key's plank with the
instrument the marble plays on that note (from instruments.json), keeping the
key's exact position/angle/animation so the timing stays perfect.

How: each instrument from marble/kit/instruments.blend is added as a CHILD of
its key (shared mesh data), turned so its long side runs across the frame (the key's local
X; along the key's own long Y axis they pointed at the camera end-on), scaled to the key, and set so its top sits on the key's strike
face. The plank and its post (Key Base) are hidden from the render; the key
still drives position, squash and glow.

    blender.exe -b course.blend --python marble/add_instruments.py -- <instruments.json> <out.blend>
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

inst_json, out = sys.argv[sys.argv.index("--") + 1:][:2]
assign = json.load(open(inst_json))["instruments"]
KIT = os.path.join(os.path.dirname(__file__), "kit", "instruments.blend")
NAMES = {"xylophone": "Inst_Xylophone_rose", "glassbell": "Inst_GlassBell", "handbell": "Inst_Bell",
         "pianokeys": "Inst_PianoKeys", "trumpet": "Inst_Trumpet", "drum": "Inst_Drum_sky",
         "cymbal": "Inst_Cymbal", "sleighbells": "Inst_SleighBells"}
LONG = {"xylophone", "pianokeys", "trumpet", "sleighbells"}      # stretch along the key; others keep round
with bpy.data.libraries.load(KIT, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in NAMES.values()]
kit = {o.name: o for o in dst.objects if o is not None}

keys = [o for o in bpy.data.objects if "MMS_Order" in o.keys()]


def local_bounds(ob):
    xs = [v.co for v in ob.data.vertices]
    return (Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs))),
            Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs))))


placed = 0
for key in keys:
    order = int(key["MMS_Order"])
    name = assign[order % len(assign)] if not key.get("MMS_LoopNote") else assign[0]
    src = kit[NAMES[name]]
    lo, hi = local_bounds(src)
    k_lo, k_hi = local_bounds(key)
    ext_x, ext_y = hi.x - lo.x, hi.y - lo.y
    key_len = k_hi.y - k_lo.y
    # long side ACROSS the frame (key local X), so the camera sees the instrument's best side
    s = 1.3 / ext_x if name in LONG else 0.95 / max(ext_x, ext_y)
    inst = bpy.data.objects.new(f"{key.name}_{name}", src.data)
    key.users_collection[0].objects.link(inst)
    inst.parent = key
    inst.matrix_parent_inverse = Matrix.Identity(4)
    inst.rotation_euler = (0.0, 0.0, 0.0)                    # instrument X -> key X (across the marble's path)
    inst.scale = (s, s, s)
    centre = (lo + hi) / 2
    inst.location = (-centre.x * s, -centre.y * s, k_hi.z - hi.z * s)   # centred on the key, top on its strike face
    inst["MMS_InstOf"] = key.name
    inst["MMS_Instrument"] = name
    key.hide_render = True
    for child in key.children:
        if child is not inst and "Key Base" in child.name:
            child.hide_render = True
    placed += 1
bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"instruments placed on {placed} keys -> {out}")
