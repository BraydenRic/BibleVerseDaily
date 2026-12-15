"""Blender 4.5 Cycles OptiX scene for cancan/ — Parisian Moulin-Gold & Rainbow Crystal Carousel Arch Chimes!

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
bar_pos = d["bar_pos"]      # (8, 3)
bar_rot_y = d["bar_rot_y"]  # (8,)
bar_rgb = d["bar_rgb"]      # (8, 3)
orb1_pos = d["orb1_pos"]    # (F, 3)
orb2_pos = d["orb2_pos"]    # (F, 3)
orb2_rad = d["orb2_rad"]    # (F,)
bar_glow = d["bar_glow"]    # (F, 8)
bar_kick = d["bar_kick"]    # (F, 8)
N_BARS = len(bar_pos)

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
sc.view_settings.exposure = 0.14

# Deep midnight velvet Parisian opera house void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.005, 0.002, 0.009, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.46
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
cam_ob.location = (0.0, -11.2, 0.40)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.16)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Moulin Gold & Glossy Obsidian Stage Floor
m_gold = bpy.data.materials.new("MoulinGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.80, 0.34, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_stage = bpy.data.materials.new("OperaStage")
m_stage.use_nodes = True
bst = m_stage.node_tree.nodes["Principled BSDF"]
bst.inputs["Base Color"].default_value = (0.010, 0.008, 0.018, 1.0)
bst.inputs["Metallic"].default_value = 0.08
bst.inputs["Roughness"].default_value = 0.16
bst.inputs["Specular IOR Level"].default_value = 0.10
bst.inputs["Coat Weight"].default_value = 0.25

# Brushed-gold Parisian Opera Arch + Curved Chime Rail!
STAGE_Z = -1.56
bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.14, depth=0.08, location=(0, 0, STAGE_Z - 0.04))
ob_st = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_st.data.materials.append(m_stage)
bpy.ops.mesh.primitive_torus_add(major_radius=2.14, minor_radius=0.028, major_segments=120, minor_segments=18, location=(0, 0, STAGE_Z))
ob_srim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_srim.data.materials.append(m_gold)

# Curved brushed-gold Parisian carousel rail supporting all 8 jewel chimes!
curve_r = bpy.data.curves.new("CarouselRail", "CURVE")
curve_r.dimensions = "3D"; curve_r.bevel_depth = 0.030; curve_r.bevel_resolution = 8
spl = curve_r.splines.new("POLY")
spl.points.add(N_BARS - 1)
for k in range(N_BARS):
    spl.points[k].co = (float(bar_pos[k, 0]), float(bar_pos[k, 1]), float(bar_pos[k, 2]) - 0.18, 1.0)
ob_rail = bpy.data.objects.new("CarouselRail", curve_r)
sc.collection.objects.link(ob_rail); ob_rail.data.materials.append(m_gold)

# Sweeping festive Moulin Gold decorative arch overhead (safely below HUD!)
curve_a = bpy.data.curves.new("OperaArch", "CURVE")
curve_a.dimensions = "3D"; curve_a.bevel_depth = 0.026; curve_a.bevel_resolution = 8
spl_a = curve_a.splines.new("POLY")
NA = 48; spl_a.points.add(NA - 1)
for k in range(NA):
    u = k / (NA - 1)
    ang = math.pi * u
    spl_a.points[k].co = (-2.04 * math.cos(ang), 0.72, STAGE_Z + 2.68 * math.sin(ang), 1.0)
ob_arch = bpy.data.objects.new("OperaArch", curve_a)
sc.collection.objects.link(ob_arch); ob_arch.data.materials.append(m_gold)

# 8 Faceted Rainbow-Jewel Crystal Carousel Chime Bars!
bar_obs = []
bar_bsdfs = []
for k in range(N_BARS):
    mb = bpy.data.materials.new(f"CanBar_{k}")
    mb.use_nodes = True
    bb = mb.node_tree.nodes["Principled BSDF"]
    rgb = bar_rgb[k]
    bb.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bb.inputs["Metallic"].default_value = 0.14
    bb.inputs["Roughness"].default_value = 0.06
    bb.inputs["Transmission Weight"].default_value = 0.58
    bb.inputs["IOR"].default_value = 1.54
    bb.inputs["Coat Weight"].default_value = 1.0
    bb.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bb.inputs["Emission Strength"].default_value = 0.35
    bar_bsdfs.append(bb)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.scale = (0.24, 0.12, 0.56)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.location = tuple(bar_pos[k])
    bev = ob.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.032; bev.segments = 3
    ob.rotation_euler = (0.0, float(bar_rot_y[k]), 0.0)
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mb)
    bar_obs.append(ob)

    # Gold mounting jewel pin under each bar
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.055,
                                         location=(float(bar_pos[k, 0]), float(bar_pos[k, 1]), float(bar_pos[k, 2]) - 0.18))
    cap = bpy.context.active_object; bpy.ops.object.shade_smooth(); cap.data.materials.append(m_gold)

# Hero Ruby-Gold Acrobat Orb 1 + Twin Electric-Cyan Orb 2 (joins on Pass 2!)
m_o1 = bpy.data.materials.new("AcrobatGold")
m_o1.use_nodes = True
bo1 = m_o1.node_tree.nodes["Principled BSDF"]
bo1.inputs["Base Color"].default_value = (1.00, 0.86, 0.38, 1.0)
bo1.inputs["Emission Color"].default_value = (1.00, 0.80, 0.28, 1.0)
bo1.inputs["Emission Strength"].default_value = 6.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.132, location=tuple(orb1_pos[0]))
ob_o1 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_o1.data.materials.append(m_o1)

m_o2 = bpy.data.materials.new("AcrobatCyan")
m_o2.use_nodes = True
bo2 = m_o2.node_tree.nodes["Principled BSDF"]
bo2.inputs["Base Color"].default_value = (0.34, 0.94, 1.00, 1.0)
bo2.inputs["Emission Color"].default_value = (0.24, 0.88, 1.00, 1.0)
bo2.inputs["Emission Strength"].default_value = 5.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=tuple(orb2_pos[0]))
ob_o2 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_o2.data.materials.append(m_o2)

# Theatrical Parisian spotlighting
for name, loc, tgt, energy, sz, col in [
    ("KeyOpera", ( 3.2, -5.0, 3.6), (0, 0, -0.2), 250, 3.6, (1.00, 0.90, 0.72)),
    ("FillRose", (-3.4, -4.6, 2.2), (0, 0, -0.2), 180, 4.0, (1.00, 0.78, 0.92)),
    ("BackRim",  ( 0.0,  4.8, 2.8), (0, 0,  0.0), 195, 4.2, (0.94, 0.88, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    ob_o1.location = tuple(orb1_pos[f])
    ob_o2.location = tuple(orb2_pos[f])
    r2 = float(orb2_rad[f])
    ob_o2.scale = (r2, r2, r2)
    for k in range(N_BARS):
        g = float(bar_glow[f, k])
        dk = float(bar_kick[f, k])
        bar_bsdfs[k].inputs["Emission Strength"].default_value = 0.35 + 6.0 * g
        bar_obs[k].location = (float(bar_pos[k, 0]), float(bar_pos[k, 1]), float(bar_pos[k, 2]) - dk)
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
