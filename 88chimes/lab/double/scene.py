"""Doubling balls: build the scene and render frames (Blender 4.5, Cycles OptiX).

    blender.exe -b --factory-startup --python scene.py -- <sim.npz> <out_dir> <percent> <samples> <frames>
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
X, R, GEN, N, HUE = d["x"], d["r"], d["gen"], d["n"], d["hue"]
FPS, FULL, HOLD, DRAIN = int(d["fps"]), float(d["full"]), float(d["hold"]), float(d["drain"])
SIM_END = len(N)
TAIL = int(0.75 * FPS)                        # doors shut, the new gold ball grows
TOTAL = SIM_END + TAIL
GATE = 0.50
T_OPEN = FULL + HOLD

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

# balls: mesh vertices -> point cloud (Cycles draws points as perfect spheres)
MAXN = X.shape[1]
mesh = bpy.data.meshes.new("balls")
obj = bpy.data.objects.new("balls", mesh)
sc.collection.objects.link(obj)
ng = bpy.data.node_groups.new("pts", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
m2p = ng.nodes.new("GeometryNodeMeshToPoints")
ra = ng.nodes.new("GeometryNodeInputNamedAttribute"); ra.data_type = "FLOAT"; ra.inputs["Name"].default_value = "rad"
sm = ng.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = ball
ng.links.new(gi.outputs[0], m2p.inputs["Mesh"])
ng.links.new(ra.outputs["Attribute"], m2p.inputs["Radius"])
ng.links.new(m2p.outputs[0], sm.inputs[0])
ng.links.new(sm.outputs[0], go.inputs[0])
obj.modifiers.new("pts", "NODES").node_group = ng


def set_balls(f):
    if f < SIM_END:
        n = int(N[f])
        p, r, g, hu = X[f, :n], R[f, :n], GEN[f, :n], HUE[f, :n]
        keep = p[:, 1] > -3.2
        p, r, g, hu = p[keep], r[keep], g[keep], hu[keep]
    else:
        u = (f - SIM_END + 1) / TAIL
        u = min(1.0, max(0.0, (u - 0.35) / 0.55))
        s = 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2 if u > 0 else 0.0    # grows with a small overshoot
        p, r, g, hu = X[0, :1], R[0, :1] * max(s, 0.0), GEN[0, :1], HUE[0, :1]
        if s <= 0.01:
            p, r, g, hu = p[:0], r[:0], g[:0], hu[:0]
    mesh.clear_geometry()
    n = len(p)
    if n:
        mesh.vertices.add(n)
        co = np.zeros((n, 3), np.float32)
        co[:, 0], co[:, 2] = p[:, 0], p[:, 1]
        mesh.vertices.foreach_set("co", co.ravel())
        mesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", r.astype(np.float32))
        c = np.ones((n, 4), np.float32)
        c[:, :3] = colours(hu, g)
        mesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
        mesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", (g == 0).astype(np.float32) * 0.9)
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


arc("ring", GATE + 0.004, 2 * math.pi - GATE - 0.004)
doors = []
for side in (1, -1):
    e = bpy.data.objects.new(f"hinge{side}", None); sc.collection.objects.link(e)
    h = 1.034
    e.location = (side * h * math.sin(GATE), 0, -h * math.cos(GATE))
    dr = arc(f"door{side}", 0.004 * side, (GATE - 0.004) * side)
    dr.parent = e
    dr.matrix_parent_inverse = e.matrix_basis.inverted()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.056, location=e.location, segments=64, ring_count=32)
    c = bpy.context.object; c.scale = (1, 1.25, 1); c.data.materials.append(gold)
    bpy.ops.object.shade_smooth()
    doors.append((side, e))


def set_doors(f):
    t = f / FPS
    a = 0.0
    if t > T_OPEN - 0.05:
        u = t - (T_OPEN - 0.05)
        a = 2.15 * (1 - math.exp(-9 * u) * math.cos(13 * u))          # swing open, settle
    close = (SIM_END + 0.10 * TAIL) / FPS
    if t > close - 0.28:
        u = min(1.0, (t - close + 0.28) / 0.28)
        a *= 1 - u * u * (3 - 2 * u)
    for side, e in doors:
        e.rotation_euler = (0, -side * a, 0)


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


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def set_cam(f):
    t = f / FPS
    push = ease((t - 2.0) / (FULL - 2.0)) * (1 - ease((t - T_OPEN - 0.2) / 2.0))
    dist = WIDE * cam.lens / 36 * (1 - 0.035 * push)
    sh = 0.0
    if FULL - 1.2 < t < T_OPEN:                      # a tremble while it is bursting full
        sh = 0.0045 * ease((t - FULL + 1.2) / 1.4)
    if T_OPEN <= t < T_OPEN + 0.5:
        sh = 0.014 * math.exp(-8 * (t - T_OPEN))
    co.location = (sh * math.sin(t * 71), -dist, -0.02 + sh * math.sin(t * 93 + 1))
    co.rotation_euler = (math.pi / 2, 0, 0)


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
