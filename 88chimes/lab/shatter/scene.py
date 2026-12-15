"""Blender 4.5 Cycles OptiX scene for shatter/ ("1 ball vs 240 crystal tiles").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

A brushed-gold rounded-square showcase frame housing 240 glossy beveled jewel-glass crystal
tiles (instanced via Geometry Nodes for blazing OptiX speed!), 1 -> 2 -> 4 -> 8 pearl-gold
glowing orbs with 4x sub-frame liquid-light trails, and crystal shard explosions!
"""
import math
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
BOX_W, BOX_H = float(d["box_w"]), float(d["box_h"])
TILE_HW, TILE_HH = float(d["tile_hw"]), float(d["tile_hh"])
BALL_R = float(d["ball_r"])
T_CLEAR = float(d["t_clear"])
RET_START = int(d["ret_start"])
T_CENTERS = d["t_centers"]     # (240, 2)
T_COLORS = d["t_colors"]       # (240, 3)
T_BREAK = d["t_break"]         # (240,)
POS = d["pos"]                 # (F, 8, 2)
ACTIVE = d["active"]           # (F, 8)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_RGB = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_rgb"]

# Radial wave order for smooth tile re-assembly during loop return
T_DIST = np.hypot(T_CENTERS[:, 0], T_CENTERS[:, 1] - 0.25)
T_DIST_NORM = T_DIST / max(1e-6, float(T_DIST.max()))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = SPP
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.025
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 4
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type != "CPU"

sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = SCALE
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.render.fps = FPS
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.12

# World HDRI
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.36
hdri_path = r"C:\Users\brays\AppData\Local\Temp\shatter\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.03, 0.04, 0.07, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Camera framed cleanly so entire brushed-gold rounded showcase frame fits with crisp margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.35, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep midnight-sapphire velvet backdrop
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.65, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.85
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.40, 0.40, 0.40)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.004, 0.008, 0.020, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.016, 0.032, 0.068, 1.0)
bl.new(tc.outputs["Object"], mp.inputs["Vector"])
bl.new(mp.outputs["Vector"], gm.inputs["Vector"])
bl.new(gm.outputs["Fac"], ramp.inputs["Fac"])
bl.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bg_obj.data.materials.append(bg_mat)


def add_area(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 430, 2.6, (1.0, 0.96, 0.90))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 280, 2.2, (0.72, 0.88, 1.0))
add_area("Top", (0.0, -2.4, 3.8), (math.radians(32), 0, 0), 220, 2.0, (1.0, 0.98, 0.94))

# Brushed-gold rounded-square arena frame tube!
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.96, 0.80, 0.40, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.19
gbs.inputs["Coat Weight"].default_value = 0.25


