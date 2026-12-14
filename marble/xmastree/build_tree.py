"""Christmas-tree bells (88chimes template idea, v2 2026-12-13). The user's idea: "a marble that
drops down around a Christmas tree in a circle and hits the branches and that makes the notes …
extremely high definition tree". Demo 1 (a Poly Haven fir sapling, the ball dipping needle tips)
was rejected: "the tree is like tiny … it just all looks bad". v2 fixes what failed
(88chimes/PLAYBOOK.md):

* a FULL, sheared, cone-shaped Christmas tree built here from real 3D needles (instanced by a
  geometry-nodes group) on whorls of branches with side shoots and twigs, trimmed to a cone like
  a shop-bought tree;
* every note has a visible cause: gold bells with red velvet bows hang on the branch tips in a
  spiral; the ball strikes each one, the bell swings, flares warm and stays softly lit, and its
  branch springs down and back. At the end the whole spiral of struck bells glows;
* the ball starts balanced on a faceted gold star, bounces bell to bell down the tree and drops
  into an open gift box; the camera follows at a distance that shows the tree, then pulls back
  to the whole lit tree in a warm room (Poly Haven christmas_photo_studio_01 HDRI, CC0).

    blender.exe -b --factory-startup --python build_tree.py -- <out.blend> <notes.json>
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # marble/ for cycles_gpu
import cycles_gpu  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT, NOTES = args[0], args[1]
WSL = r"\\wsl.localhost\Ubuntu\home\lm1"
HDRI = WSL + r"\hdri\ph\christmas_photo_studio_01_4k.exr"     # CC0: warm room, fireplace, bookshelves
TEX = WSL + r"\textures\ph"
FPS = 60
rng = np.random.default_rng(1225)

# ---------------------------------------------------------------- tree shape (metres)
Z_BOT, Z_TOP, R_BASE = 0.28, 2.16, 0.78       # foliage from 28 cm up to 2.16 m, 1.56 m wide at the base
MARBLE_R = 0.016                              # 3.2 cm glass marble, half a bell's width
G = 2.6                                       # slow-motion gravity: 0.5 s hops ~8 cm high, 1 s ~25 cm
HANG = 0.062                                  # ribbon from the branch tip down to the bell's crown (4 cm let
                                              # the ball graze the bows as it came down onto the shoulder)
BELL_LEN = 0.052


def r_env(z):
    """Outer radius of the sheared cone at height z."""
    z = np.clip(z, Z_BOT, Z_TOP)
    return R_BASE * ((Z_TOP - z) / (Z_TOP - Z_BOT)) ** 0.92 + 0.012


def trunk_r(z):
    return 0.034 * (1 - z / 2.25) + 0.004


# ---------------------------------------------------------------- song -> bell spiral
notes = json.load(open(NOTES))["notes"]
times = np.array([n["t"] for n in notes])
gaps = np.diff(times)
# height: long gaps drop further (so a 1 s hop rises less); 1.70 m down to 0.55 m
w = 0.04 + 0.10 * gaps ** 2
hang_z = np.concatenate([[1.70], 1.70 - np.cumsum((1.70 - 0.55) * w / w.sum())])
hang_r = r_env(hang_z) + 0.022                # bells hang just outside the foliage
theta = [math.radians(-35)]
for i, gp in enumerate(gaps):                 # clockwise seen from above; spacing by time, >= 10.5 cm
    d = max(0.105, 0.40 * gp)
    theta.append(theta[-1] - d / ((hang_r[i] + hang_r[i + 1]) / 2))
theta = np.array(theta)
print(f"spiral: {abs(theta[-1] - theta[0]) / (2 * math.pi):.2f} turns, {len(notes)} bells")
HANGS = [Vector((hang_r[k] * math.cos(theta[k]), hang_r[k] * math.sin(theta[k]), hang_z[k])) for k in range(len(notes))]
OUTS = [Vector((math.cos(a), math.sin(a), 0)) for a in theta]


def contact(k):
    """Ball centre when it strikes bell k: on the bell's upper outer shoulder."""
    crown = HANGS[k] - Vector((0, 0, HANG + 0.016))
    n = (OUTS[k] * 1.3 + Vector((0, 0, 0.7))).normalized()     # well outside the bow above it
    return crown + n * (0.021 + MARBLE_R)


CONTACTS = [contact(k) for k in range(len(notes))]

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cycles_gpu.enable(sc)
sc.render.resolution_x, sc.render.resolution_y = 1440, 2560
sc.render.fps = FPS
sc.cycles.samples = 160
sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, 0.01
sc.cycles.use_denoising, sc.cycles.denoiser = True, "OPENIMAGEDENOISE"
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 10, 3
sc.cycles.glossy_bounces, sc.cycles.transmission_bounces = 4, 8
sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.cycles.sample_clamp_indirect = 6.0
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, 0.25


def link(ob):
    sc.collection.objects.link(ob)
    return ob


def principled(name, base, metal=0.0, rough=0.5, **extra):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    for k, v in extra.items():
        b.inputs[k].default_value = v
    return m


def glow_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def scanned_wood(name, asset, scale=1.0, tint=None):
    m = principled(name, (1, 1, 1), rough=0.5)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(kind, cs):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, f"{asset}_{kind}_2k.jpg"), check_existing=True)
        t.image.colorspace_settings.name = cs
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    diff, rough, nor = tex("diff", "sRGB"), tex("rough", "Non-Color"), tex("nor_gl", "Non-Color")
    col = diff.outputs["Color"]
    if tint:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(col, mix.inputs[6])
        col = mix.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.6
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.12
    return m


def mesh_ob(name, verts, faces, mat=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        me.shade_smooth()
    if mat:
        me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me))
    if parent:
        ob.parent = parent
    return ob


def bm_ob(name, bm, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def add_sphere(bm, r, loc, seg=16, scale=(1, 1, 1)):
    m = Matrix.Translation(loc) @ Matrix.Diagonal((*scale, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2 + 1), radius=r, matrix=m)


def empty(name, loc, parent=None):
    e = link(bpy.data.objects.new(name, None))
    e.location = loc
    if parent:
        e.parent = parent
    return e


def torus_verts(R, r, n=24, m=10, center=(0, 0, 0), sq=(1, 1)):
    """A ring standing in the XZ plane (squashed by sq), as verts + quads."""
    vs, fs = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(m):
            b_ = 2 * math.pi * j / m
            x = (R + r * math.cos(b_)) * math.cos(a) * sq[0]
            z = (R + r * math.cos(b_)) * math.sin(a) * sq[1]
            vs.append((x + center[0], r * math.sin(b_) + center[1], z + center[2]))
    for i in range(n):
        for j in range(m):
            fs.append((i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j))
    return vs, fs


# ---------------------------------------------------------------- room
world = bpy.data.worlds.new("Room")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(HDRI)
mapping, coord = wn.new("ShaderNodeMapping"), wn.new("ShaderNodeTexCoord")
WL = world.node_tree.links
WL.new(coord.outputs["Generated"], mapping.inputs["Vector"])
WL.new(mapping.outputs["Vector"], env.inputs["Vector"])
# what the camera sees of the room is dimmer and warmer than the light it gives (a bright white
# stair wall in the HDRI showed behind the tree in the first stills)
lp = wn.new("ShaderNodeLightPath")
dim = wn.new("ShaderNodeMix")
dim.data_type, dim.blend_type = "RGBA", "MULTIPLY"
dim.inputs["Factor"].default_value = 1.0
dim.inputs[7].default_value = (0.42, 0.33, 0.25, 1)
WL.new(env.outputs["Color"], dim.inputs[6])
pick = wn.new("ShaderNodeMix")
pick.data_type = "RGBA"
WL.new(lp.outputs["Is Camera Ray"], pick.inputs["Factor"])
WL.new(env.outputs["Color"], pick.inputs[6])
WL.new(dim.outputs[2], pick.inputs[7])
WL.new(pick.outputs[2], wn["Background"].inputs["Color"])
wn["Background"].inputs["Strength"].default_value = 0.55

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=7)
FLOOR = scanned_wood("Floor Planks", "dark_wood", scale=0.6, tint=(0.55, 0.42, 0.34))
# fade the floor out into the room photo between 1.9 and 3.2 m from the tree: a hard plane edge
# made the tree look like it stood on a big table in the first wide still
fnt = FLOOR.node_tree
f_tc, f_len, f_ramp = fnt.nodes.new("ShaderNodeTexCoord"), fnt.nodes.new("ShaderNodeVectorMath"), fnt.nodes.new("ShaderNodeMapRange")
f_len.operation = "LENGTH"
f_ramp.inputs["From Min"].default_value, f_ramp.inputs["From Max"].default_value = 1.9, 3.2
f_mix, f_tr = fnt.nodes.new("ShaderNodeMixShader"), fnt.nodes.new("ShaderNodeBsdfTransparent")
fnt.links.new(f_tc.outputs["Object"], f_len.inputs[0])
fnt.links.new(f_len.outputs["Value"], f_ramp.inputs["Value"])
fnt.links.new(f_ramp.outputs["Result"], f_mix.inputs["Fac"])
fnt.links.new(fnt.nodes["Principled BSDF"].outputs[0], f_mix.inputs[1])
fnt.links.new(f_tr.outputs[0], f_mix.inputs[2])
fnt.links.new(f_mix.outputs[0], fnt.nodes["Material Output"].inputs["Surface"])
bm_ob("Floor", bm, FLOOR, smooth=False)

