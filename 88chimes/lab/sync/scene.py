"""16 Chimes Polyrhythm Wave in brushed gold & glowing crystal (Blender 4.5, Cycles OptiX).

    blender.exe -b --factory-startup --python scene.py -- <sim.npz> <out_dir> <percent> <samples> <frames>
"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu  # noqa: E402

simf, out, pct_arg, spp, frames = sys.argv[sys.argv.index("--") + 1:][:5]
d = np.load(simf)
FPS = int(d["fps"])
DUR = float(d["dur"])
SYNC_T = float(d["sync_t"]) if "sync_t" in d else 0.0
N_BALLS = int(d["n_balls"])
R_ARCS = d["r_arcs"]
BALL_R = d["ball_r"]
POS = d["pos"]
HITS = d["hits"]
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ = d["sp_vx"], d["sp_vz"]
SP_R, SP_LIFE, SP_K = d["sp_r"], d["sp_life"], d["sp_k"]
TOTAL = len(POS)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)

HEX = ["ffe066", "ffb338", "ff8038", "ff4d5a", "ff2e88", "e038d8", "a83dff", "6e52ff",
       "3b7cff", "1aa8ff", "0fd4f0", "16e5c8", "34e89e", "74ec7c", "c2f058", "ffd24d"]


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


PAL = np.array([lin(h) for h in HEX], np.float32)
GOLD = np.array([1.0, 0.65, 0.18], np.float32)

# Precompute per-frame circular time since last hit for each ball k
LAST_HIT = np.full((TOTAL, N_BALLS), 9.0, np.float32)
for k in range(N_BALLS):
    ht = HITS[HITS[:, 1] == k, 0]
    for f in range(TOTAL):
        t = f / FPS
        dt_arr = (t - ht) % DUR
        LAST_HIT[f, k] = float(dt_arr.min())

# --- Brushed Gold Semicircle Track Guides + Horizontal Striker Bar ------------------------------
gold_track = bpy.data.materials.new("gold_track"); gold_track.use_nodes = True
gtb = gold_track.node_tree.nodes["Principled BSDF"]
gtb.inputs["Base Color"].default_value = (1.0, 0.65, 0.22, 1.0)
gtb.inputs["Metallic"].default_value = 1.0
gtb.inputs["Roughness"].default_value = 0.22

bar_mat = bpy.data.materials.new("striker_bar"); bar_mat.use_nodes = True
bnt = bar_mat.node_tree; bb = bnt.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (1.0, 0.68, 0.22, 1.0)
bb.inputs["Metallic"].default_value = 1.0
bb.inputs["Roughness"].default_value = 0.14
bb.inputs["Emission Color"].default_value = (1.0, 0.85, 0.45, 1.0)
at_bg = bnt.nodes.new("ShaderNodeAttribute"); at_bg.attribute_type = "OBJECT"; at_bg.attribute_name = "glow"
bnt.links.new(at_bg.outputs["Fac"], bb.inputs["Emission Strength"])

# Build all 16 hairline semicircular gold arcs into ONE fast static mesh
vs, fs = [], []
seg = 10
for k in range(N_BALLS):
    rk = float(R_ARCS[k])
    tr = 0.0042 if k < N_BALLS - 1 else 0.0085
    steps = max(48, int(90 * rk))
    base_v = len(vs)
    for i in range(steps + 1):
        th = -0.5 * math.pi + math.pi * i / steps
        for q in range(seg):
            b_ = 2 * math.pi * q / seg
            rr = rk + tr * math.cos(b_)
            vs.append((rr * math.sin(th), 0.035 + tr * math.sin(b_), 0.22 - rr * math.cos(th)))
    for i in range(steps):
        for q in range(seg):
            p0 = base_v + i * seg + q
            p1 = base_v + i * seg + (q + 1) % seg
            fs.append((p0, p1, p1 + seg, p0 + seg))
tm = bpy.data.meshes.new("tracks"); tm.from_pydata(vs, [], fs); tm.update()
to = bpy.data.objects.new("tracks", tm); sc.collection.objects.link(to)
tm.materials.append(gold_track)
for pl in tm.polygons:
    pl.use_smooth = True

# Horizontal brushed gold striker bar across z = 0.22 with gleaming end caps
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.020, depth=2.16, location=(0.0, 0.0, 0.22), rotation=(0.0, math.pi / 2, 0.0))
bar_obj = bpy.context.object; bar_obj.data.materials.append(bar_mat); bpy.ops.object.shade_smooth()
bar_obj["glow"] = 0.10
for sx in (-1.08, 1.08):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.032, location=(sx, 0.0, 0.22))
    cap = bpy.context.object; cap.data.materials.append(bar_mat); bpy.ops.object.shade_smooth()

# --- Point Cloud (16 glowing jewel spheres + comet ribbons + striker flashes + sparks) ----------
pt_mat = bpy.data.materials.new("pts"); pt_mat.use_nodes = True
pnt = pt_mat.node_tree; pb = pnt.nodes["Principled BSDF"]
pb.inputs["Roughness"].default_value = 0.13
pb.inputs["Coat Weight"].default_value = 1.0
pb.inputs["Coat Roughness"].default_value = 0.03
at_c = pnt.nodes.new("ShaderNodeAttribute"); at_c.attribute_name = "col"
at_m = pnt.nodes.new("ShaderNodeAttribute"); at_m.attribute_name = "metal"
at_g = pnt.nodes.new("ShaderNodeAttribute"); at_g.attribute_name = "glow"
pnt.links.new(at_c.outputs["Color"], pb.inputs["Base Color"])
pnt.links.new(at_c.outputs["Color"], pb.inputs["Emission Color"])
pnt.links.new(at_m.outputs["Fac"], pb.inputs["Metallic"])
pnt.links.new(at_g.outputs["Fac"], pb.inputs["Emission Strength"])

mesh = bpy.data.meshes.new("pts")
pt_obj = bpy.data.objects.new("pts", mesh)
sc.collection.objects.link(pt_obj)
ng = bpy.data.node_groups.new("pts_gn", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
m2p = ng.nodes.new("GeometryNodeMeshToPoints")
ra = ng.nodes.new("GeometryNodeInputNamedAttribute"); ra.data_type = "FLOAT"; ra.inputs["Name"].default_value = "rad"
sm = ng.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = pt_mat
ng.links.new(gi.outputs[0], m2p.inputs["Mesh"])
ng.links.new(ra.outputs["Attribute"], m2p.inputs["Radius"])
ng.links.new(m2p.outputs[0], sm.inputs[0])
ng.links.new(sm.outputs[0], go.inputs[0])
pt_obj.modifiers.new("pts", "NODES").node_group = ng


def update_scene(f):
    t = f / FPS
    # Circular unison flash at SYNC_T and 50% split flash at (SYNC_T - DUR/2) % DUR
    d_uni = min((t - SYNC_T) % DUR, (SYNC_T - t) % DUR)
    half_t = (SYNC_T - DUR / 2.0) % DUR
    d_half = min((t - half_t) % DUR, (half_t - t) % DUR)
    u_flash = math.exp(-d_uni / 0.22)
    h_flash = math.exp(-d_half / 0.18)
    bar_obj["glow"] = 0.12 + 2.4 * u_flash + 0.9 * h_flash

    P_co, P_rad, P_col, P_glow, P_met = [], [], [], [], []
    # 16 hero spheres + 14-point tapered luminous trails
    n_tail = 14
    u = np.linspace(0, 1, n_tail)
    for k in range(N_BALLS):
        idxs = np.array([(f - i) % TOTAL for i in range(n_tail)], int)
        tp = POS[idxs, k]
        flash = math.exp(-float(LAST_HIT[f, k]) / 0.14)
        co_t = np.zeros((n_tail, 3), np.float32)
        co_t[:, 0] = tp[:, 0]
        co_t[:, 1] = -0.015 + 0.045 * u
        co_t[:, 2] = tp[:, 1]
        r_head = float(BALL_R[k]) * (1.0 + 0.24 * flash)
        rad_t = np.r_[r_head, float(BALL_R[k]) * 0.72 * (1 - u[1:]) ** 1.4].astype(np.float32)
        col_t = np.ones((n_tail, 4), np.float32)
        col_t[0, :3] = PAL[k] * (1 - 0.35 * flash) + np.array([1.0, 0.98, 0.90], np.float32) * (0.35 * flash)
        col_t[1:, :3] = PAL[k]
        glow_t = np.r_[0.75 + 2.3 * flash, (1.4 + 1.1 * flash) * (1 - u[1:]) ** 1.6].astype(np.float32)
        met_t = np.zeros(n_tail, np.float32); met_t[0] = 0.25
        P_co.append(co_t); P_rad.append(rad_t); P_col.append(col_t); P_glow.append(glow_t); P_met.append(met_t)

    # Circularly wrapped sparks so frame TOTAL-1 matches frame 0 identically!
    q = (t - SP_T) % DUR
    alive = q < SP_LIFE
    if alive.any():
        qa = q[alive]
        drg = (1 - np.exp(-2.6 * qa)) / 2.6
        sx = SP_X[alive] + SP_VX[alive] * drg
        sz = SP_Z[alive] + SP_VZ[alive] * drg - 0.65 * qa * qa
        sy = np.full(len(sx), -0.03, np.float32)
        fade = np.clip(1 - qa / SP_LIFE[alive], 0, 1)
        P_co.append(np.stack([sx, sy, sz], 1).astype(np.float32))
        P_rad.append((SP_R[alive] * fade ** 0.55).astype(np.float32))
        c_p = np.ones((len(sx), 4), np.float32); c_p[:, :3] = PAL[SP_K[alive]]
        P_col.append(c_p)
        P_glow.append((2.4 * fade).astype(np.float32))
        P_met.append(np.zeros(len(sx), np.float32))

    co = np.concatenate(P_co)
    mesh.clear_geometry()
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_rad))
    mesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(P_col).ravel())
    mesh.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_glow))
    mesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_met))
    mesh.update()


# --- Studio Wall, HDRI, Lights & Camera ---------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3.0, 0), rotation=(math.pi / 2, 0, 0))
wall = bpy.context.object
wm = bpy.data.materials.new("wall"); wm.use_nodes = True
wn = wm.node_tree; wn.nodes.clear()
oo = wn.nodes.new("ShaderNodeOutputMaterial"); em = wn.nodes.new("ShaderNodeEmission")
tc = wn.nodes.new("ShaderNodeTexCoord"); mp = wn.nodes.new("ShaderNodeMapping")
gr = wn.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
rp = wn.nodes.new("ShaderNodeValToRGB")
mp.inputs["Scale"].default_value = (0.28, 0.22, 1)
wn.links.new(tc.outputs["Object"], mp.inputs[0]); wn.links.new(mp.outputs[0], gr.inputs[0]); wn.links.new(gr.outputs["Fac"], rp.inputs[0])
WALL0 = np.array(lin("1b2256"), float)
rp.color_ramp.elements[0].color = (*lin("04050d"), 1)
rp.color_ramp.elements[1].color = (*WALL0, 1)
rp.color_ramp.interpolation = "EASE"
wn.links.new(rp.outputs[0], em.inputs[0]); wn.links.new(em.outputs[0], oo.inputs[0])
wall.data.materials.append(wm)

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(r"\\wsl.localhost\Ubuntu\home\lm1\hdri\ph\studio_small_09_2k.exr")
w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
w.node_tree.nodes["Background"].inputs[1].default_value = 0.55


def area(loc, target, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
    from mathutils import Vector
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area((-2.6, -3.2, 3.2), (0, 0, 0), 2.4, 240)
area((0.4, -6.5, 1.5), (0, 0, 0), 5.6, 440)
area((3.0, -2.6, 0.6), (0, 0, 0), 1.4, 95, (0.80, 0.88, 1.0))
area((0, 1.6, 3.6), (0, 0, 0.2), 4.5, 180, (1.0, 0.88, 0.96))

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 85; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
cam.shift_y = -0.02
WIDE = 2.14 / 0.90


def set_cam(f):
    t = f / FPS
    d_uni = min((t - SYNC_T) % DUR, (SYNC_T - t) % DUR)
    u_flash = math.exp(-d_uni / 0.30)
    c_ = WALL0 * (1 - 0.30 * u_flash) + GOLD * (0.30 * u_flash * 0.55)
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)
    dist = WIDE * cam.lens / 36 * (1 - 0.02 * u_flash)
    co.location = (0.0, -dist, -0.18)
    co.rotation_euler = (math.pi / 2, 0, 0)


r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1440, 2560, int(pct_arg)
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
r.image_settings.compression = 15
r.use_persistent_data = True
sc.cycles.samples = int(spp)
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.denoising_use_gpu = True
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 4
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.exposure = 0.0

print("TOTAL", TOTAL, flush=True)
if "-" in frames:
    a, b = frames.split("-"); todo = range(int(a), min(int(b), TOTAL - 1) + 1)
else:
    todo = [min(int(v), TOTAL - 1) for v in frames.split(",")]
t0 = time.time()
for k, f in enumerate(todo):
    path = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        continue
    update_scene(f); set_cam(f)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    if k % 25 == 0 or "," in frames:
        print("frame", f, round(time.time() - t0, 1), "s", flush=True)
print("DONE", flush=True)
