"""Run inside Blender (background) on a Marble Studio course.blend: make every
key GLOW and give a small BOUNCE at the moment the marble strikes it.

Why: hit feedback is what makes marble-music Reels satisfying, and the free
edition has no strike glow (that's a Pro feature). Each key carries its note
time in the custom prop "MMS_T" (seconds); the first note sits on the scene's
first frame, so strike frame = frame_start + (MMS_T - first_T) * fps.

    blender.exe -b course.blend --python marble/add_strike_fx.py -- OUT.blend
"""
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
scene = bpy.context.scene
fps = scene.render.fps / scene.render.fps_base
keys = [o for o in bpy.data.objects if "MMS_T" in o.keys()]
t0 = min(float(k["MMS_T"]) for k in keys)

GLOW_PEAK = 0.65       # emission at the hit (v9 used 1.6: user "the effect when the ball hits is a little too much"; bars flashed pale)
GLOW_FRAMES = 0.45     # seconds for the glow to fade (softer, longer tail)
SQUASH = 0.05          # 5% dip and spring back (10% read as too much)
SQUASH_FRAMES = 0.18   # seconds
WOBBLE_DEG = 1.2       # peak rock of the struck instrument (2.5 read as too much)
WOBBLE_HZ = 7.0
WOBBLE_TAU = 0.14      # seconds to fall to 1/e
WOBBLE_S = 0.6


def keyframe_prop(ob, frame, value):
    ob["MMS_Glow"] = value
    ob.keyframe_insert(data_path='["MMS_Glow"]', frame=frame)


for k in keys:
    f = scene.frame_start + (float(k["MMS_T"]) - t0) * fps
    k["MMS_Glow"] = 0.0
    keyframe_prop(k, f - 1, 0.0)
    keyframe_prop(k, f, 1.0)
    keyframe_prop(k, f + GLOW_FRAMES * fps, 0.0)
    for inst in [c for c in k.children if "MMS_InstOf" in c.keys()]:   # instrument on this key glows too
        keyframe_prop(inst, f - 1, 0.0)
        keyframe_prop(inst, f, 1.0)
        keyframe_prop(inst, f + GLOW_FRAMES * fps, 0.0)
    for inst in [c for c in k.children if "MMS_InstOf" in c.keys()]:   # piano: the struck key goes down
        for pk in [c for c in inst.children if c.get("MMS_PressKey")]:
            keyframe_prop(pk, f - 1, 0.0)                 # glows with its piano
            keyframe_prop(pk, f, 1.0)
            keyframe_prop(pk, f + GLOW_FRAMES * fps, 0.0)
            for df, dz in ((-1, 0.0), (0, -0.035), (0.06 * fps, -0.03), (0.2 * fps, 0.0)):
                pk.location.z = dz
                pk.keyframe_insert(data_path="location", index=2, frame=f + df)
            pk.location.z = 0.0
    # wobble: the struck instrument rocks a little and settles, like a bar ringing
    # after a mallet hit (damped sine about its own depth axis; v9, 2026-12-12)
    import math as _m
    for inst in [c for c in k.children if "MMS_InstOf" in c.keys()]:
        r0 = inst.rotation_euler.y
        n = int(WOBBLE_S * fps)
        for i in range(-1, n + 1):
            t = max(0, i) / fps
            inst.rotation_euler.y = r0 + _m.radians(WOBBLE_DEG) * _m.exp(-t / WOBBLE_TAU) * _m.sin(2 * _m.pi * WOBBLE_HZ * t)
            inst.keyframe_insert(data_path="rotation_euler", index=1, frame=f + i)
        inst.rotation_euler.y = r0
    base = tuple(k.scale)
    for df, s in ((-1, 1.0), (0, 1.0 - SQUASH), (SQUASH_FRAMES * fps * 0.5, 1.0 + SQUASH * 0.4),
                  (SQUASH_FRAMES * fps, 1.0)):
        k.scale = (base[0] * s, base[1] * s, base[2] * s)
        k.keyframe_insert(data_path="scale", frame=f + df)
    k.scale = base

# the key material(s): emission = the key's own colour x (MMS_Glow * peak)
insts = [c for k in keys for c in k.children if "MMS_InstOf" in c.keys()]
mats = {slot.material for o in keys + insts for slot in o.material_slots if slot.material}
for m in mats:
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        continue
    if m.name.startswith("K2 Clear Glass") or m.name.startswith("K2 Box LED"):
        continue           # music-box lid stays clear (a glow turned it lilac-white and hid the mechanism); LEDs keep their own light
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = "MMS_Glow"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = GLOW_PEAK
    nt.links.new(attr.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    if bsdf.inputs["Transmission Weight"].default_value > 0.5:      # glass: a faint lilac glow, not a white flash
        mul.inputs[1].default_value = GLOW_PEAK * 0.12
        bsdf.inputs["Emission Color"].default_value = (0.75, 0.62, 1.0, 1.0)
        continue
    if (not bsdf.inputs["Metallic"].is_linked and bsdf.inputs["Metallic"].default_value > 0.95
            and not bsdf.inputs["Base Color"].is_linked):
        # chrome / brass: a white emission flattened the reflections into a white blob
        # (steel pan close-up, 2026-12-12) -> a soft warm glow that keeps the metal visible
        mul.inputs[1].default_value = GLOW_PEAK * 0.2
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.82, 0.55, 1.0)
        continue
    base_link = next((l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]), None)
    if base_link is not None:
        nt.links.new(base_link.from_socket, bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Emission Color"].default_value = bsdf.inputs["Base Color"].default_value

# No compositor bloom: it hazed the whole frame (user 2026-12-12: "almost looks
# foggy"); the emission alone reads as a clean glow. Remove any Glare left over.
if scene.use_nodes and scene.node_tree:
    tree = scene.node_tree
    for g in [n for n in tree.nodes if n.type == "GLARE"]:
        tree.nodes.remove(g)
    rl = next((n for n in tree.nodes if n.type == "R_LAYERS"), None)
    comp = next((n for n in tree.nodes if n.type == "COMPOSITE"), None)
    if rl and comp:
        tree.links.new(rl.outputs["Image"], comp.inputs["Image"])
print(f"strike fx: {len(keys)} keys, {len(insts)} instruments, {len(mats)} materials, fps {fps}")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out)
