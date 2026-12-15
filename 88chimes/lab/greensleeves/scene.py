"""Blender 4.5 Cycles OptiX scene for greensleeves/ — Sculpted Emerald & Burnished-Gold Celtic Arch Harp!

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
str_bot = d["str_bot"]    # (10, 3)
str_top = d["str_top"]    # (10, 3)
str_rgb = d["str_rgb"]    # (10, 3)
orb_pos = d["orb_pos"]    # (F, 3)
str_glow = d["str_glow"]  # (F, 10)
N_STR = len(str_bot)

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
w_bg.inputs["Color"].default_value = (0.002, 0.006, 0.008, 1.0)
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
cam_ob.location = (0.0, -11.3, 0.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.14)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("CelticGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.80, 0.34, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_wood = bpy.data.materials.new("EmeraldSoundbox")
m_wood.use_nodes = True
bw = m_wood.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (0.014, 0.055, 0.036, 1.0)
bw.inputs["Metallic"].default_value = 0.18
bw.inputs["Roughness"].default_value = 0.14
bw.inputs["Coat Weight"].default_value = 0.85

# Sculpted Celtic Pillar Harp Frame (sweeping harmonic neck + curved forepillar + diagonal soundbox!)
# 1. Sweeping Celtic S-curve golden harmonic neck connecting string tops!
c_neck = bpy.data.curves.new("CelticNeck", "CURVE")
c_neck.dimensions = "3D"; c_neck.bevel_depth = 0.068; c_neck.bevel_resolution = 10
spl_n = c_neck.splines.new("POLY")
spl_n.points.add(N_STR + 1)
spl_n.points[0].co = (-1.62, 0.0, 1.04, 1.0)
for k in range(N_STR):
    spl_n.points[k + 1].co = (float(str_top[k, 0]), 0.0, float(str_top[k, 2]) + 0.06, 1.0)
spl_n.points[N_STR + 1].co = (1.62, 0.0, float(str_top[-1, 2]) - 0.14, 1.0)
ob_neck = bpy.data.objects.new("CelticNeck", c_neck); sc.collection.objects.link(ob_neck); ob_neck.data.materials.append(m_gold)

# 2. Curved Celtic golden forepillar sweeping down on the left!
c_pil = bpy.data.curves.new("CelticPillar", "CURVE")
c_pil.dimensions = "3D"; c_pil.bevel_depth = 0.072; c_pil.bevel_resolution = 10
spl_p = c_pil.splines.new("POLY"); NP = 24; spl_p.points.add(NP - 1)
for k in range(NP):
    u = k / (NP - 1)
    # Graceful outward bow on left from (-1.62, 1.04) down to (-1.52, -1.42)
    px = -1.58 - 0.30 * math.sin(u * math.pi)
    pz = 1.04 - 2.46 * u
    spl_p.points[k].co = (px, 0.0, pz, 1.0)
ob_pil = bpy.data.objects.new("CelticPillar", c_pil); sc.collection.objects.link(ob_pil); ob_pil.data.materials.append(m_gold)

# 3. Diagonal Emerald-Obsidian Soundbox & Golden Base Scroll!
c_box = bpy.data.curves.new("CelticSoundbox", "CURVE")
c_box.dimensions = "3D"; c_box.bevel_depth = 0.115; c_box.bevel_resolution = 10; c_box.use_fill_caps = True
spl_b = c_box.splines.new("POLY"); spl_b.points.add(N_STR + 1)
spl_b.points[0].co = (-1.54, 0.0, -1.42, 1.0)
for k in range(N_STR):
    spl_b.points[k + 1].co = (float(str_bot[k, 0]), 0.0, float(str_bot[k, 2]) - 0.05, 1.0)
spl_b.points[N_STR + 1].co = (1.62, 0.0, float(str_top[-1, 2]) - 0.14, 1.0)
ob_box = bpy.data.objects.new("CelticSoundbox", c_box); sc.collection.objects.link(ob_box); ob_box.data.materials.append(m_wood)

# 10 Glowing Emerald-to-Gold Crystal Harp Strings!
str_bsdfs = []
z_up = Vector((0.0, 0.0, 1.0))
for k in range(N_STR):
    ms = bpy.data.materials.new(f"CelticStr_{k}")
    ms.use_nodes = True
    bs = ms.node_tree.nodes["Principled BSDF"]
    rgb = str_rgb[k]
    bs.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bs.inputs["Metallic"].default_value = 0.35
    bs.inputs["Roughness"].default_value = 0.08
    bs.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bs.inputs["Emission Strength"].default_value = 0.65
    str_bsdfs.append(bs)

    va = Vector(str_bot[k]); vb = Vector(str_top[k])
    diff = vb - va
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.028, depth=float(diff.length), location=(va + vb) * 0.5)
    os_ = bpy.context.active_object
    os_.rotation_euler = z_up.rotation_difference(diff.normalized()).to_euler()
    bpy.ops.object.shade_smooth(); os_.data.materials.append(ms)

    # Golden tuning peg pearl along top Celtic neck
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.046, location=(float(vb.x), -0.06, float(vb.z) + 0.06))
    bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(m_gold)

# Luminous Twilight-Emerald & Gold Fairy Orb plucking the Celtic strings!
m_orb = bpy.data.materials.new("CelticFairyOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (0.72, 1.00, 0.84, 1.0)
bo.inputs["Emission Color"].default_value = (0.44, 1.00, 0.72, 1.0)
bo.inputs["Emission Strength"].default_value = 6.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.12, location=tuple(orb_pos[0]))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Enchanted Celtic twilight lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyGold",   ( 3.4, -5.0, 3.6), (0, 0, -0.2), 250, 3.8, (1.00, 0.90, 0.70)),
    ("FillJade",  (-3.6, -4.6, 2.2), (0, 0, -0.2), 185, 4.2, (0.64, 0.96, 0.82)),
    ("BackRim",   ( 0.0,  4.8, 2.8), (0, 0,  0.0), 195, 4.2, (0.94, 0.92, 0.76)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    ob_orb.location = tuple(orb_pos[f])
    for k in range(N_STR):
        str_bsdfs[k].inputs["Emission Strength"].default_value = 0.65 + 6.5 * float(str_glow[f, k])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
