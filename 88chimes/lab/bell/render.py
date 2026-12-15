"""Build the bell scene and render frames from simulate.py's data (Blender 4.5, Cycles OptiX).

    blender.exe -b --python render.py -- <data_dir> <out_dir> <percent> <samples> <first:last | f,f,f>
"""
import math
import os
import sys

import bpy
import numpy as np

REPO = r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily"
sys.path.insert(0, REPO + r"\marble")
sys.path.insert(0, REPO + r"\88chimes\lab\bell")
import cycles_gpu  # noqa: E402
import timeline as tl  # noqa: E402

data, out, pct, spp, which = sys.argv[sys.argv.index("--") + 1:][:5]
V = np.load(os.path.join(data, "verts.npy"), mmap_mode="r")
F = np.load(os.path.join(data, "faces.npy"))
BALL = np.load(os.path.join(data, "ball.npy"))
DROPS = np.load(os.path.join(data, "drops.npy"))
BALL_R = .25

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)
sc.render.engine = "CYCLES"


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m, m.node_tree, b


def obj(name, mesh, material, smooth=True):
    o = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(o)
    mesh.materials.append(material)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    return o


# --- bell ---------------------------------------------------------------------------------------
gold, _, gold_bsdf = mat("gold", Base_Color=(1.0, .56, .13, 1), Metallic=1.0, Roughness=.13)
me = bpy.data.meshes.new("bell")
me.from_pydata(V[0].tolist(), [], F.tolist())
bell = obj("bell", me, gold)

# --- ball: glossy red with cream swirls -----------------------------------------------------------
candy, nt, bsdf = mat("candy", Roughness=.07, Coat_Weight=1.0, Coat_Roughness=.03)
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Object"], sep.inputs[0])


def math_node(op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


ang = math_node("ARCTAN2", sep.outputs[1], sep.outputs[0])
twist = math_node("ADD", math_node("MULTIPLY", ang, 3.0), math_node("MULTIPLY", sep.outputs[2], 9.0 / (BALL_R / .25)))
wave = math_node("SINE", twist)
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .485, .515
ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = lin("C8102E"), lin("FFF4E6")
nt.links.new(math_node("ADD", math_node("MULTIPLY", wave, .5), .5), ramp.inputs[0])
nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=BALL_R)
ball = bpy.context.object
ball.data.materials.append(candy)
bpy.ops.object.shade_smooth()

drops = []
for i in range(DROPS.shape[1]):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1)
    d = bpy.context.object
    d.data.materials.append(gold)
    bpy.ops.object.shade_smooth()
    drops.append(d)

# --- pedestal with a bevelled edge, seamless backdrop ------------------------------------------------
stone, _, _ = mat("stone", Base_Color=lin("F3EDE4"), Roughness=.32)
trim, _, _ = mat("trim", Base_Color=(1.0, .62, .20, 1), Metallic=1.0, Roughness=.2)


def lathe(name, pts, material, seg=160):
    vs, fs = [], []
    for r, z in pts:
        vs += [(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)]
    n = len(pts)
    for i in range(n - 1):
        fs += [(i * seg + k, (i + 1) * seg + k, (i + 1) * seg + (k + 1) % seg, i * seg + (k + 1) % seg) for k in range(seg)]
    m = bpy.data.meshes.new(name)
    m.from_pydata(vs, [], fs)
    return obj(name, m, material)


PR = 1.03
b = .045
lathe("pedestal", [(0.001, 0), (PR - b, 0)] + [(PR - b + b * math.sin(a), -b + b * math.cos(a)) for a in np.linspace(.2, math.pi / 2, 8)]
      + [(PR, -.30), (PR, -3)], stone)
lathe("trim", [(PR + .001, -.145), (PR + .016, -.15), (PR + .018, -.17), (PR + .016, -.19), (PR + .001, -.195)], trim)

wall, wnt, wb = mat("wall", Roughness=.85)
wtc = wnt.nodes.new("ShaderNodeTexCoord")
wsep = wnt.nodes.new("ShaderNodeSeparateXYZ")
wr = wnt.nodes.new("ShaderNodeValToRGB")
wnt.links.new(wtc.outputs["Window"], wsep.inputs[0])
wnt.links.new(wsep.outputs[1], wr.inputs[0])
wr.color_ramp.elements[0].color, wr.color_ramp.elements[1].color = lin("2E8C93"), lin("0F4E63")
wnt.links.new(wr.outputs[0], wb.inputs["Base Color"])
me_w = bpy.data.meshes.new("wall")
me_w.from_pydata([(-9, 3.2, -6), (9, 3.2, -6), (9, 3.2, 9), (-9, 3.2, 9)], [], [(0, 1, 2, 3)])
wall_o = obj("wall", me_w, wall, False)
wall_o.visible_glossy = False            # gold mirrors the studio, not the teal wall (it went green)

