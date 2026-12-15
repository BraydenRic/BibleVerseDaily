"""Blender 4.5 Cycles OptiX scene for zen/ — Luxury Brushed-Gold & Champagne-Sand 3D Zen Garden!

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
R_TRAY = float(d["r_tray"])
R_ORB = float(d["r_orb"])
X_grid = d["x_grid"]      # (56, 96)
Y_grid = d["y_grid"]      # (56, 96)
Z_target = d["z_target"]  # (56, 96)
U_vert = d["u_vertex"]    # (56, 96)
STONES = d["stones"]      # (3, 5)
orb_pos = d["orb_pos"]    # (F, 3)
u_prog = d["u_prog"]      # (F,)
fade_env = d["fade_env"]  # (F,)
sp_u = d["sp_u"]          # (480,)
sp_xy = d["sp_xy"]        # (480, 2)
NR, NT = X_grid.shape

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

# Deep tranquil obsidian-midnight Kyoto garden void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.008, 1.0)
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

# Elevated 62° overhead showcase — grazing side light reveals EVERY 3D sculpted Zen sand ridge!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -4.9, 9.6)
cam_ob.rotation_euler = (Vector((0.0, 0.35, 0.0)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Kyoto Gold Rim, Silky Shimmering Obsidian-Champagne Zen Sand, Glossy River Stones!
m_gold = bpy.data.materials.new("ZenGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_sand = bpy.data.materials.new("SilkZenSand")
m_sand.use_nodes = True
sn, sl = m_sand.node_tree.nodes, m_sand.node_tree.links
bs = sn["Principled BSDF"]
# Warm satin champagne-obsidian silk sand with fine granular quartz sparkle!
bs.inputs["Base Color"].default_value = (0.14, 0.12, 0.10, 1.0)
bs.inputs["Metallic"].default_value = 0.24
bs.inputs["Roughness"].default_value = 0.42
bs.inputs["Specular IOR Level"].default_value = 0.35
tc = sn.new("ShaderNodeTexCoord")
ns = sn.new("ShaderNodeTexNoise")
ns.inputs["Scale"].default_value = 180.0
ns.inputs["Detail"].default_value = 6.0
bp = sn.new("ShaderNodeBump")
bp.inputs["Strength"].default_value = 0.18
bp.inputs["Distance"].default_value = 0.008
sl.new(tc.outputs["Object"], ns.inputs["Vector"])
sl.new(ns.outputs["Fac"], bp.inputs["Height"])
sl.new(bp.outputs["Normal"], bs.inputs["Normal"])

m_stone = bpy.data.materials.new("ObsidianRiverStone")
m_stone.use_nodes = True
bst = m_stone.node_tree.nodes["Principled BSDF"]
bst.inputs["Base Color"].default_value = (0.014, 0.018, 0.026, 1.0)
bst.inputs["Metallic"].default_value = 0.10
bst.inputs["Roughness"].default_value = 0.12
bst.inputs["Coat Weight"].default_value = 0.85
bst.inputs["Coat Roughness"].default_value = 0.05

# Brushed-gold circular Zen garden basin rim + dark plinth beneath
bpy.ops.mesh.primitive_torus_add(major_radius=R_TRAY, minor_radius=0.065, major_segments=128, minor_segments=22, location=(0, 0, 0.02))
ob_rim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_rim.data.materials.append(m_gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=R_TRAY + 0.02, depth=0.14, location=(0, 0, -0.10))
ob_base = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_base.data.materials.append(m_stone)

# Build Polar 56x96 High-Res Sculptable Sand Bed Mesh with bmesh (5,376 verts + center cap!)
bm = bmesh.new()
v_center = bm.verts.new((0.0, 0.0, 0.0))
v_grid = []
for ir in range(NR):
    row = []
    for it in range(NT):
        row.append(bm.verts.new((float(X_grid[ir, it]), float(Y_grid[ir, it]), 0.0)))
    v_grid.append(row)
# Center fan triangles
for it in range(NT):
    it2 = (it + 1) % NT
    bm.faces.new((v_center, v_grid[0][it], v_grid[0][it2]))
# Radial quad rings
for ir in range(NR - 1):
    for it in range(NT):
        it2 = (it + 1) % NT
        bm.faces.new((v_grid[ir][it], v_grid[ir + 1][it], v_grid[ir + 1][it2], v_grid[ir][it2]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_sand = bpy.data.meshes.new("ZenSandMesh")
bm.to_mesh(mesh_sand)
bm.free()
for p in mesh_sand.polygons:
    p.use_smooth = True
ob_sand = bpy.data.objects.new("ZenSand", mesh_sand)
sc.collection.objects.link(ob_sand)
ob_sand.data.materials.append(m_sand)

# 3 Glossy Smooth Sculpted Obsidian Zen River Stones + subtle gold base accent rings!
for k, (sx, sy, srx, sry, srz) in enumerate(STONES):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(float(sx), float(sy), 0.04))
    st = bpy.context.active_object
    st.scale = (float(srx), float(sry), float(srz))
    st.rotation_euler = (0.0, 0.0, 0.65 * k)
    bpy.ops.object.shade_smooth()
    st.data.materials.append(m_stone)

# 480 Sparkling Gold Dust Grains illuminating the carved Zen spiral ridges as the sphere passes!
m_dust = bpy.data.materials.new("ZenGoldDust")
m_dust.use_nodes = True
bd = m_dust.node_tree.nodes["Principled BSDF"]
bd.inputs["Base Color"].default_value = (1.00, 0.84, 0.36, 1.0)
bd.inputs["Emission Color"].default_value = (1.00, 0.80, 0.30, 1.0)
bd.inputs["Emission Strength"].default_value = 3.8
N_SP = len(sp_u)
dust_co = np.zeros((N_SP, 3), dtype=np.float32)
dust_co[:, 0] = sp_xy[:, 0]
dust_co[:, 1] = sp_xy[:, 1]
dust_co[:, 2] = 0.072
mesh_dust = bpy.data.meshes.new("ZenDustMesh")
mesh_dust.from_pydata(dust_co.tolist(), [], [])
mesh_dust.attributes.new("rad", "FLOAT", "POINT")
ob_dust = bpy.data.objects.new("ZenDust", mesh_dust)
sc.collection.objects.link(ob_dust)
gnd = ob_dust.modifiers.new("DustPts", "NODES")
ngd = bpy.data.node_groups.new("DustPtsGN", "GeometryNodeTree")
gnd.node_group = ngd
ngd.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ngd.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nid = ngd.nodes.new("NodeGroupInput"); nod = ngd.nodes.new("NodeGroupOutput")
m2pd = ngd.nodes.new("GeometryNodeMeshToPoints")
rind = ngd.nodes.new("GeometryNodeInputNamedAttribute"); rind.data_type = "FLOAT"; rind.inputs["Name"].default_value = "rad"
smd = ngd.nodes.new("GeometryNodeSetMaterial"); smd.inputs["Material"].default_value = m_dust
ngd.links.new(nid.outputs["Geometry"], m2pd.inputs["Mesh"])
ngd.links.new(rind.outputs["Attribute"], m2pd.inputs["Radius"])
ngd.links.new(m2pd.outputs["Points"], smd.inputs["Geometry"])
ngd.links.new(smd.outputs["Geometry"], nod.inputs["Geometry"])

# Hero Blazing Liquid-Gold Magnetic Zen Sphere!
m_orb = bpy.data.materials.new("ZenSphere")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.84, 0.36, 1.0)
bo.inputs["Metallic"].default_value = 0.96
bo.inputs["Roughness"].default_value = 0.06
bo.inputs["Emission Color"].default_value = (1.00, 0.82, 0.30, 1.0)
bo.inputs["Emission Strength"].default_value = 1.6
bpy.ops.mesh.primitive_uv_sphere_add(segments=42, ring_count=26, radius=R_ORB, location=tuple(orb_pos[0]))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Dramatic LOW-ANGLE raking golden sunlight (creates crisp dark shadows & bright gold highlights on EVERY sand ridge!)
for name, loc, tgt, energy, sz, col in [
    ("RakeKey",  ( 5.8, -1.8, 1.9), (0, 0, 0), 420, 1.8, (1.00, 0.88, 0.64)),
    ("CoolFill", (-4.8,  2.6, 3.6), (0, 0, 0), 110, 4.5, (0.68, 0.84, 1.00)),
    ("RimGold",  ( 0.0,  5.2, 2.2), (0, 0, 0), 190, 3.2, (1.00, 0.82, 0.48)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

# Preallocate flat coordinate buffer (1 center + NR*NT grid verts)
verts_co = np.zeros((1 + NR * NT, 3), dtype=np.float32)
verts_co[1:, 0] = X_grid.ravel()
verts_co[1:, 1] = Y_grid.ravel()
U_flat = U_vert.ravel()
Z_flat = Z_target.ravel()

for f in frame_list:
    u_now = float(u_prog[f])
    fe = float(fade_env[f])
    # Smoothly carve sand grooves right behind the rolling sphere!
    reveal = np.clip((u_now - U_flat) / 0.032, 0.0, 1.0)
    z_now = Z_flat * reveal * fe
    verts_co[0, 2] = 0.0
    verts_co[1:, 2] = z_now
    mesh_sand.vertices.foreach_set("co", verts_co.ravel())
    mesh_sand.update()

    # Illuminate golden sand-crest sparkle grains behind orb!
    d_rev = np.clip((u_now - sp_u) / 0.03, 0.0, 1.0) * fe
    d_rad = np.where(d_rev > 0.05, 0.019 * d_rev, 0.0001).astype(np.float32)
    mesh_dust.attributes["rad"].data.foreach_set("value", d_rad)
    mesh_dust.update()

    ob_orb.location = tuple(orb_pos[f])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
