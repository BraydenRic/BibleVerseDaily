"""Blender 4.5 Cycles OptiX scene for hall/ — Obsidian & Molten-Gold Cavern Torch-Crystal Amphitheater!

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
pil_pos = d["pil_pos"]    # (9, 3)
pil_h = d["pil_h"]        # (9,)
orb_pos = d["orb_pos"]    # (F, 3)
orb_rgb = d["orb_rgb"]    # (F, 3)
pil_glow = d["pil_glow"]  # (F, 9)
pil_rgb = d["pil_rgb"]    # (F, 9, 3)
N_PIL = len(pil_h)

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

# Deep dark volcanic obsidian cavern void + moody studio speculars
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.002, 0.006, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.42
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
cam_ob.location = (0.0, -11.4, 0.65)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.15)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Antique Cavern Gold & Glossy Obsidian Stone Stage
m_gold = bpy.data.materials.new("CavernGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.78, 0.34, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

m_obs = bpy.data.materials.new("ObsidianBasalt")
m_obs.use_nodes = True
bo = m_obs.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (0.012, 0.014, 0.020, 1.0)
bo.inputs["Metallic"].default_value = 0.14
bo.inputs["Roughness"].default_value = 0.14
bo.inputs["Specular IOR Level"].default_value = 0.12
bo.inputs["Coat Weight"].default_value = 0.35

# Glossy obsidian cavern dais + brushed-gold crown ring rim
BASE_Z = -1.35
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=2.24, depth=0.14, location=(0, 0.15, BASE_Z - 0.07))
ob_stage = bpy.context.active_object; ob_stage.data.materials.append(m_obs)
bpy.ops.mesh.primitive_torus_add(major_radius=2.16, minor_radius=0.028, major_segments=120, minor_segments=18, location=(0, 0.15, BASE_Z))
ob_rim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_rim.data.materials.append(m_gold)

# Monumental Brushed-Gold Gothic Cavern Arch framing the 9 ascending crystal pillars (safely below HUD!)
curve_a = bpy.data.curves.new("CavernArch", "CURVE")
curve_a.dimensions = "3D"; curve_a.bevel_depth = 0.032; curve_a.bevel_resolution = 8
spl = curve_a.splines.new("POLY")
NA = 48
spl.points.add(NA - 1)
for k in range(NA):
    u = k / (NA - 1)
    ang = math.pi * u
    x = -2.02 * math.cos(ang)
    # Gothic pointed arch peaking around Z = +1.15 (safely below HUD!)
    z = BASE_Z + 2.48 * (math.sin(ang) ** 0.78)
    spl.points[k].co = (x, 0.85, z, 1.0)
ob_arch = bpy.data.objects.new("CavernArch", curve_a)
sc.collection.objects.link(ob_arch); ob_arch.data.materials.append(m_gold)

# 9 Hexagonal Basalt Pillars topped with Faceted Glowing Crystal Torch-Prisms + Gold Collars!
cap_bsdfs = []
for k in range(N_PIL):
    px, py, pz = float(pil_pos[k, 0]), float(pil_pos[k, 1]), float(pil_pos[k, 2])
    h = float(pil_h[k])
    top_z = BASE_Z + h

    # Dark hexagonal basalt pedestal shaft
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.145, depth=h, location=(px, py, BASE_Z + 0.5 * h))
    shaft = bpy.context.active_object; shaft.data.materials.append(m_obs)

    # Brushed-gold crown collar near pillar top
    bpy.ops.mesh.primitive_torus_add(major_radius=0.152, minor_radius=0.020, major_segments=32, minor_segments=12,
                                     location=(px, py, top_z - 0.03))
    col_ob = bpy.context.active_object; bpy.ops.object.shade_smooth(); col_ob.data.materials.append(m_gold)

    # Glowing faceted crystal lantern cap sitting atop each basalt column!
    mc = bpy.data.materials.new(f"TorchCrystal_{k}")
    mc.use_nodes = True
    bc = mc.node_tree.nodes["Principled BSDF"]
    bc.inputs["Base Color"].default_value = (0.20, 0.94, 0.62, 1.0)
    bc.inputs["Metallic"].default_value = 0.14
    bc.inputs["Roughness"].default_value = 0.06
    bc.inputs["Transmission Weight"].default_value = 0.60
    bc.inputs["IOR"].default_value = 1.54
    bc.inputs["Coat Weight"].default_value = 1.0
    bc.inputs["Emission Color"].default_value = (0.20, 0.94, 0.62, 1.0)
    bc.inputs["Emission Strength"].default_value = 0.55
    cap_bsdfs.append(bc)

    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.125, depth=0.14, location=(px, py, top_z + 0.07))
    cap = bpy.context.active_object; cap.data.materials.append(mc)

# Hero Troll-King Luminous Jewel Orb leaping faster and faster across the 9 pillars!
m_orb = bpy.data.materials.new("KingOrb")
m_orb.use_nodes = True
b_orb = m_orb.node_tree.nodes["Principled BSDF"]
b_orb.inputs["Base Color"].default_value = (1.00, 0.86, 0.36, 1.0)
b_orb.inputs["Emission Color"].default_value = (0.24, 0.96, 0.64, 1.0)
b_orb.inputs["Emission Strength"].default_value = 6.5
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.135, location=tuple(orb_pos[0]))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Dramatic theatrical cavern lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyFire",  ( 3.2, -5.0, 3.2), (0, 0, -0.3), 240, 3.6, (1.00, 0.86, 0.62)),
    ("FillJade", (-3.4, -4.6, 2.0), (0, 0, -0.3), 165, 4.0, (0.68, 0.92, 0.88)),
    ("BackRim",  ( 0.0,  4.8, 2.8), (0, 0,  0.0), 190, 4.2, (1.00, 0.78, 0.56)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    ob_orb.location = tuple(orb_pos[f])
    oc = orb_rgb[f]
    b_orb.inputs["Emission Color"].default_value = (float(oc[0]), float(oc[1]), float(oc[2]), 1.0)
    b_orb.inputs["Base Color"].default_value = (float(oc[0]), float(oc[1]), float(oc[2]), 1.0)
    for k in range(N_PIL):
        pc = pil_rgb[f, k]
        cap_bsdfs[k].inputs["Base Color"].default_value = (float(pc[0]), float(pc[1]), float(pc[2]), 1.0)
        cap_bsdfs[k].inputs["Emission Color"].default_value = (float(pc[0]), float(pc[1]), float(pc[2]), 1.0)
        cap_bsdfs[k].inputs["Emission Strength"].default_value = 0.45 + 6.4 * float(pil_glow[f, k])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