# tree skirt: red velvet with soft folds + a cream faux-fur rim
SKIRT = principled("Skirt Plaid", (0.11, 0.004, 0.008), rough=0.85, **{"Sheen Weight": 0.25,   # plain read pink
                   "Sheen Tint": (1.0, 0.45, 0.45, 1)})
FUR = principled("Skirt Fur", (0.60, 0.56, 0.50), rough=0.9, **{"Sheen Weight": 1.0})
# red/black buffalo plaid woven look (like the rug in the room photo): bands in x and y
snt = SKIRT.node_tree
s_tc = snt.nodes.new("ShaderNodeTexCoord")
s_sep = snt.nodes.new("ShaderNodeSeparateXYZ")
snt.links.new(s_tc.outputs["Object"], s_sep.inputs[0])
bands = []
for axis in ("X", "Y"):
    m1 = snt.nodes.new("ShaderNodeMath")
    m1.operation, m1.inputs[1].default_value = "MULTIPLY", 2 * math.pi / 0.11     # 11 cm checks
    snt.links.new(s_sep.outputs[axis], m1.inputs[0])
    m2 = snt.nodes.new("ShaderNodeMath")
    m2.operation = "SINE"
    snt.links.new(m1.outputs[0], m2.inputs[0])
    m3 = snt.nodes.new("ShaderNodeMath")
    m3.operation, m3.inputs[1].default_value = "GREATER_THAN", 0.0
    snt.links.new(m2.outputs[0], m3.inputs[0])
    bands.append(m3)
s_add = snt.nodes.new("ShaderNodeMath")
s_add.operation = "ADD"
snt.links.new(bands[0].outputs[0], s_add.inputs[0])
snt.links.new(bands[1].outputs[0], s_add.inputs[1])
s_ramp = snt.nodes.new("ShaderNodeValToRGB")        # 0 bands: red, 1: dark red, 2: near black
s_ramp.color_ramp.interpolation = "CONSTANT"
s_ramp.color_ramp.elements[0].color = (0.16, 0.006, 0.010, 1)
s_ramp.color_ramp.elements[1].position = 0.70
s_ramp.color_ramp.elements[1].color = (0.010, 0.005, 0.005, 1)
mid = s_ramp.color_ramp.elements.new(0.35)
mid.color = (0.055, 0.004, 0.006, 1)
s_div = snt.nodes.new("ShaderNodeMath")
s_div.operation, s_div.inputs[1].default_value = "DIVIDE", 2.0
snt.links.new(s_add.outputs[0], s_div.inputs[0])
snt.links.new(s_div.outputs[0], s_ramp.inputs["Fac"])
snt.links.new(s_ramp.outputs["Color"], snt.nodes["Principled BSDF"].inputs["Base Color"])
nr, na = 24, 160


def fold(a, u):
    return 0.004 + 0.022 * u ** 1.5 * (0.5 + 0.5 * math.sin(9 * a + 2 * u))


verts, faces = [], []
for i in range(nr + 1):
    u = i / nr
    rr = 0.04 + 0.58 * u
    for j in range(na):
        a = 2 * math.pi * j / na
        verts.append((rr * math.cos(a), rr * math.sin(a), fold(a, u)))
for i in range(nr):
    for j in range(na):
        faces.append((i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j))
mesh_ob("Tree Skirt", verts, faces, SKIRT)
verts, faces = [], []
for j in range(na):
    a = 2 * math.pi * j / na
    for k in range(12):
        b_ = 2 * math.pi * k / 12
        rr = 0.62 + 0.03 * math.cos(b_)
        verts.append((rr * math.cos(a), rr * math.sin(a), fold(a, 1.0) + 0.02 * math.sin(b_) + 0.004))
for j in range(na):
    for k in range(12):
        faces.append((j * 12 + k, j * 12 + (k + 1) % 12, ((j + 1) % na) * 12 + (k + 1) % 12, ((j + 1) % na) * 12 + k))
mesh_ob("Skirt Rim", verts, faces, FUR)

# ---------------------------------------------------------------- branches + needles
BARK = principled("Bark", (0.075, 0.045, 0.028), rough=0.85)
TWIG = principled("Twig", (0.10, 0.075, 0.035), rough=0.75)
UP = np.array([0.0, 0.0, 1.0])


def frame(t):
    s = np.cross(t, UP)
    n = np.linalg.norm(s)
    s = np.array([1.0, 0.0, 0.0]) if n < 1e-6 else s / n
    return s, np.cross(s, t)        # side, local up


def frames(tan):
    s = np.cross(tan, UP)
    n = np.linalg.norm(s, axis=1)
    s[n < 1e-6] = (1.0, 0, 0)
    s /= np.maximum(np.linalg.norm(s, axis=1), 1e-9)[:, None]
    return s, np.cross(s, tan)


class Group:
    """Branches that move together: the static tree, or one bell's branch."""

    def __init__(self, origin):
        self.origin = np.array(origin, float)
        self.polys, self.radii = [], []
        self.n_pos, self.n_dir, self.n_up, self.n_len, self.n_fresh = [], [], [], [], []
        self.sprays = []             # tips of shoots and twigs: where lights and ornaments go


def trim(pts, slack):
    """Cut a polyline where it leaves the sheared cone (shop trees are trimmed to a cone)."""
    r = np.hypot(pts[:, 0], pts[:, 1])
    out = r > r_env(pts[:, 2]) * slack
    return pts[:int(np.argmax(out))] if out.any() else pts


def needles_on(g, pts, density=1.0, length=0.021):
    seg = np.diff(pts, axis=0)
    seglen = np.linalg.norm(seg, axis=1)
    total = seglen.sum()
    if total < 0.008:
        return
    n = int(total / 0.0026 * density)
    s = np.sort(rng.uniform(0.004, total, n))
    cum = np.concatenate([[0], np.cumsum(seglen)])
    idx = np.clip(np.searchsorted(cum, s) - 1, 0, len(seg) - 1)
    u = (s - cum[idx]) / np.maximum(seglen[idx], 1e-9)
    pos = pts[idx] + seg[idx] * u[:, None]
    tan = seg[idx] / np.maximum(seglen[idx], 1e-9)[:, None]
    side, lup = frames(tan)
    to_tip = total - s
    for _ in range(2):                                        # two needles per step, spread around
        phi = rng.uniform(-1.95, 1.95, n)                     # 0 = up, +-90 deg = sideways (flat spray)
        beta = np.radians(rng.normal(52, 11, n))              # forward lean from the twig
        rad = np.cos(phi)[:, None] * lup + np.sin(phi)[:, None] * side
        g.n_pos.append(pos + rng.normal(0, 0.0004, pos.shape))
        g.n_dir.append(np.cos(beta)[:, None] * tan + np.sin(beta)[:, None] * rad)
        g.n_up.append(lup)
        g.n_len.append(length * rng.uniform(0.82, 1.18, n) * np.clip(0.55 + to_tip / 0.035, 0, 1))
        g.n_fresh.append(np.clip(1.15 - to_tip / 0.045, 0, 1) * rng.uniform(0.6, 1.0, n))


