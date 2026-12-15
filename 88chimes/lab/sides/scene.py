"""Every bounce, it loses a side (24 -> 3): crisp morphing brushed-gold N-gon + emerald/gold orb (Blender 4.5).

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
N_START = int(d["n_start"])
R_POLY = float(d["r_poly"])
BALL_R = float(d["ball_r"])
TUBE = float(d["tube"])
T_SHAT = float(d["t_shatter"])
RET_START = int(d["ret_start"])
POS = d["pos"]
N_SIDES = d["n_sides"]
ROT = d["rot"]
HITS = d["hits"]
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ = d["sp_vx"], d["sp_vz"]
SP_R, SP_LIFE, SP_C = d["sp_r"], d["sp_life"], d["sp_c"]
TOTAL = len(POS)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


GOLD = np.array([1.0, 0.65, 0.18], np.float32)
EMERALD = np.array(lin("14f0a8"), np.float32)
CYAN = np.array(lin("1ad8ff"), np.float32)
CORAL = np.array(lin("ff4868"), np.float32)

HIT_T = HITS[:, 0] if len(HITS) else np.zeros(0)
SINCE_HIT = np.full(TOTAL, 9.0, np.float32)
for f in range(TOTAL):
    t = f / FPS
    k = int(np.searchsorted(HIT_T, t, side="right")) - 1
    if k >= 0:
        SINCE_HIT[f] = t - float(HIT_T[k])

# --- Pre-build crisp brushed-gold 3D bevelled N-gon frames for N = 3..24! -----------------------
poly_mat = bpy.data.materials.new("gold_poly"); poly_mat.use_nodes = True
pnt_p = poly_mat.node_tree; pb_p = pnt_p.nodes["Principled BSDF"]
pb_p.inputs["Base Color"].default_value = (1.0, 0.65, 0.20, 1.0)
pb_p.inputs["Metallic"].default_value = 1.0
pb_p.inputs["Roughness"].default_value = 0.14
pb_p.inputs["Emission Color"].default_value = (0.35, 1.0, 0.78, 1.0)
at_pg = pnt_p.nodes.new("ShaderNodeAttribute"); at_pg.attribute_type = "OBJECT"; at_pg.attribute_name = "glow"
pnt_p.links.new(at_pg.outputs["Fac"], pb_p.inputs["Emission Strength"])


def build_ngon_mesh(n):
    """Exact regular N-gon brushed gold tube frame with gleaming spheres at each vertex corner."""
    ang = np.arange(n) * (2.0 * math.pi / n)
    pts = np.stack([R_POLY * np.sin(ang), -R_POLY * np.cos(ang)], 1)
    vs, fs = [], []
    seg = 20
    # Smooth cylinder tube for each edge
    for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        e = p1 - p0
        L_e = math.hypot(e[0], e[1])
        ux, uz = e[0] / L_e, e[1] / L_e
        nx, nz = -uz, ux
        base = len(vs)
        for step_k, p in enumerate((p0, p1)):
            for q in range(seg):
                b_ = 2 * math.pi * q / seg
                cx = p[0] + TUBE * math.cos(b_) * nx
                cy = 1.75 * TUBE * math.sin(b_)
                cz = p[1] + TUBE * math.cos(b_) * nz
                vs.append((cx, cy, cz))
        for q in range(seg):
            qn = (q + 1) % seg
            fs.append((base + q, base + qn, base + seg + qn, base + seg + q))
    # Rounded corner beads at each vertex so corners join cleanly!
    u_s, v_s = 12, 8
    r_c = TUBE * 1.15
    for i in range(n):
        px, pz = pts[i]
        base = len(vs)
        for iv in range(v_s + 1):
            phi = math.pi * iv / v_s
            for iu in range(u_s):
                th = 2 * math.pi * iu / u_s
                vs.append((px + r_c * math.sin(phi) * math.cos(th),
                           1.45 * r_c * math.sin(phi) * math.sin(th),
                           pz + r_c * math.cos(phi)))
        for iv in range(v_s):
            for iu in range(u_s):
                iun = (iu + 1) % u_s
                p00 = base + iv * u_s + iu
                p01 = base + iv * u_s + iun
                p10 = base + (iv + 1) * u_s + iu
                p11 = base + (iv + 1) * u_s + iun
                fs.append((p00, p01, p11, p10))
    m = bpy.data.meshes.new(f"ngon_{n}"); m.from_pydata(vs, [], fs); m.update()
    o = bpy.data.objects.new(f"ngon_{n}", m); sc.collection.objects.link(o)
    m.materials.append(poly_mat)
    for pl in m.polygons:
        pl.use_smooth = True
    o["glow"] = 0.08
    o.hide_render = True
    return o


polys = {n: build_ngon_mesh(n) for n in range(3, N_START + 1)}

# --- Point Cloud (hero jewel orb + silky 4x comet ribbon + impact sparks + shatter shards) ------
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

pmesh = bpy.data.meshes.new("pts")
pt_obj = bpy.data.objects.new("pts", pmesh)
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
    cur_n = int(N_SIDES[f])
    sh = math.exp(-float(SINCE_HIT[f]) / 0.14) if SINCE_HIT[f] < 1.0 else 0.0
    t_bloom0 = (RET_START + int(0.45 * (TOTAL - RET_START))) / FPS

    for n, o in polys.items():
        if n == cur_n and cur_n > 0:
            o.hide_render = False
            o.rotation_euler = (0.0, -float(ROT[f]), 0.0)
            if t >= t_bloom0 and n == N_START:
                u = min(1.0, (t - t_bloom0) / max(0.1, TOTAL / FPS - t_bloom0 - 0.05))
                s = u + 0.09 * math.sin(u * math.pi) * (1 - u)
                o.scale = (s, s, s)
                o["glow"] = 0.08 + 1.4 * (1 - u)
            else:
                s = 1.0 + 0.022 * sh
                o.scale = (s, s, s)
                o["glow"] = 0.10 + (0.65 if cur_n <= 5 else 0.15) + 2.2 * sh
        else:
            o.hide_render = True

    # Orb color shifts emerald -> electric cyan -> hot coral on triangle -> emerald seamlessly!
    prog = (N_START - max(3, cur_n)) / (N_START - 3) if cur_n > 0 else 1.0
    u_reset = ease((t - (TOTAL / FPS - 0.55)) / 0.50)
    orb_col = (EMERALD * (1 - prog) + CORAL * prog) * (1 - u_reset) + EMERALD * u_reset

    # Silky 4x sub-frame interpolated neon ribbon
    tail_env = min(ease(t / 0.25), 1.0 - ease((t - (TOTAL / FPS - 0.35)) / 0.30))
    n_fb, sub = 16, 4
    n_tail = 1 + n_fb * sub
    fracs = np.linspace(0.0, n_fb * tail_env, n_tail)
    fa = np.clip(f - fracs, 0.0, TOTAL - 1.0001)
    i0 = fa.astype(int); i1 = np.minimum(i0 + 1, TOTAL - 1); w = (fa - i0)[:, None]
    tp = POS[i0] * (1 - w) + POS[i1] * w
    u = np.linspace(0, 1, n_tail)

    P_co = [np.stack([tp[:, 0], np.linspace(-0.005, 0.04, n_tail), tp[:, 1]], 1).astype(np.float32)]
    P_rad = [np.r_[BALL_R, BALL_R * 0.84 * (1 - u[1:]) ** 1.35 * (0.2 + 0.8 * tail_env)].astype(np.float32)]
    ct = np.ones((n_tail, 4), np.float32)
    ct[0, :3] = orb_col * 0.7 + np.array([1.0, 0.98, 0.90], np.float32) * 0.3
    ct[1:, :3] = orb_col
    P_col = [ct]
    P_glow = [np.r_[1.35 + 0.8 * sh, 1.9 * (1 - u[1:]) ** 1.5].astype(np.float32)]
    mt = np.zeros(n_tail, np.float32); mt[0] = 0.30
    P_met = [mt]

    # Sparks & triangle shatter shards
    q = t - SP_T
    alive = (q >= 0.0) & (q < SP_LIFE)
    if alive.any():
        qa = q[alive]
        drg = (1 - np.exp(-2.1 * qa)) / 2.1
        sx = SP_X[alive] + SP_VX[alive] * drg
        sz = SP_Z[alive] + SP_VZ[alive] * drg - 0.75 * qa * qa
        sy = np.sin(np.arange(alive.sum()) * 0.61) * 0.09 * qa
        fade = np.clip(1 - qa / SP_LIFE[alive], 0, 1)
        P_co.append(np.stack([sx, sy, sz], 1).astype(np.float32))
        P_rad.append((SP_R[alive] * fade ** 0.55).astype(np.float32))
        cp = np.ones((len(sx), 4), np.float32)
        cp[:, :3] = np.where((SP_C[alive] == 0)[:, None], GOLD, orb_col)
        P_col.append(cp)
        P_glow.append((0.6 + 2.2 * fade).astype(np.float32))
        P_met.append(np.where(SP_C[alive] == 0, 0.95, 0.25).astype(np.float32))

    co = np.concatenate(P_co)
    pmesh.clear_geometry()
    pmesh.vertices.add(len(co))
    pmesh.vertices.foreach_set("co", co.ravel())
    pmesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_rad))
    pmesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(P_col).ravel())
    pmesh.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_glow))
    pmesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_met))
    pmesh.update()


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
WALL0 = np.array(lin("132d40"), float)   # deep luxury emerald-midnight backdrop (distinct palette!)
rp.color_ramp.elements[0].color = (*lin("03080d"), 1)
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
area((3.0, -2.6, 0.6), (0, 0, 0), 1.4, 95, (0.80, 1.0, 0.92))
area((0, 1.6, 3.6), (0, 0, 0.2), 4.5, 180, (1.0, 0.92, 0.85))

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 85; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
cam.shift_y = 0.065
WIDE = 2.16 / 0.85


def set_cam(f):
    t = f / FPS
    fl = math.exp(-(t - T_SHAT) / 0.30) if 0 <= t - T_SHAT < 1.5 else 0.0
    c_ = WALL0 * (1 - 0.38 * fl) + GOLD * (0.38 * fl * 0.55)
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)
    sh = 0.018 * fl
    dist = WIDE * cam.lens / 36 * (1 - 0.03 * fl)
    co.location = (sh * math.sin(t * 73), -dist, -0.02 + sh * math.cos(t * 89))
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
