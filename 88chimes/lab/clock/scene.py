"""Blender 4.5 Cycles OptiX scene for clock/ — Luxury 3D Swiss Golden Skeleton Watch Tourbillon!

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
hour_ang = d["hour_ang"]
min_ang = d["min_ang"]
sec_ang = d["sec_ang"]
mid_flash = d["mid_flash"]
marker_glow = d["marker_glow"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(hour_ang)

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

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.005, 0.007, 0.015, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.62
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Luxury horology macro framing — entire 2.1-radius brushed-gold skeleton dial framed below top HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.55, 0.78)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.62)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 4.8), 230.0, 3.0, (1.00, 0.94, 0.84)),
    ("RimL", (-4.8, -2.2, 2.2), 165.0, 3.0, (0.50, 0.86, 1.00)),
    ("RimR", (4.8, -2.2, -2.5), 160.0, 2.8, (1.00, 0.74, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False


def make_mat(name, col, metal=0.96, rough=0.16, emit_col=None, emit_s=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 0.85
    if emit_col is not None:
        b.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        b.inputs["Emission Strength"].default_value = emit_s
    return m, b


m_gold, b_gold = make_mat("SwissGold", (0.96, 0.79, 0.38), 0.96, 0.15, (1.00, 0.82, 0.32), 0.08)
m_bronze, _ = make_mat("TourbillonBronze", (0.68, 0.50, 0.24), 0.94, 0.22)
m_dial, _ = make_mat("MidnightDial", (0.010, 0.013, 0.024), 0.24, 0.26)

# Deep midnight dial backing plate & double stepped Swiss watch case bezel!
bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.04, depth=0.16, location=(0.0, 0.24, 0.0))
dial = bpy.context.active_object; dial.rotation_euler = (math.pi / 2.0, 0, 0); bpy.ops.object.shade_smooth()
dial.data.materials.append(m_dial)

for r_maj, r_min, y_pos in [(2.05, 0.072, 0.02), (1.88, 0.020, 0.04), (1.12, 0.014, 0.12)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min, major_segments=120, minor_segments=24, location=(0, y_pos, 0))
    ob = bpy.context.active_object; ob.rotation_euler = (math.pi / 2.0, 0, 0); bpy.ops.object.shade_smooth()
    ob.data.materials.append(m_gold)

# 60 Fine Brushed-Gold Minute Ticks + 12 Glowing Faceted Diamond Hour Jewels!
for k in range(60):
    if k % 5 == 0:
        continue
    ang = k * (2.0 * math.pi / 60.0)
    r_tk = 1.78
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.014, 0.020, 0.085), verts=bm.verts)
    me = bpy.data.meshes.new(f"Tick_{k}")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"Tick_{k}", me); sc.collection.objects.link(ob)
    ob.location = (r_tk * math.sin(ang), 0.06, r_tk * math.cos(ang))
    ob.rotation_euler = (0.0, ang, 0.0)
    ob.data.materials.append(m_gold)

marker_bsdfs = []
for h in range(12):
    ang = h * (2.0 * math.pi / 12.0)
    r_m = 1.72
    is_12 = (h == 0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.095 if is_12 else 0.056, 0.045, 0.24 if is_12 else 0.16), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"HourMark_{h}")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"HourMark_{h}", me); sc.collection.objects.link(ob)
    ob.location = (r_m * math.sin(ang), 0.04, r_m * math.cos(ang))
    ob.rotation_euler = (0.0, ang, 0.0)
    col = (1.00, 0.84, 0.28) if is_12 else (0.72, 0.90, 1.00)
    m, b = make_mat(f"M_Mark_{h}", col, 0.30, 0.06, col, 0.55 if is_12 else 0.28)
    ob.data.materials.append(m)
    marker_bsdfs.append(b)


# 3 Exposed Interlocking Brushed-Gold Skeleton Gears inside the dial!
def build_gear(name, r_outer, n_teeth, loc, mat):
    parent = bpy.data.objects.new(name, None)
    sc.collection.objects.link(parent)
    parent.location = loc
    bpy.ops.mesh.primitive_torus_add(major_radius=r_outer * 0.84, minor_radius=0.032, major_segments=64, minor_segments=12, location=(0, 0, 0))
    rim = bpy.context.active_object; rim.rotation_euler = (math.pi / 2.0, 0, 0); rim.data.materials.append(mat); rim.parent = parent
    bpy.ops.mesh.primitive_torus_add(major_radius=r_outer * 0.28, minor_radius=0.025, major_segments=32, minor_segments=10, location=(0, 0, 0))
    hub = bpy.context.active_object; hub.rotation_euler = (math.pi / 2.0, 0, 0); hub.data.materials.append(mat); hub.parent = parent
    for s in range(5):
        a = s * (2.0 * math.pi / 5.0)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.024, 0.028, r_outer * 0.62), verts=bm.verts)
        me = bpy.data.meshes.new(f"{name}_sp{s}"); bm.to_mesh(me); bm.free()
        sp = bpy.data.objects.new(f"{name}_sp{s}", me); sc.collection.objects.link(sp)
        sp.location = (0.55 * r_outer * math.sin(a), 0.0, 0.55 * r_outer * math.cos(a))
        sp.rotation_euler = (0.0, a, 0.0); sp.data.materials.append(mat); sp.parent = parent
    for t in range(n_teeth):
        a = t * (2.0 * math.pi / n_teeth)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.042, 0.034, 0.088), verts=bm.verts)
        me = bpy.data.meshes.new(f"{name}_t{t}"); bm.to_mesh(me); bm.free()
        th = bpy.data.objects.new(f"{name}_t{t}", me); sc.collection.objects.link(th)
        th.location = (r_outer * 0.94 * math.sin(a), 0.0, r_outer * 0.94 * math.cos(a))
        th.rotation_euler = (0.0, a, 0.0); th.data.materials.append(mat); th.parent = parent
    return parent


gear_main = build_gear("GearMain", 0.78, 24, (0.0, 0.14, 0.0), m_bronze)
gear_sub1 = build_gear("GearSub1", 0.48, 16, (-0.72, 0.16, -0.58), m_gold)
gear_sub2 = build_gear("GearSub2", 0.42, 14, (+0.74, 0.16, -0.52), m_bronze)


# 3 Luminous Luxury Watch Hands (pivoting cleanly around (0, y, 0) in XZ plane!):
def make_hand(name, length, width, y_pos, col, emit_s):
    piv = bpy.data.objects.new(f"Piv_{name}", None)
    sc.collection.objects.link(piv)
    piv.location = (0.0, y_pos, 0.0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width, 0.030, length), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, length * 0.44), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(width * 0.32, 0.010), segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"M_{name}"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    m, b = make_mat(f"Mat_{name}", col, 0.35, 0.05, col, emit_s)
    ob.data.materials.append(m)
    ob.parent = piv
    return piv, b


piv_hour, b_hour = make_hand("HourHand", 1.12, 0.072, -0.02, (1.00, 0.80, 0.24), 2.4)
piv_min,  b_min  = make_hand("MinHand",  1.52, 0.048, -0.06, (0.12, 0.88, 1.00), 2.6)
piv_sec,  b_sec  = make_hand("SecHand",  1.64, 0.024, -0.10, (1.00, 0.22, 0.52), 3.0)

# Center Jewel Pinion Cap
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.105, location=(0.0, -0.11, 0.0))
cap = bpy.context.active_object; bpy.ops.object.shade_smooth(); cap.data.materials.append(m_gold)

# Midnight Stardust Burst GN Cloud!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, 0))
sp_proto = bpy.context.active_object; sc.collection.objects.unlink(sp_proto)
m_sp, _ = make_mat("MidSparks", (1.00, 0.88, 0.44), 0.2, 0.05, (1.00, 0.84, 0.36), 4.8)
sp_proto.data.materials.append(m_sp)

sp_me = bpy.data.meshes.new("SparkCloud")
sp_me.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
sp_me.attributes.new("rad", "FLOAT", "POINT")
sp_ob = bpy.data.objects.new("SparkCloud", sp_me)
sc.collection.objects.link(sp_ob)
sm = sp_ob.modifiers.new("GN", "NODES")
snt = bpy.data.node_groups.new("SparkGN", "GeometryNodeTree")
sm.node_group = snt
snt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
snt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
si, so = snt.nodes.new("NodeGroupInput"), snt.nodes.new("NodeGroupOutput")
sm2p = snt.nodes.new("GeometryNodeMeshToPoints")
soi = snt.nodes.new("GeometryNodeObjectInfo"); soi.inputs["Object"].default_value = sp_proto
sra = snt.nodes.new("GeometryNodeInputNamedAttribute"); sra.data_type = "FLOAT"; sra.inputs["Name"].default_value = "rad"
siop = snt.nodes.new("GeometryNodeInstanceOnPoints")
snt.links.new(si.outputs[0], sm2p.inputs["Mesh"])
snt.links.new(sm2p.outputs["Points"], siop.inputs["Points"])
snt.links.new(soi.outputs["Geometry"], siop.inputs["Instance"])
snt.links.new(sra.outputs["Attribute"], siop.inputs["Scale"])
snt.links.new(siop.outputs["Instances"], so.inputs[0])


for f in frame_list:
    ha = float(hour_ang[f])
    ma = float(min_ang[f])
    sa = float(sec_ang[f])
    mf = float(mid_flash[f])

    # Rotate hands clockwise around Y axis (looking from -Y toward +Y -> +rot_y rotates +Z toward +X = CLOCKWISE!)
    piv_hour.rotation_euler = (0.0, ha, 0.0)
    piv_min.rotation_euler  = (0.0, ma, 0.0)
    piv_sec.rotation_euler  = (0.0, sa, 0.0)

    # Interlocking mechanical skeleton gears spin smoothly in exact meshed ratios (returning exact 0 mod 2pi/teeth!)
    gear_main.rotation_euler = (0.0, ha * 2.0, 0.0)
    gear_sub1.rotation_euler = (0.0, -ha * 3.0, 0.0)
    gear_sub2.rotation_euler = (0.0, -ha * 4.0, 0.0)

    b_gold.inputs["Emission Strength"].default_value = 0.08 + 1.35 * mf
    b_hour.inputs["Emission Strength"].default_value = 2.2 + 3.0 * mf
    b_min.inputs["Emission Strength"].default_value  = 2.4 + 3.0 * mf
    b_sec.inputs["Emission Strength"].default_value  = 2.8 + 3.2 * mf

    for h in range(12):
        g = float(marker_glow[f, h])
        marker_bsdfs[h].inputs["Emission Strength"].default_value = (0.55 if h == 0 else 0.24) + 3.4 * g

    sp_me.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    sp_me.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    sp_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
