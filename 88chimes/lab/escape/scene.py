"""10 spinning rings in raytraced Cycles gold & jewel crystal (Blender 4.5, Cycles OptiX).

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

simf, out, pct, spp, frames = sys.argv[sys.argv.index("--") + 1:][:5]
d = np.load(simf)
FPS = int(d["fps"])
N_RINGS = int(d["n_rings"])
R_RINGS = d["r_rings"]
TUBE = float(d["tube"])
BALL_R = float(d["ball_r"])
GAP_HALF = d["gap_half"]
POS = d["pos"]
ACT = d["active"]
PHI = d["phi"]
BREAK_T = d["break_t"]
HITS = d["hits"]
T_ESC = float(d["t_esc"])
RET_START = int(d["ret_start"])
SH_T, SH_X, SH_Z = d["sh_t"], d["sh_x"], d["sh_z"]
SH_VX, SH_VZ = d["sh_vx"], d["sh_vz"]
SH_R, SH_LIFE, SH_K = d["sh_r"], d["sh_life"], d["sh_k"]
TOTAL = len(POS)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)

HEX = ["ffc21a", "ff8c24", "ff4d4d", "ff2e88", "d638e8", "8f3dff", "3b6cff", "12b0ff", "0fe0d8", "ffd24d"]


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


PAL = np.array([lin(h) for h in HEX], np.float32)
GOLD = np.array([1.0, 0.65, 0.18], np.float32)

# Precompute per-frame last bounce time per ring for emissive ring flashes
LAST_HIT = np.full((TOTAL, N_RINGS), -9.0, np.float32)
for k in range(N_RINGS):
    ht = HITS[HITS[:, 1] == k, 0] if len(HITS) else np.zeros(0)
    if len(ht):
        t_arr = np.arange(TOTAL) / FPS
        idx = np.searchsorted(ht, t_arr, side="right") - 1
        valid = idx >= 0
        LAST_HIT[valid, k] = ht[idx[valid]]

# Precompute per-frame time since any ring broke (for camera punch + wall color pulse)
SINCE_BREAK = np.full(TOTAL, 9.0, np.float32)
LAST_B_RING = np.full(TOTAL, -1, np.int16)
for f in range(TOTAL):
    t = f / FPS
    k = int(np.searchsorted(BREAK_T, t, side="right")) - 1
    if k >= 0:
        SINCE_BREAK[f] = t - float(BREAK_T[k])
        LAST_B_RING[f] = k


# --- Materials ----------------------------------------------------------------------------------
def make_ring_mat(k):
    m = bpy.data.materials.new(f"ring_{k}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    col = PAL[k]
    # Luxury jewel-tinted metallic gold/crystal: outer ring pure rich gold, inner rings jewel metallic
    base = GOLD * 0.55 + col * 0.45 if k < N_RINGS - 1 else GOLD
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = 0.92 if k < N_RINGS - 1 else 1.0
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_type = "OBJECT"
    at.attribute_name = "glow"
    nt.links.new(at.outputs["Fac"], b.inputs["Emission Strength"])
    return m


# Point cloud material (orb + comet trail + sparks + broken ring shards)
pt_mat = bpy.data.materials.new("pts")
pt_mat.use_nodes = True
pnt = pt_mat.node_tree
pb = pnt.nodes["Principled BSDF"]
pb.inputs["Roughness"].default_value = 0.14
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


# --- 10 C-Shaped 3D Brushed Rings with Rounded End-Caps -----------------------------------------
def build_c_ring(k):
    rk = float(R_RINGS[k])
    gh = float(GAP_HALF[k])
    a0, a1 = gh, 2 * math.pi - gh
    steps = max(72, int(180 * rk))
    seg = 24
    vs, fs = [], []
    # Main tube along arc
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        for q in range(seg):
            b_ = 2 * math.pi * q / seg
            rr = rk + TUBE * math.cos(b_)
            vs.append((rr * math.sin(a), 1.65 * TUBE * math.sin(b_), -rr * math.cos(a)))
    for i in range(steps):
        for q in range(seg):
            p0, p1 = i * seg + q, i * seg + (q + 1) % seg
            fs.append((p0, p1, p1 + seg, p0 + seg))
    # Rounded hemisphere-like caps at both ends so the gaps look jewel-finished
    for end_idx, (a_end, sign) in enumerate(((a0, -1), (a1, 1))):
        base_ring = 0 if end_idx == 0 else steps * seg
        tip_idx = len(vs)
        for ring_step, (t_ang, r_fac) in enumerate(((0.55, 0.82), (1.05, 0.45))):
            a_c = a_end + sign * (t_ang * TUBE / rk)
            for q in range(seg):
                b_ = 2 * math.pi * q / seg
                rr = rk + TUBE * r_fac * math.cos(b_)
                vs.append((rr * math.sin(a_c), 1.65 * TUBE * r_fac * math.sin(b_), -rr * math.cos(a_c)))
        pole = len(vs)
        a_p = a_end + sign * (1.35 * TUBE / rk)
        vs.append((rk * math.sin(a_p), 0.0, -rk * math.cos(a_p)))
        # connect base -> cap1 -> cap2 -> pole
        r1 = tip_idx
        r2 = tip_idx + seg
        for q in range(seg):
            qn = (q + 1) % seg
            if end_idx == 0:
                fs.append((base_ring + qn, base_ring + q, r1 + q, r1 + qn))
                fs.append((r1 + qn, r1 + q, r2 + q, r2 + qn))
                fs.append((r2 + qn, r2 + q, pole))
            else:
                fs.append((base_ring + q, base_ring + qn, r1 + qn, r1 + q))
                fs.append((r1 + q, r1 + qn, r2 + qn, r2 + q))
                fs.append((r2 + q, r2 + qn, pole))
    m = bpy.data.meshes.new(f"ring_m_{k}")
    m.from_pydata(vs, [], fs)
    m.update()
    o = bpy.data.objects.new(f"ring_{k}", m)
    sc.collection.objects.link(o)
    m.materials.append(make_ring_mat(k))
    for pl in m.polygons:
        pl.use_smooth = True
    o["glow"] = 0.08
    return o


rings = [build_c_ring(k) for k in range(N_RINGS)]


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def update_rings(f):
    t = f / FPS
    t_ret = RET_START / FPS
    t_bloom0 = (TOTAL - int(0.85 * FPS)) / FPS
    for k, o in enumerate(rings):
        o.rotation_euler = (0.0, -float(PHI[f, k]), 0.0)   # matches (sin a, -cos a) orientation
        bt = float(BREAK_T[k])
        if t < bt:
            o.hide_render = False
            dt_h = t - float(LAST_HIT[f, k])
            flash = math.exp(-dt_h / 0.14) if dt_h >= 0 else 0.0
            # active inner ring glows slightly brighter so viewer's eye locks on target!
            is_act = (k == int(ACT[f]))
            o["glow"] = (0.32 if is_act else 0.10) + 2.4 * flash
            sc_pulse = 1.0 + 0.015 * flash
            o.scale = (sc_pulse, sc_pulse, sc_pulse)
        elif t >= t_bloom0:
            # Smooth staggered re-bloom back to exact frame-0 pose
            stagger = k * 0.025
            u = min(1.0, max(0.0, (t - t_bloom0 - stagger) / 0.55))
            if u <= 0.005:
                o.hide_render = True
            else:
                o.hide_render = False
                # spring pop into place
                s = u + 0.08 * math.sin(u * math.pi) * (1 - u)
                o.scale = (s, s, s)
                o["glow"] = (0.32 if k == 0 else 0.10) + 1.2 * (1 - u)
        else:
            o.hide_render = True


def update_points(f):
    t = f / FPS
    # 1. Hero orb + smooth 4x sub-frame interpolated neon comet ribbon (zero separated beads!)
    cur_ring = min(int(ACT[f]), N_RINGS - 1)
    u_reset = ease((t - (TOTAL / FPS - 0.55)) / 0.50)
    orb_col = PAL[cur_ring] * (1 - u_reset) + GOLD * u_reset

    # Taper tail cleanly near frame 0 and end so no stray trail pokes outside ring 0 on frame 0
    tail_env = min(ease(t / 0.30), 1.0 - ease((t - (TOTAL / FPS - 0.40)) / 0.35))
    n_frames_back = 18
    sub = 4
    n_tail = 1 + n_frames_back * sub
    fracs = np.linspace(0.0, n_frames_back * tail_env, n_tail)
    f_arr = np.clip(f - fracs, 0.0, TOTAL - 1.0001)
    i0 = f_arr.astype(int)
    i1 = np.minimum(i0 + 1, TOTAL - 1)
    w = (f_arr - i0)[:, None]
    tail_p = POS[i0] * (1 - w) + POS[i1] * w

    co_tail = np.zeros((n_tail, 3), np.float32)
    co_tail[:, 0] = tail_p[:, 0]
    co_tail[:, 1] = np.linspace(-0.005, 0.035, n_tail)
    co_tail[:, 2] = tail_p[:, 1]
    u = np.linspace(0, 1, n_tail)
    rad_tail = np.r_[BALL_R, BALL_R * 0.84 * (1 - u[1:]) ** 1.35 * (0.2 + 0.8 * tail_env)].astype(np.float32)
    col_tail = np.ones((n_tail, 4), np.float32)
    col_tail[0, :3] = orb_col * 0.65 + np.array([1.0, 0.96, 0.85], np.float32) * 0.35
    col_tail[1:, :3] = orb_col
    glow_tail = np.r_[1.45, 2.0 * (1 - u[1:]) ** 1.5].astype(np.float32)
    met_tail = np.zeros(n_tail, np.float32); met_tail[0] = 0.35

    # 2. Active shattering shards + impact sparks
    q = t - SH_T
    alive = (q >= 0.0) & (q < SH_LIFE)
    # also wrap any shards that straddle end->start (none if SH_T + SH_LIFE < DUR, keep clean!)
    if alive.any():
        qa = q[alive]
        drag = (1.0 - np.exp(-2.1 * qa)) / 2.1
        sx = SH_X[alive] + SH_VX[alive] * drag
        sz = SH_Z[alive] + SH_VZ[alive] * drag - 0.85 * qa * qa
        # slight z-depth spread for 3D luxury parallax
        sy = np.sin(SH_K[alive] * 1.7 + np.arange(alive.sum()) * 0.37) * 0.10 * qa
        fade = np.clip(1.0 - qa / SH_LIFE[alive], 0.0, 1.0)
        co_sh = np.stack([sx, sy, sz], 1).astype(np.float32)
        rad_sh = (SH_R[alive] * (fade ** 0.55)).astype(np.float32)
        sc_rgb = PAL[SH_K[alive]]
        # mix half gold, half jewel color
        is_gold = (np.arange(alive.sum()) % 3 == 0)[:, None]
        sc_rgb = np.where(is_gold, GOLD, sc_rgb)
        col_sh = np.ones((len(co_sh), 4), np.float32)
        col_sh[:, :3] = sc_rgb
        glow_sh = (0.45 + 2.3 * (fade ** 1.1)).astype(np.float32)
        met_sh = np.where(is_gold[:, 0], 0.95, 0.25).astype(np.float32)

        co = np.concatenate([co_tail, co_sh])
        rad = np.concatenate([rad_tail, rad_sh])
        col = np.concatenate([col_tail, col_sh])
        glow = np.concatenate([glow_tail, glow_sh])
        met = np.concatenate([met_tail, met_sh])
    else:
        co, rad, col, glow, met = co_tail, rad_tail, col_tail, glow_tail, met_tail

    mesh.clear_geometry()
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", rad)
    mesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.ravel())
    mesh.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", glow)
    mesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", met)
    mesh.update()


# --- Studio Wall, HDRI, Lights & Camera (matching 88chimes signature luxury look) ---------------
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
area((0.4, -6.5, 1.5), (0, 0, 0), 5.6, 440)           # big front light card for luxury gold reflections
area((3.0, -2.6, 0.6), (0, 0, 0), 1.4, 95, (0.80, 0.88, 1.0))
area((0, 1.6, 3.6), (0, 0, 0.2), 4.5, 180, (1.0, 0.88, 0.96))

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 85; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
cam.shift_y = 0.072                                    # generous sky gap between counter and top outer ring
WIDE = 2.24 / 0.86


def set_cam(f):
    t = f / FPS
    sb = float(SINCE_BREAK[f])
    k = int(LAST_B_RING[f])
    pulse = math.exp(-sb / 0.35) if (k >= 0 and sb < 2.0) else 0.0
    # Backdrop subtly pulses with the shattered ring's jewel color
    if k >= 0:
        u_reset = ease((t - (TOTAL / FPS - 0.55)) / 0.50)
        c_ = WALL0 * (1 - 0.35 * pulse * (1 - u_reset)) + PAL[k] * (0.35 * pulse * (1 - u_reset) * 0.55)
    else:
        c_ = WALL0
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)
    # Gentle zoom punch on each ring break + seamless return
    sh = 0.008 * pulse * (1.8 if k == N_RINGS - 1 else 1.0)
    dist = WIDE * cam.lens / 36 * (1 - 0.025 * pulse)
    co.location = (sh * math.sin(t * 73), -dist, -0.02 + sh * math.cos(t * 89))
    co.rotation_euler = (math.pi / 2, 0, 0)


r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1440, 2560, int(pct)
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
    update_rings(f); update_points(f); set_cam(f)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    if k % 25 == 0 or "," in frames:
        print("frame", f, round(time.time() - t0, 1), "s", flush=True)
print("DONE", flush=True)