def shoot(g, start, d0, tan_parent, length, level):
    """A side shoot (level 1) or twig (level 2) leaving `start` along d0, sweeping forward."""
    steps = 4 if level == 1 else 2
    pts = [start]
    d = d0.copy()
    for _ in range(steps):
        d = d + tan_parent * (0.22 if level == 1 else 0.15)
        d[2] -= 0.05 * length / 0.2
        d = d / np.linalg.norm(d)
        pts.append(pts[-1] + d * length / steps)
    pts = trim(np.array(pts), rng.uniform(0.975, 1.02))
    if len(pts) < 2 or np.linalg.norm(pts[-1] - pts[0]) < 0.01:
        return None
    g.polys.append(pts)
    g.radii.append(np.linspace(0.0026 if level == 1 else 0.0013, 0.0008, len(pts)))
    needles_on(g, pts, density=1.0 if level == 1 else 0.85, length=0.022 if level == 1 else 0.019)
    g.sprays.append(pts[-1])
    return pts


def grow_branch(g, azim, z_base, tip_r, untrimmed=False):
    """A whorl branch from the trunk out to radius tip_r: rises a little, sags, tip turns up."""
    L = tip_r
    s = np.linspace(0, 1, 10)
    a = azim + rng.uniform(-0.06, 0.06) * np.sin(np.pi * s)
    r = trunk_r(z_base) + (tip_r - trunk_r(z_base)) * s
    z = z_base + L * (0.25 * s - 0.45 * s ** 2 + 0.18 * s ** 3)
    up = max(0.0, (z_base - Z_BOT) / (Z_TOP - Z_BOT) - 0.55) / 0.45   # upper branches angle upward
    z = z + L * 0.9 * up * s
    pts = np.stack([r * np.cos(a), r * np.sin(a), z], axis=1)
    if not untrimmed:
        pts = trim(pts, 1.02)
    if len(pts) < 3:
        return
    g.polys.append(pts)
    g.radii.append(np.linspace(min(0.011, 0.004 + 0.012 * L), 0.0018, len(pts)))
    seg = np.diff(pts, axis=0)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(seg, axis=1))])
    total = cum[-1]
    needles_on(g, pts[np.searchsorted(cum, total * 0.55):], density=0.8)   # outer part of the branch
    pos = 0.08 * total
    side_sign = 1
    while pos < total * 0.985:
        k = max(min(np.searchsorted(cum, pos), len(seg)) - 1, 0)
        tan = seg[k] / np.linalg.norm(seg[k])
        p = pts[k] + tan * (pos - cum[k])
        side, lup = frame(tan)
        remain = total - pos
        for sgn in ((side_sign, -side_sign) if rng.random() < 0.35 else (side_sign,)):
            th = np.radians(rng.normal(52, 9))
            d = np.cos(th) * tan + np.sin(th) * sgn * side + rng.uniform(-0.15, 0.35) * lup
            d /= np.linalg.norm(d)
            sp = shoot(g, p, d, tan, min(0.21, 0.5 * remain + 0.035) * rng.uniform(0.75, 1.1), 1)
            if sp is None:
                continue
            sseg = np.diff(sp, axis=0)
            slen = np.linalg.norm(sseg, axis=1)
            scum = np.concatenate([[0], np.cumsum(slen)])
            q = 0.18 * scum[-1]
            tsign = 1
            while q < scum[-1] * 0.92:                       # twigs along the shoot
                kk = max(min(np.searchsorted(scum, q), len(sseg)) - 1, 0)
                st = sseg[kk] / max(slen[kk], 1e-9)
                sp_side, sp_up = frame(st)
                tth = np.radians(rng.normal(55, 10))
                td = np.cos(tth) * st + np.sin(tth) * tsign * sp_side + rng.uniform(-0.1, 0.45) * sp_up
                td /= np.linalg.norm(td)
                shoot(g, sp[kk] + st * (q - scum[kk]), td, st, rng.uniform(0.04, 0.07) * (1.1 - 0.5 * q / scum[-1]), 2)
                q += rng.uniform(0.024, 0.034)
                tsign = -tsign
        side_sign = -side_sign
        pos += rng.uniform(0.028, 0.038)


# bell branches first (each its own group so it can spring), then the tree around them
bell_groups = []
for k in range(len(HANGS)):
    zb = hang_z[k] + 0.02 * hang_r[k]
    gk = Group((trunk_r(zb) * math.cos(theta[k]), trunk_r(zb) * math.sin(theta[k]), zb))
    grow_branch(gk, theta[k], zb, hang_r[k], untrimmed=True)
    bell_groups.append(gk)

