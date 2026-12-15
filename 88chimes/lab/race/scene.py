"""Blender 4.5 Cycles OptiX scene for race/ ("pick your color before it starts").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

6 concentric brushed-gold C-rings with rounded end-caps, 4 vivid jewel racer orbs (Gold, Rose,
Cyan, Emerald) with 4x sub-frame liquid-light silk ribbons, and 480-spark celebratory winner burst!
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
N_ORBS = int(d["n_orbs"])
N_RINGS = int(d["n_rings"])
R_RINGS = d["r_rings"]
GAP_HALF = d["gap_half"]
TUBE = float(d["tube"])
BALL_R = float(d["ball_r"])
ORB_RGB = d["orb_rgb"]
T_WIN = float(d["t_win"])
RET_START = int(d["ret_start"])
POS = d["pos"]       # (F, 4, 2)
PHI = d["phi"]       # (F, 6)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_C = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_c"]

# 5-color palette for sparks: 0..3 racers + 4 warm gold
SPARK_PAL = np.vstack([ORB_RGB, np.array([[1.0, 0.86, 0.42]], np.float32)])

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
sc.view_settings.exposure = 0.10

# World: studio HDRI for rich gold reflections + subtle dark obsidian depth
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.35
hdri_path = r"C:\Users\brays\AppData\Local\Temp\race\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.04, 0.035, 0.06, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Camera (framed cleanly so 6 rings R=1.02 + breakout confetti fit with luxury dark margins!)
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.082
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep obsidian-bronze velvety backdrop plane
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.65, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn = bg_mat.node_tree.nodes
bl = bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.82
bsdf.inputs["Metallic"].default_value = 0.06
# Subtle radial obsidian-plum vignette via Object texture coords
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.42, 0.42, 0.42)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.006, 0.005, 0.014, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.036, 0.024, 0.052, 1.0)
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


add_area("KeyWarm", (-2.6, -3.5, 2.8), (math.radians(52), 0, math.radians(-35)), 420, 2.6, (1.0, 0.94, 0.86))
add_area("RimCool", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 260, 2.2, (0.76, 0.88, 1.0))
add_area("TopSpec", (0.0, -2.5, 3.8), (math.radians(32), 0, 0), 210, 2.0, (1.0, 0.97, 0.92))

# Brushed gold material for the 6 concentric C-rings
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.20
gbs.inputs["Coat Weight"].default_value = 0.25


def make_c_ring(name, r, gap_half, tube_r, segs_arc=96, segs_tube=18):
    """Build a crisp 3D brushed-gold C-ring tube in XZ plane with gap centered at angle=0 (+X), plus rounded caps."""
    mesh = bpy.data.meshes.new(name)
    a0 = gap_half
    a1 = 2.0 * math.pi - gap_half
    angs = np.linspace(a0, a1, segs_arc + 1)
    thetas = np.linspace(0.0, 2.0 * math.pi, segs_tube, endpoint=False)
    verts, faces = [], []
    for a in angs:
        ca, sa = math.cos(a), math.sin(a)
        for th in thetas:
            ct, st = math.cos(th), math.sin(th)
            rr = r + tube_r * ct
            verts.append((rr * ca, tube_r * st, rr * sa))
    for i in range(segs_arc):
        r0 = i * segs_tube
        r1 = (i + 1) * segs_tube
        for j in range(segs_tube):
            jn = (j + 1) % segs_tube
            faces.append((r0 + j, r0 + jn, r1 + jn, r1 + j))
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(ob)
    ob.data.materials.append(gold_mat)

    # Rounded gold end-caps at both lips of the gap!
    for sign, ca_ang in ((1, a0), (-1, a1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=tube_r * 1.02,
                                             location=(r * math.cos(ca_ang), 0.0, r * math.sin(ca_ang)))
        cap = bpy.context.active_object
        cap.data.materials.append(gold_mat)
        cap.parent = ob
    return ob


rings = [make_c_ring(f"Ring_{i}", float(R_RINGS[i]), float(GAP_HALF[i]), TUBE) for i in range(N_RINGS)]


def make_orb_mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0)
    bs.inputs["Metallic"].default_value = 0.10
    bs.inputs["Roughness"].default_value = 0.08
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Coat Roughness"].default_value = 0.04
    bs.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bs.inputs["Emission Strength"].default_value = 1.35
    return m


orbs = []
for k in range(N_ORBS):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=BALL_R)
    ob = bpy.context.active_object
    ob.name = f"Orb_{k}"
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.materials.append(make_orb_mat(f"OrbMat_{k}", ORB_RGB[k]))
    orbs.append(ob)


def make_point_cloud(name, emit_strength=3.2):
    mesh = bpy.data.meshes.new(name + "_M")
    ob = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    mn = mat.node_tree.nodes
    ml = mat.node_tree.links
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
    gi = gn.new("NodeGroupInput")
    go = gn.new("NodeGroupOutput")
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


trail_ob = make_point_cloud("Trails", emit_strength=2.4)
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
    # Ring animation: rotate by -phi around Y (since XZ right-handed: +Y rotation maps +X toward -Z, so rot_y = -phi!)
    if t < T_WIN + 0.08:
        ring_s = 1.0
    elif fr < RET_START + 26:
        u_out = min(1.0, (t - (T_WIN + 0.08)) / 0.35)
        ring_s = max(0.0, 1.0 - u_out * u_out)
    else:
        u_in = min(1.0, (fr - (RET_START + 26)) / max(1, (TOTAL - 1 - (RET_START + 26))))
        # Smooth elastic bloom back to 1.0!
        ring_s = 1.0 - (1.0 - u_in) ** 3

    for i, rob in enumerate(rings):
        rob.hide_render = ring_s < 0.01
        rob.scale = (ring_s, ring_s, ring_s)
        rob.rotation_euler = (0.0, -float(PHI[fr, i]), 0.0)

    # 4 Jewel Orbs
    for k, oob in enumerate(orbs):
        oob.location = (float(POS[fr, k, 0]), 0.0, float(POS[fr, k, 1]))

    # 4x sub-frame liquid-light silk ribbons behind all 4 orbs!
    t_pts, t_rads, t_cols = [], [], []
    TLEN = 18
    SUB_S = 4
    for k in range(N_ORBS):
        for back in range(TLEN):
            f_hi = fr - back
            f_lo = f_hi - 1
            if f_hi <= 0:
                continue
            p1 = POS[f_hi % TOTAL, k]
            p0 = POS[f_lo % TOTAL, k]
            # Avoid jump across frame-0 seam on first few frames
            if f_lo < 0 and np.linalg.norm(p1 - p0) > 0.15:
                continue
            for s in range(SUB_S):
                frac = s / SUB_S
                age = (back + frac) / TLEN
                px = p1[0] * (1 - frac) + p0[0] * frac
                pz = p1[1] * (1 - frac) + p0[1] * frac
                t_pts.append((px, 0.018 + 0.015 * age, pz))
                t_rads.append(BALL_R * 0.72 * ((1.0 - age) ** 1.35))
                t_cols.append(ORB_RGB[k] * (1.0 - 0.52 * age))
    if t_pts:
        update_cloud(trail_ob, np.array(t_pts, np.float32), np.array(t_rads, np.float32), np.array(t_cols, np.float32))
    else:
        update_cloud(trail_ob, np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))

    # Active sparks & celebratory jewel confetti
    dt = t - SP_T
    m = (dt >= 0.0) & (dt < SP_LIFE)
    if np.any(m):
        d_m = dt[m]
        u = d_m / SP_LIFE[m]
        drag = (1.0 - np.exp(-2.1 * d_m)) / 2.1
        sx = SP_X[m] + SP_VX[m] * drag
        sz = SP_Z[m] + SP_VZ[m] * drag - 0.5 * 1.15 * d_m * d_m
        sy = np.sin(d_m * 7.0 + SP_X[m] * 5.0) * 0.08 * u
        pts = np.stack([sx, sy, sz], 1).astype(np.float32)
        rads = (SP_R[m] * (1.0 - u * u)).astype(np.float32)
        cols = SPARK_PAL[SP_C[m]] * (1.0 - 0.35 * u)[:, None]
        update_cloud(spark_ob, pts, rads, cols)
    else:
        update_cloud(spark_ob, np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
