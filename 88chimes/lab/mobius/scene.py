"""Blender 4.5 Cycles OptiX scene for mobius/ — 3D Sculpted Brushed-Gold & Crystal Möbius Strip Rollercoaster!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
R_MAJ = float(d["r_maj"])
HALF_W = float(d["half_w"])
HALF_THICK = float(d["half_thick"])
TILT_X = float(d["tilt_x"])
TILT_Z = float(d["tilt_z"])
ball_pos = d["ball_pos"]        # (F, 12, 3)
ball_rad = d["ball_rad"]        # (12,)
ball_rgb = d["ball_rgb"]        # (12, 3)
gate_pos = d["gate_pos"]        # (24, 3)
gate_glow = d["gate_glow"]      # (F, 24)
strip_rot_z = d["strip_rot_z"]  # (F,)
N_BALLS = len(ball_rad)
N_GATES = len(gate_pos)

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

# Pitch-black luxury horology gallery + crisp HDRI reflections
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
w_bg_refl.inputs["Strength"].default_value = 0.58
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean vertical sculpture showcase — entire tilted Möbius strip + marbles cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.8, 0.55)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.42)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Iridescent Sapphire-Obsidian Crystal Strip + Brushed Gold Rail + Obsidian Bezel
m_strip = bpy.data.materials.new("MobiusCrystal")
m_strip.use_nodes = True
bs = m_strip.node_tree.nodes["Principled BSDF"]
bs.inputs["Base Color"].default_value = (0.08, 0.24, 0.54, 1.0)
bs.inputs["Metallic"].default_value = 0.22
bs.inputs["Roughness"].default_value = 0.08
bs.inputs["Transmission Weight"].default_value = 0.55
bs.inputs["IOR"].default_value = 1.54
bs.inputs["Coat Weight"].default_value = 1.0
bs.inputs["Coat Roughness"].default_value = 0.03

m_gold = bpy.data.materials.new("MobiusGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14


def rot_world(p):
    cx, sx = math.cos(TILT_X), math.sin(TILT_X)
    cz, sz = math.cos(TILT_Z), math.sin(TILT_Z)
    x, y, z = p
    y1 = y * cx - z * sx
    z1 = y * sx + z * cx
    return (x * cz - y1 * sz, x * sz + y1 * cz, z1)


def mobius_pt_nrm(u, v):
    hu = 0.5 * u
    cu, su = math.cos(u), math.sin(u)
    chu, shu = math.cos(hu), math.sin(hu)
    r = R_MAJ + v * chu
    P = np.array([r * cu, r * su, v * shu])
    dr_du = -0.5 * v * shu
    dP_du = np.array([dr_du * cu - r * su, dr_du * su + r * cu, 0.5 * v * chu])
    dP_dv = np.array([chu * cu, chu * su, shu])
    N = np.cross(dP_du, dP_dv)
    N /= np.linalg.norm(N) + 1e-12
    return P, N


# Parent Empty so the entire Möbius strip + gold edge rails + 24 gate jewels yaw cleanly together!
root_empty = bpy.data.objects.new("MobiusRoot", None)
sc.collection.objects.link(root_empty)

# 1. Exact Closed Solid Thickened 3D Möbius Strip Mesh (bmesh, smooth normals, zero non-manifold seams!)
NU = 192
NV = 10
vs_vals = np.linspace(-HALF_W, HALF_W, NV)
bm = bmesh.new()

# Create top & bottom offset vertex rings for i in [0..NU-1]
# Note: at i = NU (u = 2*pi), v maps to -v AND +nrm maps to -nrm! So top[NU, j] connects seamlessly to bot[0, NV-1-j]!
top_grid = []
bot_grid = []
for i in range(NU):
    u = 2.0 * math.pi * i / NU
    row_t = []
    row_b = []
    for v in vs_vals:
        P, N = mobius_pt_nrm(u, float(v))
        row_t.append(bm.verts.new(rot_world(P + N * HALF_THICK)))
        row_b.append(bm.verts.new(rot_world(P - N * HALF_THICK)))
    top_grid.append(row_t)
    bot_grid.append(row_b)

for i in range(NU):
    i2 = i + 1
    for j in range(NV - 1):
        if i2 < NU:
            bm.faces.new((top_grid[i][j], top_grid[i2][j], top_grid[i2][j + 1], top_grid[i][j + 1]))
            bm.faces.new((bot_grid[i][j + 1], bot_grid[i2][j + 1], bot_grid[i2][j], bot_grid[i][j]))
        else:
            # Half-twist seam closure: top[NU-1, j] -> bot[0, NV-1-j]!
            bm.faces.new((top_grid[i][j], bot_grid[0][NV - 1 - j], bot_grid[0][NV - 2 - j], top_grid[i][j + 1]))
            bm.faces.new((bot_grid[i][j + 1], top_grid[0][NV - 2 - j], top_grid[0][NV - 1 - j], bot_grid[i][j]))
    # Side bevel walls connecting top & bottom at edges j=0 and j=NV-1
    if i2 < NU:
        bm.faces.new((top_grid[i][0], bot_grid[i][0], bot_grid[i2][0], top_grid[i2][0]))
        bm.faces.new((top_grid[i][-1], top_grid[i2][-1], bot_grid[i2][-1], bot_grid[i][-1]))
    else:
        bm.faces.new((top_grid[i][0], bot_grid[i][0], top_grid[0][-1], bot_grid[0][-1]))
        bm.faces.new((top_grid[i][-1], bot_grid[0][0], top_grid[0][0], bot_grid[i][-1]))

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_mob = bpy.data.meshes.new("MobiusStripMesh")
bm.to_mesh(mesh_mob)
bm.free()
for p in mesh_mob.polygons:
    p.use_smooth = True
ob_mob = bpy.data.objects.new("MobiusStrip", mesh_mob)
sc.collection.objects.link(ob_mob)
ob_mob.data.materials.append(m_strip)
ob_mob.parent = root_empty

# 2. Single Continuous Brushed-Gold Boundary Edge Rail (proves visually it has ONLY ONE continuous edge!)
curve_d = bpy.data.curves.new("MobiusGoldEdge", "CURVE")
curve_d.dimensions = "3D"
curve_d.bevel_depth = 0.044
curve_d.bevel_resolution = 8
spl = curve_d.splines.new("POLY")
N_EDGE = 240
spl.points.add(N_EDGE - 1)
spl.use_cyclic_u = True
for k in range(N_EDGE):
    u = 4.0 * math.pi * k / N_EDGE
    P, _ = mobius_pt_nrm(u, HALF_W)
    pt = rot_world(P)
    spl.points[k].co = (pt[0], pt[1], pt[2], 1.0)
ob_edge = bpy.data.objects.new("MobiusGoldEdge", curve_d)
sc.collection.objects.link(ob_edge)
ob_edge.data.materials.append(m_gold)
ob_edge.parent = root_empty

# 3. 24 Glowing Crystal Chime Studs along the centerline (12 on "outer", 12 on "inner"!)
gate_bsdfs = []
for k in range(N_GATES):
    mg = bpy.data.materials.new(f"Gate_{k}")
    mg.use_nodes = True
    bgk = mg.node_tree.nodes["Principled BSDF"]
    col = (0.35, 0.88, 1.00, 1.0) if k < 12 else (1.00, 0.78, 0.34, 1.0)
    bgk.inputs["Base Color"].default_value = col
    bgk.inputs["Emission Color"].default_value = col
    bgk.inputs["Emission Strength"].default_value = 0.4
    gate_bsdfs.append(bgk)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.042, location=tuple(gate_pos[k]))
    og = bpy.context.active_object; bpy.ops.object.shade_smooth(); og.data.materials.append(mg)
    og.parent = root_empty

# 4. Static Delicate Brushed-Gold Observatory Halo Frame behind sculpture!
bpy.ops.mesh.primitive_torus_add(major_radius=2.16, minor_radius=0.022, major_segments=120, minor_segments=16, location=(0, 0.45, 0))
ob_halo = bpy.context.active_object; ob_halo.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_halo.data.materials.append(m_gold)

# 5. 12 Luminous Jewel Marbles (Hero Liquid-Gold + 11 Glowing Iridescent Beads!)
ball_obs = []
for b in range(N_BALLS):
    mb = bpy.data.materials.new(f"Ball_{b}")
    mb.use_nodes = True
    bb = mb.node_tree.nodes["Principled BSDF"]
    rgb = ball_rgb[b]
    bb.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bb.inputs["Metallic"].default_value = 0.35 if b == 0 else 0.15
    bb.inputs["Roughness"].default_value = 0.06
    bb.inputs["Coat Weight"].default_value = 1.0
    bb.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bb.inputs["Emission Strength"].default_value = 5.4 if b == 0 else (3.8 - 0.18 * b)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36 if b == 0 else 24, ring_count=20 if b == 0 else 14,
                                         radius=float(ball_rad[b]), location=tuple(ball_pos[0, b]))
    ob = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob.data.materials.append(mb)
    ball_obs.append(ob)

# Luxury museum 3-point lighting (sculpts brushed gold edge rail & translucent sapphire twist!)
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.2, -5.2, 3.6), (0, 0, 0), 260, 3.4, (1.00, 0.90, 0.72)),
    ("FillCool", (-3.6, -4.6, 2.2), (0, 0, 0), 185, 4.0, (0.76, 0.90, 1.00)),
    ("BackRim",  ( 0.0,  4.8, 2.6), (0, 0, 0), 210, 4.2, (0.94, 0.88, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    root_empty.rotation_euler = (0.0, 0.0, float(strip_rot_z[f]))
    for b in range(N_BALLS):
        ball_obs[b].location = tuple(ball_pos[f, b])
    for k in range(N_GATES):
        gate_bsdfs[k].inputs["Emission Strength"].default_value = 0.35 + 5.8 * float(gate_glow[f, k])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
