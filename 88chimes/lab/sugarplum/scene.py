"""Blender 4.5 Cycles OptiX scene for sugarplum/ — Winter Fabergé Snow-Crystal Celesta Carousel!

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
orb1 = d["orb1"]
orb2 = d["orb2"]
orb2_scale = d["orb2_scale"]
chime_xy = d["chime_xy"]
chime_h = d["chime_h"]
chime_angles = d["chime_angles"]
chime_glow = d["chime_glow"]
chime_vib = d["chime_vib"]
bass_xy = d["bass_xy"]
bass_glow = d["bass_glow"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
sp_hue = d["sp_hue"]

TOTAL = len(orb1)
if "-" in frames_arg:
    a, b = map(int, frames_arg.split("-"))
    frame_list = list(range(a, b + 1))
else:
    frame_list = [int(x) for x in frames_arg.split(",")]

# Clean scene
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

# Deep midnight winter world + studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.008, 0.015, 0.036, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.55
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Camera — luxurious 36° jewel-box angle, framed cleanly below top header
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 46.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam_obj)
cam_obj.location = (0.0, -7.15, 5.05)
direction = Vector((0.0, 0.0, 0.42)) - cam_obj.location
cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_obj

# Three-point studio lighting (only Key visible_glossy to keep obsidian floor spotless!)
for name, loc, energy, size, col in [
    ("Key",  (3.6, -4.0, 5.8), 210.0, 2.8, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, 2.5, 4.2), 185.0, 3.0, (0.52, 0.84, 1.00)),
    ("RimR", (4.5,  3.2, 3.6), 140.0, 2.8, (0.85, 0.68, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = (name == "Key")


def make_mat_gold(name="AntiqueGold", col=(0.95, 0.78, 0.42), rough=0.17):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = rough
    return m


def make_mat_crystal(name, base_col, emit_col, ior=1.54):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Transmission Weight"].default_value = 0.72
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.35
    return m, bsdf


def make_mat_orb(name, base_col, emit_col, emit_s=3.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_s
    return m, bsdf


# Dark frosted midnight-sapphire mirror floor (huge so zero horizon cut behind header!)
bpy.ops.mesh.primitive_plane_add(size=140.0, location=(0.0, 0.0, -0.58))
floor = bpy.context.active_object
mf = bpy.data.materials.new("WinterObsidian")
mf.use_nodes = True
bf = mf.node_tree.nodes["Principled BSDF"]
bf.inputs["Base Color"].default_value = (0.006, 0.010, 0.022, 1.0)
bf.inputs["Metallic"].default_value = 0.20
bf.inputs["Roughness"].default_value = 0.16
bf.inputs["Coat Weight"].default_value = 0.65
bf.inputs["Coat Roughness"].default_value = 0.08
floor.data.materials.append(mf)

mat_gold = make_mat_gold("ChampagneGold", (0.96, 0.80, 0.46), 0.16)
mat_gold_dark = make_mat_gold("WarmBronze", (0.72, 0.56, 0.30), 0.24)

# Luxury Carousel Base Pedestal: double beveled antique-gold rings + 6-point snowflake filigree spokes
for rad, minor, zpos, mat in [
    (1.76, 0.045, -0.34, mat_gold),
    (1.58, 0.024, -0.30, mat_gold_dark),
    (0.76, 0.032, -0.26, mat_gold),
    (0.32, 0.022, -0.22, mat_gold),
]:
    bpy.ops.mesh.primitive_torus_add(
        major_radius=rad, minor_radius=minor, major_segments=96, minor_segments=24,
        location=(0.0, 0.0, zpos)
    )
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)

# Rotating 6-fold Snowflake Filigree Halo (rotates exact pi/3 = 60 deg over full loop -> 0.0000 seam!)
halo_parent = bpy.data.objects.new("SnowflakeHalo", None)
sc.collection.objects.link(halo_parent)
for k in range(6):
    ang = k * math.pi / 3.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.016, depth=1.68, location=(0, 0, 0))
    spoke = bpy.context.active_object
    spoke.rotation_euler = (math.pi / 2.0, 0.0, ang + math.pi / 2.0)
    spoke.location = (0.88 * math.cos(ang), 0.88 * math.sin(ang), -0.31)
    spoke.data.materials.append(mat_gold_dark)
    spoke.parent = halo_parent
    # Tiny diamond star finial at outer rim of each snowflake arm
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.068, location=(1.94 * math.cos(ang), 1.94 * math.sin(ang), -0.30))
    fin = bpy.context.active_object
    fin.scale = (1.0, 1.0, 1.45)
    fin.data.materials.append(mat_gold)
    fin.parent = halo_parent

# Central Levitating Faceted Winter Diamond Star Core (rotates exact 60 deg over loop!)
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.34, radius2=0.0, depth=0.62, location=(0, 0, 0.34))
c_top = bpy.context.active_object
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.34, radius2=0.0, depth=0.46, location=(0, 0, -0.20))
c_bot = bpy.context.active_object
c_bot.rotation_euler = (math.pi, 0.0, 0.0)
mat_core, bsdf_core = make_mat_crystal("CoreDiamond", (0.72, 0.90, 1.00), (0.48, 0.82, 1.00))
core_parent = bpy.data.objects.new("CoreParent", None)
sc.collection.objects.link(core_parent)
for ob in (c_top, c_bot):
    ob.data.materials.append(mat_core)
    ob.parent = core_parent

# 8 Faceted Hexagonal Crystal Icicle Chimes (Outer Crown)
# Winter palette: frosty sapphire -> ice cyan -> diamond periwinkle -> lavender crystal
CHIME_COLS = [
    ((0.55, 0.78, 1.00), (0.35, 0.74, 1.00)),
    ((0.62, 0.86, 1.00), (0.42, 0.86, 1.00)),
    ((0.74, 0.82, 1.00), (0.62, 0.76, 1.00)),
    ((0.82, 0.76, 1.00), (0.78, 0.62, 1.00)),
    ((0.92, 0.78, 1.00), (0.94, 0.62, 1.00)),
    ((0.68, 0.92, 1.00), (0.45, 0.95, 1.00)),
    ((0.98, 0.88, 0.74), (1.00, 0.80, 0.45)),
    ((0.80, 0.96, 1.00), (0.62, 0.98, 1.00)),
]

chime_objs = []
chime_bsdfs = []
for i in range(len(chime_xy)):
    x, y = float(chime_xy[i, 0]), float(chime_xy[i, 1])
    h = float(chime_h[i])
    # Gold socket cup at base of each crystal
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.145, depth=0.14, location=(x, y, -0.26))
    cup = bpy.context.active_object
    cup.data.materials.append(mat_gold)

    # Faceted hexagonal crystal spire with pointed diamond tip (built cleanly with bmesh!)
    bm = bmesh.new()
    r_bot, r_mid = 0.112, 0.125
    h_shaft = h * 0.76
    bot_v = [bm.verts.new((r_bot * math.cos(k * math.pi / 3), r_bot * math.sin(k * math.pi / 3), 0.0)) for k in range(6)]
    mid_v = [bm.verts.new((r_mid * math.cos(k * math.pi / 3), r_mid * math.sin(k * math.pi / 3), h_shaft)) for k in range(6)]
    tip_v = bm.verts.new((0.0, 0.0, h))
    bm.faces.new(bot_v[::-1])
    for k in range(6):
        k2 = (k + 1) % 6
        bm.faces.new((bot_v[k], bot_v[k2], mid_v[k2], mid_v[k]))
        bm.faces.new((mid_v[k], mid_v[k2], tip_v))
    me = bpy.data.meshes.new(f"Crystal_{i}")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"Crystal_{i}", me)
    sc.collection.objects.link(ob)
    ob.location = (x, y, -0.22)
    m, b = make_mat_crystal(f"MatCrystal_{i}", CHIME_COLS[i][0], CHIME_COLS[i][1])
    ob.data.materials.append(m)
    chime_objs.append(ob)
    chime_bsdfs.append(b)

# 4 Inner Champagne-Gold Bass Pillars
bass_objs = []
bass_bsdfs = []
for j in range(len(bass_xy)):
    x, y = float(bass_xy[j, 0]), float(bass_xy[j, 1])
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.078, depth=0.50, location=(x, y, 0.02))
    ob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    m, b = make_mat_crystal(f"MatBass_{j}", (1.00, 0.86, 0.56), (1.00, 0.78, 0.34), ior=1.48)
    b.inputs["Metallic"].default_value = 0.55
    b.inputs["Transmission Weight"].default_value = 0.25
    b.inputs["Roughness"].default_value = 0.12
    ob.data.materials.append(m)
    bass_objs.append(ob)
    bass_bsdfs.append(b)

# Striker Orb 1 (Warm Champagne-Gold Starlight) & Orb 2 (Frost-Cyan Harmony Twin)
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.138, location=(0, 0, 1))
ob_orb1 = bpy.context.active_object
bpy.ops.object.shade_smooth()
m_o1, b_o1 = make_mat_orb("OrbGold", (1.00, 0.88, 0.52), (1.00, 0.80, 0.36), 3.4)
ob_orb1.data.materials.append(m_o1)

bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.118, location=(0, 0, 1))
ob_orb2 = bpy.context.active_object
bpy.ops.object.shade_smooth()
m_o2, b_o2 = make_mat_orb("OrbFrost", (0.55, 0.92, 1.00), (0.36, 0.88, 1.00), 3.8)
ob_orb2.data.materials.append(m_o2)

# Ribbon Trails (28 tapered spheres behind Orb 1 & 20 behind Orb 2 — smooth silky comet arc!)
N_TR1, N_TR2 = 30, 22
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0))
tr_proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
sc.collection.objects.unlink(tr_proto)


def make_gn_cloud(name, n_pts, mat):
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
    n_in = nt.nodes.new("NodeGroupInput")
    n_out = nt.nodes.new("NodeGroupOutput")
    n_m2p = nt.nodes.new("GeometryNodeMeshToPoints")
    n_oi = nt.nodes.new("GeometryNodeObjectInfo")
    n_oi.inputs["Object"].default_value = tr_proto
    n_attr = nt.nodes.new("GeometryNodeInputNamedAttribute")
    n_attr.data_type = "FLOAT"
    n_attr.inputs["Name"].default_value = "rad"
    n_iop = nt.nodes.new("GeometryNodeInstanceOnPoints")
    n_sm = nt.nodes.new("GeometryNodeSetMaterial")
    n_sm.inputs["Material"].default_value = mat
    nt.links.new(n_in.outputs[0], n_m2p.inputs["Mesh"])
    nt.links.new(n_m2p.outputs["Points"], n_iop.inputs["Points"])
    nt.links.new(n_oi.outputs["Geometry"], n_iop.inputs["Instance"])
    nt.links.new(n_attr.outputs["Attribute"], n_iop.inputs["Scale"])
    nt.links.new(n_iop.outputs["Instances"], n_sm.inputs["Geometry"])
    nt.links.new(n_sm.outputs["Geometry"], n_out.inputs[0])
    return ob, me


m_tr1, _ = make_mat_orb("TrailGold", (1.00, 0.85, 0.45), (1.00, 0.76, 0.30), 2.8)
m_tr2, _ = make_mat_orb("TrailFrost", (0.50, 0.90, 1.00), (0.35, 0.86, 1.00), 3.0)
m_sp_ice, _ = make_mat_orb("SparkIce", (0.76, 0.96, 1.00), (0.62, 0.95, 1.00), 4.8)
m_sp_gold, _ = make_mat_orb("SparkGold", (1.00, 0.90, 0.56), (1.00, 0.82, 0.38), 4.8)

_, me_tr1 = make_gn_cloud("Trail1", N_TR1, m_tr1)
_, me_tr2 = make_gn_cloud("Trail2", N_TR2, m_tr2)
ice_mask = sp_hue > 0.3
gold_mask = ~ice_mask
_, me_sp_ice = make_gn_cloud("SparksIce", int(ice_mask.sum()), m_sp_ice)
_, me_sp_gold = make_gn_cloud("SparksGold", int(gold_mask.sum()), m_sp_gold)


def update_cloud(me, pts, rads):
    me.vertices.foreach_set("co", pts.astype(np.float32).ravel())
    me.attributes["rad"].data.foreach_set("value", rads.astype(np.float32))
    me.update()


# Precompute interpolated sub-frame trail lookup (cyclic!)
def sample_orb_cyclic(arr, f_float):
    f0 = int(math.floor(f_float)) % TOTAL
    f1 = (f0 + 1) % TOTAL
    a = f_float - math.floor(f_float)
    return (1.0 - a) * arr[f0] + a * arr[f1]


for f in frame_list:
    u_loop = f / TOTAL
    # 6-fold rotational symmetry -> exact 60 deg over full loop -> 0.0000 seam!
    halo_parent.rotation_euler = (0.0, 0.0, u_loop * (math.pi / 3.0))
    core_parent.rotation_euler = (0.0, 0.0, -u_loop * (math.pi / 3.0))
    core_parent.location = (0.0, 0.0, 0.06 * math.sin(2.0 * math.pi * 2.0 * u_loop))

    # Pass 2 bloom intensity (smooth rise at t=6.4s, smooth fade back right before 12.8s -> 0.0000 seam)
    t = f / 60.0
    p2_bloom = float(orb2_scale[f])
    bsdf_core.inputs["Emission Strength"].default_value = 0.45 + 1.45 * p2_bloom + 0.55 * float(np.max(chime_glow[f]))

    # Update Orbs
    ob_orb1.location = tuple(orb1[f])
    s2 = float(orb2_scale[f])
    ob_orb2.location = tuple(orb2[f])
    ob_orb2.scale = (max(s2, 0.0001),) * 3

    # Update Chime glows & recoil vibration
    for i in range(len(chime_objs)):
        g = float(chime_glow[f, i])
        v = float(chime_vib[f, i])
        ang = float(chime_angles[i])
        chime_bsdfs[i].inputs["Emission Strength"].default_value = 0.22 + 3.45 * g
        # Subtle outward chime tilt ring & vertical shimmer
        chime_objs[i].rotation_euler = (-0.055 * v * math.sin(ang), 0.055 * v * math.cos(ang), 0.0)
        chime_objs[i].scale = (1.0 + 0.05 * g, 1.0 + 0.05 * g, 1.0 + 0.04 * g)

    # Update Bass pillars
    for j in range(len(bass_objs)):
        bg = float(bass_glow[f, j])
        bass_bsdfs[j].inputs["Emission Strength"].default_value = 0.16 + 2.40 * bg
        bass_objs[j].scale = (1.0 + 0.06 * bg, 1.0 + 0.06 * bg, 1.0 + 0.08 * bg)

    # Update silky comet trails (0.55 frame step back)
    tr1_pts = np.zeros((N_TR1, 3), dtype=np.float32)
    tr1_rad = np.zeros(N_TR1, dtype=np.float32)
    for k in range(N_TR1):
        tr1_pts[k] = sample_orb_cyclic(orb1, f - (k + 1) * 0.48)
        tr1_rad[k] = 0.112 * ((1.0 - k / N_TR1) ** 1.45)
    update_cloud(me_tr1, tr1_pts, tr1_rad)

    tr2_pts = np.zeros((N_TR2, 3), dtype=np.float32)
    tr2_rad = np.zeros(N_TR2, dtype=np.float32)
    for k in range(N_TR2):
        f_back = f - (k + 1) * 0.48
        tr2_pts[k] = sample_orb_cyclic(orb2, f_back)
        s_back = float(orb2_scale[int(math.floor(f_back)) % TOTAL])
        tr2_rad[k] = 0.095 * ((1.0 - k / N_TR2) ** 1.45) * s_back
    update_cloud(me_tr2, tr2_pts, tr2_rad)

    # Update diamond snow-sparkles
    update_cloud(me_sp_ice, sp_pos[f, ice_mask], sp_rad[f, ice_mask])
    update_cloud(me_sp_gold, sp_pos[f, gold_mask], sp_rad[f, gold_mask])

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