static = Group((0, 0, 0))
n_main, tier, z = 0, 0, Z_BOT + 0.02
while z < Z_TOP - 0.05:
    frac = (z - Z_BOT) / (Z_TOP - Z_BOT)
    n = max(5, round(5 + 5 * r_env(z) / R_BASE))       # v2 stills: the top third read sparse
    phase = rng.uniform(0, 2 * math.pi)
    for half, cnt in ((0.0, n), (0.5, max(2, n // 2))):
        zz = z + half * 0.075 + rng.uniform(-0.01, 0.01)
        for i in range(cnt):
            a = phase + half * 0.7 + 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / cnt
            # leave room for the bell branches (they dip; a static branch through them would show)
            if any(abs((a - theta[k] + math.pi) % (2 * math.pi) - math.pi) < 0.20 and abs(zz - hang_z[k]) < 0.06
                   for k in range(len(HANGS))):
                continue
            grow_branch(static, a, zz, r_env(zz - 0.02) * rng.uniform(0.82, 0.94))
            n_main += 1
    z += 0.075 - 0.032 * frac                           # tiers closer together near the top
    tier += 1
# the leader: needles up the top of the trunk and a crown of up-swept shoots under the star
# (first stills showed a bare stick between the top tier and the star)
lead = np.array([(0, 0, zz) for zz in np.linspace(Z_TOP - 0.45, Z_TOP + 0.01, 12)])
needles_on(static, lead, density=1.8, length=0.020)
for zz in np.arange(Z_TOP - 0.42, Z_TOP - 0.015, 0.02):
    e = math.radians(35 + 30 * (zz - (Z_TOP - 0.42)) / 0.42)
    for a in rng.uniform(0, 2 * math.pi, 3):
        d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
        shoot(static, np.array([0.0, 0.0, zz]), d, UP * 0.3, min(0.15, float(r_env(zz)) * 1.4 + 0.03), 1)
print(f"tree: {tier} tiers, {n_main} branches + {len(bell_groups)} bell branches, "
      f"{sum(len(a) for a in static.n_pos)} needles before pruning")

# ---------------------------------------------------------------- marble path
T_FIRST, T_LAST = float(times[0]), float(times[-1])
STAR_C = Vector((0, 0, Z_TOP + 0.075))
STAR_R = 0.125
REST = STAR_C + Vector((0, 0, STAR_R + MARBLE_R - 0.004))          # balanced on the star's top point
T_DROP = math.sqrt(2 * (REST.z - CONTACTS[0].z) / G)
T_TIP = T_FIRST - T_DROP
GIFT_A = theta[-1] - 0.22
GIFT_C = Vector((0.98 * math.cos(GIFT_A), 0.98 * math.sin(GIFT_A), 0))
GIFT_W, GIFT_H = 0.24, 0.17
T_IN = 0.62                                                          # last bell -> into the gift
T_END = T_LAST + 4.0
FRAMES = int(round(T_END * FPS))
sc.frame_start, sc.frame_end = 1, FRAMES


def arc(p0, p1, T, dt):
    """Ballistic in height; around the tree it follows the circle (a straight chord between two
    bells cut up to 5 cm into the foliage and grazed the next bow)."""
    vz = (p1.z - p0.z + 0.5 * G * T * T) / T
    u = dt / T
    a0, a1 = math.atan2(p0.y, p0.x), math.atan2(p1.y, p1.x)
    a1 = a0 + ((a1 - a0 + math.pi) % (2 * math.pi) - math.pi)
    a = a0 + (a1 - a0) * u
    r = math.hypot(p0.x, p0.y) * (1 - u) + math.hypot(p1.x, p1.y) * u
    return Vector((r * math.cos(a), r * math.sin(a), p0.z + vz * dt - 0.5 * G * dt * dt))


def marble_pos(t):
    out0 = Vector((CONTACTS[0].x, CONTACTS[0].y, 0)).normalized()
    if t <= T_TIP - 0.35:
        return REST.copy()
    if t <= T_TIP:                                   # teeters over the point
        u = (t - (T_TIP - 0.35)) / 0.35
        return REST + out0 * 0.006 * u * u - Vector((0, 0, 0.0015 * u * u))
    if t < T_FIRST:                                  # falls to the first bell
        u = (t - T_TIP) / T_DROP
        p0 = REST + out0 * 0.006 - Vector((0, 0, 0.0015))
        h = p0.lerp(CONTACTS[0], 1 - (1 - u) ** 2)    # out early, then straight down beside the bow
        return Vector((h.x, h.y, p0.z - (p0.z - CONTACTS[0].z) * u * u))
    for k in range(len(CONTACTS) - 1):
        if times[k] <= t < times[k + 1]:
            return arc(CONTACTS[k], CONTACTS[k + 1], times[k + 1] - times[k], t - times[k])
    dt = t - T_LAST                                  # last bell: out and down into the open gift
    land = GIFT_C + Vector((0, 0, GIFT_H + MARBLE_R + 0.02))
    if dt <= T_IN:
        return arc(CONTACTS[-1], land, T_IN, dt)
    v_end = (land.z - CONTACTS[-1].z + 0.5 * G * T_IN ** 2) / T_IN - G * T_IN
    dz = v_end * (dt - T_IN) - 0.5 * 9.8 * (dt - T_IN) ** 2
    return Vector((land.x, land.y, max(MARBLE_R + 0.012, land.z + dz)))


PATH = [marble_pos(t) for t in np.arange(0, T_END, 1 / 240)]
kd_path = KDTree(len(PATH))
for i, p in enumerate(PATH):
    kd_path.insert(p, i)
kd_path.balance()
BELL_C = [h - Vector((0, 0, HANG + BELL_LEN * 0.5)) for h in HANGS]
kd_bell = KDTree(len(BELL_C))
for i, p in enumerate(BELL_C):
    kd_bell.insert(p, i)
kd_bell.balance()

# ---------------------------------------------------------------- needle instancing
NEEDLE = principled("Needle", (0.012, 0.050, 0.018), rough=0.38, **{"Specular IOR Level": 0.45,
                    "Coat Weight": 0.25, "Coat Roughness": 0.25})
nt = NEEDLE.node_tree
bsdf = nt.nodes["Principled BSDF"]
attr = nt.nodes.new("ShaderNodeAttribute")
attr.attribute_type, attr.attribute_name = "INSTANCER", "fresh"
oinfo = nt.nodes.new("ShaderNodeObjectInfo")
mixc = nt.nodes.new("ShaderNodeMix")
mixc.data_type = "RGBA"
mixc.inputs[6].default_value = (0.010, 0.040, 0.016, 1)            # deep fir green
mixc.inputs[7].default_value = (0.045, 0.110, 0.030, 1)            # fresh new growth at the tips
nt.links.new(attr.outputs["Fac"], mixc.inputs["Factor"])
hue = nt.nodes.new("ShaderNodeHueSaturation")                     # each needle a touch different
hmath = nt.nodes.new("ShaderNodeMath")
hmath.operation = "MULTIPLY_ADD"
hmath.inputs[1].default_value, hmath.inputs[2].default_value = 0.04, 0.48
nt.links.new(oinfo.outputs["Random"], hmath.inputs[0])
nt.links.new(hmath.outputs[0], hue.inputs["Hue"])
nt.links.new(mixc.outputs[2], hue.inputs["Color"])
nt.links.new(hue.outputs["Color"], bsdf.inputs["Base Color"])
transl = nt.nodes.new("ShaderNodeBsdfTranslucent")                 # light through the needles
transl.inputs["Color"].default_value = (0.05, 0.16, 0.03, 1)
mixs = nt.nodes.new("ShaderNodeMixShader")
mixs.inputs["Fac"].default_value = 0.14
nt.links.new(bsdf.outputs[0], mixs.inputs[1])
nt.links.new(transl.outputs[0], mixs.inputs[2])
nt.links.new(mixs.outputs[0], nt.nodes["Material Output"].inputs["Surface"])

# one needle: 1 unit long along +Z, flat (width X, thickness Y), slightly curved, pointed tip
secs = [(0.0, 0.022, 0.012), (0.08, 0.040, 0.016), (0.45, 0.046, 0.018), (0.80, 0.036, 0.014), (0.95, 0.016, 0.008)]
nv, nf = [], []
for zz, wd, th in secs:
    cy = 0.05 * zz * zz
    nv += [(wd, cy, zz), (0, cy + th, zz), (-wd, cy, zz), (0, cy - th * 0.6, zz)]
nv.append((0, 0.05, 1.0))
for i in range(len(secs) - 1):
    for j in range(4):
        nf.append((i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j))
last = (len(secs) - 1) * 4
for j in range(4):
    nf.append((last + j, last + (j + 1) % 4, len(nv) - 1))
nf.append((3, 2, 1, 0))
needle_ob = mesh_ob("Needle Source", nv, nf, NEEDLE)
needle_ob.location = (0, 0, -50)
needle_ob.hide_render = True

ng = bpy.data.node_groups.new("Needles", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N = ng.nodes
gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
m2p, iop = N.new("GeometryNodeMeshToPoints"), N.new("GeometryNodeInstanceOnPoints")
oi = N.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = needle_ob
oi.inputs["As Instance"].default_value = True
na_rot, na_scl = N.new("GeometryNodeInputNamedAttribute"), N.new("GeometryNodeInputNamedAttribute")
na_rot.data_type, na_scl.data_type = "FLOAT_VECTOR", "FLOAT"
na_rot.inputs["Name"].default_value, na_scl.inputs["Name"].default_value = "rot", "scl"
e2r = N.new("FunctionNodeEulerToRotation")
GL = ng.links
GL.new(gi.outputs[0], m2p.inputs["Mesh"])
GL.new(m2p.outputs["Points"], iop.inputs["Points"])
GL.new(oi.outputs["Geometry"], iop.inputs["Instance"])
GL.new(na_rot.outputs["Attribute"], e2r.inputs["Euler"])
GL.new(e2r.outputs["Rotation"], iop.inputs["Rotation"])
GL.new(na_scl.outputs["Attribute"], iop.inputs["Scale"])
GL.new(iop.outputs["Instances"], go.inputs[0])


def keep_mask(pos):
    """False for needles in the ball's path or inside a bell's swing (all outside the cone)."""
    keep = np.ones(len(pos), bool)
    r = np.hypot(pos[:, 0], pos[:, 1])
    for i in np.nonzero(r > 0.6 * r_env(pos[:, 2]))[0]:
        p = Vector(pos[i])
        if kd_path.find(p)[2] < MARBLE_R + 0.010 or kd_bell.find(p)[2] < 0.050:
            keep[i] = False
    return keep


def build_group(g, name, parent=None, wood_mat=TWIG):
    """Tubes for the wood + a point cloud the Needles node group turns into needle instances."""
    o = g.origin
    verts, faces = [], []
    for pts, rad in zip(g.polys, g.radii):
        sides = 6 if rad[0] > 0.004 else (4 if rad[0] > 0.002 else 3)
        base = len(verts)
        tans = np.gradient(pts, axis=0)
        tans /= np.maximum(np.linalg.norm(tans, axis=1), 1e-9)[:, None]
        ss, uu = frames(tans)
        for p, rr, s_, u_ in zip(pts, rad, ss, uu):
            for j in range(sides):
                a = 2 * math.pi * j / sides
                verts.append(p - o + rr * (math.cos(a) * s_ + math.sin(a) * u_))
        for i in range(len(pts) - 1):
            for j in range(sides):
                faces.append((base + i * sides + j, base + i * sides + (j + 1) % sides,
                              base + (i + 1) * sides + (j + 1) % sides, base + (i + 1) * sides + j))
    wood = mesh_ob(name + " Wood", verts, faces, wood_mat, parent=parent)
    wood.location = (0, 0, 0) if parent else tuple(o)
    if not g.n_pos:
        return 0
    pos = np.concatenate(g.n_pos)
    d = np.concatenate(g.n_dir)
    up = np.concatenate(g.n_up)
    ln = np.concatenate(g.n_len)
    fr = np.concatenate(g.n_fresh)
    keep = keep_mask(pos)
    pos, d, up, ln, fr = pos[keep], d[keep], up[keep], ln[keep], fr[keep]
    zax = d / np.linalg.norm(d, axis=1)[:, None]
    xax = np.cross(up, zax)
    bad = np.linalg.norm(xax, axis=1) < 1e-4
    xax[bad] = np.cross(np.array([1.0, 0, 0]), zax[bad])
    xax /= np.linalg.norm(xax, axis=1)[:, None]
    yax = np.cross(zax, xax)
    ry = np.arcsin(np.clip(-xax[:, 2], -1, 1))                    # R = [x y z] columns -> Euler XYZ
    rx = np.arctan2(yax[:, 2], zax[:, 2])
    rz = np.arctan2(xax[:, 1], xax[:, 0])
    me = bpy.data.meshes.new(name + " Needle Points")
    me.vertices.add(len(pos))
    me.vertices.foreach_set("co", (pos - o).astype(np.float32).ravel())
    for aname, kind, arr, key in (("rot", "FLOAT_VECTOR", np.stack([rx, ry, rz], 1), "vector"),
                                  ("scl", "FLOAT", ln, "value"), ("fresh", "FLOAT", fr, "value")):
        at = me.attributes.new(aname, kind, "POINT")
        at.data.foreach_set(key, arr.astype(np.float32).ravel())
    me.update()
    ob = link(bpy.data.objects.new(name + " Needles", me))
    if parent:
        ob.parent = parent
    else:
        ob.location = tuple(o)
    ob.modifiers.new("Needles", "NODES").node_group = ng
    return len(pos)


n_total = build_group(static, "Tree")
trunk = Group((0, 0, 0))
trunk.polys.append(np.array([(0, 0, (Z_TOP + 0.03) * i / 24) for i in range(25)]))
trunk.radii.append(np.array([trunk_r((Z_TOP + 0.03) * i / 24) for i in range(25)]))
build_group(trunk, "Trunk", wood_mat=BARK)

# ---------------------------------------------------------------- bells, bows, branch springs
GOLD_BELL = principled("Bell Gold", (1.0, 0.74, 0.38), metal=1.0, rough=0.16,
                       **{"Emission Color": (1.0, 0.50, 0.15, 1)})
bt = GOLD_BELL.node_tree
battr = bt.nodes.new("ShaderNodeAttribute")
battr.attribute_type, battr.attribute_name = "OBJECT", "glow"
bmul = bt.nodes.new("ShaderNodeMath")
bmul.operation, bmul.inputs[1].default_value = "MULTIPLY", 1.6   # 7, then 2.4 still flashed white
bt.links.new(battr.outputs["Fac"], bmul.inputs[0])
bt.links.new(bmul.outputs[0], bt.nodes["Principled BSDF"].inputs["Emission Strength"])
VELVET = principled("Bow Velvet", (0.30, 0.003, 0.010), rough=0.6, **{"Sheen Weight": 0.5,   # 0.9 read pink
                    "Sheen Tint": (1.0, 0.20, 0.20, 1), "Sheen Roughness": 0.35})

# bell: lathe of a classic profile (outside down to the lip, inside back up); origin = hang point
OUTER = [(0.0, 0.0), (0.007, -0.0006), (0.012, -0.0030), (0.0155, -0.0075), (0.0172, -0.014), (0.0180, -0.022),
         (0.0193, -0.030), (0.0225, -0.038), (0.0268, -0.0445), (0.0305, -0.0490), (0.0322, -0.0515), (0.0318, -0.0525)]
INNER = [(0.0298, -0.0522), (0.0282, -0.0492), (0.0246, -0.0440), (0.0205, -0.0375), (0.0178, -0.0300),
         (0.0165, -0.0220), (0.0152, -0.0140), (0.0120, -0.0075), (0.0060, -0.0040), (0.0, -0.0032)]
prof = OUTER + INNER
SEG = 72
bv, bf = [], []
for (rr, zz) in prof:
    for j in range(SEG):
        a = 2 * math.pi * j / SEG
        bv.append((rr * math.cos(a), rr * math.sin(a), zz - HANG))
for i in range(len(prof) - 1):
    for j in range(SEG):
        bf.append((i * SEG + j, (i + 1) * SEG + j, (i + 1) * SEG + (j + 1) % SEG, i * SEG + (j + 1) % SEG))
bell_me = bpy.data.meshes.new("Bell")
bell_me.from_pydata(bv, [], bf)
bell_me.shade_smooth()
bell_me.materials.append(GOLD_BELL)

bells, pivots, branch_pivots, bell_lights = [], [], [], []
for k, g in enumerate(bell_groups):
    bp = empty(f"Branch Pivot {k}", tuple(g.origin))
    n_total += build_group(g, f"Bell Branch {k}", parent=bp)
    branch_pivots.append(bp)
    hp = empty(f"Bell Pivot {k}", tuple(HANGS[k] - Vector(g.origin)), parent=bp)
    pivots.append(hp)
    bell = link(bpy.data.objects.new(f"Bell {k}", bell_me))
    bell.parent = hp
    bell.rotation_euler = (0, 0, theta[k])
    bell["glow"] = 0.0
    bells.append(bell)
    vs, fs = torus_verts(0.0045, 0.0013, 16, 8, (0, 0, -HANG + 0.003))      # crown loop
    mesh_ob(f"Bell Loop {k}", vs, fs, GOLD_BELL, parent=hp).rotation_euler = (0, 0, theta[k])
    bmc = bmesh.new()
    add_sphere(bmc, 0.0068, (0, 0, -HANG - 0.046), 20)                      # clapper in the mouth
    bm_ob(f"Bell Clapper {k}", bmc, GOLD_BELL).parent = hp
    rv = [(-0.0028, 0, 0), (0.0028, 0, 0), (0.0028, 0, -HANG + 0.006), (-0.0028, 0, -HANG + 0.006)]
    rib = mesh_ob(f"Ribbon {k}", rv, [(0, 1, 2, 3)], VELVET, smooth=False, parent=hp)
    rib.rotation_euler = (0, 0, theta[k] + math.pi / 2)
    rib.modifiers.new("Solid", "SOLIDIFY").thickness = 0.0012
    vs_all, fs_all = [], []                                                  # bow: 2 loops + 2 tails
    for sgn in (-1, 1):
        vs, fs = torus_verts(0.0085, 0.0030, 24, 10, (sgn * 0.0095, 0, 0.002), sq=(1.0, 0.62))
        tail = [(sgn * 0.002, 0, -0.002), (sgn * 0.006, 0, -0.003), (sgn * 0.011, 0, -0.019), (sgn * 0.005, 0, -0.016)]
        for vv, ff in ((vs, fs), (tail, [(0, 1, 2, 3)])):
            o_ = len(vs_all)
            vs_all += vv
            fs_all += [tuple(i + o_ for i in f) for f in ff]
    bow = mesh_ob(f"Bow {k}", vs_all, fs_all, VELVET, parent=hp)
    bow.rotation_euler = (0, 0, theta[k] + math.pi / 2)
    bow.modifiers.new("Solid", "SOLIDIFY").thickness = 0.0015
    bmk = bmesh.new()
    add_sphere(bmk, 0.0042, (0, 0, 0.001), 14, scale=(1.2, 1.0, 0.9))
    bm_ob(f"Bow Knot {k}", bmk, VELVET).parent = hp
    # a small warm light in front of the bell: when struck it lights the needles around it
    ld = bpy.data.lights.new(f"Bell Light {k}", "POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.62, 0.30), 0.015, 0.0
    lo = link(bpy.data.objects.new(f"Bell Light {k}", ld))
    lo.parent = hp
    lo.location = tuple(OUTS[k] * 0.045 + Vector((0, 0, -HANG - 0.024)))
    bell_lights.append(ld)
print(f"needles: {n_total}")

for k in range(len(notes)):
    f0 = 1 + times[k] * FPS
    out = OUTS[k]
    nxt = CONTACTS[k + 1] if k + 1 < len(CONTACTS) else GIFT_C
    travel = Vector((nxt.x - CONTACTS[k].x, nxt.y - CONTACTS[k].y, 0)).normalized()
    push = (travel - out * 0.8).normalized()                  # the ball knocks the bell inward + along
    vel = notes[k].get("vel", 105) / 105
    # bell swings on its ribbon (~2.4 Hz), about the axis across the push
    pv = pivots[k]
    pv.rotation_mode = "QUATERNION"
    swing_axis = Vector((0, 0, 1)).cross(push).normalized()
    keys = [(1, 0.0), (f0, 0.0)] + [(f0 + i, 0.30 * vel * math.exp(-(i / FPS) / 0.75) * math.sin(2 * math.pi * 2.4 * i / FPS))
                                    for i in range(1, int(2.2 * FPS))] + [(f0 + int(2.2 * FPS), 0.0)]
    for f, ang in keys:
        pv.rotation_quaternion = Quaternion(swing_axis, ang)
        pv.keyframe_insert("rotation_quaternion", frame=f)
    # its branch springs down and back (~2.8 Hz)
    bp = branch_pivots[k]
    bp.rotation_mode = "QUATERNION"
    tang = Vector((0, 0, 1)).cross(out).normalized()          # about this axis the tip goes down
    keys = [(1, 0.0), (f0, 0.0)] + [(f0 + i, 0.055 * vel * math.exp(-(i / FPS) / 0.42) * math.sin(2 * math.pi * 2.8 * i / FPS))
                                    for i in range(1, int(1.6 * FPS))] + [(f0 + int(1.6 * FPS), 0.0)]
    for f, ang in keys:
        bp.rotation_quaternion = Quaternion(tang, ang)
        bp.keyframe_insert("rotation_quaternion", frame=f)
    # glow: dark until struck, flares, settles to a lasting soft glow
    b = bells[k]
    for f, v in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0 * vel), (f0 + 0.15 * FPS, 0.55 * vel), (f0 + 1.1 * FPS, 0.22),
                 (FRAMES, 0.22)):
        b["glow"] = v
        b.keyframe_insert('["glow"]', frame=f)
    ld = bell_lights[k]
    for f, v in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.6 * vel), (f0 + 0.15 * FPS, 0.9 * vel), (f0 + 1.1 * FPS, 0.25),
                 (FRAMES, 0.25)):
        ld.energy = v
        ld.keyframe_insert("energy", frame=f)

# ---------------------------------------------------------------- star, lights, ornaments, gifts
th_open = theta[0] - 0.20
STAR = principled("Star Gold", (0.80, 0.46, 0.12), metal=1.0, rough=0.18,     # paler ones read as paper
                  **{"Emission Color": (1.0, 0.45, 0.10, 1), "Emission Strength": 0.6})
pts = []
for i in range(10):
    rr = STAR_R if i % 2 == 0 else STAR_R * 0.42
    pts.append((rr * math.sin(i * math.pi / 5), 0, rr * math.cos(i * math.pi / 5)))
sv = pts + [(0, -0.030, 0), (0, 0.030, 0)]                     # faceted: a raised centre front + back
sf = []
for i in range(10):
    sf.append((i, (i + 1) % 10, 10))
    sf.append(((i + 1) % 10, i, 11))
star = mesh_ob("Star", sv, sf, STAR, smooth=False)
star.location = tuple(STAR_C)
star.rotation_euler = (0, 0, th_open - math.pi / 2 + 0.25)    # faces the opening camera, a little turned
star_l = bpy.data.lights.new("Star Light", "POINT")
star_l.energy, star_l.color, star_l.shadow_soft_size = 2.5, (1.0, 0.70, 0.38), 0.05
link(bpy.data.objects.new("Star Light", star_l)).location = tuple(STAR_C + Vector((0.0, 0.0, -0.17)))

sprays = np.array(static.sprays)
outer = sprays[np.hypot(sprays[:, 0], sprays[:, 1]) > 0.86 * r_env(sprays[:, 2])]
rng.shuffle(outer)
BULBS = [glow_mat(f"Fairy {i}", c, 26.0) for i, c in enumerate([(1.0, 0.72, 0.40), (1.0, 0.64, 0.30), (1.0, 0.80, 0.55)])]
bulb_bm = [bmesh.new() for _ in BULBS]
placed = []
for p in outer:
    v = Vector(p)
    if len(placed) >= 540 or v.z > Z_TOP - 0.06:
        continue
    if kd_path.find(v)[2] < 0.07 or kd_bell.find(v)[2] < 0.08 or any((v - q).length < 0.045 for q in placed):
        continue
    placed.append(v)
    add_sphere(bulb_bm[len(placed) % 3], 0.0042, v, 10, scale=(1, 1, 1.35))
for i, b_ in enumerate(bulb_bm):
    bm_ob(f"Fairy Lights {i}", b_, BULBS[i])
print(f"fairy lights: {len(placed)}")

ORN = [principled("Ornament Red", (0.50, 0.010, 0.018), metal=0.85, rough=0.10),
       principled("Ornament Burgundy Matte", (0.26, 0.010, 0.020), metal=0.6, rough=0.42),
       principled("Ornament Gold", (0.95, 0.66, 0.28), metal=1.0, rough=0.14),
       principled("Ornament Champagne", (0.90, 0.72, 0.50), metal=1.0, rough=0.36)]
CAP = principled("Ornament Cap", (0.85, 0.70, 0.45), metal=1.0, rough=0.3)
orn_bm = [bmesh.new() for _ in ORN]
cap_bm = bmesh.new()
orns = []
for p in outer[::-1]:
    v = Vector(p) - Vector((0, 0, 0.03))
    if len(orns) >= 52 or v.z > Z_TOP - 0.30 or v.z < Z_BOT + 0.05:
        continue
    r_o = rng.uniform(0.026, 0.040) * (1.0 + 0.35 * (1 - (v.z - Z_BOT) / (Z_TOP - Z_BOT)))
    if kd_path.find(v)[2] < 0.10 + r_o or kd_bell.find(v)[2] < 0.10 + r_o:
        continue
    if any((v - q).length < 0.16 for q in orns) or any((v - q).length < r_o + 0.012 for q in placed):
        continue
    orns.append(v)
    add_sphere(orn_bm[int(rng.integers(0, 4))], r_o, v, 40)
    bmesh.ops.create_cone(cap_bm, cap_ends=True, segments=16, radius1=r_o * 0.24, radius2=r_o * 0.24, depth=r_o * 0.22,
                          matrix=Matrix.Translation(v + Vector((0, 0, r_o * 0.98))))
for i, b_ in enumerate(orn_bm):
    bm_ob(f"Ornaments {i}", b_, ORN[i])
bm_ob("Ornament Caps", cap_bm, CAP)
print(f"ornaments: {len(orns)}")

def paper(name, base, accent, kind, scale, metal_accent=True):
    """Wrapping paper with a printed pattern (flat colours read as plastic in the first stills):
    gold polka dots, pin stripes or candy stripes in object space."""
    m = principled(name, base, rough=0.38, **{"Coat Weight": 0.35, "Coat Roughness": 0.2})
    nt_ = m.node_tree
    b_ = nt_.nodes["Principled BSDF"]
    tc_, mp_ = nt_.nodes.new("ShaderNodeTexCoord"), nt_.nodes.new("ShaderNodeMapping")
    mp_.inputs["Scale"].default_value = (scale,) * 3
    mp_.inputs["Rotation"].default_value = (0.3, 0.2, 0.7)
    nt_.links.new(tc_.outputs["Object"], mp_.inputs["Vector"])
    if kind == "dots":
        tx = nt_.nodes.new("ShaderNodeTexVoronoi")
        tx.feature = "F1"
        tx.inputs["Randomness"].default_value = 0.0
        out_ = tx.outputs["Distance"]
        thr = nt_.nodes.new("ShaderNodeMath")
        thr.operation, thr.inputs[1].default_value = "LESS_THAN", 0.22
    else:
        tx = nt_.nodes.new("ShaderNodeTexWave")
        tx.wave_type, tx.bands_direction = "BANDS", "DIAGONAL"
        tx.inputs["Distortion"].default_value = 0.0
        out_ = tx.outputs["Fac"]
        thr = nt_.nodes.new("ShaderNodeMath")
        thr.operation, thr.inputs[1].default_value = "GREATER_THAN", (0.82 if kind == "pin" else 0.5)
    nt_.links.new(mp_.outputs["Vector"], tx.inputs["Vector"])
    nt_.links.new(out_, thr.inputs[0])
    mix_ = nt_.nodes.new("ShaderNodeMix")
    mix_.data_type = "RGBA"
    mix_.inputs[6].default_value, mix_.inputs[7].default_value = (*base, 1), (*accent, 1)
    nt_.links.new(thr.outputs[0], mix_.inputs["Factor"])
    nt_.links.new(mix_.outputs[2], b_.inputs["Base Color"])
    if metal_accent:
        nt_.links.new(thr.outputs[0], b_.inputs["Metallic"])
    return m


PAPERS = [paper("Paper Red Dots", (0.40, 0.015, 0.022), (0.95, 0.68, 0.30), "dots", 22),
          paper("Paper Green Pin", (0.015, 0.10, 0.045), (0.95, 0.70, 0.34), "pin", 9),
          paper("Paper Gold Dots", (0.80, 0.56, 0.24), (0.92, 0.88, 0.80), "dots", 30, metal_accent=False),
          paper("Paper Cream Candy", (0.82, 0.77, 0.68), (0.55, 0.02, 0.03), "candy", 7, metal_accent=False)]
PAPERS[2].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
RIB_G = principled("Gift Ribbon Gold", (0.95, 0.70, 0.36), metal=0.7, rough=0.25)
RIB_R = principled("Gift Ribbon Red", (0.55, 0.01, 0.02), rough=0.45, **{"Sheen Weight": 0.6})


def gift(center, size, ang, paper, ribbon, open_top=False):
    sx, sy, sz = size
    bmg = bmesh.new()
    bmesh.ops.create_cube(bmg, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1)))
    if open_top:
        bmesh.ops.delete(bmg, geom=[f for f in bmg.faces if f.normal.z > 0.5], context="FACES")
    ob = bm_ob("Gift", bmg, paper, smooth=False)
    ob.location = (center.x, center.y, sz / 2)
    ob.rotation_euler = (0, 0, ang)
    if open_top:
        ob.modifiers.new("Wall", "SOLIDIFY").thickness = 0.006
    else:
        ob.modifiers.new("Bevel", "BEVEL").width = 0.004
    for rx, ry in ((sx + 0.003, 0.016), (0.016, sy + 0.003)):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0, matrix=Matrix.Diagonal((rx, ry, sz + 0.003, 1)))
        if open_top:
            bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.normal.z > 0.5], context="FACES")
        r_ob = bm_ob("Gift Ribbon", b2, ribbon, smooth=False)
        r_ob.location, r_ob.rotation_euler = ob.location, ob.rotation_euler
    if not open_top:
        for sgn in (-1, 1):
            vs, fs = torus_verts(0.026, 0.008, 24, 10, (sgn * 0.028, 0, 0), sq=(1.0, 0.55))
            bo = mesh_ob("Gift Bow", vs, fs, ribbon)
            bo.location = (center.x, center.y, sz + 0.012)
            bo.rotation_euler = (0, 0, ang + 0.6)
    return ob


