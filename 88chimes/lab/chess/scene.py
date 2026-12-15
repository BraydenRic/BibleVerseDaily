"""Blender 4.5 Cycles OptiX scene for chess/ — Luxury Obsidian & Gold Crystal 64-Square Knight's Tour!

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
TILE_S = float(d["tile_s"])
tour_xy = d["tour_xy"]        # (64, 2)
knight_pos = d["knight_pos"]  # (F, 3)
knight_yaw = d["knight_yaw"]  # (F,)
tile_glow = d["tile_glow"]    # (F, 64)
tile_lit_u = d["tile_lit_u"]  # (F, 64)
seg_prog = d["seg_prog"]      # (F, 64)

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

# Deep midnight grandmaster vault void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.009, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.45
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Elevated 64° overhead grandmaster showcase — ALL 64 squares & golden tour trail razor-clear below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -4.6, 10.6)
cam_ob.rotation_euler = (Vector((0.0, 0.36, 0.0)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Gold Chessboard Frame & Sculpted Liquid-Gold Knight!
m_gold = bpy.data.materials.new("ChessGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_frame = bpy.data.materials.new("BoardBase")
m_frame.use_nodes = True
bf = m_frame.node_tree.nodes["Principled BSDF"]
bf.inputs["Base Color"].default_value = (0.010, 0.012, 0.018, 1.0)
bf.inputs["Metallic"].default_value = 0.16
bf.inputs["Roughness"].default_value = 0.18

# Brushed-gold beveled square frame border around the 8x8 board (board width = 8 * 0.38 = 3.04)
B_HALF = 4.0 * TILE_S + 0.10
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
ob_base = bpy.context.active_object
ob_base.scale = (B_HALF * 2.0 + 0.14, B_HALF * 2.0 + 0.14, 0.14)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
ob_base.location = (0.0, 0.0, -0.09)
ob_base.data.materials.append(m_frame)

for sx, sy, w, h in [
    (0.0,  B_HALF, B_HALF * 2.0 + 0.12, 0.08),
    (0.0, -B_HALF, B_HALF * 2.0 + 0.12, 0.08),
    ( B_HALF, 0.0, 0.08, B_HALF * 2.0 + 0.12),
    (-B_HALF, 0.0, 0.08, B_HALF * 2.0 + 0.12),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    rb = bpy.context.active_object
    rb.scale = (w, h, 0.09)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rb.location = (sx, sy, 0.02)
    rb.data.materials.append(m_gold)

# 64 Individual Beveled Obsidian & Pearl-Marble Glass Chessboard Tiles (light up sapphire-gold when visited!)
tile_bsdfs = []
tile_base_rgb = []
for r in range(8):
    for c in range(8):
        sq = r * 8 + c
        is_light = ((r + c) % 2 == 0)
        base_c = (0.12, 0.14, 0.20) if is_light else (0.018, 0.022, 0.036)
        tile_base_rgb.append(base_c)
        mt = bpy.data.materials.new(f"Tile_{sq}")
        mt.use_nodes = True
        bt = mt.node_tree.nodes["Principled BSDF"]
        bt.inputs["Base Color"].default_value = (*base_c, 1.0)
        bt.inputs["Metallic"].default_value = 0.18
        bt.inputs["Roughness"].default_value = 0.14
        bt.inputs["Coat Weight"].default_value = 0.85
        bt.inputs["Emission Color"].default_value = (0.28, 0.86, 1.00, 1.0) if is_light else (1.00, 0.78, 0.30, 1.0)
        bt.inputs["Emission Strength"].default_value = 0.0
        tile_bsdfs.append(bt)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        ot = bpy.context.active_object
        ot.scale = (TILE_S * 0.92, TILE_S * 0.92, 0.05)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        ot.location = ((c - 3.5) * TILE_S, (r - 3.5) * TILE_S, 0.0)
        ot.data.materials.append(mt)

# 64 Glowing Golden Silk Tour Links showing the exact Hamiltonian Knight's Tour constellation across the board!
m_link = bpy.data.materials.new("TourSilk")
m_link.use_nodes = True
bl = m_link.node_tree.nodes["Principled BSDF"]
bl.inputs["Base Color"].default_value = (1.00, 0.88, 0.42, 1.0)
bl.inputs["Emission Color"].default_value = (1.00, 0.82, 0.32, 1.0)
bl.inputs["Emission Strength"].default_value = 5.2

bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.017, depth=1.0, location=(0, 0, -20.0))
l_proto = bpy.context.active_object; bpy.ops.object.shade_smooth()
l_mesh = l_proto.data; bpy.data.objects.remove(l_proto)
l_mesh.materials.append(m_link)

link_obs = []
z_up = Vector((0.0, 0.0, 1.0))
link_rots = []
link_lens = []
for k in range(64):
    va = Vector((float(tour_xy[k, 0]), float(tour_xy[k, 1]), 0.055))
    vb = Vector((float(tour_xy[(k + 1) % 64, 0]), float(tour_xy[(k + 1) % 64, 1]), 0.055))
    diff = vb - va
    link_rots.append(z_up.rotation_difference(diff.normalized()).to_euler())
    link_lens.append(float(diff.length))
    ol = bpy.data.objects.new(f"TourLink_{k}", l_mesh)
    sc.collection.objects.link(ol)
    ol.rotation_euler = link_rots[-1]
    link_obs.append(ol)

# Sculpted Luxury Liquid-Gold & Diamond Chess Knight Piece (recognizable pedestal + arched neck + equine crest!)
knight_root = bpy.data.objects.new("ChessKnightRoot", None)
sc.collection.objects.link(knight_root)

m_kn = bpy.data.materials.new("RoyalKnightGold")
m_kn.use_nodes = True
bkn = m_kn.node_tree.nodes["Principled BSDF"]
bkn.inputs["Base Color"].default_value = (1.00, 0.90, 0.48, 1.0)
bkn.inputs["Metallic"].default_value = 0.92
bkn.inputs["Roughness"].default_value = 0.08
bkn.inputs["Emission Color"].default_value = (1.00, 0.84, 0.34, 1.0)
bkn.inputs["Emission Strength"].default_value = 2.6

# Pedestal base + collar + sculpted arched neck + horse snout + diamond crown crest!
for prim, kw, loc, rot, scl in [
    ("cyl",  dict(vertices=28, radius=0.145, depth=0.07), (0.0, 0.0, 0.035), (0, 0, 0), (1, 1, 1)),
    ("cyl",  dict(vertices=24, radius=0.110, depth=0.08), (0.0, 0.0, 0.10),  (0, 0, 0), (1, 1, 1)),
    ("cyl",  dict(vertices=20, radius=0.088, depth=0.28), (-0.02, 0.0, 0.25), (0, 0.22, 0), (1.0, 0.72, 1.0)),
    ("sph",  dict(segments=24, ring_count=16, radius=0.115), (0.04, 0.0, 0.39), (0, 0.35, 0), (1.45, 0.78, 0.85)),
    ("cone", dict(vertices=12, radius1=0.042, radius2=0.008, depth=0.12), (-0.03, 0.035, 0.48), (0.2, -0.25, 0), (1, 1, 1)),
    ("cone", dict(vertices=12, radius1=0.042, radius2=0.008, depth=0.12), (-0.03, -0.035, 0.48), (-0.2, -0.25, 0), (1, 1, 1)),
]:
    if prim == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(**kw, location=(0, 0, 0))
    elif prim == "sph":
        bpy.ops.mesh.primitive_uv_sphere_add(**kw, location=(0, 0, 0))
    else:
        bpy.ops.mesh.primitive_cone_add(**kw, location=(0, 0, 0))
    part = bpy.context.active_object
    part.scale = scl; part.rotation_euler = rot; part.location = loc
    bpy.ops.object.shade_smooth(); part.data.materials.append(m_kn); part.parent = knight_root

# Luxury museum showcase 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("TopKey",   ( 3.2, -3.6, 6.4), (0, 0, 0), 320, 4.2, (1.00, 0.92, 0.76)),
    ("FillBlue", (-3.8, -2.8, 4.8), (0, 0, 0), 190, 4.6, (0.72, 0.88, 1.00)),
    ("BackRim",  ( 0.0,  4.4, 4.6), (0, 0, 0), 210, 4.2, (1.00, 0.86, 0.62)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    knight_root.location = tuple(knight_pos[f])
    knight_root.rotation_euler = (0.0, 0.0, float(knight_yaw[f]))

    for sq in range(64):
        tile_bsdfs[sq].inputs["Emission Strength"].default_value = float(tile_glow[f, sq])

    for k in range(64):
        p = float(seg_prog[f, k])
        if p <= 0.005:
            link_obs[k].location = (0.0, 0.0, -9.0)
            link_obs[k].scale = (0.001, 0.001, 0.001)
        else:
            va = Vector((float(tour_xy[k, 0]), float(tour_xy[k, 1]), 0.055))
            vb = Vector((float(tour_xy[(k + 1) % 64, 0]), float(tour_xy[(k + 1) % 64, 1]), 0.055))
            vend = va.lerp(vb, p)
            link_obs[k].location = (va + vend) * 0.5
            link_obs[k].scale = (1.0, 1.0, link_lens[k] * p)

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
