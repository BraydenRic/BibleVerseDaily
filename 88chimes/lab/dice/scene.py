"""Blender 4.5 Cycles OptiX scene for dice/ — 6 Faceted Gemstone Crystal Casino Dice With Glowing Gold Pips!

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
HALF_S = float(d["half_s"])
TRAY_Z = float(d["tray_z"])
dice_pos = d["dice_pos"]    # (F, 6, 3)
dice_rot = d["dice_rot"]    # (F, 6, 3)
dice_rgb = d["dice_rgb"]    # (6, 3)
dice_glow = d["dice_glow"]  # (F, 6)
sp_pos = d["sp_pos"]        # (F, 180, 3)
sp_rad = d["sp_rad"]        # (F, 180)
sp_rgb = d["sp_rgb"]        # (180, 3)
N_DICE = len(dice_rgb)
N_SP = sp_pos.shape[1]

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

# Deep velvet casino-midnight void + studio highlights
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

# Elevated 58° overhead luxury dice-tray camera — ALL 6 TOP FACES & PIPS crystal clear below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -5.8, 8.8)
cam_ob.rotation_euler = (Vector((0.0, -0.30, 0.05)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Gold Octagon Tray Rim & Matte Obsidian Velvet Tray Felt (zero HDRI glare!)
m_gold = bpy.data.materials.new("CasinoGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

m_felt = bpy.data.materials.new("ObsidianVelvet")
m_felt.use_nodes = True
bf = m_felt.node_tree.nodes["Principled BSDF"]
bf.inputs["Base Color"].default_value = (0.008, 0.012, 0.022, 1.0)
bf.inputs["Metallic"].default_value = 0.04
bf.inputs["Roughness"].default_value = 0.42
bf.inputs["Specular IOR Level"].default_value = 0.08

# Luxury Octagonal Velvet Dice Tray + Brushed-Gold Bezel Wall!
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.95, depth=0.10, location=(0, 0, TRAY_Z - 0.05))
ob_tray = bpy.context.active_object; ob_tray.rotation_euler = (0, 0, math.pi / 8); ob_tray.data.materials.append(m_felt)
bpy.ops.mesh.primitive_torus_add(major_radius=1.94, minor_radius=0.055, major_segments=8, minor_segments=18, location=(0, 0, TRAY_Z + 0.04))
ob_rim = bpy.context.active_object; ob_rim.rotation_euler = (0, 0, math.pi / 8); ob_rim.data.materials.append(m_gold)

# Standard 2D pip offsets on each unit die face (in range [-0.52, +0.52] * HALF_S)
O = 0.52 * HALF_S
PIP_2D = {
    1: [(0, 0)],
    2: [(-O, -O), (O, O)],
    3: [(-O, -O), (0, 0), (O, O)],
    4: [(-O, -O), (O, -O), (-O, O), (O, O)],
    5: [(-O, -O), (O, -O), (0, 0), (-O, O), (O, O)],
    6: [(-O, -O), (-O, 0), (-O, O), (O, -O), (O, 0), (O, O)],
}

# Build 6 complete luxury gemstone crystal dice with glowing inlaid gold pips on ALL 6 faces!
dice_roots = []
pip_bsdfs = []
body_bsdfs = []

for i in range(N_DICE):
    root = bpy.data.objects.new(f"DieRoot_{i}", None)
    sc.collection.objects.link(root)
    dice_roots.append(root)

    # Translucent glossy gemstone cube body (dark tinted crystal so golden pips POP with razor contrast!)
    mb = bpy.data.materials.new(f"DieBody_{i}")
    mb.use_nodes = True
    bb = mb.node_tree.nodes["Principled BSDF"]
    rgb = dice_rgb[i]
    bb.inputs["Base Color"].default_value = (float(rgb[0]) * 0.42, float(rgb[1]) * 0.42, float(rgb[2]) * 0.42, 1.0)
    bb.inputs["Metallic"].default_value = 0.16
    bb.inputs["Roughness"].default_value = 0.06
    bb.inputs["Coat Weight"].default_value = 1.0
    bb.inputs["Coat Roughness"].default_value = 0.03
    bb.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bb.inputs["Emission Strength"].default_value = 0.12
    body_bsdfs.append(bb)

    bpy.ops.mesh.primitive_cube_add(size=HALF_S * 2.0, location=(0, 0, 0))
    body = bpy.context.active_object
    bev = body.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.055; bev.segments = 4
    bpy.ops.object.shade_smooth()
    body.data.materials.append(mb)
    body.parent = root

    # Glowing Liquid-Gold Inlaid Pips material (flashes blazing gold when 6 locks in!)
    mp = bpy.data.materials.new(f"DiePips_{i}")
    mp.use_nodes = True
    bp = mp.node_tree.nodes["Principled BSDF"]
    bp.inputs["Base Color"].default_value = (1.00, 0.90, 0.50, 1.0)
    bp.inputs["Metallic"].default_value = 0.85
    bp.inputs["Roughness"].default_value = 0.12
    bp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.36, 1.0)
    bp.inputs["Emission Strength"].default_value = 1.6
    pip_bsdfs.append(bp)

    # Place pips cleanly on all 6 faces matching FACE_EULER!
    # 6:+Z, 1:-Z, 2:+X, 5:-X, 3:+Y, 4:-Y
    S = HALF_S + 0.003
    pip_coords = []
    for u, v in PIP_2D[6]: pip_coords.append((u, v, S))
    for u, v in PIP_2D[1]: pip_coords.append((u, v, -S))
    for u, v in PIP_2D[2]: pip_coords.append((S, u, v))
    for u, v in PIP_2D[5]: pip_coords.append((-S, u, v))
    for u, v in PIP_2D[3]: pip_coords.append((u, S, v))
    for u, v in PIP_2D[4]: pip_coords.append((u, -S, v))

    # Merge all 21 pips of this die into one clean Mesh-to-Points or lightweight spheres parented to root!
    # Using a single Mesh-to-Points point-cloud parented to root = ZERO overhead + super crisp spheres!
    pmesh = bpy.data.meshes.new(f"PipMesh_{i}")
    pmesh.from_pydata(pip_coords, [], [])
    pob = bpy.data.objects.new(f"Pips_{i}", pmesh)
    sc.collection.objects.link(pob)
    pob.parent = root
    gnp = pob.modifiers.new("PipSpheres", "NODES")
    ngp = bpy.data.node_groups.new(f"PipGN_{i}", "GeometryNodeTree")
    gnp.node_group = ngp
    ngp.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ngp.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni = ngp.nodes.new("NodeGroupInput"); no = ngp.nodes.new("NodeGroupOutput")
    m2p = ngp.nodes.new("GeometryNodeMeshToPoints"); m2p.inputs["Radius"].default_value = 0.044
    sm = ngp.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mp
    ngp.links.new(ni.outputs["Geometry"], m2p.inputs["Mesh"])
    ngp.links.new(m2p.outputs["Points"], sm.inputs["Geometry"])
    ngp.links.new(sm.outputs["Geometry"], no.inputs["Geometry"])

# 180 Jackpot Diamond Confetti Sparks!
m_sp = bpy.data.materials.new("JackpotSparks")
m_sp.use_nodes = True
sn, sl = m_sp.node_tree.nodes, m_sp.node_tree.links
bs = sn["Principled BSDF"]
ac = sn.new("ShaderNodeAttribute"); ac.attribute_name = "col"
sl.new(ac.outputs["Color"], bs.inputs["Base Color"])
sl.new(ac.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 6.5

mesh_sp = bpy.data.meshes.new("JackpotCloud")
mesh_sp.from_pydata(sp_pos[0].tolist(), [], [])
mesh_sp.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_sp.attributes.new("rad", "FLOAT", "POINT")
ob_sp = bpy.data.objects.new("JackpotCloud", mesh_sp)
sc.collection.objects.link(ob_sp)
cflat = np.ones((N_SP, 4), dtype=np.float32); cflat[:, :3] = sp_rgb
mesh_sp.attributes["col"].data.foreach_set("color", cflat.ravel())

gns = ob_sp.modifiers.new("SpPts", "NODES")
ngs = bpy.data.node_groups.new("SpPtsGN", "GeometryNodeTree")
gns.node_group = ngs
ngs.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ngs.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nis = ngs.nodes.new("NodeGroupInput"); nos = ngs.nodes.new("NodeGroupOutput")
m2ps = ngs.nodes.new("GeometryNodeMeshToPoints")
rin = ngs.nodes.new("GeometryNodeInputNamedAttribute"); rin.data_type = "FLOAT"; rin.inputs["Name"].default_value = "rad"
sms = ngs.nodes.new("GeometryNodeSetMaterial"); sms.inputs["Material"].default_value = m_sp
ngs.links.new(nis.outputs["Geometry"], m2ps.inputs["Mesh"])
ngs.links.new(rin.outputs["Attribute"], m2ps.inputs["Radius"])
ngs.links.new(m2ps.outputs["Points"], sms.inputs["Geometry"])
ngs.links.new(sms.outputs["Geometry"], nos.inputs["Geometry"])

# Luxury casino showcase 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("TopKey",   ( 2.8, -3.6, 6.2), (0, 0, 0), 320, 4.2, (1.00, 0.93, 0.80)),
    ("FillCool", (-3.4, -2.8, 4.8), (0, 0, 0), 195, 4.4, (0.78, 0.90, 1.00)),
    ("BackRim",  ( 0.0,  4.2, 4.6), (0, 0, 0), 220, 4.0, (1.00, 0.86, 0.64)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    for i in range(N_DICE):
        dice_roots[i].location = tuple(dice_pos[f, i])
        dice_roots[i].rotation_euler = tuple(dice_rot[f, i])
        g = float(dice_glow[f, i])
        pip_bsdfs[i].inputs["Emission Strength"].default_value = 1.6 + 2.8 * g
        body_bsdfs[i].inputs["Emission Strength"].default_value = 0.10 + 0.28 * g
    mesh_sp.vertices.foreach_set("co", sp_pos[f].ravel())
    mesh_sp.attributes["rad"].data.foreach_set("value", sp_rad[f])
    mesh_sp.update()
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