gift(GIFT_C, (GIFT_W, GIFT_W, GIFT_H), GIFT_A, PAPERS[0], RIB_G, open_top=True)
gift(GIFT_C + Vector((math.cos(GIFT_A - 0.9), math.sin(GIFT_A - 0.9), 0)) * 0.21, (GIFT_W + 0.01, GIFT_W + 0.01, 0.045),
     GIFT_A + 0.4, PAPERS[0], RIB_G)                                          # its lid, on the floor
for i, (ang_off, rad, size, paper, rib) in enumerate((
        (0.9, 0.80, (0.30, 0.22, 0.20), PAPERS[1], RIB_R), (1.7, 0.70, (0.22, 0.22, 0.26), PAPERS[2], RIB_R),
        (2.6, 0.85, (0.36, 0.26, 0.14), PAPERS[3], RIB_R), (-0.95, 0.78, (0.20, 0.20, 0.30), PAPERS[1], RIB_G),
        (3.6, 0.80, (0.26, 0.20, 0.18), PAPERS[0], RIB_G), (4.5, 0.72, (0.18, 0.18, 0.16), PAPERS[2], RIB_R))):
    a = GIFT_A + ang_off
    gift(Vector((rad * math.cos(a), rad * math.sin(a), 0)), size, a + 0.3 * i, paper, rib)

