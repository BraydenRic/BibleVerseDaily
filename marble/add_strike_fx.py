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

GLOW_PEAK = 3.0        # emission strength at the hit (6 washed the colour out to white)
GLOW_FRAMES = 0.30     # seconds for the glow to fade
SQUASH = 0.10          # 10% dip and spring back
SQUASH_FRAMES = 0.18   # seconds


def keyframe_prop(ob, frame, value):
    ob["MMS_Glow"] = value
    ob.keyframe_insert(data_path='["MMS_Glow"]', frame=frame)


for k in keys:
    f = scene.frame_start + (float(k["MMS_T"]) - t0) * fps
    k["MMS_Glow"] = 0.0
    keyframe_prop(k, f - 1, 0.0)
    keyframe_prop(k, f, 1.0)
    keyframe_prop(k, f + GLOW_FRAMES * fps, 0.0)
    base = tuple(k.scale)
    for df, s in ((-1, 1.0), (0, 1.0 - SQUASH), (SQUASH_FRAMES * fps * 0.5, 1.0 + SQUASH * 0.4),
                  (SQUASH_FRAMES * fps, 1.0)):
        k.scale = (base[0] * s, base[1] * s, base[2] * s)
        k.keyframe_insert(data_path="scale", frame=f + df)
    k.scale = base

# the key material(s): emission = the key's own colour x (MMS_Glow * peak)
mats = {slot.material for k in keys for slot in k.material_slots if slot.material}
for m in mats:
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        continue
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = "MMS_Glow"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = GLOW_PEAK
    nt.links.new(attr.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    base_link = next((l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]), None)
    if base_link is not None:
        nt.links.new(base_link.from_socket, bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Emission Color"].default_value = bsdf.inputs["Base Color"].default_value

# soft halo around the lit key: EEVEE (4.2+) has no bloom switch, so a compositor Glare
scene.use_nodes = True
tree = scene.node_tree
rl = next((n for n in tree.nodes if n.type == "R_LAYERS"), None) or tree.nodes.new("CompositorNodeRLayers")
comp = next((n for n in tree.nodes if n.type == "COMPOSITE"), None) or tree.nodes.new("CompositorNodeComposite")
glare = tree.nodes.new("CompositorNodeGlare")
glare.glare_type = "BLOOM" if "BLOOM" in [i.identifier for i in glare.bl_rna.properties["glare_type"].enum_items] else "FOG_GLOW"
glare.quality = "HIGH"
if hasattr(glare, "threshold"):
    glare.threshold = 1.0      # only the glowing keys (emission > 1) bloom, not the lilac wall
tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
tree.links.new(glare.outputs["Image"], comp.inputs["Image"])
print("glare:", glare.glare_type)
print(f"strike fx: {len(keys)} keys, {len(mats)} materials, fps {fps}")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out)
