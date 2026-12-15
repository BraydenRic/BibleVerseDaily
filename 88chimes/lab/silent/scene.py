"""Blender 4.5 Cycles OptiX scene for silent/ — Floating Golden Christmas Crystal Lanterns & Star of Bethlehem!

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
lan_pos = d["lan_pos"]
lan_glow = d["lan_glow"]
snow_pos = d["snow_pos"]
snow_rad = d["snow_rad"]
TOTAL = len(orb)
N_LAN = lan_pos.shape[1]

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
sc.cycles.transmission_bounces = 5
sc.cycles.transparent_max_bounces = 5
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

# Deep Silent-Night midnight indigo sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.008, 0.024, 1.0)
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

# Dreamy portrait sky framing — 6 floating crystal lanterns & Bethlehem Star cleanly below top HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.20, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.62)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 4.8), 200.0, 3.2, (1.00, 0.90, 0.74)),
    ("RimL", (-4.8, 2.5, 3.8), 160.0, 3.0, (0.45, 0.78, 1.00)),
    ("RimR", (4.8,  2.5, 3.2), 150.0, 2.8, (1.00, 0.76, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("LanternGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Radiant 8-Pointed Golden Star of Bethlehem hovering serenely upper-left of the constellation!
star_root = bpy.data.objects.new("BethlehemStar", None)
sc.collection.objects.link(star_root)
star_root.location = (-0.78, 0.85, 0.96)
m_star = bpy.data.materials.new("StarGold")
m_star.use_nodes = True
b_star = m_star.node_tree.nodes["Principled BSDF"]
b_star.inputs["Base Color"].default_value = (1.00, 0.90, 0.56, 1.0)
b_star.inputs["Emission Color"].default_value = (1.00, 0.86, 0.42, 1.0)
b_star.inputs["Emission Strength"].default_value = 4.2

for k, (ang, r_len, r_rad) in enumerate([
    (0.0, 0.56, 0.055), (math.pi / 2.0, 0.42, 0.048), (math.pi, 0.68, 0.055), (3 * math.pi / 2.0, 0.42, 0.048),
    (math.pi / 4.0, 0.28, 0.036), (3 * math.pi / 4.0, 0.28, 0.036), (5 * math.pi / 4.0, 0.28, 0.036), (7 * math.pi / 4.0, 0.28, 0.036),
]):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r_rad, radius2=0.0, depth=r_len, location=(0.5 * r_len * math.sin(ang), 0.0, 0.5 * r_len * math.cos(ang)))
    ray = bpy.context.active_object
    ray.rotation_euler = (0.0, ang, 0.0)
    ray.data.materials.append(m_star)
    ray.parent = star_root

# 6 Floating Faceted Crystal Candlelight Lanterns (hexagonal glowing warm-amber & winter-ice crystal lanterns with gold caps!)
LAN_COLS = [
    (1.00, 0.64, 0.22),  # E5: warm beeswax amber
    (1.00, 0.78, 0.30),  # G5: golden candle
    (0.98, 0.86, 0.52),  # A5: champagne starlight
    (0.58, 0.88, 1.00),  # B5: frost glacier crystal
    (0.76, 0.92, 1.00),  # C6: winter diamond ice
    (1.00, 0.82, 0.36),  # D6: royal star gold!
]

lan_roots = []
lan_bsdfs = []
for i in range(N_LAN):
    root = bpy.data.objects.new(f"Lantern_{i}", None)
    sc.collection.objects.link(root)

    # Faceted hexagonal crystal lantern glass body (pure bmesh!)
    bm = bmesh.new()
    h_body = 0.44
    r_mid, r_end = 0.175, 0.125
    b_ring = [bm.verts.new((r_end * math.cos(k * math.pi / 3), r_end * math.sin(k * math.pi / 3), -h_body * 0.5)) for k in range(6)]
    m_ring = [bm.verts.new((r_mid * math.cos(k * math.pi / 3), r_mid * math.sin(k * math.pi / 3), 0.0)) for k in range(6)]
    t_ring = [bm.verts.new((r_end * math.cos(k * math.pi / 3), r_end * math.sin(k * math.pi / 3), +h_body * 0.5)) for k in range(6)]
    bm.faces.new(b_ring[::-1]); bm.faces.new(t_ring)
    for k in range(6):
        k2 = (k + 1) % 6
        bm.faces.new((b_ring[k], b_ring[k2], m_ring[k2], m_ring[k]))
        bm.faces.new((m_ring[k], m_ring[k2], t_ring[k2], t_ring[k]))
    me = bpy.data.meshes.new(f"LanBody_{i}"); bm.to_mesh(me); bm.free()
    body = bpy.data.objects.new(f"LanBody_{i}", me); sc.collection.objects.link(body)
    col = LAN_COLS[i]
    m = bpy.data.materials.new(f"LanMat_{i}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.14
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Transmission Weight"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.45
    body.data.materials.append(m)
    body.parent = root

    # Brushed-gold lantern crown cap, bottom finial & fine hanging golden thread!
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.145, radius2=0.03, depth=0.12, location=(0, 0, h_body * 0.5 + 0.06))
    cap_t = bpy.context.active_object; cap_t.data.materials.append(m_gold); cap_t.parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.135, radius2=0.0, depth=0.14, location=(0, 0, -h_body * 0.5 - 0.07))
    cap_b = bpy.context.active_object; cap_b.rotation_euler = (math.pi, 0, 0); cap_b.data.materials.append(m_gold); cap_b.parent = root
    # Delicate golden thread capped neatly at Z = 1.62 chandelier bar (ZERO overlap with HUD text!)
    z_bar = 1.62
    z_cap = float(lan_pos[0, i, 2]) + h_body * 0.5 + 0.11
    w_len = max(0.25, z_bar - z_cap)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.008, depth=w_len, location=(0, 0, h_body * 0.5 + 0.11 + 0.5 * w_len))
    wire = bpy.context.active_object; wire.data.materials.append(m_gold); wire.parent = root

    lan_roots.append(root)
    lan_bsdfs.append(b)

# Graceful brushed-gold chandelier crossbar at Z = 1.62 cleanly below HUD text!
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.022, depth=3.55, location=(0.0, 0.0, 1.62))
cbar = bpy.context.active_object; cbar.rotation_euler = (0.0, math.pi / 2.0, 0.0); bpy.ops.object.shade_smooth(); cbar.data.materials.append(m_gold)
for sx in (-1.78, 1.78):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=10, radius=0.048, location=(sx, 0.0, 1.62))
    fin = bpy.context.active_object; bpy.ops.object.shade_smooth(); fin.data.materials.append(m_gold)

# Starlight Lullaby Comet Orb + Silky Ribbon Trail + Drifting Snowfall GN Clouds!
m_orb = bpy.data.materials.new("LullabyOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.92, 0.62, 1.0)
bo.inputs["Roughness"].default_value = 0.04
bo.inputs["Coat Weight"].default_value = 1.0
bo.inputs["Emission Color"].default_value = (1.00, 0.88, 0.48, 1.0)
bo.inputs["Emission Strength"].default_value = 4.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.115, location=(0, 0, 0))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=1.0, location=(0, 0, 0))
proto = bpy.context.active_object; bpy.ops.object.shade_smooth(); sc.collection.objects.unlink(proto)


def make_cloud(name, n_pts, col, emit_s):
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0.0, 0.0, 0.0)] * n_pts, [], [])
    me.attributes.new("rad", "FLOAT", "POINT")
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    nt = bpy.data.node_groups.new(f"NT_{name}", "GeometryNodeTree")
    mod.node_group = nt
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
    noi = nt.nodes.new("GeometryNodeObjectInfo"); noi.inputs["Object"].default_value = proto
    nra = nt.nodes.new("GeometryNodeInputNamedAttribute"); nra.data_type = "FLOAT"; nra.inputs["Name"].default_value = "rad"
    niop = nt.nodes.new("GeometryNodeInstanceOnPoints")
    nsm = nt.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m
    nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
    nt.links.new(nm2p.outputs["Points"], niop.inputs["Points"])
    nt.links.new(noi.outputs["Geometry"], niop.inputs["Instance"])
    nt.links.new(nra.outputs["Attribute"], niop.inputs["Scale"])
    nt.links.new(niop.outputs["Instances"], nsm.inputs["Geometry"])
    nt.links.new(nsm.outputs["Geometry"], no.inputs[0])
    return me


N_TR = 44
me_tr = make_cloud("StarTrail", N_TR, (1.00, 0.86, 0.44), 3.0)
me_snow = make_cloud("WinterSnow", snow_pos.shape[1], (0.85, 0.94, 1.00), 3.2)


def sample_cyc(arr, f_fl):
    f0 = int(math.floor(f_fl)) % TOTAL
    f1 = (f0 + 1) % TOTAL
    a = f_fl - math.floor(f_fl)
    return (1.0 - a) * arr[f0] + a * arr[f1]


for f in frame_list:
    u_loop = f / TOTAL
    ob_orb.location = tuple(orb[f])
    # Gentle Bethlehem Star shimmer breath
    b_star.inputs["Emission Strength"].default_value = 3.6 + 1.4 * math.sin(2.0 * math.pi * 2.0 * u_loop)

    for i in range(N_LAN):
        g = float(lan_glow[f, i])
        lan_roots[i].location = tuple(float(v) for v in lan_pos[f, i])
        lan_roots[i].rotation_euler = (0.0, 0.0, u_loop * (math.pi / 3.0) * (1 if i % 2 == 0 else -1))  # 6-fold hex symmetry!
        lan_bsdfs[i].inputs["Emission Strength"].default_value = 0.42 + 3.40 * g

    tr_pts = np.zeros((N_TR, 3), dtype=np.float32)
    tr_rads = np.zeros(N_TR, dtype=np.float32)
    for k in range(N_TR):
        tr_pts[k] = sample_cyc(orb, f - (k + 1) * 0.36)
        tr_rads[k] = 0.092 * ((1.0 - k / N_TR) ** 1.45)
    me_tr.vertices.foreach_set("co", tr_pts.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_rads)
    me_tr.update()

    me_snow.vertices.foreach_set("co", snow_pos[f].astype(np.float32).ravel())
    me_snow.attributes["rad"].data.foreach_set("value", snow_rad[f].astype(np.float32))
    me_snow.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
