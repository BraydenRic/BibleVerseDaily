"""Blender 4.5 Cycles OptiX scene for sort/ — 64 Beveled Rainbow Crystal Organ Bars!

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
bar_x = d["bar_x"]
heights = d["heights"]
bar_rgb = d["bar_rgb"]
bar_emit = d["bar_emit"]
scan_x = d["scan_x"]
scan_vis = d["scan_vis"]
TOTAL = len(heights)
N_BARS = len(bar_x)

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
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 5
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = scale_pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.06

# Midnight obsidian studio + HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.006, 0.008, 0.015, 1.0)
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

# Elevated gentle 3D hero angle showing glossy obsidian floor reflections under the 64 rainbow bars!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.75, 2.55)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 1.55)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 5.2), 210.0, 3.0, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, 2.5, 4.2), 160.0, 3.0, (0.55, 0.86, 1.00)),
    ("RimR", (4.8,  2.5, 3.6), 140.0, 2.8, (1.00, 0.72, 0.88)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Sleek finite beveled mirror-obsidian reflection deck directly beneath the organ bars (ZERO horizon gray band!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.45, -0.06))
floor = bpy.context.active_object
floor.scale = (4.60, 2.40, 0.12)
bpy.ops.object.transform_apply(scale=True)
bevf = floor.modifiers.new("Bevel", "BEVEL"); bevf.width = 0.02; bevf.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
mf = bpy.data.materials.new("MirrorObsidian")
mf.use_nodes = True
bf = mf.node_tree.nodes["Principled BSDF"]
bf.inputs["Base Color"].default_value = (0.004, 0.006, 0.012, 1.0)
bf.inputs["Metallic"].default_value = 0.15
bf.inputs["Roughness"].default_value = 0.09
bf.inputs["Coat Weight"].default_value = 0.45
bf.inputs["Specular IOR Level"].default_value = 0.30
floor.data.materials.append(mf)

# Sleek Brushed-Gold Organ Plinth Pedestal under the 64 bars
m_gold = bpy.data.materials.new("OrganGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.045))
plinth = bpy.context.active_object
plinth.scale = (3.70, 0.34, 0.09)
bpy.ops.object.transform_apply(scale=True)
bevp = plinth.modifiers.new("Bevel", "BEVEL"); bevp.width = 0.016; bevp.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
plinth.data.materials.append(m_gold)

# Beveled Rainbow Crystal Organ Bar Prototype (base at z=0, unit height z=1.0!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
bar_proto = bpy.context.active_object
bar_proto.scale = (0.042, 0.125, 1.0)
bpy.ops.object.transform_apply(scale=True)
for v in bar_proto.data.vertices:
    v.co.z += 0.5
bevb = bar_proto.modifiers.new("Bevel", "BEVEL"); bevb.width = 0.006; bevb.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")

b_mat = bpy.data.materials.new("CrystalBar")
b_mat.use_nodes = True
bn, bl = b_mat.node_tree.nodes, b_mat.node_tree.links
bbs = bn["Principled BSDF"]
bbs.inputs["Metallic"].default_value = 0.18
bbs.inputs["Roughness"].default_value = 0.06
bbs.inputs["Coat Weight"].default_value = 1.0
bbs.inputs["Coat Roughness"].default_value = 0.02
b_ca = bn.new("ShaderNodeAttribute"); b_ca.attribute_type = "INSTANCER"; b_ca.attribute_name = "bcol"
b_ea = bn.new("ShaderNodeAttribute"); b_ea.attribute_type = "INSTANCER"; b_ea.attribute_name = "bemi"
bl.new(b_ca.outputs["Color"], bbs.inputs["Base Color"])
bl.new(b_ca.outputs["Color"], bbs.inputs["Emission Color"])
bl.new(b_ea.outputs["Fac"], bbs.inputs["Emission Strength"])
bar_proto.data.materials.append(b_mat)
sc.collection.objects.unlink(bar_proto)

# Geometry Nodes instancer for all 64 bars with per-bar Z scale!
bar_pts = [(float(x), 0.0, 0.09) for x in bar_x]
bar_me = bpy.data.meshes.new("BarCloud")
bar_ob = bpy.data.objects.new("BarCloud", bar_me)
sc.collection.objects.link(bar_ob)
bm = bar_ob.modifiers.new("GN", "NODES")
bnt = bpy.data.node_groups.new("BarGN", "GeometryNodeTree")
bm.node_group = bnt
bnt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
bnt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
bi, bo = bnt.nodes.new("NodeGroupInput"), bnt.nodes.new("NodeGroupOutput")
boi = bnt.nodes.new("GeometryNodeObjectInfo"); boi.inputs["Object"].default_value = bar_proto
bsc = bnt.nodes.new("GeometryNodeInputNamedAttribute"); bsc.data_type = "FLOAT_VECTOR"; bsc.inputs["Name"].default_value = "bscl"
biop = bnt.nodes.new("GeometryNodeInstanceOnPoints")
bnt.links.new(bi.outputs[0], biop.inputs["Points"])
bnt.links.new(boi.outputs["Geometry"], biop.inputs["Instance"])
bnt.links.new(bsc.outputs["Attribute"], biop.inputs["Scale"])
bnt.links.new(biop.outputs["Instances"], bo.inputs[0])

# Hovering Golden Scanner Jewel riding along the plinth rail!
m_scan = bpy.data.materials.new("ScannerGold")
m_scan.use_nodes = True
bs = m_scan.node_tree.nodes["Principled BSDF"]
bs.inputs["Base Color"].default_value = (1.00, 0.88, 0.42, 1.0)
bs.inputs["Roughness"].default_value = 0.05
bs.inputs["Emission Color"].default_value = (1.00, 0.86, 0.36, 1.0)
bs.inputs["Emission Strength"].default_value = 4.6
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.072, location=(0, -0.22, 0.08))
ob_scan = bpy.context.active_object
ob_scan.data.materials.append(m_scan)


for f in frame_list:
    hs = heights[f]
    scales = np.stack([np.ones(N_BARS, np.float32), np.ones(N_BARS, np.float32), hs], 1)
    rgba = np.ones((N_BARS, 4), dtype=np.float32)
    rgba[:, :3] = bar_rgb[f]

    bar_me.clear_geometry()
    bar_me.from_pydata(bar_pts, [], [])
    bar_me.attributes.new("bscl", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", scales.ravel())
    bar_me.attributes.new("bcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    bar_me.attributes.new("bemi", "FLOAT", "POINT").data.foreach_set("value", bar_emit[f].astype(np.float32))
    bar_me.update()

    sv = float(scan_vis[f])
    ob_scan.location = (float(scan_x[f]), -0.24, 0.08)
    ob_scan.scale = (max(sv, 0.0001),) * 3

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
