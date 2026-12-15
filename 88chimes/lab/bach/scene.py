"""Blender 4.5 Cycles OptiX scene for bach/ — Suspended Emerald-Gold Baroque Crystal Marimba Wave!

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
bar_xyz = d["bar_xyz"]
bar_len = d["bar_len"]
bar_glow = d["bar_glow"]
bar_dip = d["bar_dip"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(orb)
N_BARS = len(bar_xyz)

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

# Deep baroque forest-emerald midnight world + studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.005, 0.015, 0.014, 1.0)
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

# Luxurious elevated gallery framing showing all 8 crystal wave bars + mirror reflections below!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.45, 3.85)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 1.25)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -4.8, 5.5), 220.0, 3.0, (1.00, 0.94, 0.82)),
    ("RimL", (-5.0, 2.5, 4.2), 165.0, 3.0, (0.35, 0.96, 0.78)),
    ("RimR", (4.8,  2.8, 3.8), 150.0, 2.8, (1.00, 0.78, 0.38)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = (name == "Key")

# Sleek finite beveled mirror-emerald obsidian deck directly beneath the baroque marimba (ZERO horizon gray band!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.52))
floor = bpy.context.active_object
floor.scale = (4.80, 2.80, 0.14)
bpy.ops.object.transform_apply(scale=True)
bevf = floor.modifiers.new("Bevel", "BEVEL"); bevf.width = 0.025; bevf.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
mf = bpy.data.materials.new("EmeraldObsidian")
mf.use_nodes = True
bf = mf.node_tree.nodes["Principled BSDF"]
bf.inputs["Base Color"].default_value = (0.002, 0.007, 0.007, 1.0)
bf.inputs["Metallic"].default_value = 0.12
bf.inputs["Roughness"].default_value = 0.22
bf.inputs["Coat Weight"].default_value = 0.16
bf.inputs["Specular IOR Level"].default_value = 0.12
floor.data.materials.append(mf)

# Antique Champagne-Gold frame material
m_gold = bpy.data.materials.new("BaroqueGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.78, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

# Two graceful curved brushed-gold resonator support rails underneath the 8 crystal bars!
for y_off in (-0.32, +0.32):
    cd = bpy.data.curves.new(f"Rail_{y_off}", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.028
    cd.bevel_resolution = 8
    sp = cd.splines.new("POLY")
    sp.points.add(N_BARS - 1)
    for i in range(N_BARS):
        sp.points[i].co = (float(bar_xyz[i, 0]), float(bar_xyz[i, 1]) + y_off, float(bar_xyz[i, 2]) - 0.14, 1.0)
    ro = bpy.data.objects.new(f"Rail_{y_off}", cd)
    sc.collection.objects.link(ro)
    ro.data.materials.append(m_gold)

# 8 Beveled Emerald -> Jade -> Champagne-Gold Crystal Resonator Bars + vertical golden resonator tubes!
BAR_PALETTE = [
    (0.06, 0.62, 0.54),  # G3: deep baroque emerald
    (0.08, 0.74, 0.58),  # D4: rich jade
    (0.14, 0.84, 0.62),  # E4: luminous malachite
    (0.28, 0.88, 0.60),  # F#4: mint crystal
    (0.56, 0.86, 0.42),  # G4: peridot gold
    (0.84, 0.80, 0.32),  # A4: warm amber-gold
    (0.98, 0.76, 0.26),  # B4: royal gold
    (1.00, 0.88, 0.48),  # C5: radiant champagne diamond
]

bar_objs = []
bar_bsdfs = []
for i in range(N_BARS):
    bx, by, bz = float(bar_xyz[i, 0]), float(bar_xyz[i, 1]), float(bar_xyz[i, 2])
    blen = float(bar_len[i])
    col = BAR_PALETTE[i]

    # Golden acoustic resonator pipe hanging below each bar
    pipe_h = 0.36 + 0.55 * (1.0 - i / (N_BARS - 1))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.055, depth=pipe_h, location=(bx, by, bz - 0.18 - pipe_h * 0.5))
    pipe = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    pipe.data.materials.append(m_gold)

    # Beveled crystal marimba key bar built cleanly via pure bmesh (100% deterministic!)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.31, blen, 0.095), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.014, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"BarMesh_{i}")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"BarObj_{i}", me)
    sc.collection.objects.link(ob)
    ob.location = (bx, by, bz)
    m = bpy.data.materials.new(f"BarMat_{i}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.22
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Transmission Weight"].default_value = 0.10
    b.inputs["IOR"].default_value = 1.52
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.03
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.45
    ob.data.materials.append(m)
    bar_objs.append(ob)
    bar_bsdfs.append(b)

# Flowing Molten-Gold Cello-Bow Pearl Orb!
m_orb = bpy.data.materials.new("BowOrb")
m_orb.use_nodes = True
b_orb = m_orb.node_tree.nodes["Principled BSDF"]
b_orb.inputs["Base Color"].default_value = (1.00, 0.86, 0.42, 1.0)
b_orb.inputs["Metallic"].default_value = 0.30
b_orb.inputs["Roughness"].default_value = 0.04
b_orb.inputs["Coat Weight"].default_value = 1.0
b_orb.inputs["Emission Color"].default_value = (1.00, 0.82, 0.34, 1.0)
b_orb.inputs["Emission Strength"].default_value = 3.6
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.138, location=(0, 0, 1))
ob_orb = bpy.context.active_object
bpy.ops.object.shade_smooth()
ob_orb.data.materials.append(m_orb)

# Silky Golden Ribbon Trail + Emerald-Gold Sparkles via GN!
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0))
proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
sc.collection.objects.unlink(proto)


def make_cloud(name, n_pts, col, emit_s):
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = 0.05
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


N_TR = 80
me_tr = make_cloud("BowTrail", N_TR, (1.00, 0.80, 0.32), 2.8)
me_sp = make_cloud("BarSparks", sp_pos.shape[1], (0.55, 1.00, 0.82), 4.6)


def sample_cyc(arr, f_fl):
    f0 = int(math.floor(f_fl)) % TOTAL
    f1 = (f0 + 1) % TOTAL
    a = f_fl - math.floor(f_fl)
    return (1.0 - a) * arr[f0] + a * arr[f1]


for f in frame_list:
    ob_orb.location = tuple(orb[f])
    for i in range(N_BARS):
        g = float(bar_glow[f, i])
        dp = float(bar_dip[f, i])
        bar_objs[i].location = (float(bar_xyz[i, 0]), float(bar_xyz[i, 1]), float(bar_xyz[i, 2]) + dp)
        bar_bsdfs[i].inputs["Emission Strength"].default_value = 0.45 + 3.00 * g

    tr_pts = np.zeros((N_TR, 3), dtype=np.float32)
    tr_rads = np.zeros(N_TR, dtype=np.float32)
    for k in range(N_TR):
        tr_pts[k] = sample_cyc(orb, f - (k + 1) * 0.20)
        tr_rads[k] = 0.112 * ((1.0 - k / N_TR) ** 1.45)
    me_tr.vertices.foreach_set("co", tr_pts.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_rads)
    me_tr.update()

    me_sp.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_sp.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_sp.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