# ---------------------------------------------------------------- the ball: glass, candy-cane swirl
glass = principled("Marble Glass", (1, 1, 1), rough=0.0, **{"Transmission Weight": 1.0, "IOR": 1.5})
bmm = bmesh.new()
add_sphere(bmm, MARBLE_R, (0, 0, 0), 64)
marble = bm_ob("Marble", bmm, glass)
swirl_red = principled("Swirl Red", (0.80, 0.03, 0.04), rough=0.25, **{"Emission Color": (0.9, 0.05, 0.05, 1),
                       "Emission Strength": 0.5})
swirl_white = principled("Swirl White", (0.95, 0.93, 0.90), rough=0.3, **{"Emission Color": (1, 0.95, 0.9, 1),
                         "Emission Strength": 0.4})
for k in range(4):                                     # four twisted ribbons through the centre
    bmr = bmesh.new()
    steps = 40
    vs = []
    for j in range(steps + 1):
        u = j / steps
        zc = (u - 0.5) * 2 * MARBLE_R * 0.78
        rad = math.sqrt(max(0.0, (MARBLE_R * 0.8) ** 2 - zc * zc))
        ang = k * math.pi / 2 + u * math.pi * 1.6
        wd = 0.35 * rad
        c = Vector((0, 0, zc))
        d = Vector((math.cos(ang), math.sin(ang), 0))
        sd = d.cross(Vector((0, 0, 1)))
        vs.append((bmr.verts.new(c + d * (rad - wd * 0.1) - sd * wd * 0.5),
                   bmr.verts.new(c + d * (rad - wd * 0.1) + sd * wd * 0.5), bmr.verts.new(c + d * 0.0005)))
    for j in range(steps):
        a0, b0, c0 = vs[j]
        a1, b1, c1 = vs[j + 1]
        bmr.faces.new((a0, b0, b1, a1))
        bmr.faces.new((c0, a0, a1, c1))
        bmr.faces.new((b0, c0, c1, b1))
    bm_ob("Swirl", bmr, swirl_red if k % 2 == 0 else swirl_white).parent = marble

