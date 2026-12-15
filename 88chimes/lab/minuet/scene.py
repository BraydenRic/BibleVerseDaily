"""Blender 4.5 Cycles OptiX scene for minuet/ — Versailles Royal Brushed-Gold Baroque Harpsichord Arch!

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
key_pos = d["key_pos"]    # (9, 3)
key_h = d["key_h"]        # (9,)
key_rgb = d["key_rgb"]    # (9, 3)
orb_pos = d["orb_pos"]    # (F, 3)
key_glow = d["key_glow"]  # (F, 9)
key_vib = d["key_vib"]    # (F, 9)
N_KEYS = len(key_h)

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

# Deep Royal Emerald-Obsidian Palace Void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.006, 0.009, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.48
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
cam_ob.location = (0.0, -11.3, 0.40)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.16)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("VersaillesGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.81, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_ped = bpy.data.materials.new("EmeraldMarble")
m_ped.use_nodes = True
bp = m_ped.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.008, 0.018, 0.016, 1.0)
bp.inputs["Metallic"].default_value = 0.10
bp.inputs["Roughness"].default_value = 0.14
bp.inputs["Specular IOR Level"].default_value = 0.10
bp.inputs["Coat Weight"].default_value = 0.35

# Baroque Versailles Pedestal & Sculpted Curved Harpsichord S-Bentside Gold Crown Rail!
BASE_Z = -1.25
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=2.14, depth=0.14, location=(0, 0.10, BASE_Z - 0.07))
ob_st = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_st.data.materials.append(m_ped)
bpy.ops.mesh.primitive_torus_add(major_radius=2.14, minor_radius=0.028, major_segments=120, minor_segments=18, location=(0, 0.10, BASE_Z))
ob_srim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_srim.data.materials.append(m_gold)

# Curved brushed-gold baroque harpsichord bentside crown spanning tops of all 9 crystal bell strings!
curve_top = bpy.data.curves.new("BentsideCrown", "CURVE")
curve_top.dimensions = "3D"; curve_top.bevel_depth = 0.036; curve_top.bevel_resolution = 8
spl_t = curve_top.splines.new("POLY")
spl_t.points.add(N_KEYS - 1)
for k in range(N_KEYS):
    spl_t.points[k].co = (float(key_pos[k, 0]), float(key_pos[k, 1]), -1.10 + float(key_h[k]) + 0.08, 1.0)
ob_crown = bpy.data.objects.new("BentsideCrown", curve_top)
sc.collection.objects.link(ob_crown); ob_crown.data.materials.append(m_gold)

# Lower gold anchor rail
curve_bot = bpy.data.curves.new("BaseRail", "CURVE")
curve_bot.dimensions = "3D"; curve_bot.bevel_depth = 0.032; curve_bot.bevel_resolution = 8
spl_b = curve_bot.splines.new("POLY")
spl_b.points.add(N_KEYS - 1)
for k in range(N_KEYS):
    spl_b.points[k].co = (float(key_pos[k, 0]), float(key_pos[k, 1]), -1.14, 1.0)
ob_bot = bpy.data.objects.new("BaseRail", curve_bot)
sc.collection.objects.link(ob_bot); ob_bot.data.materials.append(m_gold)

# 9 Beveled Emerald-to-Gold Crystal Harpsichord Resonator Chimes!
key_obs = []
key_bsdfs = []
for k in range(N_KEYS):
    mk = bpy.data.materials.new(f"BaroqueKey_{k}")
    mk.use_nodes = True
    bk = mk.node_tree.nodes["Principled BSDF"]
    rgb = key_rgb[k]
    bk.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bk.inputs["Metallic"].default_value = 0.16
    bk.inputs["Roughness"].default_value = 0.06
    bk.inputs["Transmission Weight"].default_value = 0.60
    bk.inputs["IOR"].default_value = 1.54
    bk.inputs["Coat Weight"].default_value = 1.0
    bk.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bk.inputs["Emission Strength"].default_value = 0.30
    key_bsdfs.append(bk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.scale = (0.18, 0.09, float(key_h[k]))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = ob.modifiers.new("Bevel", "BEVEL"); bev.width = 0.022; bev.segments = 3
    ob.location = tuple(key_pos[k])
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mk)
    key_obs.append(ob)

    # Golden finial pearls capping top & bottom of every crystal string
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.055,
                                         location=(float(key_pos[k, 0]), float(key_pos[k, 1]), -1.10 + float(key_h[k]) + 0.08))
    bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(m_gold)

# Radiant Gilded Pearl Orb dancing gracefully across the Versailles harpsichord!
m_orb = bpy.data.materials.new("VersaillesOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.68, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.86, 0.42, 1.0)
bo.inputs["Emission Strength"].default_value = 6.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.125, location=tuple(orb_pos[0]))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Royal palace chandelier 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyCourt",  ( 3.2, -5.0, 3.6), (0, 0, -0.2), 250, 3.8, (1.00, 0.90, 0.72)),
    ("FillJade",  (-3.4, -4.6, 2.2), (0, 0, -0.2), 180, 4.2, (0.72, 0.96, 0.86)),
    ("BackRim",   ( 0.0,  4.8, 2.8), (0, 0,  0.0), 195, 4.2, (1.00, 0.88, 0.66)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    ob_orb.location = tuple(orb_pos[f])
    for k in range(N_KEYS):
        g = float(key_glow[f, k])
        v = float(key_vib[f, k])
        key_bsdfs[k].inputs["Emission Strength"].default_value = 0.30 + 5.8 * g
        key_obs[k].location = (float(key_pos[k, 0]), float(key_pos[k, 1]) + v, float(key_pos[k, 2]))
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
