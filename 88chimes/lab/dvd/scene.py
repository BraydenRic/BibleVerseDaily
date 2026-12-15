"""Blender 4.5 Cycles OptiX scene for dvd/ — Luxury 3D Jewel Billiard Corner-Hit Showcase!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import colorsys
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
pos = d["pos"]
color_idx = d["color_idx"]
corner_flash = d["corner_flash"]
wall_hit_side = d["wall_hit_side"]
HALF_W = float(d["half_w"])
HALF_H = float(d["half_h"])
R_ORB = float(d["r_orb"])
conf_pos = d["conf_pos"]
conf_rad = d["conf_rad"]
conf_hue = d["conf_hue"]
TOTAL = len(pos)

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
sc.view_settings.exposure = 0.08

# Deep obsidian velvet world + HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.006, 0.008, 0.015, 1.0)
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

# Clean hero framing — entire brushed-gold museum rectangle sits comfortably below top HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.15, 0.62)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.52)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 4.5), 220.0, 3.0, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, -2.0, 2.0), 160.0, 3.0, (0.52, 0.86, 1.00)),
    ("RimR", (4.8, -2.0, -2.5), 160.0, 2.8, (1.00, 0.62, 0.86)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Subtle recessed dark satin-obsidian interior stage plate inside the frame
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.16, 0.0))
plate = bpy.context.active_object
plate.scale = (HALF_W * 2.0 + 0.08, 0.10, HALF_H * 2.0 + 0.08)
mp = bpy.data.materials.new("StagePlate")
mp.use_nodes = True
bp = mp.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.011, 0.013, 0.022, 1.0)
bp.inputs["Metallic"].default_value = 0.20
bp.inputs["Roughness"].default_value = 0.28
plate.data.materials.append(mp)

# 4 Independently Glowing Brushed-Gold Museum Frame Rails (L=0, R=1, B=2, T=3) + 4 Corner Jewel Targets!
wall_bsdfs = []
rail_specs = [
    ("RailL", (-HALF_W - 0.035, 0.0, 0.0), (0.070, 0.18, HALF_H * 2.0 + 0.14)),
    ("RailR", (+HALF_W + 0.035, 0.0, 0.0), (0.070, 0.18, HALF_H * 2.0 + 0.14)),
    ("RailB", (0.0, 0.0, -HALF_H - 0.035), (HALF_W * 2.0 + 0.14, 0.18, 0.070)),
    ("RailT", (0.0, 0.0, +HALF_H + 0.035), (HALF_W * 2.0 + 0.14, 0.18, 0.070)),
]
for name, loc, scl in rail_specs:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.active_object
    ob.scale = scl
    bpy.ops.object.transform_apply(scale=True)
    bev = ob.modifiers.new("Bevel", "BEVEL"); bev.width = 0.014; bev.segments = 2
    bpy.ops.object.modifier_apply(modifier="Bevel")
    m = bpy.data.materials.new(f"Mat_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
    b.inputs["Metallic"].default_value = 0.96
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["Emission Color"].default_value = (1.00, 0.84, 0.36, 1.0)
    b.inputs["Emission Strength"].default_value = 0.08
    ob.data.materials.append(m)
    wall_bsdfs.append(b)

# 4 Corner Target Sockets (glowing subtle gold notches so every viewer's eyes lock onto the 4 corners!)
corner_bsdfs = []
for sx in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.078, location=(sx * (HALF_W + 0.035), -0.05, sz * (HALF_H + 0.035)))
        ob = bpy.context.active_object
        m = bpy.data.materials.new(f"Corner_{int(sx)}_{int(sz)}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (1.00, 0.84, 0.38, 1.0)
        b.inputs["Metallic"].default_value = 0.88
        b.inputs["Roughness"].default_value = 0.10
        b.inputs["Emission Color"].default_value = (1.00, 0.84, 0.34, 1.0)
        b.inputs["Emission Strength"].default_value = 0.65
        ob.data.materials.append(m)
        corner_bsdfs.append((sx > 0 and sz > 0, b))

# Iconic Vivid DVD Jewel Palette (shifts rich saturated gemstone color on EVERY bounce!)
JEWEL_COLS = [
    (0.08, 0.86, 1.00),   # electric cyan
    (1.00, 0.18, 0.54),   # ruby magenta
    (1.00, 0.74, 0.12),   # molten gold
    (0.14, 0.94, 0.62),   # emerald mint
    (0.58, 0.24, 1.00),   # royal amethyst
    (1.00, 0.42, 0.14),   # vivid tangerine
    (0.22, 0.56, 1.00),   # cobalt sapphire
]

# Hero Faceted Jewel Diamond Orb!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=R_ORB, location=(0, 0, 0))
orb_ob = bpy.context.active_object
m_orb = bpy.data.materials.new("HeroJewel")
m_orb.use_nodes = True
b_orb = m_orb.node_tree.nodes["Principled BSDF"]
b_orb.inputs["Metallic"].default_value = 0.22
b_orb.inputs["Roughness"].default_value = 0.05
b_orb.inputs["Coat Weight"].default_value = 1.0
b_orb.inputs["Coat Roughness"].default_value = 0.02
orb_ob.data.materials.append(m_orb)

# Silky Neon Comet Trail + 320 Rainbow Prism Confetti GN Clouds
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0))
proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
sc.collection.objects.unlink(proto)

N_TR = 34
m_tr = bpy.data.materials.new("TrailMat")
m_tr.use_nodes = True
b_tr = m_tr.node_tree.nodes["Principled BSDF"]
b_tr.inputs["Roughness"].default_value = 0.06
b_tr.inputs["Coat Weight"].default_value = 1.0

tr_me = bpy.data.meshes.new("TrailCloud")
tr_me.from_pydata([(0.0, 0.0, 0.0)] * N_TR, [], [])
tr_me.attributes.new("rad", "FLOAT", "POINT")
tr_ob = bpy.data.objects.new("TrailCloud", tr_me)
sc.collection.objects.link(tr_ob)
tm = tr_ob.modifiers.new("GN", "NODES")
tnt = bpy.data.node_groups.new("TrailGN", "GeometryNodeTree")
tm.node_group = tnt
tnt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
tnt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ti, to = tnt.nodes.new("NodeGroupInput"), tnt.nodes.new("NodeGroupOutput")
toi = tnt.nodes.new("GeometryNodeObjectInfo"); toi.inputs["Object"].default_value = proto
tra = tnt.nodes.new("GeometryNodeInputNamedAttribute"); tra.data_type = "FLOAT"; tra.inputs["Name"].default_value = "rad"
tiop = tnt.nodes.new("GeometryNodeInstanceOnPoints")
tsm = tnt.nodes.new("GeometryNodeSetMaterial"); tsm.inputs["Material"].default_value = m_tr
tnt.links.new(ti.outputs[0], tiop.inputs["Points"])
tnt.links.new(toi.outputs["Geometry"], tiop.inputs["Instance"])
tnt.links.new(tra.outputs["Attribute"], tiop.inputs["Scale"])
tnt.links.new(tiop.outputs["Instances"], tsm.inputs["Geometry"])
tnt.links.new(tsm.outputs["Geometry"], to.inputs[0])

# Confetti GN cloud with per-particle rainbow color
c_mat = bpy.data.materials.new("ConfMat")
c_mat.use_nodes = True
cn, cl = c_mat.node_tree.nodes, c_mat.node_tree.links
cbs = cn["Principled BSDF"]
cbs.inputs["Roughness"].default_value = 0.06
cbs.inputs["Coat Weight"].default_value = 1.0
cbs.inputs["Emission Strength"].default_value = 3.2
c_ca = cn.new("ShaderNodeAttribute"); c_ca.attribute_type = "INSTANCER"; c_ca.attribute_name = "ccol"
cl.new(c_ca.outputs["Color"], cbs.inputs["Base Color"])
cl.new(c_ca.outputs["Color"], cbs.inputs["Emission Color"])

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, 0))
conf_proto = bpy.context.active_object
conf_proto.data.materials.append(c_mat)
sc.collection.objects.unlink(conf_proto)

conf_me = bpy.data.meshes.new("ConfCloud")
conf_ob = bpy.data.objects.new("ConfCloud", conf_me)
sc.collection.objects.link(conf_ob)
cm = conf_ob.modifiers.new("GN", "NODES")
cnt = bpy.data.node_groups.new("ConfGN", "GeometryNodeTree")
cm.node_group = cnt
cnt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
cnt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ci, co = cnt.nodes.new("NodeGroupInput"), cnt.nodes.new("NodeGroupOutput")
coi = cnt.nodes.new("GeometryNodeObjectInfo"); coi.inputs["Object"].default_value = conf_proto
cra = cnt.nodes.new("GeometryNodeInputNamedAttribute"); cra.data_type = "FLOAT"; cra.inputs["Name"].default_value = "crad"
ciop = cnt.nodes.new("GeometryNodeInstanceOnPoints")
cnt.links.new(ci.outputs[0], ciop.inputs["Points"])
cnt.links.new(coi.outputs["Geometry"], ciop.inputs["Instance"])
cnt.links.new(cra.outputs["Attribute"], ciop.inputs["Scale"])
cnt.links.new(ciop.outputs["Instances"], co.inputs[0])

conf_rgba = np.ones((len(conf_hue), 4), dtype=np.float32)
for k, h in enumerate(conf_hue):
    conf_rgba[k, :3] = colorsys.hsv_to_rgb(float(h), 0.85, 1.0)


def sample_cyc(arr, f_fl):
    f0 = int(math.floor(f_fl)) % TOTAL
    f1 = (f0 + 1) % TOTAL
    a = f_fl - math.floor(f_fl)
    return (1.0 - a) * arr[f0] + a * arr[f1]


for f in frame_list:
    orb_ob.location = tuple(pos[f])
    orb_ob.rotation_euler = (f * 0.045, f * 0.062, f * 0.032)
    cf = float(corner_flash[f])
    col = (1.00, 0.82, 0.22) if cf > 0.05 else JEWEL_COLS[int(color_idx[f]) % len(JEWEL_COLS)]

    b_orb.inputs["Base Color"].default_value = (*col, 1.0)
    b_orb.inputs["Emission Color"].default_value = (*col, 1.0)
    b_orb.inputs["Emission Strength"].default_value = 2.0 + 2.8 * cf
    b_tr.inputs["Base Color"].default_value = (*col, 1.0)
    b_tr.inputs["Emission Color"].default_value = (*col, 1.0)
    b_tr.inputs["Emission Strength"].default_value = 1.6 + 1.8 * cf

    for w_i in range(4):
        fl = float(wall_hit_side[f, w_i])
        wall_bsdfs[w_i].inputs["Emission Strength"].default_value = 0.08 + 3.2 * fl
    for is_tr, cb in corner_bsdfs:
        cb.inputs["Emission Strength"].default_value = 0.65 + (6.5 * cf if is_tr else 1.5 * cf)

    tr_pts = np.zeros((N_TR, 3), dtype=np.float32)
    tr_rads = np.zeros(N_TR, dtype=np.float32)
    for k in range(N_TR):
        tr_pts[k] = sample_cyc(pos, f - (k + 1) * 0.35)
        tr_rads[k] = R_ORB * 0.72 * ((1.0 - k / N_TR) ** 1.5)
    tr_me.vertices.foreach_set("co", tr_pts.ravel())
    tr_me.attributes["rad"].data.foreach_set("value", tr_rads)
    tr_me.update()

    conf_me.clear_geometry()
    conf_me.from_pydata(conf_pos[f].tolist(), [], [])
    conf_me.attributes.new("crad", "FLOAT", "POINT").data.foreach_set("value", conf_rad[f].astype(np.float32))
    conf_me.attributes.new("ccol", "FLOAT_COLOR", "POINT").data.foreach_set("color", conf_rgba.ravel())
    conf_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
