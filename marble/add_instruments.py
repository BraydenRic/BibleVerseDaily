"""Run inside Blender on a Marble Studio course: replace every key's plank with the
instrument the marble plays on that note (from instruments.json), keeping the
key's exact position/angle/animation so the timing stays perfect.

How: each instrument from marble/kit/instruments.blend is added as a CHILD of
its key (shared mesh data), turned so its long side runs across the frame (the key's local
X; along the key's own long Y axis they pointed at the camera end-on), scaled to the key, and set so its top sits on the key's strike
face. The plank and its post (Key Base) are hidden from the render; the key
still drives position, squash and glow.

    blender.exe -b course.blend --python marble/add_instruments.py -- <instruments.json> <out.blend> [v2]

v2 (2026-12-12): the detailed kit (build_instruments_v2.py) is built at final
size inside the solver envelope make_course.py widened (1.0 x 0.2), so pieces
are placed 1:1, never stretched; the glockenspiel gets a rainbow colour per
note (C red ... B violet, like a kids' glockenspiel). At the end every pair of
instruments is tested for overlap in the course plane and the count printed.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
inst_json, out = args[:2]
V2 = len(args) > 2 and args[2] == "v2"
assign = json.load(open(inst_json))["instruments"]
KIT = os.path.join(os.path.dirname(__file__), "kit", "instruments.blend")
NAMES = {"xylophone": "Inst_Xylophone_rose", "glassbell": "Inst_GlassBell", "handbell": "Inst_Bell",
         "pianokeys": "Inst_PianoKeys", "trumpet": "Inst_Trumpet", "drum": "Inst_Drum_sky",
         "cymbal": "Inst_Cymbal", "sleighbells": "Inst_SleighBells"}
LONG = {"xylophone", "pianokeys", "trumpet", "sleighbells"}      # stretch along the key; others keep round
if V2:
    KIT = os.path.join(os.path.dirname(__file__), "kit", "instruments_v2.blend")
    NAMES = {"glock": "Inst2_Glock", "marimba": "Inst2_Marimba", "piano": "Inst2_Piano",
             "steelpan": "Inst2_SteelPan", "musicbox": "Inst2_MusicBox", "crystal": "Inst2_Crystal"}
RAINBOW = [(1.0, 0.16, 0.16), (1.0, 0.36, 0.12), (1.0, 0.55, 0.08), (1.0, 0.78, 0.10), (0.95, 0.92, 0.15),
           (0.35, 0.85, 0.25), (0.15, 0.80, 0.55), (0.12, 0.70, 0.95), (0.20, 0.45, 1.0), (0.40, 0.30, 1.0),
           (0.62, 0.28, 1.0), (0.90, 0.30, 0.85)]          # by pitch class, C .. B
# deep jewel tones for the glockenspiel (pastel rainbow read as a toy, 2026-12-12)
JEWELS = [(0.55, 0.02, 0.05), (0.62, 0.10, 0.02), (0.75, 0.32, 0.02), (0.85, 0.55, 0.10), (0.70, 0.62, 0.08),
          (0.06, 0.40, 0.12), (0.02, 0.38, 0.30), (0.02, 0.30, 0.45), (0.04, 0.12, 0.60), (0.18, 0.06, 0.55),
          (0.38, 0.05, 0.50), (0.60, 0.08, 0.30)]          # ruby .. rose, by pitch class
# Christmas glockenspiel (Last Christmas, 2026-12-13; user on Snowman: glock bars "kind of bland"):
# deep red / emerald / gold by pitch class
XMAS = [(0.55, 0.015, 0.035), (0.02, 0.30, 0.09), (0.80, 0.52, 0.10)] * 4
GLOCK_PALETTE = XMAS if "xmas" in sys.argv[sys.argv.index("--") + 1:] else JEWELS
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
ENGRAVE = bpy.data.materials.new("K2 Engrave")
ENGRAVE.use_nodes = True
_eb = ENGRAVE.node_tree.nodes["Principled BSDF"]
_eb.inputs["Base Color"].default_value = (0.03, 0.03, 0.035, 1)
_eb.inputs["Metallic"].default_value = 0.6
_eb.inputs["Roughness"].default_value = 0.45
with bpy.data.libraries.load(KIT, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in NAMES.values() or n == "Inst2_PianoKeyMid"]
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
    s = 1.0 if V2 else (1.3 / ext_x if name in LONG else 0.95 / max(ext_x, ext_y))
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
    if V2:
        c = (GLOCK_PALETTE if name == "glock" else RAINBOW)[int(key.get("MMS_Pitch", 60)) % 12]
        inst.color = (*c, 1.0)
        if name == "glock":            # stamped note letter near one end, like a real glockenspiel bar
            letter = NOTE_NAMES[int(key.get("MMS_Pitch", 60)) % 12]
            cu = bpy.data.curves.new(f"{key.name}_letter", "FONT")
            cu.body = letter
            cu.size = 0.075
            cu.align_x, cu.align_y = "CENTER", "CENTER"
            cu.extrude = 0.0015
            txt = bpy.data.objects.new(f"{key.name}_letter", cu)
            key.users_collection[0].objects.link(txt)
            txt.parent = inst
            txt.matrix_parent_inverse = Matrix.Identity(4)
            txt.location = (-0.17, 0.0, 0.0012)          # top face is z = 0
            cu.materials.append(ENGRAVE)
        if name == "piano" and "Inst2_PianoKeyMid" in kit:     # the key the marble presses
            mk = bpy.data.objects.new(f"{key.name}_pianokey", kit["Inst2_PianoKeyMid"].data)
            key.users_collection[0].objects.link(mk)
            mk.parent = inst
            mk.matrix_parent_inverse = Matrix.Identity(4)
            mk["MMS_PressKey"] = True
    key.hide_render = True
    for child in key.children:
        if child is not inst and "Key Base" in child.name:
            child.hide_render = True
    placed += 1


# --- overlap check: convex hull of each instrument in the course plane (world XZ),
# separating-axis test for every pair. Keys sit in one plane, so XZ overlap = 3D overlap.
def hull_xz(ob):
    mw = ob.matrix_world
    pts = sorted({(round((mw @ v.co).x, 4), round((mw @ v.co).z, 4)) for v in ob.data.vertices})
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def overlap(h1, h2):
    for h in (h1, h2):
        for i in range(len(h)):
            ax, az = h[i]
            bx, bz = h[(i + 1) % len(h)]
            nx, nz = bz - az, ax - bx
            p1 = [nx * x + nz * z for x, z in h1]
            p2 = [nx * x + nz * z for x, z in h2]
            if max(p1) < min(p2) or max(p2) < min(p1):
                return False
    return True


bpy.context.view_layer.update()
insts = [o for o in bpy.data.objects if "MMS_InstOf" in o.keys() and not o.get("MMS_Echo")]
hulls = [(o.name, hull_xz(o)) for o in insts]
clashes = [(a, b) for i, (a, ha) in enumerate(hulls) for b, hb in hulls[i + 1:] if overlap(ha, hb)]
print(f"overlap check: {len(clashes)} overlapping pairs of {len(insts)} instruments", clashes[:10])
# ON SCREEN too: project along the camera's view (looking down cam_tilt), where
# front-to-back depth shows. Screen up = (0, sin t, cos t).
import math as _m
t = float(getattr(bpy.context.scene.mms, "cam_tilt", 0.0))


def hull_screen(ob):
    mw = ob.matrix_world
    pts = []
    for v in ob.data.vertices:
        w = mw @ v.co
        pts.append((round(w.x, 4), round(w.y * _m.sin(t) + w.z * _m.cos(t), 4)))
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


shulls = [(o.name, hull_screen(o)) for o in insts]
sclashes = [(a, b) for i, (a, ha) in enumerate(shulls) for b, hb in shulls[i + 1:] if overlap(ha, hb)]
print(f"on-screen check (tilt {_m.degrees(t):.0f}): {len(sclashes)} pairs overlap on screen", sclashes[:12])
bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"instruments placed on {placed} keys -> {out}")
