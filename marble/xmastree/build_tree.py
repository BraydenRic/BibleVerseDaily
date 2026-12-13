"""Christmas-tree marble (88chimes template idea, user 2026-12-13): "a marble that drops down
around a Christmas tree in a circle and hits the branches and that makes the notes … extremely
high definition tree, where the branches move down and it looks like a completely real ball".

    blender.exe -b --factory-startup --python build_tree.py -- <out.blend> <notes.json>

Tree: Poly Haven fir_sapling_medium (CC0, scanned-looking fir; variant b has clear branch tiers),
scaled to 2.1 m, in the dusk Christmas room of the music box (same HDRI + tint). The glass marble
(candy-cane swirl inside) falls from above the star and bounces down a spiral: one landing per
note, each on a real branch surface (ray cast down onto the tree; hits on transparent parts of the
needle cards are skipped by sampling the twig alpha texture). Between landings it flies a
ballistic arc (gravity G); each landed branch dips under it and springs back (a Warp modifier
per landing, damped oscillation). Fairy lights, red/gold ornaments and a star dress the tree.
The camera follows the marble from outside the tree with a shallow depth of field.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # marble/ for cycles_gpu
import cycles_gpu  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT, NOTES = args[0], args[1]
WSL = r"\\wsl.localhost\Ubuntu\home\lm1"
TREE_BLEND = WSL + r"\models\ph\fir_sapling_medium\fir_sapling_medium_4k.blend"
TREE_NAME = "fir_sapling_medium_b_LOD0"
HDRI = WSL + r"\hdri\ph\combination_room_4k.exr"
FPS = 60
TREE_H = 2.1                     # metres, a living-room Christmas tree
MARBLE_R = 0.02                  # a 4 cm glass marble: heavy enough to bend a twig visibly
G = 4.5                          # m/s^2: real gravity makes 0.5-1 s gaps metre-high hops; this reads
                                 # as gentle slow motion (the branch springs are timed to match)
DIP = 0.050                      # how far a branch dips under the marble (m); 2.8 cm read too subtle in the first demo
Z_TOP, Z_BOTTOM = 1.80, 0.85     # first and last landing heights
ANGLE_STEP = math.radians(-38)   # around the tree per landing (clockwise seen from above)

notes = json.load(open(NOTES))["notes"]
T_END = notes[-1]["t"] + 2.4    # room for the closing pull-back to the whole tree
FRAMES = int(T_END * FPS)
rng = random.Random(1225)

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cycles_gpu.enable(sc)
sc.render.resolution_x, sc.render.resolution_y = 1440, 2560
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, FRAMES
sc.cycles.samples = 128
sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, 0.01
sc.cycles.use_denoising, sc.cycles.denoiser = True, "OPENIMAGEDENOISE"
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
sc.cycles.max_bounces, sc.cycles.glossy_bounces, sc.cycles.transmission_bounces = 10, 4, 10
sc.cycles.transparent_max_bounces = 32            # stacked needle cards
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


def glow(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def sphere(name, r, loc, mat, seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me))
    ob.location = loc
    return ob


# dusk room: the music box's Christmas-Eve world (HDRI x blue tint, low strength)
world = bpy.data.worlds.new("Room")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(HDRI)
mapping, coord = wn.new("ShaderNodeMapping"), wn.new("ShaderNodeTexCoord")
mapping.inputs["Rotation"].default_value = (0, 0, math.radians(200))
tint = wn.new("ShaderNodeMix")
tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
tint.inputs["Factor"].default_value = 1.0
tint.inputs["B"].default_value = (0.45, 0.55, 0.85, 1)
L = world.node_tree.links
L.new(coord.outputs["Generated"], mapping.inputs["Vector"])
L.new(mapping.outputs["Vector"], env.inputs["Vector"])
L.new(env.outputs["Color"], tint.inputs["A"])
L.new(tint.outputs["Result"], wn["Background"].inputs["Color"])
wn["Background"].inputs["Strength"].default_value = 0.25

floor = bpy.data.meshes.new("Floor")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6)
bm.to_mesh(floor)
bm.free()
floor.materials.append(principled("Floor", (0.16, 0.09, 0.05), rough=0.35))
link(bpy.data.objects.new("Floor", floor))

# warm room light (a fire out of shot) + soft cold window fill
for name, kind, loc, rot, energy, color, size in (
        ("Fireside", "AREA", (-1.6, -1.8, 1.0), (math.radians(70), 0, math.radians(-40)), 220.0, (1.0, 0.58, 0.30), 1.2),
        ("Window", "AREA", (1.8, 1.4, 2.2), (math.radians(55), 0, math.radians(130)), 90.0, (0.62, 0.72, 1.0), 1.8)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color, ld.size = energy, color, size
    lo = link(bpy.data.objects.new(name, ld))
    lo.location, lo.rotation_euler = loc, rot

# ---------------------------------------------------------------- the tree
with bpy.data.libraries.load(TREE_BLEND, link=False) as (src, dst):
    dst.objects = [TREE_NAME]
tree = link(dst.objects[0])
me = tree.data
co = np.empty(len(me.vertices) * 3, np.float32)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
zmin, zmax = co[:, 2].min(), co[:, 2].max()
base = co[co[:, 2] < zmin + 0.02 * (zmax - zmin)].mean(axis=0)       # trunk foot
s = TREE_H / (zmax - zmin)
me.transform(Matrix.Translation((-base[0], -base[1], -zmin)))
me.transform(Matrix.Scale(s, 4))
tree.location = (0, 0, 0)
me.update()
co = np.empty(len(me.vertices) * 3, np.float32)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
r_xy = np.hypot(co[:, 0], co[:, 1])


def radius_at(z):
    """Outer radius of the foliage around height z (95th percentile of vertex radii in a band)."""
    band = np.abs(co[:, 2] - z) < 0.06
    return float(np.percentile(r_xy[band], 95)) if band.sum() > 50 else 0.1


# BVH + per-face material and UVs, to find solid landing spots
polys = [tuple(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons([tuple(v) for v in co.tolist()], polys)
mat_names = [m.name for m in me.materials]
twig_idx = [i for i, n in enumerate(mat_names) if "twig" in n]
# this asset stores its UVs as a plain corner attribute "UVMap" (no UV layer registered)
_uv_attr = me.attributes["UVMap"]
_uv = np.empty(len(me.loops) * 3, np.float32)             # stored as FLOAT_VECTOR (x, y, 0)
_uv_attr.data.foreach_get("vector", _uv)
_uv = _uv.reshape(-1, 3)[:, :2]
alpha_img = next(img for img in bpy.data.images if "twigs_alpha" in img.name)
alpha_img.scale(1024, 1024)
alpha = np.array(alpha_img.pixels[:], np.float32).reshape(1024, 1024, -1)[:, :, 0]


def solid_at(face_index, point):
    poly = me.polygons[face_index]
    if poly.material_index not in twig_idx:
        return True                                           # bark / branch: always solid
    loops = list(poly.loop_indices)
    pts = [Vector(co[me.loops[li].vertex_index]) for li in loops]
    # barycentric on the first triangle that contains the point (cards are quads/tris)
    for k in range(1, len(pts) - 1):
        a, b, c = pts[0], pts[k], pts[k + 1]
        v0, v1, v2 = b - a, c - a, point - a
        d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01
        if abs(den) < 1e-12:
            continue
        v = (d11 * d20 - d01 * d21) / den
        w = (d00 * d21 - d01 * d20) / den
        u = 1 - v - w
        if min(u, v, w) >= -0.02:
            uv = (u * Vector(_uv[loops[0]]) + v * Vector(_uv[loops[k]]) + w * Vector(_uv[loops[k + 1]]))
            x, y = int((uv.x % 1) * 1023), int((uv.y % 1) * 1023)
            return alpha[y, x] > 0.5
    return False


def first_solid_hit(origin, direction=Vector((0, 0, -1)), max_dist=0.6):
    o = Vector(origin)
    travelled = 0.0
    while travelled < max_dist:
        loc, nor, idx, dist = bvh.ray_cast(o, direction, max_dist - travelled)
        if loc is None:
            return None
        if solid_at(idx, loc):
            return loc
        o = loc + direction * 0.002
        travelled += dist + 0.002
    return None


def landing(z, angle):
    """A solid spot on a branch top near height z at this angle, with room for the marble."""
    R = radius_at(z)
    for d_ang in (0, 0.12, -0.12, 0.24, -0.24, 0.36, -0.36, 0.5, -0.5, 0.65, -0.65):
        a = angle + d_ang
        for frac in (0.80, 0.74, 0.86, 0.68, 0.62, 0.92, 0.55):   # outer part first: seen from outside, tips bend most
            r = max(0.16, frac * R)
            top = Vector((r * math.cos(a), r * math.sin(a), z + 0.18))
            hit = first_solid_hit(top, max_dist=0.40)
            if hit is None or hit.z > z + 0.14 or hit.z < z - 0.24:
                continue
            # marble footprint: nothing solid poking up through the ball around the spot
            clear = True
            for k in range(6):
                off = Vector((math.cos(k * math.pi / 3), math.sin(k * math.pi / 3), 0)) * MARBLE_R * 0.9
                h2 = first_solid_hit(top + off, max_dist=0.40)
                if h2 is not None and h2.z > hit.z + MARBLE_R * 0.8:
                    clear = False
                    break
            if clear:
                return hit, a
    return None, angle


hits = []
angle = math.radians(-60)
for i, n in enumerate(notes):
    z = Z_TOP + (Z_BOTTOM - Z_TOP) * i / max(1, len(notes) - 1)
    spot, used = landing(z, angle)
    for dz in (-0.08, 0.08, -0.16, 0.16):          # the tiers have gaps: try a little lower/higher
        if spot is not None:
            break
        spot, used = landing(z + dz, angle)
    if spot is None:
        raise SystemExit(f"no landing spot for note {i} at z={z:.2f}")
    hits.append((n["t"], spot))
    angle = used + ANGLE_STEP
print("landings:", [(round(t, 2), tuple(round(c, 3) for c in p)) for t, p in hits])

# ---------------------------------------------------------------- marble path
CONTACT = 3 / FPS                # the ball rides the branch down for 3 frames, then launches


def marble_pos(t):
    """Centre of the marble at time t: free fall onto the first branch, arcs between landings."""
    t0, p0 = hits[0]
    c0 = p0 + Vector((0, 0, MARBLE_R))
    if t <= t0:                                       # dropped from rest, hits branch 1 at t0
        drop = 0.5 * G * (0.62 ** 2)
        if t <= t0 - 0.62:
            return c0 + Vector((0, 0, drop))
        dt = t - (t0 - 0.62)
        return c0 + Vector((0, 0, drop - 0.5 * G * dt * dt))
    for k in range(len(hits)):
        tk, pk = hits[k]
        ck = pk + Vector((0, 0, MARBLE_R))
        if tk <= t < tk + CONTACT:                    # pressed into the dipping branch
            u = (t - tk) / CONTACT
            return ck - Vector((0, 0, DIP * 0.75 * math.sin(math.pi * u * 0.5)))
        nxt = hits[k + 1] if k + 1 < len(hits) else None
        launch_t = tk + CONTACT
        start = ck - Vector((0, 0, DIP * 0.75))
        if nxt is None:                               # last note: bounce off outward and away
            dt = t - launch_t
            out = Vector((ck.x, ck.y, 0)).normalized() * 0.35
            return start + out * dt + Vector((0, 0, 1.2 * dt - 0.5 * G * dt * dt))
        if launch_t <= t < nxt[0]:
            end = nxt[1] + Vector((0, 0, MARBLE_R))
            T = nxt[0] - launch_t
            dt = t - launch_t
            vz = (end.z - start.z + 0.5 * G * T * T) / T
            hor = start.lerp(end, dt / T)
            return Vector((hor.x, hor.y, start.z + vz * dt - 0.5 * G * dt * dt))
    return marble_pos(hits[-1][0] + CONTACT + 1e-4)


# glass marble with a red/white candy-cane swirl inside
glass = bpy.data.materials.new("Marble Glass")
glass.use_nodes = True
gb = glass.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (1, 1, 1, 1)
gb.inputs["Roughness"].default_value = 0.0
gb.inputs["Transmission Weight"].default_value = 1.0
gb.inputs["IOR"].default_value = 1.5
marble = sphere("Marble", MARBLE_R, (0, 0, 0), glass, 48)
swirl_red = principled("Swirl Red", (0.80, 0.03, 0.04), rough=0.25, **{"Emission Color": (0.9, 0.05, 0.05, 1), "Emission Strength": 0.6})
swirl_white = principled("Swirl White", (0.95, 0.93, 0.90), rough=0.3, **{"Emission Color": (1, 0.95, 0.9, 1), "Emission Strength": 0.5})
for k in range(4):                                     # four twisted ribbons through the centre
    bm = bmesh.new()
    steps = 40
    verts = []
    for j in range(steps + 1):
        u = j / steps
        zc = (u - 0.5) * 2 * MARBLE_R * 0.78
        rad = math.sqrt(max(0.0, (MARBLE_R * 0.8) ** 2 - zc * zc))
        ang = k * math.pi / 2 + u * math.pi * 1.6
        w = 0.35 * rad
        c = Vector((0, 0, zc))
        d = Vector((math.cos(ang), math.sin(ang), 0))
        verts.append((bm.verts.new(c + d * (rad - w * 0.1) - d.cross(Vector((0, 0, 1))) * w * 0.5),
                      bm.verts.new(c + d * (rad - w * 0.1) + d.cross(Vector((0, 0, 1))) * w * 0.5),
                      bm.verts.new(c + d * 0.0005)))
    for j in range(steps):
        a0, b0, c0 = verts[j]
        a1, b1, c1 = verts[j + 1]
        bm.faces.new((a0, b0, b1, a1))
        bm.faces.new((c0, a0, a1, c1))
        bm.faces.new((b0, c0, c1, b1))
    rib = bpy.data.meshes.new("Swirl")
    bm.to_mesh(rib)
    bm.free()
    rib.materials.append(swirl_red if k % 2 == 0 else swirl_white)
    ro = link(bpy.data.objects.new("Swirl", rib))
    ro.parent = marble

# bake the path + rolling spin per frame
marble.rotation_mode = "QUATERNION"
q = Quaternion()
prev = marble_pos(0.0)
for f in range(1, FRAMES + 1):
    t = (f - 1) / FPS
    p = marble_pos(t)
    v = p - prev
    hv = Vector((v.x, v.y, 0))
    if hv.length > 1e-6:                               # spin as if it rolled the distance it travels
        axis = Vector((0, 0, 1)).cross(hv).normalized()
        q = Quaternion(axis, hv.length / MARBLE_R * 0.6) @ q
    marble.location, marble.rotation_quaternion = p, q
    marble.keyframe_insert("location", frame=f)
    marble.keyframe_insert("rotation_quaternion", frame=f)
    prev = p

# ---------------------------------------------------------------- branches dip and spring back
for k, (t, p) in enumerate(hits):
    src = link(bpy.data.objects.new(f"Dip From {k}", None))
    dst_e = link(bpy.data.objects.new(f"Dip To {k}", None))
    src.location = dst_e.location = p
    f0 = 1 + t * FPS
    # damped spring: down with the ball, overshoot up, settle (about 0.9 s)
    for df, amount in ((-1, 0.0), (0, 0.0), (CONTACT * FPS, -DIP), (CONTACT * FPS + 9, 0.38 * DIP),
                       (CONTACT * FPS + 19, -0.16 * DIP), (CONTACT * FPS + 30, 0.06 * DIP), (CONTACT * FPS + 44, 0.0)):
        dst_e.location = p + Vector((0, 0, amount))
        dst_e.keyframe_insert("location", frame=f0 + df)
    w = tree.modifiers.new(f"Dip {k}", "WARP")
    w.object_from, w.object_to = src, dst_e
    w.falloff_type = "SMOOTH"
    w.falloff_radius = 0.22
    w.use_volume_preserve = False

# ---------------------------------------------------------------- Christmas dressing
path_pts = [marble_pos(t) for t in np.linspace(0, T_END, 240)]


def near_path(pt, margin):
    return any((pt - q_).length < margin for q_ in path_pts)


twig_faces = [p for p in me.polygons if p.material_index in twig_idx]
bulb_mats = [glow(f"Fairy {i}", c, 22.0) for i, c in enumerate([(1.0, 0.72, 0.38), (1.0, 0.62, 0.28), (1.0, 0.80, 0.52)])]
red = principled("Ornament Red", (0.55, 0.015, 0.02), metal=0.7, rough=0.12)
gold = principled("Ornament Gold", (0.85, 0.60, 0.22), metal=1.0, rough=0.18)
placed_bulbs = placed_orns = 0
tries = 0
while (placed_bulbs < 320 or placed_orns < 34) and tries < 40000:
    tries += 1
    poly = rng.choice(twig_faces)
    c = Vector(poly.center)
    R = radius_at(c.z)
    if math.hypot(c.x, c.y) < 0.72 * R or c.z > TREE_H - 0.12:
        continue                                       # only on the outer surface of the foliage
    if not solid_at(poly.index, c):
        continue
    if placed_bulbs < 320 and not near_path(c, 0.07):
        sphere("Fairy Light", 0.0055, c, rng.choice(bulb_mats), 10)
        placed_bulbs += 1
    elif placed_orns < 34 and not near_path(c, 0.16) and c.z < TREE_H - 0.3:
        rr = rng.uniform(0.026, 0.036)
        sphere("Ornament", rr, c - Vector((0, 0, rr + 0.01)), rng.choice([red, red, gold]), 32)
        placed_orns += 1
print(f"dressing: {placed_bulbs} fairy lights, {placed_orns} ornaments")
star_pts = [((0.05 if i % 2 == 0 else 0.021) * math.sin(i * math.pi / 5),
             (0.05 if i % 2 == 0 else 0.021) * math.cos(i * math.pi / 5)) for i in range(10)]
bm = bmesh.new()
top_v = [bm.verts.new((x, -0.008, y)) for x, y in star_pts]
bot_v = [bm.verts.new((x, 0.008, y)) for x, y in star_pts]
bm.faces.new(top_v)
bm.faces.new(list(reversed(bot_v)))
for i in range(10):
    bm.faces.new((top_v[i], top_v[(i + 1) % 10], bot_v[(i + 1) % 10], bot_v[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
star_me = bpy.data.meshes.new("Star")
bm.to_mesh(star_me)
bm.free()
star_me.materials.append(principled("Star Gold", (0.95, 0.70, 0.30), metal=1.0, rough=0.25,
                                    **{"Emission Color": (1.0, 0.70, 0.30, 1), "Emission Strength": 3.0}))
star_bevel = None
star = link(bpy.data.objects.new("Star", star_me))
star.location = (0, 0, TREE_H + 0.05)
tree_glow = bpy.data.lights.new("Tree Glow", "POINT")
tree_glow.energy, tree_glow.color, tree_glow.shadow_soft_size = 25.0, (1.0, 0.62, 0.30), 0.5
link(bpy.data.objects.new("Tree Glow", tree_glow)).location = (0, -0.9, 1.3)

# ---------------------------------------------------------------- follow camera
cam_data = bpy.data.cameras.new("Camera")
cam = link(bpy.data.objects.new("Camera", cam_data))
sc.camera = cam
look = link(bpy.data.objects.new("Look", None))
tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = look, "TRACK_NEGATIVE_Z", "UP_Y"
cam_data.lens = 50
key_light = bpy.data.lights.new("Camera Soft Light", "AREA")
key_light.size, key_light.energy, key_light.color = 0.35, 6.0, (1.0, 0.80, 0.62)
kl = link(bpy.data.objects.new("Camera Soft Light", key_light))
kl.parent = cam
kl.location = (0.12, 0.10, 0.0)                         # just beside the lens, aimed with it
kl.visible_camera = False
cam_data.dof.use_dof = True
focus = link(bpy.data.objects.new("Focus", None))   # follows the marble, then the tree (focus_object can't be keyed)
cam_data.dof.focus_object = focus
cam_data.dof.aperture_fstop = 2.8
cam_data.clip_start = 0.01
times = np.arange(FRAMES) / FPS
T_FIRST, T_LAST = hits[0][0], hits[-1][0]
first_spot = hits[0][1] + Vector((0, 0, 0.10))


def followed(t):
    """What the camera follows: the first landing (with the star above) until the marble arrives,
    then the marble; the first demo opened on a marble floating in empty air."""
    return first_spot if t < T_FIRST - 0.15 else marble_pos(t)


pos = np.array([followed(t)[:] for t in times])
win = int(0.45 * FPS)                                   # smooth the follow so hops read as motion
ker = np.ones(win) / win
smooth = np.stack([np.convolve(np.pad(pos[:, i], (win // 2, win - win // 2 - 1), mode="edge"), ker, "valid")
                   for i in range(3)], axis=1)
# ending: a medium shot of the glowing upper tree (the full-tree wide shot in demo 2 showed how
# sparse this natural fir is: thin trunk, clumped ornaments, bright window)
WIDE_LOC, WIDE_LOOK = Vector((0.55, -1.45, 1.30)), Vector((0, 0, 1.22))
PULL0, PULL1 = T_LAST + 0.35, T_LAST + 1.9
for f in range(1, FRAMES + 1):
    t = (f - 1) / FPS
    m = Vector(smooth[f - 1])
    ang = math.atan2(m.y, m.x) + 0.30                  # a little ahead of the ball around the tree
    R = radius_at(m.z)
    dist = R + 0.55
    loc = Vector((dist * math.cos(ang), dist * math.sin(ang), m.z + 0.16))
    tgt = Vector((m.x * 0.85, m.y * 0.85, m.z - 0.02))
    if t > PULL0:                                       # ending: ease back to reveal the lit tree
        u = min(1.0, (t - PULL0) / (PULL1 - PULL0))
        u = u * u * (3 - 2 * u)
        if not hasattr(sys, "_held"):
            sys._held = (loc.copy(), tgt.copy())
        loc = sys._held[0].lerp(WIDE_LOC, u)
        tgt = sys._held[1].lerp(WIDE_LOOK, u)
        cam_data.dof.aperture_fstop = 2.8 + 1.2 * u    # a little more of the tree sharp
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
    fpt = followed(t) if t <= PULL0 else marble_pos(PULL0).lerp(WIDE_LOOK, u)   # demo 2: focusing the
    # still-unseen marble high above blurred the whole opening; followed() = the first landing
    focus.location = fpt
    focus.keyframe_insert("location", frame=f)
    cam.location, look.location = loc, tgt
    cam.keyframe_insert("location", frame=f)
    look.keyframe_insert("location", frame=f)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"tree scene -> {OUT}: {len(hits)} landings, {FRAMES} frames, tree {len(me.vertices)} verts")