marble.rotation_mode = "QUATERNION"
q = Quaternion()
prev = marble_pos(0.0)
for f in range(1, FRAMES + 1):
    p = marble_pos((f - 1) / FPS)
    v = p - prev
    hv = Vector((v.x, v.y, 0))
    if hv.length > 1e-6:                               # spin as if it rolled the distance it travels
        q = Quaternion(Vector((0, 0, 1)).cross(hv).normalized(), hv.length / MARBLE_R * 0.6) @ q
    marble.location, marble.rotation_quaternion = p, q
    marble.keyframe_insert("location", frame=f)
    marble.keyframe_insert("rotation_quaternion", frame=f)
    prev = p

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new("Camera")
cam = link(bpy.data.objects.new("Camera", cam_data))
sc.camera = cam
look = empty("Look", (0, 0, 1))
tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = look, "TRACK_NEGATIVE_Z", "UP_Y"
cam_data.lens = 35
cam_data.clip_start = 0.01
cam_data.dof.use_dof = True
focus = empty("Focus", (0, 0, 1))
cam_data.dof.focus_object = focus                      # focus_object can't be keyed: the empty moves
key = bpy.data.lights.new("Camera Key", "AREA")
key.size, key.color = 0.7, (1.0, 0.80, 0.60)
kl = link(bpy.data.objects.new("Camera Key", key))
kl.parent = cam
kl.location = (-0.45, 0.35, 0.05)
kl.rotation_euler = (math.radians(-18), math.radians(-28), 0)
kl.visible_camera = False

