"""You and your best friend: two glowing jewel marbles (rose + sky) in brushed gold Cycles studio.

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
R_ARENA = float(d["r_arena"])
R_ORB = float(d["r_orb"])
POS_A, POS_B = d["pos_a"], d["pos_b"]
CAGE_C = d["cage_c"]
CAGE_R = float(d["cage_r"])
CAGE_SC = d["cage_scale"]
CAGE_SH = d["cage_shake"]
CAGE_CR = d["cage_crack"]
T_SHAT, T_CATCH, T_HEART = float(d["t_shatter"]), float(d["t_catch"]), float(d["t_heart"])
PT_T, PT_X, PT_Z = d["pt_t"], d["pt_x"], d["pt_z"]
PT_VX, PT_VZ = d["pt_vx"], d["pt_vz"]
PT_R, PT_LIFE, PT_C = d["pt_r"], d["pt_life"], d["pt_c"]
TOTAL = len(POS_A)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


GOLD = np.array([1.0, 0.65, 0.18], np.float32)
ROSE = np.array(lin("ff447a"), np.float32)
SKY = np.array(lin("1ad1ff"), np.float32)
WARM = np.array(lin("ffe8a6"), np.float32)
COLS = np.stack([GOLD, ROSE, SKY, WARM])

# --- Outer Brushed Gold Arena Ring + Inner Trapping Gold Cage Ring ------------------------------
def make_ring_mat(name, col, em_col):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.15
    b.inputs["Emission Color"].default_value = (*em_col, 1.0)
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "OBJECT"; at.attribute_name = "glow"
    nt.links.new(at.outputs["Fac"], b.inputs["Emission Strength"])
    return m


def make_torus_mesh(name, radius, tube, steps=260, seg=32, mat=None):
    vs, fs = [], []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        for q in range(seg):
            b_ = 2 * math.pi * q / seg
            rr = radius + tube * math.cos(b_)
            vs.append((rr * math.sin(a), 1.8 * tube * math.sin(b_), -rr * math.cos(a)))
    for i in range(steps):
        inxt = (i + 1) % steps
        for q in range(seg):
            p0, p1 = i * seg + q, i * seg + (q + 1) % seg
            q0, q1 = inxt * seg + q, inxt * seg + (q + 1) % seg
            fs.append((p0, p1, q1, q0))
    m = bpy.data.meshes.new(name); m.from_pydata(vs, [], fs); m.update()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o)
    m.materials.append(mat)
    for pl in m.polygons:
        pl.use_smooth = True
    o["glow"] = 0.08
    return o


arena_mat = make_ring_mat("arena_gold", GOLD, (1.0, 0.72, 0.35))
cage_mat = make_ring_mat("cage_gold", GOLD, (1.0, 0.45, 0.25))
arena_obj = make_torus_mesh("arena", R_ARENA + 0.036, 0.036, 300, 36, arena_mat)
cage_obj = make_torus_mesh("cage", CAGE_R, 0.022, 160, 28, cage_mat)
cage_obj.location = (float(CAGE_C[0]), 0.0, float(CAGE_C[1]))

# --- Point Cloud (Rose + Sky orbs, twin ribbons, shards, catch burst, heart halo) ---------------
pt_mat = bpy.data.materials.new("pts"); pt_mat.use_nodes = True
pnt = pt_mat.node_tree; pb = pnt.nodes["Principled BSDF"]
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


def update_scene(f):
    t = f / FPS
    # Cage visibility, shake, and glowing cracks
    cs = float(CAGE_SC[f])
    if cs <= 0.01:
        cage_obj.hide_render = True
    else:
        cage_obj.hide_render = False
        sh = float(CAGE_SH[f])
        cage_obj.location = (float(CAGE_C[0]) + 0.03 * sh, 0.0, float(CAGE_C[1]) + 0.015 * sh)
        cage_obj.scale = (cs, cs, cs)
        cage_obj["glow"] = 0.15 + 0.85 * float(CAGE_CR[f]) + 2.5 * abs(sh)

    # Arena subtle warm pulse on shatter, catch, heart bloom
    pulse = 0.0
    for te in (T_SHAT, T_CATCH, T_HEART):
        if 0 <= t - te < 1.2:
            pulse = max(pulse, math.exp(-(t - te) / 0.35))
    arena_obj["glow"] = 0.08 + 1.1 * pulse

    # Twin hero orbs + silky 4x sub-frame interpolated liquid-light ribbons (even during fast ram/dive!)
    n_fb, sub = 22, 4
    n_tail = 1 + n_fb * sub
    fracs = np.linspace(0.0, n_fb, n_tail)
    f_arr = (f - fracs) % TOTAL
    i0 = f_arr.astype(int)
    i1 = (i0 + 1) % TOTAL
    w = (f_arr - i0)[:, None]
    u = np.linspace(0, 1, n_tail)
    P_co, P_rad, P_col, P_glow, P_met = [], [], [], [], []
    for (pos_arr, base_col, y_off) in ((POS_A, ROSE, -0.01), (POS_B, SKY, 0.01)):
        tp = pos_arr[i0] * (1 - w) + pos_arr[i1] * w
        co_t = np.zeros((n_tail, 3), np.float32)
        co_t[:, 0] = tp[:, 0]
        co_t[:, 1] = y_off + np.linspace(0.0, 0.055, n_tail)
        co_t[:, 2] = tp[:, 1]
        rad_t = np.r_[R_ORB, R_ORB * 0.84 * (1 - u[1:]) ** 1.35].astype(np.float32)
        col_t = np.ones((n_tail, 4), np.float32)
        col_t[0, :3] = base_col * 0.72 + WARM * 0.28
        col_t[1:, :3] = base_col
        glow_t = np.r_[1.35 + 0.8 * pulse, 1.9 * (1 - u[1:]) ** 1.55].astype(np.float32)
        met_t = np.zeros(n_tail, np.float32); met_t[0] = 0.30
        P_co.append(co_t); P_rad.append(rad_t); P_col.append(col_t); P_glow.append(glow_t); P_met.append(met_t)

    # Sparks, shattered gold cage shards, heart halo bloom (with circular wrap for seamless loop!)
    q = (t - PT_T) % (TOTAL / FPS)
    alive = (q >= 0.0) & (q < PT_LIFE) & ((t >= PT_T) | (t < 1.2))
    if alive.any():
        qa = q[alive]
        drg = (1 - np.exp(-2.0 * qa)) / 2.0
        sx = PT_X[alive] + PT_VX[alive] * drg
        sz = PT_Z[alive] + PT_VZ[alive] * drg - 0.55 * qa * qa
        sy = np.sin(np.arange(alive.sum()) * 0.73) * 0.08 * qa
        fade = np.clip(1 - qa / PT_LIFE[alive], 0, 1)
        P_co.append(np.stack([sx, sy, sz], 1).astype(np.float32))
        P_rad.append((PT_R[alive] * fade ** 0.55).astype(np.float32))
        c_p = np.ones((len(sx), 4), np.float32); c_p[:, :3] = COLS[PT_C[alive]]
        P_col.append(c_p)
        P_glow.append((0.6 + 2.2 * fade).astype(np.float32))
        P_met.append(np.where(PT_C[alive] == 0, 0.92, 0.25).astype(np.float32))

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
mp.inputs["Scale"].default_value = (0.30, 0.22, 1)
wn.links.new(tc.outputs["Object"], mp.inputs[0]); wn.links.new(mp.outputs[0], gr.inputs[0]); wn.links.new(gr.outputs["Fac"], rp.inputs[0])
WALL0 = np.array(lin("1e2256"), float)
rp.color_ramp.elements[0].color = (*lin("05060f"), 1)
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
    sh = 0.0
    tint = np.zeros(3)
    for (te, col, amp) in ((T_SHAT, GOLD, 0.016), (T_CATCH, SKY, 0.012), (T_HEART, ROSE, 0.008)):
        if 0 <= t - te < 0.9:
            p = math.exp(-(t - te) / 0.28)
            sh = max(sh, amp * p)
            tint += col * (0.28 * p)
    c_ = WALL0 * (1 - min(0.4, tint.max())) + tint * 0.45
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)
    dist = WIDE * cam.lens / 36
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
