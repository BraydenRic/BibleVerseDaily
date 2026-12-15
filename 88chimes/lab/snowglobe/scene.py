"""Blender 4.5 Cycles OptiX scene for snowglobe/ — Luxury 3D Crystal Christmas Snowglobe & Singing Ornament Tree!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
orb = d["orb"]
bell_pos = d["bell_pos"]
bell_glow = d["bell_glow"]
star_flash = d["star_flash"]
snow_pos = d["snow_pos"]
snow_rad = d["snow_rad"]
TOTAL = len(orb)
N_BELLS = len(bell_pos)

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
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 5
sc.cycles.transmission_bounces = 6
sc.cycles.transparent_max_bounces = 6
sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = scale_pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.08

# Velvety winter midnight-evergreen sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.008, 0.018, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.56
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Luxury Tiffany Snowglobe Portrait Framing — entire crystal dome & golden pedestal cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.85, 0.65)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.35)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -5.0, 5.2), 230.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 2.5, 4.0), 170.0, 3.0, (0.45, 0.86, 1.00)),
    ("RimR", (5.0,  2.5, 3.6), 170.0, 2.8, (1.00, 0.72, 0.34)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("GlobeGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

m_base = bpy.data.materials.new("VelvetBase")
m_base.use_nodes = True
bb_m = m_base.node_tree.nodes["Principled BSDF"]
bb_m.inputs["Base Color"].default_value = (0.14, 0.02, 0.04, 1.0)  # Deep royal Christmas crimson velvet!
bb_m.inputs["Metallic"].default_value = 0.35
bb_m.inputs["Roughness"].default_value = 0.24
bb_m.inputs["Coat Weight"].default_value = 0.45

# Sculpted Luxury Snowglobe Pedestal (z in [-1.85, -1.02]) + White Crystal Snow Mound inside dome!
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=1.36, depth=0.62, location=(0, 0, -1.48))
ped = bpy.context.active_object; bpy.ops.object.shade_smooth(); ped.data.materials.append(m_base)
for rr, zp, mr in [(1.40, -1.78, 0.055), (1.36, -1.18, 0.045), (1.28, -1.04, 0.040)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=mr, major_segments=96, minor_segments=18, location=(0, 0, zp))
    tr = bpy.context.active_object; bpy.ops.object.shade_smooth(); tr.data.materials.append(m_gold)

# Soft glistening snow floor inside the bottom of the globe
m_snow_f = bpy.data.materials.new("SnowFloor")
m_snow_f.use_nodes = True
bsf = m_snow_f.node_tree.nodes["Principled BSDF"]
bsf.inputs["Base Color"].default_value = (0.86, 0.94, 1.00, 1.0)
bsf.inputs["Roughness"].default_value = 0.32
bsf.inputs["Emission Color"].default_value = (0.76, 0.90, 1.00, 1.0)
bsf.inputs["Emission Strength"].default_value = 0.18
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.22, depth=0.14, location=(0, 0, -1.02))
fl = bpy.context.active_object; bpy.ops.object.shade_smooth(); fl.data.materials.append(m_snow_f)

# Sculpted 5-Tier Faceted Emerald-Crystal Christmas Tree standing center stage inside the globe!
m_tree = bpy.data.materials.new("CrystalTree")
m_tree.use_nodes = True
bt = m_tree.node_tree.nodes["Principled BSDF"]
bt.inputs["Base Color"].default_value = (0.04, 0.56, 0.28, 1.0)
bt.inputs["Metallic"].default_value = 0.22
bt.inputs["Roughness"].default_value = 0.12
bt.inputs["Coat Weight"].default_value = 1.0
bt.inputs["Emission Color"].default_value = (0.05, 0.62, 0.32, 1.0)
bt.inputs["Emission Strength"].default_value = 0.22

for r1, h_t, z_t in [(0.74, 0.62, -0.68), (0.60, 0.56, -0.28), (0.46, 0.50, 0.08), (0.33, 0.44, 0.40), (0.20, 0.38, 0.68)]:
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r1, radius2=0.04, depth=h_t, location=(0, 0, z_t))
    tier = bpy.context.active_object; tier.data.materials.append(m_tree)

# Radiant 3D Golden Star Topper crowning the tree at Z = +0.96!
m_star = bpy.data.materials.new("TreeStar")
m_star.use_nodes = True
b_star = m_star.node_tree.nodes["Principled BSDF"]
b_star.inputs["Base Color"].default_value = (1.00, 0.88, 0.42, 1.0)
b_star.inputs["Emission Color"].default_value = (1.00, 0.86, 0.36, 1.0)
b_star.inputs["Emission Strength"].default_value = 2.8
star_root = bpy.data.objects.new("TreeStar", None); sc.collection.objects.link(star_root)
star_root.location = (0.0, 0.0, 0.98)
for k in range(5):
    ang = k * 2.0 * math.pi / 5.0
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.058, radius2=0.0, depth=0.26, location=(0.12 * math.sin(ang), 0.0, 0.12 * math.cos(ang)))
    ray = bpy.context.active_object; ray.rotation_euler = (0.0, ang, 0.0); ray.data.materials.append(m_star); ray.parent = star_root

# 7 Festive Jewel Ornament Crystal Bells encircling the Christmas tree (Ruby, Gold, Emerald, Cyan, Sapphire, Rose, Pearl!)
BELL_COLS = [
    (0.98, 0.14, 0.24),  # D5: Christmas Ruby
    (1.00, 0.72, 0.16),  # E5: Warm Gold
    (0.10, 0.92, 0.48),  # F#5: Holly Emerald
    (0.14, 0.84, 1.00),  # G5: Frost Cyan
    (0.98, 0.22, 0.46),  # A5: Berry Crimson
    (1.00, 0.82, 0.28),  # B5: Star Gold
    (0.76, 0.94, 1.00),  # C6: Snow Diamond!
]
bell_bsdfs = []
for i in range(N_BELLS):
    col = BELL_COLS[i]
    mb = bpy.data.materials.new(f"OrnMat_{i}")
    mb.use_nodes = True
    b = mb.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.22
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.45

    bx, by, bz = [float(c) for c in bell_pos[i]]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.125, location=(bx, by, bz))
    orn = bpy.context.active_object; bpy.ops.object.shade_smooth(); orn.data.materials.append(mb)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.042, depth=0.05, location=(bx, by, bz + 0.125))
    cap = bpy.context.active_object; cap.data.materials.append(m_gold)
    bell_bsdfs.append(b)

# Crystal-Clear Blown-Glass Snowglobe Dome (R = 1.62, Fresnel rim highlight without hiding tree/bells!)
m_glass = bpy.data.materials.new("GlobeGlass")
m_glass.use_nodes = True
gn, gl = m_glass.node_tree.nodes, m_glass.node_tree.links
gn.clear()
g_out = gn.new("ShaderNodeOutputMaterial")
g_tr = gn.new("ShaderNodeBsdfTransparent"); g_tr.inputs["Color"].default_value = (0.97, 0.99, 1.00, 1.0)
g_gl = gn.new("ShaderNodeBsdfGlossy"); g_gl.inputs["Color"].default_value = (0.86, 0.95, 1.00, 1.0); g_gl.inputs["Roughness"].default_value = 0.03
g_lw = gn.new("ShaderNodeLayerWeight"); g_lw.inputs["Blend"].default_value = 0.26
g_mix = gn.new("ShaderNodeMixShader")
gl.new(g_lw.outputs["Facing"], g_mix.inputs["Fac"])
gl.new(g_tr.outputs["BSDF"], g_mix.inputs[1])
gl.new(g_gl.outputs["BSDF"], g_mix.inputs[2])
gl.new(g_mix.outputs["Shader"], g_out.inputs["Surface"])

bpy.ops.mesh.primitive_uv_sphere_add(segments=72, ring_count=40, radius=1.62, location=(0.0, 0.0, 0.08))
dome = bpy.context.active_object; bpy.ops.object.shade_smooth(); dome.data.materials.append(m_glass)

# Golden Star-Comet Striker Orb + Silky Trail + Swirling Snowflakes Cloud!
m_orb = bpy.data.materials.new("CarolOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.68, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bo.inputs["Emission Strength"].default_value = 4.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.088, location=(0, 0, 0))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)


def make_pts(name, n_pts, col, emit_s):
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0.0, 0.0, -9.0)] * n_pts, [], [])
    me.attributes.new("rad", "FLOAT", "POINT")
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    nt = bpy.data.node_groups.new(f"NT_{name}", "GeometryNodeTree")
    mod.node_group = nt
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
    nrad = nt.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
    nsm = nt.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m
    nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
    nt.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
    nt.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
    nt.links.new(nsm.outputs["Geometry"], no.inputs[0])
    return me


TRAIL_N = 32
me_tr = make_pts("OrbTrail", TRAIL_N, (1.00, 0.88, 0.48), 3.2)
me_sn = make_pts("SnowCloud", snow_pos.shape[1], (0.94, 0.98, 1.00), 3.0)

for f in frame_list:
    sc.frame_set(f)
    ob_orb.location = tuple(float(v) for v in orb[f])

    tr_p = np.zeros((TRAIL_N, 3), dtype=np.float32)
    tr_r = np.zeros(TRAIL_N, dtype=np.float32)
    for k in range(TRAIL_N):
        fi = (f - k) % TOTAL
        tr_p[k] = orb[fi]
        u = 1.0 - k / TRAIL_N
        tr_r[k] = 0.072 * (u ** 1.55)
    me_tr.vertices.foreach_set("co", tr_p.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_r)
    me_tr.update()

    me_sn.vertices.foreach_set("co", snow_pos[f].astype(np.float32).ravel())
    me_sn.attributes["rad"].data.foreach_set("value", snow_rad[f].astype(np.float32))
    me_sn.update()

    for i in range(N_BELLS):
        bell_bsdfs[i].inputs["Emission Strength"].default_value = 0.45 + 3.6 * float(bell_glow[f, i])

    b_star.inputs["Emission Strength"].default_value = 1.6 + 2.2 * float(star_flash[f])
    star_root.rotation_euler = (0.0, 0.0, 2.0 * math.pi * (f / TOTAL))

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