pos = np.array([marble_pos(t)[:] for t in np.arange(FRAMES) / FPS])
win = int(0.6 * FPS)
ker = np.ones(win) / win
smooth = np.stack([np.convolve(np.pad(pos[:, i], (win // 2, win - win // 2 - 1), mode="edge"), ker, "valid")
                   for i in range(3)], axis=1)


def smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def follow(i):
    m = Vector(smooth[i])
    rm = math.hypot(m.x, m.y)
    th = math.atan2(m.y, m.x) if rm > 0.05 else theta[0]  # on the star the ball is on the axis
    th_c = th - 0.20                                     # a little ahead: the next bells are in view
    loc = Vector(((rm + 0.80) * math.cos(th_c), (rm + 0.80) * math.sin(th_c), m.z + 0.10))
    tgt = Vector((m.x * 0.80, m.y * 0.80, m.z - 0.04))
    return loc, tgt, th_c


OPEN_LOC = Vector((1.20 * math.cos(th_open), 1.20 * math.sin(th_open), 2.12))   # a touch above:
OPEN_LOOK = Vector((0, 0, 2.02))                     # no ceiling beam behind the star
END_PULL0, END_PULL1 = T_LAST + 0.35, T_LAST + 2.9
th_wide = follow(int(END_PULL0 * FPS))[2] - 0.25
WIDE_LOC = Vector((3.25 * math.cos(th_wide), 3.25 * math.sin(th_wide), 1.18))
WIDE_LOOK = Vector((0, 0, 1.13))
# background: the HDRI's fireplace (equirect centre = +X) straight behind the tree in the wide shot
view = -Vector((math.cos(th_wide), math.sin(th_wide), 0))
mapping.inputs["Rotation"].default_value = (0, 0, -math.atan2(view.y, view.x) + math.radians(4))
T_OPEN0 = T_TIP - 0.5
held = None
for f in range(1, FRAMES + 1):
    t = (f - 1) / FPS
    loc, tgt, _ = follow(f - 1)
    fpt = Vector(pos[f - 1])
    fstop = 2.8
    if t < T_FIRST:                                       # opening: the star and the ball on top
        u = smoothstep((t - T_OPEN0) / (T_FIRST - T_OPEN0))
        drift = OPEN_LOC.lerp(OPEN_LOOK, 0.08 * min(t, T_OPEN0) / T_OPEN0)   # a slow push-in
        loc, tgt = drift.lerp(loc, u), OPEN_LOOK.lerp(tgt, u)
        fpt = REST.lerp(fpt, u)
        fstop = 4.0 - 1.2 * u
    if t > END_PULL0:                                     # ending: back to the whole lit tree
        if held is None:
            held = (loc.copy(), tgt.copy())
        u = smoothstep((t - END_PULL0) / (END_PULL1 - END_PULL0))
        loc, tgt = held[0].lerp(WIDE_LOC, u), held[1].lerp(WIDE_LOOK, u)
        fpt = fpt.lerp(Vector((0.55 * math.cos(th_wide), 0.55 * math.sin(th_wide), 1.1)), u)
        fstop = 2.8 + 3.2 * u
    cam.location, look.location, focus.location = loc, tgt, fpt
    for ob in (cam, look, focus):
        ob.keyframe_insert("location", frame=f)
    cam_data.dof.aperture_fstop = fstop
    cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
    key.energy = 14.0 * max(1.0, (loc - tgt).length / 0.9) ** 2      # same light on the subject near or far
    key.keyframe_insert("energy", frame=f)

# warm fire light from the room (fixed), so the wide shot has direction and depth
fire = bpy.data.lights.new("Fireside", "AREA")
fire.size, fire.energy, fire.color = 1.4, 160.0, (1.0, 0.55, 0.26)
fo = link(bpy.data.objects.new("Fireside", fire))
fa = th_wide + 1.1
fo.location = (2.2 * math.cos(fa), 2.2 * math.sin(fa), 0.8)
ft = fo.constraints.new("TRACK_TO")
ft.target, ft.track_axis, ft.up_axis = empty("Fire Aim", (0, 0, 1.0)), "TRACK_NEGATIVE_Z", "UP_Y"

# soft glow around lights (compositor fog glow)
sc.use_nodes = True
ct = sc.node_tree
rl, comp = ct.nodes.get("Render Layers"), ct.nodes.get("Composite")
glare = ct.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
for attr_, val in (("quality", "HIGH"), ("threshold", 1.5), ("size", 7), ("mix", -0.6)):
    if hasattr(glare, attr_):
        setattr(glare, attr_, val)
for name, val in (("Threshold", 2.5), ("Strength", 0.22), ("Size", 0.4)):
    if name in glare.inputs:
        glare.inputs[name].default_value = val
ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
ct.links.new(glare.outputs["Image"], comp.inputs["Image"])

# checks: the ball never passes through a bow, a bell it is not striking, or into the cone
seg = PATH[int((T_TIP - 0.1) * 240):int((T_LAST + T_IN) * 240)]
seg_t = np.arange(int((T_TIP - 0.1) * 240), int((T_LAST + T_IN) * 240)) / 240
worst = min(((p - h).length, round(float(t), 3), k) for p, t in zip(seg, seg_t) for k, h in enumerate(HANGS))
print(f"closest ball centre to a bow: {worst[0] * 100:.1f} cm at t={worst[1]} bow {worst[2]} (needs > 3.0)")
prof_z = np.array([z_ for _, z_ in OUTER])[::-1]
prof_r = np.array([r_ for r_, _ in OUTER])[::-1]
worst_bell, wb_at = 9.0, None
for p, t in zip(seg, seg_t):
    for k in range(len(HANGS)):
        if -0.03 < t - times[k] < 0.12:
            continue                                  # striking this one (and leaving it)
        rel = p.z - (HANGS[k].z - HANG)               # height relative to the crown top
        dh = math.hypot(p.x - HANGS[k].x, p.y - HANGS[k].y)
        if rel > 0:
            gap = math.hypot(dh, rel)                 # above the crown
        elif rel < -BELL_LEN:
            gap = math.hypot(max(0.0, dh - 0.032), rel + BELL_LEN)
        else:
            gap = dh - float(np.interp(rel, prof_z, prof_r))
        if gap < worst_bell:
            worst_bell, wb_at = gap, (round(float(t), 3), k)
print(f"closest ball centre to a bell it isn't striking: {worst_bell * 100:.1f} cm at {wb_at} (needs > 1.6)")
inside = max((float(r_env(p.z)) - math.hypot(p.x, p.y), round(float(t), 3)) for p, t in zip(seg, seg_t)
             if p.z < Z_TOP)
print(f"deepest the ball centre goes inside the cone: {inside[0] * 100:.1f} cm at t={inside[1]}")
print(f"frames {FRAMES} ({T_END:.2f} s), tip-off {T_TIP:.2f} s, hits {[round(float(t), 2) for t in times]}")

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"tree scene -> {OUT}")
