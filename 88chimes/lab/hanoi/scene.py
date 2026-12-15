"""Blender 4.5 Cycles OptiX scene for hanoi/ — 3 Tapered Brushed-Gold Pegs & 6 Gemstone Crystal Hanoi Rings!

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
peg_x = d["peg_x"]
BASE_Z = float(d["base_z"])
PEG_TOP_Z = float(d["peg_top_z"])
DISC_H = float(d["disc_h"])
disc_rad = d["disc_rad"]    # (6,)
disc_rgb = d["disc_rgb"]    # (6, 3)
disc_pos = d["disc_pos"]    # (F, 6, 3)
disc_glow = d["disc_glow"]  # (F, 6)
N_DISCS = len(disc_rad)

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

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.010, 1.0)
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

# Clean slightly elevated front showcase — all 3 pegs & 6 crystal rings framed cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 2.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.05)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("HanoiGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.81, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_plinth = bpy.data.materials.new("ObsidianPlinth")
m_plinth.use_nodes = True
bp = m_plinth.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.012, 0.014, 0.022, 1.0)
bp.inputs["Metallic"].default_value = 0.12
bp.inputs["Roughness"].default_value = 0.14
bp.inputs["Specular IOR Level"].default_value = 0.10
bp.inputs["Coat Weight"].default_value = 0.40

# Long Brushed-Gold & Obsidian Temple Plinth holding the 3 Hanoi pegs!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
ob_pl = bpy.context.active_object
ob_pl.scale = (3.88, 1.42, 0.22)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bev = ob_pl.modifiers.new("Bevel", "BEVEL"); bev.width = 0.04; bev.segments = 3
ob_pl.location = (0.0, 0.0, BASE_Z - 0.11)
bpy.ops.object.shade_smooth(); ob_pl.data.materials.append(m_plinth)

# Gold inlay border rail on plinth
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
ob_gr = bpy.context.active_object
ob_gr.scale = (3.94, 1.48, 0.045)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
ob_gr.location = (0.0, 0.0, BASE_Z - 0.02)
ob_gr.data.materials.append(m_gold)

# 3 Sculpted Tapered Brushed-Gold Obelisk Hanoi Pegs + Golden Finial Spheres!
peg_h = PEG_TOP_Z - BASE_Z
for px in peg_x:
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.075, radius2=0.042, depth=peg_h,
                                    location=(float(px), 0.0, BASE_Z + 0.5 * peg_h))
    pg = bpy.context.active_object; bpy.ops.object.shade_smooth(); pg.data.materials.append(m_gold)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.068,
                                         location=(float(px), 0.0, PEG_TOP_Z + 0.02))
    fin = bpy.context.active_object; bpy.ops.object.shade_smooth(); fin.data.materials.append(m_gold)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.56, minor_radius=0.014, major_segments=64, minor_segments=12,
                                     location=(float(px), 0.0, BASE_Z + 0.005))
    pad = bpy.context.active_object; bpy.ops.object.shade_smooth(); pad.data.materials.append(m_gold)

# 6 Graduated Translucent Faceted Gemstone Crystal Hanoi Torus Rings!
disc_obs = []
disc_bsdfs = []
for i in range(N_DISCS):
    md = bpy.data.materials.new(f"HanoiDisc_{i}")
    md.use_nodes = True
    bd = md.node_tree.nodes["Principled BSDF"]
    rgb = disc_rgb[i]
    bd.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bd.inputs["Metallic"].default_value = 0.20
    bd.inputs["Roughness"].default_value = 0.06
    bd.inputs["Transmission Weight"].default_value = 0.55
    bd.inputs["IOR"].default_value = 1.54
    bd.inputs["Coat Weight"].default_value = 1.0
    bd.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bd.inputs["Emission Strength"].default_value = 0.35
    disc_bsdfs.append(bd)

    r_out = float(disc_rad[i])
    r_hole = 0.11
    r_maj = 0.5 * (r_out + r_hole)
    r_min = max(0.065, min(0.088, 0.5 * (r_out - r_hole)))
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min,
                                     major_segments=64, minor_segments=24, location=(0, 0, 0))
    od = bpy.context.active_object
    # Flatten torus smoothly into a luxurious machined jewel disc matching DISC_H!
    od.scale = (1.0, 1.0, (DISC_H * 0.46) / r_min)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    od.location = tuple(disc_pos[0, i])
    bpy.ops.object.shade_smooth()
    od.data.materials.append(md)
    disc_obs.append(od)

# Museum temple showcase lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.4, -5.0, 4.2), (0, 0, -0.3), 260, 3.8, (1.00, 0.90, 0.72)),
    ("FillBlue", (-3.6, -4.6, 2.8), (0, 0, -0.3), 185, 4.2, (0.72, 0.88, 1.00)),
    ("BackRim",  ( 0.0,  4.8, 3.2), (0, 0, -0.2), 205, 4.2, (1.00, 0.88, 0.66)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    for i in range(N_DISCS):
        disc_obs[i].location = tuple(disc_pos[f, i])
        disc_bsdfs[i].inputs["Emission Strength"].default_value = 0.35 + float(disc_glow[f, i])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
