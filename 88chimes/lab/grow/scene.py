"""Growing ball inside brushed gold ring -> 100% prism shatter -> swirl loop (Blender 4.5 Cycles).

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
R_RING = float(d["r_ring"])
R0 = float(d["r0"])
POS = d["pos"]
RAD = d["rad"]
PCT = d["pct"]
HITS = d["hits"]
T_FULL = float(d["t_full"])
T_BURST = float(d["t_burst"])
BURST_DUR = float(d["burst_dur"])
P_X0, P_Y0, P_Z0 = d["p_x0"], d["p_y0"], d["p_z0"]
P_VX, P_VY, P_VZ = d["p_vx"], d["p_vy"], d["p_vz"]
P_R, P_HUE = d["p_r"], d["p_hue"]
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ = d["sp_vx"], d["sp_vz"]
SP_R, SP_LIFE = d["sp_r"], d["sp_life"]
TOTAL = len(POS)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)

HEX = ["ffc21a", "ff8624", "ff4848", "ff2b84", "d438f0", "883dff", "3a6bff", "10b8ff", "16e5c8", "ffe066"]


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


PAL = np.array([lin(h) for h in HEX], np.float32)
GOLD = np.array([1.0, 0.65, 0.18], np.float32)


def ramp(u):
    u = np.clip(u, 0.0, 0.9999) * (len(PAL) - 1)
    k = u.astype(int)
    w = (u - k)[..., None] if np.ndim(u) else (u - k)
    return PAL[k] * (1 - w) + PAL[np.minimum(k + 1, len(PAL) - 1)] * w


# Precompute per-frame time since last hit
HIT_T = HITS[:, 0] if len(HITS) else np.zeros(0)
SINCE_HIT = np.full(TOTAL, 9.0, np.float32)
for f in range(TOTAL):
    t = f / FPS
    k = int(np.searchsorted(HIT_T, t, side="right")) - 1
    if k >= 0:
        SINCE_HIT[f] = t - float(HIT_T[k])


# --- Brushed Gold Ring (glows warm/hot under 90-100% pressure!) ---------------------------------
ring_mat = bpy.data.materials.new("gold_ring")
ring_mat.use_nodes = True
rnt = ring_mat.node_tree
rb = rnt.nodes["Principled BSDF"]
rb.inputs["Base Color"].default_value = (1.0, 0.63, 0.20, 1.0)
rb.inputs["Metallic"].default_value = 1.0
rb.inputs["Roughness"].default_value = 0.15
rb.inputs["Emission Color"].default_value = (1.0, 0.72, 0.28, 1.0)
at_rg = rnt.nodes.new("ShaderNodeAttribute"); at_rg.attribute_type = "OBJECT"; at_rg.attribute_name = "glow"
rnt.links.new(at_rg.outputs["Fac"], rb.inputs["Emission Strength"])

tube = 0.036
steps, seg = 300, 36
vs, fs = [], []
for i in range(steps):
    a = 2 * math.pi * i / steps
    for q in range(seg):
        b_ = 2 * math.pi * q / seg
        rr = R_RING + tube + tube * math.cos(b_)
        vs.append((rr * math.sin(a), 1.85 * tube * math.sin(b_), -rr * math.cos(a)))
for i in range(steps):
    inxt = (i + 1) % steps
    for q in range(seg):
        p0, p1 = i * seg + q, i * seg + (q + 1) % seg
        q0, q1 = inxt * seg + q, inxt * seg + (q + 1) % seg
        fs.append((p0, p1, q1, q0))
rm = bpy.data.meshes.new("ring_m"); rm.from_pydata(vs, [], fs); rm.update()
ring_obj = bpy.data.objects.new("ring", rm); sc.collection.objects.link(ring_obj)
rm.materials.append(ring_mat)
for pl in rm.polygons:
    pl.use_smooth = True
ring_obj["glow"] = 0.0

# --- Point Cloud (hero growing marble + prism shatter particles + impact sparks) ----------------
pt_mat = bpy.data.materials.new("pts")
pt_mat.use_nodes = True
pnt = pt_mat.node_tree
pb = pnt.nodes["Principled BSDF"]
pb.inputs["Roughness"].default_value = 0.12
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


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def update_scene(f):
    t = f / FPS
    pct = float(PCT[f])
    u_pct = (pct - 1.0) / 99.0
    sh_hit = math.exp(-float(SINCE_HIT[f]) / 0.11) if SINCE_HIT[f] < 1.0 else 0.0

    # Ring strain glow + radial thrum
    if t < T_BURST:
        strain = ease((pct - 80.0) / 20.0)
        hold_pulse = ease((t - T_FULL) / max(0.05, T_BURST - T_FULL)) if t >= T_FULL else 0.0
        ring_obj["glow"] = 0.08 + 0.55 * sh_hit + 1.8 * strain + 2.5 * hold_pulse
        r_sc = 1.0 + 0.008 * sh_hit + 0.018 * hold_pulse * math.sin(t * 95)
        ring_obj.scale = (r_sc, r_sc, r_sc)
    else:
        tb = t - T_BURST
        ring_obj["glow"] = 3.2 * math.exp(-tb / 0.25) + 0.08
        r_sc = 1.0 + 0.055 * math.exp(-tb / 0.18) * math.cos(tb * 28)
        ring_obj.scale = (r_sc, r_sc, r_sc)

    P_co, P_rad, P_col, P_glow, P_met = [], [], [], [], []

    if t < T_BURST:
        # Hero growing glossy jewel sphere (rich color + crisp studio specular highlights, never washed out!)
        cur_col = GOLD * (1 - u_pct * 0.90) + ramp(u_pct * 0.88) * (u_pct * 0.90)
        if t >= T_FULL:
            hp = ease((t - T_FULL) / max(0.05, T_BURST - T_FULL))
            cur_col = cur_col * (1 - 0.28 * hp) + np.array([1.0, 0.95, 0.82], np.float32) * (0.28 * hp)
        P_co.append(np.array([[POS[f, 0], 0.0, POS[f, 1]]], np.float32))
        P_rad.append(np.array([RAD[f]], np.float32))
        deep_col = cur_col * (1.0 - 0.38 * (u_pct ** 1.2))
        P_col.append(np.array([[*deep_col, 1.0]], np.float32))
        hold_g = 0.22 * ease((t - T_FULL) / max(0.05, T_BURST - T_FULL)) if t >= T_FULL else 0.0
        P_glow.append(np.array([0.06 + 0.12 * sh_hit + 0.08 * (u_pct ** 1.5) + hold_g], np.float32))
        P_met.append(np.array([0.85 * (1 - u_pct * 0.50)], np.float32))

        # Smooth 4x sub-frame interpolated trail while marble is small/medium
        if RAD[f] < 0.55:
            t_fade = max(0.0, 1.0 - RAD[f] / 0.55) * ease(t / 0.22)
            if t_fade > 0.02:
                n_fb, sub = 10, 4
                nt_ = n_fb * sub
                fracs = np.linspace(0.25, n_fb, nt_)
                fa = np.clip(f - fracs, 0.0, TOTAL - 1.0001)
                i0 = fa.astype(int); i1 = np.minimum(i0 + 1, TOTAL - 1); w = (fa - i0)[:, None]
                tp = POS[i0] * (1 - w) + POS[i1] * w
                u_t = np.linspace(0, 1, nt_)
                co_t = np.zeros((nt_, 3), np.float32)
                co_t[:, 0], co_t[:, 1], co_t[:, 2] = tp[:, 0], 0.03 + 0.04 * u_t, tp[:, 1]
                P_co.append(co_t)
                P_rad.append((RAD[f] * 0.78 * (1 - u_t) ** 1.35 * t_fade).astype(np.float32))
                ct = np.ones((nt_, 4), np.float32); ct[:, :3] = cur_col
                P_col.append(ct)
                P_glow.append((1.15 * (1 - u_t) ** 1.5 * t_fade).astype(np.float32))
                P_met.append(np.zeros(nt_, np.float32))
    else:
        # 100% PRISM SHATTER -> VORTEX SWIRL BACK INTO 1% MARBLE AT (POS[0], R0)!
        tb = t - T_BURST
        u_b = min(1.0, tb / max(0.1, BURST_DUR))
        # Phase 1 (0..0.48): radiant outward explosion; Phase 2 (0.48..0.95): spiral vortex pull to POS[0]!
        drag = (1.0 - np.exp(-2.6 * tb)) / 2.6
        ex = P_X0 + P_VX * drag
        ey = P_Y0 + P_VY * drag
        ez = P_Z0 + P_VZ * drag
        pull = ease((u_b - 0.36) / 0.56)
        if pull > 0.0:
            # Swirl around target POS[0] as it pulls inward!
            dx, dz = ex - POS[0, 0], ez - POS[0, 1]
            ang_sw = pull * 3.8 * (1.0 + 0.35 * P_HUE)
            cs, sn = np.cos(ang_sw), np.sin(ang_sw)
            rx = dx * cs - dz * sn
            rz = dx * sn + dz * cs
            ex = POS[0, 0] + rx * (1 - pull)
            ez = POS[0, 1] + rz * (1 - pull)
            ey = ey * (1 - pull)
        # Shrink particles gracefully to 0 right as the fresh 1% marble pops in!
        pscale = (1.0 - ease((u_b - 0.78) / 0.20))
        if pscale > 0.02:
            P_co.append(np.stack([ex, ey, ez], 1).astype(np.float32))
            P_rad.append((P_R * pscale * (1.0 + 0.25 * math.exp(-tb / 0.15))).astype(np.float32))
            c_p = np.ones((len(ex), 4), np.float32)
            c_p[:, :3] = ramp(P_HUE) * (1 - pull * 0.85) + GOLD * (pull * 0.85)
            P_col.append(c_p)
            P_glow.append(np.full(len(ex), 1.8 * (1 - 0.5 * u_b) + 0.6, np.float32))
            P_met.append(np.full(len(ex), 0.35 + 0.55 * pull, np.float32))

        # Fresh 1% gold marble blooms in during final 26% so frame TOTAL-1 matches frame 0!
        regrow = ease((u_b - 0.72) / 0.26)
        if regrow > 0.01:
            pop_s = regrow + 0.12 * math.sin(regrow * math.pi) * (1 - regrow)
            P_co.append(np.array([[POS[0, 0], 0.0, POS[0, 1]]], np.float32))
            P_rad.append(np.array([R0 * pop_s], np.float32))
            P_col.append(np.array([[*GOLD, 1.0]], np.float32))
            P_glow.append(np.array([0.28 + 1.1 * (1 - regrow)], np.float32))
            P_met.append(np.array([0.85], np.float32))

    # Impact sparks
    q = t - SP_T
    alive = (q >= 0.0) & (q < SP_LIFE)
    if alive.any():
        qa = q[alive]
        drg = (1 - np.exp(-2.8 * qa)) / 2.8
        sx = SP_X[alive] + SP_VX[alive] * drg
        sz = SP_Z[alive] + SP_VZ[alive] * drg - 0.8 * qa * qa
        sy = np.full(len(sx), -0.04, np.float32)
        fade = np.clip(1 - qa / SP_LIFE[alive], 0, 1)
        P_co.append(np.stack([sx, sy, sz], 1).astype(np.float32))
        P_rad.append((SP_R[alive] * fade ** 0.6).astype(np.float32))
        sc_ = np.ones((len(sx), 4), np.float32); sc_[:, :3] = GOLD * 0.5 + ramp(np.full(len(sx), u_pct * 0.85)) * 0.5
        P_col.append(sc_)
        P_glow.append((2.4 * fade).astype(np.float32))
        P_met.append(np.zeros(len(sx), np.float32))

    co = np.concatenate(P_co)
    rad = np.concatenate(P_rad)
    col = np.concatenate(P_col)
    glow = np.concatenate(P_glow)
    met = np.concatenate(P_met)
    mesh.clear_geometry()
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", rad)
    mesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.ravel())
    mesh.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", glow)
    mesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", met)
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
mp.inputs["Scale"].default_value = (0.30, 0.22, 1)
wn.links.new(tc.outputs["Object"], mp.inputs[0]); wn.links.new(mp.outputs[0], gr.inputs[0]); wn.links.new(gr.outputs["Fac"], rp.inputs[0])
WALL0 = np.array(lin("1e245c"), float)
rp.color_ramp.elements[0].color = (*lin("04050e"), 1)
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
area((0.4, -6.5, 1.5), (0, 0, 0), 5.5, 430)
area((3.0, -2.6, 0.6), (0, 0, 0), 1.4, 95, (0.80, 0.88, 1.0))
area((0, 1.6, 3.6), (0, 0, 0.2), 4.5, 180, (1.0, 0.86, 0.95))

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 85; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
cam.shift_y = 0.045
WIDE = 2.0 / 0.845


def set_cam(f):
    t = f / FPS
    u_pct = (float(PCT[f]) - 1.0) / 99.0
    # Subtle room tint warms as ball grows, resets seamlessly during burst
    if t < T_BURST:
        tint = 0.25 * (u_pct ** 1.3)
        c_ = WALL0 * (1 - tint) + ramp(u_pct * 0.85) * tint * 0.65
    else:
        tb = t - T_BURST
        flash = math.exp(-tb / 0.28)
        c_ = WALL0 * (1 - 0.35 * flash) + np.array([0.85, 0.72, 1.0]) * (0.35 * flash * 0.55)
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)

    push = ease((t - 2.0) / max(1.0, T_FULL - 2.0)) * (1 - ease((t - T_BURST) / 1.2))
    dist = WIDE * cam.lens / 36 * (1 - 0.04 * push)
    sh = 0.0
    if T_FULL - 1.5 < t < T_BURST:
        sh = 0.008 * ease((t - T_FULL + 1.5) / 1.7)
    elif t >= T_BURST:
        sh = 0.020 * math.exp(-7 * (t - T_BURST))
    co.location = (sh * math.sin(t * 79), -dist, -0.02 + sh * math.cos(t * 97))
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
