"""Blender 4.5 Cycles OptiX scene for swan/ — Moonlit White-Crystal Twin-Winged Swan Harp!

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
chime_pos = d["chime_pos"]      # (14, 3)
chime_rot_y = d["chime_rot_y"]  # (14,)
chime_len = d["chime_len"]      # (14,)
chime_rgb = d["chime_rgb"]      # (14, 3)
orb1_pos = d["orb1_pos"]        # (F, 3)
orb2_pos = d["orb2_pos"]        # (F, 3)
orb2_rad = d["orb2_rad"]        # (F,)
chime_glow = d["chime_glow"]    # (F, 14)
chime_vib = d["chime_vib"]      # (F, 14)
N_CHIMES = len(chime_pos)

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
sc.view_settings.exposure = 0.12

# Moonlit Midnight Sapphire Lake Sky (deep cobalt-black void + crisp studio highlights)
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.003, 0.005, 0.015, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.36
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean vertical concert framing — Twin Swan Wings + Golden Crown cleanly centered below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.35, 0.45)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.12)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Royal Gold, Dark Moonlit Mirror Lake, Silver Moon
m_gold = bpy.data.materials.new("SwanGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

m_lake = bpy.data.materials.new("MoonlitLake")
m_lake.use_nodes = True
bl = m_lake.node_tree.nodes["Principled BSDF"]
bl.inputs["Base Color"].default_value = (0.004, 0.009, 0.024, 1.0)
bl.inputs["Metallic"].default_value = 0.08
bl.inputs["Roughness"].default_value = 0.16
bl.inputs["Specular IOR Level"].default_value = 0.09
bl.inputs["Coat Weight"].default_value = 0.22
bl.inputs["Coat Roughness"].default_value = 0.12

# Moonlit mirror lake disc + brushed gold border (clean framing margin!)
LAKE_Z = -1.62
bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.12, depth=0.05, location=(0, 0, LAKE_Z - 0.03))
ob_lake = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_lake.data.materials.append(m_lake)
bpy.ops.mesh.primitive_torus_add(major_radius=2.12, minor_radius=0.026, major_segments=120, minor_segments=18, location=(0, 0, LAKE_Z))
ob_lrim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_lrim.data.materials.append(m_gold)

# Luminous Silver Full Moon floating gracefully behind the swan wings (safely below HUD!)
m_moon = bpy.data.materials.new("SwanMoon")
m_moon.use_nodes = True
bm = m_moon.node_tree.nodes["Principled BSDF"]
bm.inputs["Base Color"].default_value = (0.92, 0.96, 1.00, 1.0)
bm.inputs["Emission Color"].default_value = (0.78, 0.88, 1.00, 1.0)
bm.inputs["Emission Strength"].default_value = 2.4
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=0.42, location=(0, 2.25, 0.86))
ob_moon = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_moon.data.materials.append(m_moon)

# Delicate Royal Gold Swan Crown Medallion + Wing Arch Frame at center!
bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.024, major_segments=64, minor_segments=18, location=(0, 0.0, -0.34))
ob_cr = bpy.context.active_object; ob_cr.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_cr.data.materials.append(m_gold)
# 3 delicate crown spires atop center medallion
for ang, h_sp in [(-0.42, 0.16), (0.0, 0.24), (0.42, 0.16)]:
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.036, radius2=0.004, depth=h_sp,
                                    location=(0.14 * math.sin(ang), 0.0, -0.12 + 0.5 * h_sp))
    sp = bpy.context.active_object; sp.rotation_euler = (0, -ang * 0.7, 0); bpy.ops.object.shade_smooth(); sp.data.materials.append(m_gold)

# Curved brushed-gold wing spine connecting all 14 feathered crystal chimes right at their sockets!
for side in (-1, 1):
    pts = [chime_pos[k] for k in (range(7) if side == -1 else range(7, 14))]
    curve_d = bpy.data.curves.new(f"WingArch_{side}", "CURVE")
    curve_d.dimensions = "3D"
    curve_d.bevel_depth = 0.028
    curve_d.bevel_resolution = 8
    spl = curve_d.splines.new("POLY")
    spl.points.add(len(pts) - 1)
    for j, p in enumerate(pts):
        spl.points[j].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
    ob_a = bpy.data.objects.new(f"WingArch_{side}", curve_d)
    sc.collection.objects.link(ob_a)
    ob_a.data.materials.append(m_gold)

# 14 Feathered Beveled White-Crystal & Champagne-Pearl Swan Wing Plumes rooted FLUSH on the gold wing arch!
chime_obs = []
chime_bsdfs = []
chime_centers = []
for k in range(N_CHIMES):
    mc = bpy.data.materials.new(f"FeatherChime_{k}")
    mc.use_nodes = True
    bc = mc.node_tree.nodes["Principled BSDF"]
    rgb = chime_rgb[k]
    bc.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bc.inputs["Metallic"].default_value = 0.14
    bc.inputs["Roughness"].default_value = 0.06
    bc.inputs["Transmission Weight"].default_value = 0.65
    bc.inputs["IOR"].default_value = 1.52
    bc.inputs["Coat Weight"].default_value = 1.0
    bc.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bc.inputs["Emission Strength"].default_value = 0.24
    chime_bsdfs.append(bc)

    # Root each plume at chime_pos[k] extending UP & OUT along its local angled feather axis!
    ang = float(chime_rot_y[k])
    L_plume = float(chime_len[k]) * 0.78
    cx = float(chime_pos[k, 0]) + 0.5 * L_plume * math.sin(ang)
    cy = float(chime_pos[k, 1])
    cz = float(chime_pos[k, 2]) + 0.5 * L_plume * math.cos(ang)
    chime_centers.append((cx, cy, cz))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.scale = (0.115, 0.056, L_plume)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.location = (cx, cy, cz)
    bev = ob.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.024
    bev.segments = 3
    ob.rotation_euler = (0.0, ang, 0.0)
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mc)
    chime_obs.append(ob)

    # Brushed-gold clasp jewel right where each feather locks into the gold wing arch!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.052, location=tuple(chime_pos[k]))
    cap = bpy.context.active_object; bpy.ops.object.shade_smooth(); cap.data.materials.append(m_gold)

# Hero Orb 1: Luminous White-Pearl Swan Orb (Pass 1 + Pass 2 melody!)
m_orb1 = bpy.data.materials.new("WhiteSwanOrb")
m_orb1.use_nodes = True
b_o1 = m_orb1.node_tree.nodes["Principled BSDF"]
b_o1.inputs["Base Color"].default_value = (0.94, 0.98, 1.00, 1.0)
b_o1.inputs["Emission Color"].default_value = (0.72, 0.92, 1.00, 1.0)
b_o1.inputs["Emission Strength"].default_value = 5.5
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=22, radius=0.125, location=tuple(orb1_pos[0]))
ob_o1 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_o1.data.materials.append(m_orb1)

# Hero Orb 2: Liquid-Gold Crown Orb (joins in Pass 2 soaring octave harmony!)
m_orb2 = bpy.data.materials.new("GoldSwanOrb")
m_orb2.use_nodes = True
b_o2 = m_orb2.node_tree.nodes["Principled BSDF"]
b_o2.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
b_o2.inputs["Emission Color"].default_value = (1.00, 0.82, 0.30, 1.0)
b_o2.inputs["Emission Strength"].default_value = 5.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=22, radius=1.0, location=tuple(orb2_pos[0]))
ob_o2 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_o2.data.materials.append(m_orb2)

# Sculpted moonlit concert lighting (cool moonlight rim + warm gold key)
for name, loc, tgt, energy, sz, col in [
    ("KeyMoon",  (-3.2, -5.0, 3.8), (0, 0, 0.0), 210, 3.8, (0.86, 0.93, 1.00)),
    ("WarmGold", ( 3.4, -4.6, 2.2), (0, 0, -0.2), 185, 3.2, (1.00, 0.88, 0.66)),
    ("BackRim",  ( 0.0,  4.2, 2.8), (0, 0, 0.1), 160, 4.5, (0.78, 0.88, 1.00)),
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
    for k in range(N_CHIMES):
        g = float(chime_glow[f, k])
        v = float(chime_vib[f, k])
        chime_bsdfs[k].inputs["Emission Strength"].default_value = 0.24 + 5.4 * g
        cx, cy, cz = chime_centers[k]
        chime_obs[k].location = (cx, cy + v, cz)
        chime_obs[k].rotation_euler = (v * 1.4, float(chime_rot_y[k]), 0.0)
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
