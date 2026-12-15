"""Blender 4.5 Cycles OptiX scene for survive/ ("100 balls enter. only 1 survives").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

100 vivid rainbow jewel spheres inside a rotating brushed-gold C-ring with crimson-accented
elimination gap lips. Balls falling out sparkle downward offscreen; the lone survivor glows
with a triumphant golden crown halo before 99 orbs bloom back seamlessly!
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
R_RING = float(d["r_ring"])
BALL_R = float(d["ball_r"])
TUBE = float(d["tube"])
GAP_HALF = float(d["gap_half"])
T_WIN = float(d["t_win"])
WINNER = int(d["winner"])
RET_START = int(d["ret_start"])
COLS = d["cols"]         # (100, 3)
POS = d["pos"]           # (F, 100, 2)
ALIVE = d["alive"]       # (F, 100)
PHI = d["phi"]           # (F,)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_RGB = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_rgb"]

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

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.40
hdri_path = r"C:\Users\brays\AppData\Local\Temp\survive\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.04, 0.025, 0.05, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep royal-crimson obsidian backdrop (unique battle-royale luxury vibe!)
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.65, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.88
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.42, 0.42, 0.42)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.008, 0.004, 0.012, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.048, 0.015, 0.036, 1.0)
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


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 450, 2.8, (1.0, 0.95, 0.88))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 280, 2.2, (0.76, 0.86, 1.0))
add_area("Top", (0.0, -2.5, 3.8), (math.radians(32), 0, 0), 230, 2.0, (1.0, 0.97, 0.92))

# Brushed gold C-ring with glowing crimson-gold end-caps marking the spinning danger gate!
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.18
gbs.inputs["Coat Weight"].default_value = 0.25

lip_mat = bpy.data.materials.new("GateLip")
lip_mat.use_nodes = True
lbs = lip_mat.node_tree.nodes["Principled BSDF"]
lbs.inputs["Base Color"].default_value = (1.0, 0.24, 0.36, 1.0)
lbs.inputs["Roughness"].default_value = 0.10
lbs.inputs["Emission Color"].default_value = (1.0, 0.22, 0.34, 1.0)
lbs.inputs["Emission Strength"].default_value = 2.6


def make_gate_ring(r, gap_half, tube_r, segs_arc=112, segs_tube=20):
    mesh = bpy.data.meshes.new("ArenaRing")
    a0, a1 = gap_half, 2.0 * math.pi - gap_half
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
        r0, r1 = i * segs_tube, (i + 1) * segs_tube
        for j in range(segs_tube):
            jn = (j + 1) % segs_tube
            faces.append((r0 + j, r0 + jn, r1 + jn, r1 + j))
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    ob = bpy.data.objects.new("ArenaRing", mesh)
    sc.collection.objects.link(ob)
    ob.data.materials.append(gold_mat)
    for ca_ang in (a0, a1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=tube_r * 1.18,
                                             location=(r * math.cos(ca_ang), 0.0, r * math.sin(ca_ang)))
        cap = bpy.context.active_object
        cap.data.materials.append(lip_mat)
        cap.parent = ob
    return ob


ring_ob = make_gate_ring(R_RING, GAP_HALF, TUBE)

# Point cloud for all 100 jewel spheres + sparks
cloud_mesh = bpy.data.meshes.new("Balls_M")
cloud_ob = bpy.data.objects.new("Balls", cloud_mesh)
sc.collection.objects.link(cloud_ob)
b_mat = bpy.data.materials.new("Balls_Mat")
b_mat.use_nodes = True
mn, ml = b_mat.node_tree.nodes, b_mat.node_tree.links
bs = mn["Principled BSDF"]
bs.inputs["Metallic"].default_value = 0.14
bs.inputs["Roughness"].default_value = 0.09
bs.inputs["Coat Weight"].default_value = 1.0
bs.inputs["Coat Roughness"].default_value = 0.03
a_col = mn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = mn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
ml.new(a_col.outputs["Color"], bs.inputs["Base Color"])
ml.new(a_col.outputs["Color"], bs.inputs["Emission Color"])
ml.new(a_glo.outputs["Fac"], bs.inputs["Emission Strength"])

mod = cloud_ob.modifiers.new("Pts", "NODES")
ng = bpy.data.node_groups.new("Balls_GN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = ng.nodes, ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2p = gn.new("GeometryNodeMeshToPoints")
pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = b_mat
gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
mod.node_group = ng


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
    ring_ob.rotation_euler = (0.0, -float(PHI[fr]), 0.0)

    # Filter balls still in frame (z > -2.4)
    p = POS[fr]
    vis = (p[:, 1] > -2.4) & (ALIVE[fr] | (fr < RET_START))
    idx_v = np.where(vis)[0]
    pts = np.stack([p[idx_v, 0], np.zeros(len(idx_v)), p[idx_v, 1]], 1).astype(np.float32)
    rads = np.full(len(idx_v), BALL_R, np.float32)
    cols = COLS[idx_v].copy()
    glos = np.where(ALIVE[fr, idx_v], 0.65, 0.30).astype(np.float32)

    # Scale re-blooming 99 orbs smoothly in during final return!
    if fr >= RET_START:
        u_ret = (fr - RET_START) / max(1, (TOTAL - 1 - RET_START))
        sc_re = min(1.0, max(0.0, (u_ret - 0.25) / 0.55))
        sc_re = sc_re * sc_re * (3.0 - 2.0 * sc_re)
        non_w = idx_v != WINNER
        rads[non_w] *= sc_re

    # Winner crown glow & dramatic scale boost during celebration!
    if t >= T_WIN and fr < RET_START + 25:
        u_w = min(1.0, (t - T_WIN) / 0.35)
        w_loc = np.where(idx_v == WINNER)[0]
        if len(w_loc) > 0:
            wi = w_loc[0]
            boost = 1.0 + 1.15 * u_w * (1.0 - max(0.0, (fr - RET_START) / 25.0))
            rads[wi] *= boost
            glos[wi] = 2.6

    # Active sparks
    dt_s = t - SP_T
    m = (dt_s >= 0.0) & (dt_s < SP_LIFE)
    if np.any(m):
        dm = dt_s[m]
        u = dm / SP_LIFE[m]
        drag = (1.0 - np.exp(-2.1 * dm)) / 2.1
        sx = SP_X[m] + SP_VX[m] * drag
        sz = SP_Z[m] + SP_VZ[m] * drag - 0.5 * 1.2 * dm * dm
        sy = np.full(len(sx), -0.04, np.float32)
        pts = np.vstack([pts, np.stack([sx, sy, sz], 1).astype(np.float32)])
        rads = np.concatenate([rads, (SP_R[m] * (1.0 - u * u)).astype(np.float32)])
        cols = np.vstack([cols, SP_RGB[m] * (1.0 - 0.3 * u)[:, None]])
        glos = np.concatenate([glos, (3.6 * (1.0 - u)).astype(np.float32)])

    cloud_mesh.clear_geometry()
    cloud_mesh.from_pydata(pts.tolist(), [], [])
    cloud_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", rads)
    cloud_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", glos)
    rgba = np.ones((len(cols), 4), np.float32); rgba[:, :3] = cols
    cloud_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    cloud_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
