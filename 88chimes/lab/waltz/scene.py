"""Blender 4.5 Cycles OptiX scene for waltz/ — Rotating Viennese Sapphire & Gold Crystal Chandelier!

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
prism_base = d["prism_base"]  # (12, 3)
prism_rgb = d["prism_rgb"]    # (12, 3)
chan_yaw = d["chan_yaw"]      # (F,)
orb1_pos = d["orb1_pos"]      # (F, 3)
orb2_pos = d["orb2_pos"]      # (F, 3)
prism_glow = d["prism_glow"]  # (F, 12)
N_PRISMS = len(prism_base)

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

# Deep Viennese Royal Midnight Ballroom void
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
w_bg_refl.inputs["Strength"].default_value = 0.52
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Slightly elevated majestic ballroom camera framing the entire 2-tier crystal chandelier cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.8, 2.45)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.12)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("ViennaGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.81, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

# Rotating Chandelier Root Empty!
chan_root = bpy.data.objects.new("ChandelierRoot", None)
sc.collection.objects.link(chan_root)

# Central brushed-gold chandelier finial spire & 2 sculpted concentric royal gold rings!
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.042, depth=1.95, location=(0, 0, -0.05))
ob_stem = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_stem.data.materials.append(m_gold); ob_stem.parent = chan_root
# Top crown finial jewel cap (peaks cleanly at Z = +0.98 — safely below HUD!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.14, location=(0, 0, 0.92))
ob_fin = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_fin.data.materials.append(m_gold); ob_fin.parent = chan_root
# Bottom crystal-gold drop finial
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.12, radius2=0.01, depth=0.38, location=(0, 0, -1.18))
ob_drop = bpy.context.active_object; ob_drop.rotation_euler = (math.pi, 0, 0); bpy.ops.object.shade_smooth(); ob_drop.data.materials.append(m_gold); ob_drop.parent = chan_root

# Tier 1 Lower Gold Ring (R=1.48, Z=-0.34) + Tier 2 Upper Gold Ring (R=0.96, Z=+0.52)
for rr, zr in [(1.48, -0.34), (0.96, 0.52)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.036, major_segments=96, minor_segments=18, location=(0, 0, zr))
    rg = bpy.context.active_object; bpy.ops.object.shade_smooth(); rg.data.materials.append(m_gold); rg.parent = chan_root
    # 6 delicate radial gold chandelier arms connecting central stem to each tier ring!
    for k in range(6):
        a = k * math.pi / 3.0
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.016, depth=rr,
                                            location=(0.5 * rr * math.cos(a), 0.5 * rr * math.sin(a), zr))
        arm = bpy.context.active_object
        arm.rotation_euler = (0.0, math.pi / 2.0, a)
        bpy.ops.object.shade_smooth(); arm.data.materials.append(m_gold); arm.parent = chan_root

# 12 Faceted Teardrop Danube-Sapphire & Champagne-Diamond Crystal Prisms hanging from both tiers!
prism_bsdfs = []
for k in range(N_PRISMS):
    mp = bpy.data.materials.new(f"WaltzPrism_{k}")
    mp.use_nodes = True
    bp = mp.node_tree.nodes["Principled BSDF"]
    rgb = prism_rgb[k]
    bp.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bp.inputs["Metallic"].default_value = 0.14
    bp.inputs["Roughness"].default_value = 0.05
    bp.inputs["Transmission Weight"].default_value = 0.68
    bp.inputs["IOR"].default_value = 1.56
    bp.inputs["Coat Weight"].default_value = 1.0
    bp.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bp.inputs["Emission Strength"].default_value = 0.35
    prism_bsdfs.append(bp)

    # Elongated faceted octagonal diamond crystal chandelier prism!
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=tuple(prism_base[k]))
    pr = bpy.context.active_object
    pr.scale = (0.14, 0.14, 0.32) if k < 6 else (0.115, 0.115, 0.26)
    pr.data.materials.append(mp)
    pr.parent = chan_root

# Twin Ballroom Dancing Pearl Orbs (Electric Sapphire Dancer 1 + Liquid Gold Partner 2!)
m_o1 = bpy.data.materials.new("DanubeOrb1")
m_o1.use_nodes = True
bo1 = m_o1.node_tree.nodes["Principled BSDF"]
bo1.inputs["Base Color"].default_value = (0.34, 0.88, 1.00, 1.0)
bo1.inputs["Emission Color"].default_value = (0.24, 0.82, 1.00, 1.0)
bo1.inputs["Emission Strength"].default_value = 6.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.125, location=tuple(orb1_pos[0]))
ob_o1 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_o1.data.materials.append(m_o1)

m_o2 = bpy.data.materials.new("DanubeOrb2")
m_o2.use_nodes = True
bo2 = m_o2.node_tree.nodes["Principled BSDF"]
bo2.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bo2.inputs["Emission Color"].default_value = (1.00, 0.82, 0.34, 1.0)
bo2.inputs["Emission Strength"].default_value = 6.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.112, location=tuple(orb2_pos[0]))
ob_o2 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_o2.data.materials.append(m_o2)

# Grand Viennese palace ballroom 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyPalace", ( 3.4, -5.0, 4.2), (0, 0, -0.1), 270, 3.8, (1.00, 0.90, 0.72)),
    ("FillBlue",  (-3.6, -4.4, 2.6), (0, 0, -0.1), 190, 4.2, (0.72, 0.88, 1.00)),
    ("BackRim",   ( 0.0,  4.8, 3.2), (0, 0,  0.0), 210, 4.2, (0.94, 0.90, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    chan_root.rotation_euler = (0.0, 0.0, float(chan_yaw[f]))
    ob_o1.location = tuple(orb1_pos[f])
    ob_o2.location = tuple(orb2_pos[f])
    for k in range(N_PRISMS):
        prism_bsdfs[k].inputs["Emission Strength"].default_value = 0.35 + 6.2 * float(prism_glow[f, k])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