def make_rounded_frame(bw, bh, cr=0.14, tube_r=0.024):
    """Build a crisp closed brushed-gold rounded-rectangle tube around [-bw, bw] x [-bh, bh]."""
    pts2d = []
    corners = [
        (bw - cr, bh - cr, 0.0, math.pi * 0.5),
        (-bw + cr, bh - cr, math.pi * 0.5, math.pi),
        (-bw + cr, -bh + cr, math.pi, math.pi * 1.5),
        (bw - cr, -bh + cr, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cz, a0, a1 in corners:
        for a in np.linspace(a0, a1, 14, endpoint=False):
            pts2d.append((cx + cr * math.cos(a), cz + cr * math.sin(a)))
    pts2d = np.array(pts2d, np.float64)
    n_p = len(pts2d)
    segs_t = 18
    thetas = np.linspace(0.0, 2.0 * math.pi, segs_t, endpoint=False)
    verts, faces = [], []
    for i in range(n_p):
        p_prev = pts2d[(i - 1) % n_p]
        p_cur = pts2d[i]
        p_next = pts2d[(i + 1) % n_p]
        tang = p_next - p_prev
        tl = math.hypot(tang[0], tang[1])
        # Outward normal in XZ plane
        nx, nz = tang[1] / tl, -tang[0] / tl
        if nx * p_cur[0] + nz * p_cur[1] < 0:
            nx, nz = -nx, -nz
        for th in thetas:
            ct, st = math.cos(th), math.sin(th)
            verts.append((p_cur[0] + tube_r * ct * nx, tube_r * st, p_cur[1] + tube_r * ct * nz))
    for i in range(n_p):
        r0 = i * segs_t
        r1 = ((i + 1) % n_p) * segs_t
        for j in range(segs_t):
            jn = (j + 1) % segs_t
            faces.append((r0 + j, r0 + jn, r1 + jn, r1 + j))
    mesh = bpy.data.meshes.new("GoldFrame")
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    ob = bpy.data.objects.new("GoldFrame", mesh)
    sc.collection.objects.link(ob)
    ob.data.materials.append(gold_mat)
    return ob


make_rounded_frame(BOX_W + 0.025, BOX_H + 0.025)

# Single beveled jewel-crystal tile prototype at origin, unlinked from scene so only GN instances render!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
proto = bpy.context.active_object
proto.name = "TileProto"
proto.scale = (TILE_HW * 1.92, 0.058, TILE_HH * 1.90)
bpy.ops.object.transform_apply(scale=True)
bev = proto.modifiers.new("Bevel", "BEVEL")
bev.width = 0.008
bev.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
proto.data.polygons.foreach_set("use_smooth", [True] * len(proto.data.polygons))
sc.collection.objects.unlink(proto)

tile_mat = bpy.data.materials.new("CrystalTile")
tile_mat.use_nodes = True
tn, tl = tile_mat.node_tree.nodes, tile_mat.node_tree.links
tbs = tn["Principled BSDF"]
tbs.inputs["Metallic"].default_value = 0.14
tbs.inputs["Roughness"].default_value = 0.09
tbs.inputs["Coat Weight"].default_value = 1.0
tbs.inputs["Coat Roughness"].default_value = 0.03
tbs.inputs["Emission Strength"].default_value = 0.48
t_attr = tn.new("ShaderNodeAttribute")
t_attr.attribute_type = "INSTANCER"
t_attr.attribute_name = "pcol"
tl.new(t_attr.outputs["Color"], tbs.inputs["Base Color"])
tl.new(t_attr.outputs["Color"], tbs.inputs["Emission Color"])
proto.data.materials.append(tile_mat)

# Geometry Nodes tile cloud: instances beveled crystal tile at each alive tile center with per-instance color & scale!
tile_mesh = bpy.data.meshes.new("TilesCloud_M")
tile_ob = bpy.data.objects.new("TilesCloud", tile_mesh)
sc.collection.objects.link(tile_ob)
t_mod = tile_ob.modifiers.new("InstTiles", "NODES")
t_ng = bpy.data.node_groups.new("Tiles_GN", "GeometryNodeTree")
t_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
t_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = t_ng.nodes, t_ng.links
gi = gn.new("NodeGroupInput")
go = gn.new("NodeGroupOutput")
oi = gn.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = proto
sc_attr = gn.new("GeometryNodeInputNamedAttribute"); sc_attr.data_type = "FLOAT"; sc_attr.inputs["Name"].default_value = "pscale"
comb = gn.new("ShaderNodeCombineXYZ")
iop = gn.new("GeometryNodeInstanceOnPoints")
gl.new(gi.outputs["Geometry"], iop.inputs["Points"])
gl.new(oi.outputs["Geometry"], iop.inputs["Instance"])
gl.new(sc_attr.outputs["Attribute"], comb.inputs["X"])
gl.new(sc_attr.outputs["Attribute"], comb.inputs["Y"])
gl.new(sc_attr.outputs["Attribute"], comb.inputs["Z"])
gl.new(comb.outputs["Vector"], iop.inputs["Scale"])
gl.new(iop.outputs["Instances"], go.inputs["Geometry"])
t_mod.node_group = t_ng


def update_tiles(pts, scales, cols):
    mesh = tile_ob.data
    mesh.clear_geometry()
    if len(pts) == 0:
        return
    mesh.from_pydata(pts.tolist(), [], [])
    a_s = mesh.attributes.new("pscale", "FLOAT", "POINT")
    a_s.data.foreach_set("value", scales.astype(np.float32))
    a_c = mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT")
    rgba = np.ones((len(cols), 4), np.float32)
    rgba[:, :3] = cols
    a_c.data.foreach_set("color", rgba.ravel())
    mesh.update()


# Pearl-gold luminous orbs (up to 8)
orb_mat = bpy.data.materials.new("PearlOrb")
orb_mat.use_nodes = True
obs = orb_mat.node_tree.nodes["Principled BSDF"]
obs.inputs["Base Color"].default_value = (1.0, 0.94, 0.78, 1.0)
obs.inputs["Metallic"].default_value = 0.20
obs.inputs["Roughness"].default_value = 0.06
obs.inputs["Coat Weight"].default_value = 1.0
obs.inputs["Emission Color"].default_value = (1.0, 0.88, 0.56, 1.0)
obs.inputs["Emission Strength"].default_value = 2.1

MAX_BALLS = POS.shape[1]
orbs = []
for k in range(MAX_BALLS):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=BALL_R)
    ob = bpy.context.active_object
    ob.name = f"Ball_{k}"
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.materials.append(orb_mat)
    orbs.append(ob)


def make_point_cloud(name, emit_strength=3.4):
    mesh = bpy.data.meshes.new(name + "_M")
    ob = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bs = mn["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.12
    bs.inputs["Emission Strength"].default_value = emit_strength
    attr = mn.new("ShaderNodeAttribute")
    attr.attribute_name = "pcol"
    ml.new(attr.outputs["Color"], bs.inputs["Base Color"])
    ml.new(attr.outputs["Color"], bs.inputs["Emission Color"])

    mod = ob.modifiers.new("Pts", "NODES")
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gn, gl = ng.nodes, ng.links
    gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
    m2p = gn.new("GeometryNodeMeshToPoints")
    pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
    sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
    gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
    gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
    gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
    mod.node_group = ng
    return ob


def update_cloud(ob, pts, rads, cols):
    mesh = ob.data
    mesh.clear_geometry()
    if len(pts) == 0:
        return
    mesh.from_pydata(pts.tolist(), [], [])
    a_r = mesh.attributes.new("prad", "FLOAT", "POINT")
    a_r.data.foreach_set("value", rads.astype(np.float32))
    a_c = mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT")
    rgba = np.ones((len(cols), 4), np.float32)
    rgba[:, :3] = cols
    a_c.data.foreach_set("color", rgba.ravel())
    mesh.update()


trail_ob = make_point_cloud("Trails", emit_strength=2.2)
spark_ob = make_point_cloud("Sparks", emit_strength=3.8)


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


for fr in parse_frames(FRAMES):
    t = fr / FPS
    # Alive crystal tiles (plus crisp center-outward ripple re-assembly during return!)
    if fr < RET_START:
        m_alive = (T_BREAK < 0) | (T_BREAK > t)
        if np.any(m_alive):
            c_xy = T_CENTERS[m_alive]
            pts = np.stack([c_xy[:, 0], np.zeros(len(c_xy)), c_xy[:, 1]], 1).astype(np.float32)
            scales = np.ones(len(c_xy), np.float32)
            cols = T_COLORS[m_alive]
            update_tiles(pts, scales, cols)
        else:
            update_tiles(np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))
    else:
        u_ret = (fr - RET_START) / max(1, (TOTAL - 1 - RET_START))
        # Tiles ripple back cleanly from u_ret = 0.22..0.95 -> all 1.0 at frame TOTAL-1!
        local_u = np.clip((u_ret - 0.20 - 0.36 * T_DIST_NORM) / 0.28, 0.0, 1.0)
        scales = (1.0 - (1.0 - local_u) ** 3).astype(np.float32)
        m_vis = scales > 0.02
        if np.any(m_vis):
            c_xy = T_CENTERS[m_vis]
            pts = np.stack([c_xy[:, 0], np.zeros(len(c_xy)), c_xy[:, 1]], 1).astype(np.float32)
            update_tiles(pts, scales[m_vis], T_COLORS[m_vis])
        else:
            update_tiles(np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))

    # Active pearl-gold orbs
    for k in range(MAX_BALLS):
        act = bool(ACTIVE[fr, k])
        orbs[k].hide_render = not act
        if act:
            orbs[k].location = (float(POS[fr, k, 0]), 0.0, float(POS[fr, k, 1]))

    # 8x sub-frame liquid-light trails behind active orbs (silky continuous even at 12x speed!)
    t_pts, t_rads, t_cols = [], [], []
    TLEN = 10
    SUB_S = 8
    trail_col = np.array([1.0, 0.86, 0.52], np.float32)
    for k in range(MAX_BALLS):
        if not ACTIVE[fr, k]:
            continue
        for back in range(TLEN):
            f_hi = fr - back
            f_lo = f_hi - 1
            if f_lo < 0 or not ACTIVE[f_hi, k] or not ACTIVE[f_lo, k]:
                continue
            p1, p0 = POS[f_hi, k], POS[f_lo, k]
            if np.linalg.norm(p1 - p0) > 0.22:
                continue
            for s in range(SUB_S):
                frac = s / SUB_S
                age = (back + frac) / TLEN
                px = p1[0] * (1 - frac) + p0[0] * frac
                pz = p1[1] * (1 - frac) + p0[1] * frac
                t_pts.append((px, 0.015 + 0.012 * age, pz))
                t_rads.append(BALL_R * 0.65 * ((1.0 - age) ** 1.35))
                t_cols.append(trail_col * (1.0 - 0.55 * age))
    if t_pts:
        update_cloud(trail_ob, np.array(t_pts, np.float32), np.array(t_rads, np.float32), np.array(t_cols, np.float32))
    else:
        update_cloud(trail_ob, np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))

    # Crystal shard sparks
    dt = t - SP_T
    m = (dt >= 0.0) & (dt < SP_LIFE)
    if np.any(m):
        d_m = dt[m]
        u = d_m / SP_LIFE[m]
        drag = (1.0 - np.exp(-2.3 * d_m)) / 2.3
        sx = SP_X[m] + SP_VX[m] * drag
        sz = SP_Z[m] + SP_VZ[m] * drag - 0.5 * 1.45 * d_m * d_m
        sy = -0.04 * (1.0 - u) + np.sin(d_m * 8.0 + SP_X[m] * 6.0) * 0.05
        pts = np.stack([sx, sy, sz], 1).astype(np.float32)
        rads = (SP_R[m] * (1.0 - u * u)).astype(np.float32)
        cols = SP_RGB[m] * (1.0 - 0.35 * u)[:, None]
        update_cloud(spark_ob, pts, rads, cols)
    else:
        update_cloud(spark_ob, np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
