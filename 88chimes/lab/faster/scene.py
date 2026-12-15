"""The ball that gets faster until it sings: scene and frames (Blender 4.5, Cycles OptiX).

    blender.exe -b --factory-startup --python scene.py -- <m.npz> <out_dir> <percent> <samples> <frames>
    frames: "0-700" (skips finished ones), or "0,120,450" for stills
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu  # noqa: E402

simf, out, pct, spp, frames = sys.argv[sys.argv.index("--") + 1:][:5]
d = np.load(simf)
PH, RATE, ENV, NOTE, FPS, PEGS = d["phase"], d["rate"], d["env"], d["note"], int(d["fps"]), int(d["pegs"])
SINCE, IDX, STARTS, FREQS = d["since"], d["idx"], d["starts"], d["freqs"]
TOTAL = len(PH)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)

# the whole colour range; the first ball is gold, and each split halves its share of the range
HEX = ["ffc21a", "ff8a1f", "ff4d3d", "ff2e7e", "e03bd0", "8f3dff", "3f5bff", "159bff", "0fd0e0", "2fe3a0"]


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


PAL = np.array([lin(h) for h in HEX], np.float32)
GOLD = np.array([1.0, 0.66, 0.16], np.float32)


def colours(h, g):
    u = np.clip(h, 0, 1) * (len(PAL) - 1)
    k = np.clip(u.astype(int), 0, len(PAL) - 2); w = (u - k)[:, None]
    c = PAL[k] * (1 - w) + PAL[k + 1] * w
    c[g == 0] = GOLD
    return c


def principled(name, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m, b


gold, _ = principled("gold", Base_Color=(1.0, 0.62, 0.20, 1), Metallic=1.0, Roughness=0.16)
ball, bb = principled("ball", Roughness=0.22)
bb.inputs["Coat Weight"].default_value = 1.0
bb.inputs["Coat Roughness"].default_value = 0.04
nt = ball.node_tree
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"
nt.links.new(at.outputs["Color"], bb.inputs["Base Color"])
nt.links.new(at.outputs["Color"], bb.inputs["Emission Color"])
bb.inputs["Emission Strength"].default_value = 0.22      # keeps the colours rich inside the pile
me_ = nt.nodes.new("ShaderNodeAttribute"); me_.attribute_name = "metal"
nt.links.new(me_.outputs["Fac"], bb.inputs["Metallic"])

# the ball and its comet tail: one point cloud, the tail is light
mesh = bpy.data.meshes.new("balls"); obj = bpy.data.objects.new("balls", mesh); sc.collection.objects.link(obj)
ng = bpy.data.node_groups.new("pts", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
m2p = ng.nodes.new("GeometryNodeMeshToPoints")
ra = ng.nodes.new("GeometryNodeInputNamedAttribute"); ra.data_type = "FLOAT"; ra.inputs["Name"].default_value = "rad"
sm = ng.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = ball
ng.links.new(gi.outputs[0], m2p.inputs["Mesh"]); ng.links.new(ra.outputs["Attribute"], m2p.inputs["Radius"])
ng.links.new(m2p.outputs[0], sm.inputs[0]); ng.links.new(sm.outputs[0], go.inputs[0])
obj.modifiers.new("pts", "NODES").node_group = ng
em_ = nt.nodes.new("ShaderNodeAttribute"); em_.attribute_name = "glow"
nt.links.new(em_.outputs["Fac"], bb.inputs["Emission Strength"])
RB, BR = 0.80, 0.105                                  # path radius, ball radius


NEAR = {262: 0.02, 294: 0.19, 330: 0.36, 349: 0.60, 392: 0.86}       # gold, coral, magenta, blue, aqua


def ramp(h):
    u = float(np.clip(h, 0, 1)) * (len(PAL) - 1); k = min(int(u), len(PAL) - 2)
    return PAL[k] * (1 - (u - k)) + PAL[k + 1] * (u - k)


def hue_of(f):
    """Colour follows the pitch: gold while slow, round the whole range as it speeds up."""
    near = NEAR       # melody: one colour per note
    if NOTE[f] > 0:
        return near[min(near, key=lambda k: abs(k - NOTE[f]))]
    return float(np.clip(np.log2(RATE[f] / 3.0) / np.log2(300 / 3.0), 0, 1))


def lobes(f):
    k = {262: 4, 294: 5, 330: 6, 349: 7, 392: 8}
    return k[min(k, key=lambda q: abs(q - (NOTE[f] or 262)))]


SPARK = []                                            # every note throws sparks off the ring of light
_r = np.random.default_rng(11)
for k, t0 in enumerate(STARTS):
    big = k == len(STARTS) - 1
    n_ = 420 if big else 110
    a_ = _r.uniform(0, 2 * math.pi, n_)
    sp = _r.uniform(0.7, 2.3, n_) * (1.35 if big else 1.0)
    SPARK.append((float(t0), a_, sp, _r.uniform(-0.6, 0.6, n_), _r.uniform(0.008, 0.019, n_), _r.uniform(0.55, 1.25, n_) * (1.5 if big else 1),
                  _r.uniform(-0.04, 0.04, n_), min(NEAR, key=lambda q: abs(q - FREQS[k]))))


def sparks(f):
    P, Rr, C = [], [], []
    for t0, a_, sp, side, rr, life, dh, note in SPARK:
        q = f / FPS - t0
        if not 0 <= q < 1.9:
            continue
        drag = (1 - np.exp(-2.2 * q)) / 2.2
        vx = sp * np.sin(a_) + side * np.cos(a_); vz = -sp * np.cos(a_) + side * np.sin(a_)
        p = np.stack([RB * np.sin(a_) + vx * drag, np.full(len(a_), -0.13), -RB * np.cos(a_) + vz * drag - 0.55 * q * q], 1)
        u = np.clip(1 - q / life, 0, 1)
        keep = u > 0.02
        P.append(p[keep]); Rr.append((rr * u ** 0.6)[keep])
        C.append(np.stack([ramp(NEAR[note] + x) for x in dh[keep]]) if keep.any() else np.zeros((0, 3)))
    if not P:
        return np.zeros((0, 3)), np.zeros(0), np.zeros((0, 3))
    return np.concatenate(P), np.concatenate(Rr), np.concatenate(C)


def set_balls(f):
    w = RATE[f] / PEGS                                # laps per second
    th = 2 * math.pi * PH[f] / PEGS
    length = min(1.0, w * 0.085)                      # share of the ring the tail covers
    n = max(2, int(900 * length))
    s = np.arange(n) / 900.0                          # laps behind the ball
    full = min(1.0, max(0.0, (w - 3.0) / 11.0)); full = full * full * (3 - 2 * full)        # above ~10 laps/s the eye sees a closed ring
    fade = np.clip(1 - s / max(length, 1e-3), 0, 1) ** 1.4 * (1 - full) + full
    a = th - 2 * math.pi * s
    wob = np.zeros(n)
    if full > 0.5:                                    # the ring of light vibrates like a string: more waves, higher note
        amp = 0.016 * full if NOTE[f] == 0 else 0.11 * math.exp(-SINCE[f] / 0.38) * ENV[f] + 0.012
        wob = amp * np.sin(lobes(f) * a + math.pi / 2) * math.cos(2 * math.pi * 7.5 * f / FPS)
    RR = RB * (1 + wob)
    co = np.zeros((n + 1, 3), np.float32)
    co[1:, 0], co[1:, 2] = RR * np.sin(a), -RR * np.cos(a)
    co[0] = (RR[0] * math.sin(th), 0, -RR[0] * math.cos(th))
    breathe = 0.65 + 0.35 * ENV[f]
    rad = np.r_[BR * (1 - 0.72 * full), np.maximum(0.004, BR * 0.80 * fade ** 0.7 * (1 - 0.50 * full) * breathe)]
    h = hue_of(f)
    hv = np.clip(h - s * 0.55 * (1 - full) + full * 0.10 * np.sin(a * 2 + f * 0.05), 0, 1)
    u = hv * (len(PAL) - 1); kk = np.clip(u.astype(int), 0, len(PAL) - 2); ww = (u - kk)[:, None]
    c = PAL[kk] * (1 - ww) + PAL[kk + 1] * ww
    col = np.ones((n + 1, 4), np.float32); col[1:, :3] = c; col[0, :3] = GOLD * (1 - full) + c[0] * full
    kick = 1 + 0.9 * math.exp(-SINCE[f] / 0.12)
    glow = np.r_[0.15 + 1.3 * full, (0.40 + 1.25 * full) * fade * breathe * kick]
    met = np.zeros(n + 1, np.float32); met[0] = 0.9 * (1 - full)
    sp_, sr_, sc_ = sparks(f)
    if len(sp_):
        co = np.concatenate([co, sp_.astype(np.float32)]); rad = np.r_[rad, sr_]
        col = np.concatenate([col, np.c_[sc_, np.ones(len(sc_))].astype(np.float32)])
        glow = np.r_[glow, np.full(len(sp_), 2.6)]; met = np.r_[met, np.zeros(len(sp_), np.float32)]
    mesh.clear_geometry(); mesh.vertices.add(len(co)); mesh.vertices.foreach_set("co", co.ravel())
    mesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", rad.astype(np.float32))
    mesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.astype(np.float32).ravel())
    mesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", met.astype(np.float32))
    mesh.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", glow.astype(np.float32))
    mesh.update()


def arc(name, a0, a1, tube=0.034, steps=320, seg=40):
    """A round gold tube from angle a0 to a1 (0 = bottom, going right) whose inside edge is at radius 1."""
    k = max(10, int(steps * abs(a1 - a0) / (2 * math.pi)))
    vs, fs = [], []
    for i in range(k + 1):
        a = a0 + (a1 - a0) * i / k
        for q in range(seg):
            b_ = 2 * math.pi * q / seg
            rr = 1.0 + tube + tube * math.cos(b_)
            vs.append((rr * math.sin(a), 1.9 * tube * math.sin(b_), -rr * math.cos(a)))
    for i in range(k):
        for q in range(seg):
            p0, p1 = i * seg + q, i * seg + (q + 1) % seg
            fs.append((p0, p1, p1 + seg, p0 + seg))
    fs += [tuple(range(seg)), tuple(k * seg + q for q in reversed(range(seg)))]
    m = bpy.data.meshes.new(name); m.from_pydata(vs, [], fs); m.update()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o)
    m.materials.append(gold)
    for pl in m.polygons:
        pl.use_smooth = len(pl.vertices) == 4
    return o


arc("ring", 0.0, 2 * math.pi)
pegs = []
for q in range(PEGS):                                 # 12 little chime pegs, each lights up when it is struck
    a = 2 * math.pi * q / PEGS
    pm = gold.copy(); pm.name = f"peg{q}"
    pb = pm.node_tree.nodes["Principled BSDF"]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.046, segments=48, ring_count=24, location=(0.955 * math.sin(a), 0, -0.955 * math.cos(a)))
    o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(pm)
    pegs.append((o, pb))


def set_doors(f):
    ph = PH[f]
    for q, (o, pb) in enumerate(pegs):
        last = math.floor((ph - q) / PEGS + 1e-6) * PEGS + q          # last time this peg was struck, in hits
        dt = (ph - last) / max(RATE[f], 1e-6)
        g_ = math.exp(-dt / 0.16)
        h = hue_of(f); u = h * (len(PAL) - 1); kk = min(int(u), len(PAL) - 2)
        c = PAL[kk] * (1 - (u - kk)) + PAL[kk + 1] * (u - kk)
        pb.inputs["Emission Color"].default_value = (*[float(v) for v in c], 1)
        pb.inputs["Emission Strength"].default_value = 3.2 * g_ * (0.5 + 0.5 * ENV[f])
        o.scale = (1 + 0.28 * g_,) * 3


# backdrop: a deep blue-violet wall with a soft glow behind the ring
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3.0, 0), rotation=(math.pi / 2, 0, 0))
wall = bpy.context.object
wm = bpy.data.materials.new("wall"); wm.use_nodes = True
wn = wm.node_tree; wn.nodes.clear()
oo = wn.nodes.new("ShaderNodeOutputMaterial"); em = wn.nodes.new("ShaderNodeEmission")
tc = wn.nodes.new("ShaderNodeTexCoord"); mp = wn.nodes.new("ShaderNodeMapping"); gr = wn.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
rp = wn.nodes.new("ShaderNodeValToRGB")
mp.inputs["Scale"].default_value = (0.30, 0.22, 1)
wn.links.new(tc.outputs["Object"], mp.inputs[0]); wn.links.new(mp.outputs[0], gr.inputs[0]); wn.links.new(gr.outputs["Fac"], rp.inputs[0])
rp.color_ramp.elements[0].color = (*lin("05060f"), 1); rp.color_ramp.elements[1].color = (*lin("20265c"), 1)
rp.color_ramp.interpolation = "EASE"
wn.links.new(rp.outputs[0], em.inputs[0]); wn.links.new(em.outputs[0], oo.inputs[0])
wall.data.materials.append(wm)

# light: studio HDRI for reflections (hidden from the camera by the wall) and two softboxes
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(r"\\wsl.localhost\Ubuntu\home\lm1\hdri\ph\studio_small_09_2k.exr")
w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
w.node_tree.nodes["Background"].inputs[1].default_value = 0.55


def area(loc, target, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
    v = np.array(target) - np.array(loc)
    from mathutils import Vector
    o.rotation_euler = Vector(v).to_track_quat("-Z", "Y").to_euler()


area((-2.6, -3.2, 3.2), (0, 0, 0), 2.4, 230)
area((0.4, -6.5, 1.5), (0, 0, 0), 5.5, 420)            # big front card: what the gold reflects
area((3.0, -2.6, 0.6), (0, 0, 0), 1.4, 90, (0.80, 0.86, 1.0))
area((0, 1.6, 3.6), (0, 0, 0.2), 4.5, 170, (1.0, 0.86, 0.95))

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 85; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
WIDE = 2.0 / 0.845                                   # the ring's inner width is 88.5 % of the frame


WALL0 = np.array(lin("20265c"))


def set_cam(f):
    on = 0.0 if IDX[f] < 0 else 0.15 + 0.19 * math.exp(-SINCE[f] / 0.34)      # the room takes the note's colour
    c_ = WALL0 * (1 - on) + ramp(hue_of(f)) * on * 0.55
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)
    fast = min(1.0, max(0.0, np.log2(RATE[f] / 20) / 4))
    dist = WIDE * cam.lens / 36 * (1 - 0.03 * fast)
    co.location = (0, -dist, -0.02); co.rotation_euler = (math.pi / 2, 0, 0)


cam.shift_y = 0.045                                  # ring a little below the middle: text above it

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
import time
t0 = time.time()
for k, f in enumerate(todo):
    path = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        continue
    set_balls(f); set_doors(f); set_cam(f)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    if k % 20 == 0 or "," in frames:
        print("frame", f, round(time.time() - t0, 1), "s", flush=True)
print("DONE", flush=True)
