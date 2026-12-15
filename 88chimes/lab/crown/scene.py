"""Blender 4.5 Cycles OptiX scene for crown/ — Milestone #70: 288 Jewels Assembling Into a 3D Royal Gold Crown!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
pos = d["pos"]    # (F, 288, 3)
rgb = d["rgb"]    # (F, 288, 3)
rad = d["rad"]    # (F, 288)
emit = d["emit"]  # (F, 288)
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

# Deep royal velvet midnight vault
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.003, 0.003, 0.011, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.56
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
cam_ob.location = (0.0, -10.8, 0.48)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.36)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Delicate brushed-gold royal pedestal halo beneath the floating crown!
m_gold = bpy.data.materials.new("RoyalGoldHalo")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.81, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

bpy.ops.mesh.primitive_torus_add(major_radius=1.88, minor_radius=0.024, major_segments=120, minor_segments=18, location=(0, 0, -1.42))
ob_ped = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_ped.data.materials.append(m_gold)
bpy.ops.mesh.primitive_torus_add(major_radius=2.16, minor_radius=0.020, major_segments=120, minor_segments=16, location=(0, 0.55, -0.04))
ob_halo = bpy.context.active_object; ob_halo.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_halo.data.materials.append(m_gold)

# 288 Faceted Royal Gemstone & Brushed-Gold Crown Shards (GN Instance on Points with Octahedral Diamond Prototype!)
m_jewel = bpy.data.materials.new("CrownJewels")
m_jewel.use_nodes = True
jn, jl = m_jewel.node_tree.nodes, m_jewel.node_tree.links
bj = jn["Principled BSDF"]
bj.inputs["Metallic"].default_value = 0.52
bj.inputs["Roughness"].default_value = 0.08
bj.inputs["Coat Weight"].default_value = 1.0
a_col = jn.new("ShaderNodeAttribute"); a_col.attribute_name = "col"; a_col.attribute_type = "INSTANCER"
a_em = jn.new("ShaderNodeAttribute"); a_em.attribute_name = "emit"; a_em.attribute_type = "INSTANCER"
jl.new(a_col.outputs["Color"], bj.inputs["Base Color"])
jl.new(a_col.outputs["Color"], bj.inputs["Emission Color"])
jl.new(a_em.outputs["Fac"], bj.inputs["Emission Strength"])

# Faceted diamond-cut jewel prototype (icosphere subdivisions=1 -> crisp royal gemstone facets!)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, -20.0))
proto = bpy.context.active_object
proto.name = "JewelProto"
proto.data.materials.append(m_jewel)
proto.hide_render = True; proto.hide_viewport = True

mesh_c = bpy.data.meshes.new("CrownPoints")
mesh_c.from_pydata(pos[0].tolist(), [], [])
mesh_c.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_c.attributes.new("emit", "FLOAT", "POINT")
mesh_c.attributes.new("rad", "FLOAT", "POINT")
ob_c = bpy.data.objects.new("CrownPoints", mesh_c)
sc.collection.objects.link(ob_c)

gn = ob_c.modifiers.new("CrownInst", "NODES")
ng = bpy.data.node_groups.new("CrownInstGN", "GeometryNodeTree")
gn.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
oinf = ng.nodes.new("GeometryNodeObjectInfo"); oinf.inputs["Object"].default_value = proto
rin = ng.nodes.new("GeometryNodeInputNamedAttribute"); rin.data_type = "FLOAT"; rin.inputs["Name"].default_value = "rad"
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
ng.links.new(ni.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oinf.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(rin.outputs["Attribute"], iop.inputs["Scale"])
ng.links.new(iop.outputs["Instances"], no.inputs["Geometry"])

# Regal museum jewelry showcase 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyGold",  ( 3.2, -5.0, 3.6), (0, 0, -0.1), 280, 3.5, (1.00, 0.90, 0.70)),
    ("FillBlue", (-3.4, -4.6, 2.2), (0, 0, -0.1), 175, 4.0, (0.76, 0.88, 1.00)),
    ("BackRim",  ( 0.0,  4.8, 3.0), (0, 0,  0.0), 210, 4.2, (1.00, 0.86, 0.62)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

col_buf = np.ones((N, 4), dtype=np.float32)

for f in frame_list:
    mesh_c.vertices.foreach_set("co", pos[f].ravel())
    col_buf[:, :3] = rgb[f]
    mesh_c.attributes["col"].data.foreach_set("color", col_buf.ravel())
    mesh_c.attributes["rad"].data.foreach_set("value", rad[f])
    mesh_c.attributes["emit"].data.foreach_set("value", emit[f])
    mesh_c.update()
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