# --- big live percentage on the wall, cleanly above the ball's highest apex -------------------------
cream, _, _ = mat("digits", Base_Color=lin("FFF3DC"), Roughness=.5, Emission_Color=lin("FFF3DC"), Emission_Strength=.55)
font = bpy.data.fonts.load(os.path.join(data, "digits.ttf"))      # make_font.py
digits = {}
for p in range(0, 101, 10):
    cu = bpy.data.curves.new(f"p{p}", "FONT")
    cu.body, cu.font, cu.size, cu.extrude = f"{p}%", font, .88 if p == 100 else .98, .05
    cu.bevel_depth, cu.bevel_resolution = .012, 2
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    o = bpy.data.objects.new(f"p{p}", cu)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = (0, 2.9, 2.78)
    o.visible_glossy = False
    cu.materials.append(cream)
    sc.collection.objects.link(o)
    digits[p] = o

# --- light: studio HDRI for the metal, big soft key, warm rim -------------------------------------------
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(r"\\wsl.localhost\Ubuntu\home\lm1\hdri\ph\studio_small_09_2k.exr")
w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
w.node_tree.nodes["Background"].inputs[1].default_value = .8


def area(loc, size, power, color, target=(0, 0, .6)):
    li = bpy.data.lights.new("a", "AREA")
    li.size, li.energy, li.color = size, power, color
    o = bpy.data.objects.new("a", li)
    o.location = loc
    from mathutils import Vector
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


area((-3.2, -3.4, 4.6), 2.6, 330, (1, .95, .88))
area((3.6, -1.4, 2.6), 1.6, 110, (.75, .90, 1))
area((0, 1.2, 5.0), 1.6, 130, (1, .9, .75))

cam = bpy.data.cameras.new("cam")
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
cam.lens, cam.sensor_fit, cam.sensor_width = 64, "VERTICAL", 36
cam.sensor_height = 36
from mathutils import Vector  # noqa: E402
CAM, AIM = Vector((0, -8.5, 2.35)), Vector((0, 0, 1.48))

r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1440, 2560, int(pct)
r.use_persistent_data = True
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
r.image_settings.compression = 15
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = .25
cy = sc.cycles
cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = int(spp), True, .03
cy.use_denoising, cy.denoiser = True, "OPTIX"
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 6, 2, 5, 2
cy.caustics_reflective = cy.caustics_refractive = False
cy.sample_clamp_indirect = 4
cy.seed = 3

frames = range(int(which.split(":")[0]), int(which.split(":")[1]) + 1) if ":" in which else [int(x) for x in which.split(",")]
os.makedirs(out, exist_ok=True)
HIT_SHAKE = float(os.environ.get("SHAKE_FROM", str(int(round(tl.T_SPLAT * tl.FPS)) + 7)))
for f in frames:
    path = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        continue
    me.vertices.foreach_set("co", np.ascontiguousarray(V[f]).ravel())
    me.update()
    x, y, z, _, p = BALL[f]
    # subtle finish shift: crisp hard gold (0.12) -> soft satin rubbery gold (0.20) -> molten glossy gold puddle (0.06)
    gold_bsdf.inputs["Roughness"].default_value = .06 if int(p) == 100 else (.12 + .09 * (int(p) / 90.0))
    ball.location = (x, y, z)
    u = f / len(V) * 2 * math.pi                         # whole turns over the loop
    ball.rotation_euler = (u * 2, .5, u * 5)
    for d, (dx, dy, dz, dr) in zip(drops, DROPS[f]):
        d.hide_render = bool(dr < 1e-4)
        d.location, d.scale = (dx, dy, dz), (dr, dr, dr * .8)
    for k, o in digits.items():
        o.hide_render = k != int(p)
        since = f - next((g for g in range(f, -1, -1) if int(BALL[g][4]) != int(p)), -99)
        o.scale = (1 + .16 * math.exp(-since / 5),) * 3 if since < 60 else (1, 1, 1)
    sh = Vector((0, 0, 0))
    ts = (f - HIT_SHAKE) / 60
    if HIT_SHAKE > 0 and 0 <= ts < .6:
        sh = Vector((.022 * math.sin(60 * ts), 0, .042 * math.sin(47 * ts))) * math.exp(-7.5 * ts)
    co.location = CAM + sh
    co.rotation_euler = (AIM - CAM).to_track_quat("-Z", "Y").to_euler()
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
