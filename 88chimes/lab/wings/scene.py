"""Blender 4.5 Cycles OptiX scene for wings/ — Milestone #80: 144 Sculpted Crystal Angel Wings Unfurling!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
pos = d["pos"]              # (F, 144, 3)
rot = d["rot"]              # (F, 144, 3)
f_scale = d["f_scale"]      # (144, 3)
f_rgb = d["f_rgb"]          # (144, 3)
emit = d["emit"]            # (F, 144)
heart_glow = d["heart_glow"]# (F,)
halo_scale = d["halo_scale"]# (F,)
N = pos.shape[1]

if "-" in frames_arg:
    a, b = map(int, frames_arg.split("-"))
    frame_list = list(range(a, b + 1))
else:
    frame_list = [int(x) for x in frames_arg.split(",")]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = True
sc.cycles.device = "GPU"
sc.cycles.samples = spp
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 3
sc.cycles.transparent_max_bounces = 3
sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = scale_pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.14

# Deep celestial sapphire-midnight sky void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.004, 0.014, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.50
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.18)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Central Radiant Liquid-Gold Heart Core Orb + Expanding Angelic Brushed-Gold Halo Ring!
m_gold = bpy.data.materials.new("AngelHaloGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (1.00, 0.84, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14
bg.inputs["Emission Color"].default_value = (1.00, 0.82, 0.34, 1.0)
bg.inputs["Emission Strength"].default_value = 1.4

bpy.ops.mesh.primitive_torus_add(major_radius=1.08, minor_radius=0.024, major_segments=120, minor_segments=18, location=(0, 0.45, 0.06))
ob_halo = bpy.context.active_object; ob_halo.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_halo.data.materials.append(m_gold)

m_core = bpy.data.materials.new("AngelHeart")
m_core.use_nodes = True
bcore = m_core.node_tree.nodes["Principled BSDF"]
bcore.inputs["Base Color"].default_value = (1.00, 0.94, 0.68, 1.0)
bcore.inputs["Emission Color"].default_value = (1.00, 0.86, 0.42, 1.0)
bcore.inputs["Emission Strength"].default_value = 3.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=22, radius=0.22, location=(0, -0.04, -0.18))
ob_core = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_core.data.materials.append(m_core)

# Sculpted Tapered Faceted Diamond Feather Blade Prototype (bmesh -> ultra-crisp angel plume silhouette!)
def make_feather_proto():
    bm = bmesh.new()
    v_top = bm.verts.new((0.0, 0.0,  1.0))   # root quill
    v_bot = bm.verts.new((0.0, 0.0, -1.0))   # pointed feather tip!
    v_l   = bm.verts.new((-1.0, 0.0,  0.15))
    v_r   = bm.verts.new(( 1.0, 0.0,  0.15))
    v_f   = bm.verts.new(( 0.0, -1.0, 0.15))
    v_b   = bm.verts.new(( 0.0,  1.0, 0.15))
    for a, b in [(v_l, v_f), (v_f, v_r), (v_r, v_b), (v_b, v_l)]:
        bm.faces.new((v_top, a, b))
        bm.faces.new((v_bot, b, a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("FeatherBladeProto"); bm.to_mesh(m); bm.free()
    return m


# 144 Sculpted Crystal Angel Feathers (GN Instance on Points with per-instance pos/rot/scale/col/emit!)
m_ft = bpy.data.materials.new("CrystalFeathers")
m_ft.use_nodes = True
fn, fl = m_ft.node_tree.nodes, m_ft.node_tree.links
bf = fn["Principled BSDF"]
bf.inputs["Metallic"].default_value = 0.25
bf.inputs["Roughness"].default_value = 0.07
bf.inputs["Coat Weight"].default_value = 1.0
ac = fn.new("ShaderNodeAttribute"); ac.attribute_name = "col"; ac.attribute_type = "INSTANCER"
ae = fn.new("ShaderNodeAttribute"); ae.attribute_name = "emit"; ae.attribute_type = "INSTANCER"
fl.new(ac.outputs["Color"], bf.inputs["Base Color"])
fl.new(ac.outputs["Color"], bf.inputs["Emission Color"])
fl.new(ae.outputs["Fac"], bf.inputs["Emission Strength"])

proto = bpy.data.objects.new("FeatherProto", make_feather_proto())
sc.collection.objects.link(proto)
proto.location = (0, 0, -20.0)
proto.data.materials.append(m_ft)
proto.hide_render = True; proto.hide_viewport = True

mesh_w = bpy.data.meshes.new("WingsPts")
mesh_w.from_pydata(pos[0].tolist(), [], [])
mesh_w.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_w.attributes.new("emit", "FLOAT", "POINT")
mesh_w.attributes.new("rot", "FLOAT_VECTOR", "POINT")
mesh_w.attributes.new("scl", "FLOAT_VECTOR", "POINT")
ob_w = bpy.data.objects.new("WingsPts", mesh_w)
sc.collection.objects.link(ob_w)

cflat = np.ones((N, 4), dtype=np.float32); cflat[:, :3] = f_rgb
mesh_w.attributes["col"].data.foreach_set("color", cflat.ravel())
mesh_w.attributes["scl"].data.foreach_set("vector", f_scale.ravel())

gn = ob_w.modifiers.new("WingInst", "NODES")
ng = bpy.data.node_groups.new("WingInstGN", "GeometryNodeTree"); gn.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
oinf = ng.nodes.new("GeometryNodeObjectInfo"); oinf.inputs["Object"].default_value = proto
rin = ng.nodes.new("GeometryNodeInputNamedAttribute"); rin.data_type = "FLOAT_VECTOR"; rin.inputs["Name"].default_value = "rot"
sin = ng.nodes.new("GeometryNodeInputNamedAttribute"); sin.data_type = "FLOAT_VECTOR"; sin.inputs["Name"].default_value = "scl"
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
ng.links.new(ni.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oinf.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(rin.outputs["Attribute"], iop.inputs["Rotation"])
ng.links.new(sin.outputs["Attribute"], iop.inputs["Scale"])
ng.links.new(iop.outputs["Instances"], no.inputs["Geometry"])

# Heavenly celestial 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyHeaven", ( 3.2, -5.0, 3.8), (0, 0, -0.1), 260, 3.8, (1.00, 0.92, 0.76)),
    ("FillSky",   (-3.4, -4.6, 2.2), (0, 0, -0.1), 190, 4.2, (0.72, 0.88, 1.00)),
    ("BackHalo",  ( 0.0,  4.8, 2.8), (0, 0,  0.0), 220, 4.4, (1.00, 0.90, 0.72)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    bcore.inputs["Emission Strength"].default_value = float(heart_glow[f])
    hs = 0.28 + 0.82 * float(halo_scale[f])
    ob_halo.scale = (hs, hs, hs)
    bg.inputs["Emission Strength"].default_value = 0.3 + 2.4 * float(halo_scale[f])

    mesh_w.vertices.foreach_set("co", pos[f].ravel())
    mesh_w.attributes["rot"].data.foreach_set("vector", rot[f].ravel())
    mesh_w.attributes["emit"].data.foreach_set("value", emit[f])
    mesh_w.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
