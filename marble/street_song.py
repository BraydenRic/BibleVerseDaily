"""Full-length "marble on the same street" video synced to a REAL song: the
marble hits every sung note (hits.json from marble/snowman/vocal_hits.py),
hides in chimneys through the longest held notes, and lands home on the last.
Grown from the 10 s proof of concept (street_poc.py).

Design (user OK 2026-12-12), built for viewer psychology:
- the goal is visible from frame one (curiosity gap): a glowing house at the
  vanishing point of a dead-straight street; the marble drops in from the sky;
- mostly predictable hits (roof, tree, roof...) with one impossible moment:
  into a chimney, out of another chimney three houses ahead on the next note;
- every hit turns that house's windows on, so the lit street is a progress bar;
- it lands on the goal house's porch on the long last note and the whole
  street lights up.

Own marble engine (no Marble Studio): given hit points P_i and note times
t_i, each hop is the ballistic arc that leaves P_i and reaches P_i+1 exactly
Δt later under constant gravity: v0 = (ΔP − ½·g·Δt²)/Δt. Treetop contact
points are solved so the sphere's normal bisects the in/out velocities
(looks like a real bounce); roof hits are on the ridge (an edge can send the
marble anywhere).

    blender.exe -b --factory-startup --python marble/street_poc.py -- <song_dir> [fps]
reads <song_dir>/hits.json + song.wav, writes <song_dir>/street_song.blend
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
SONG = args[0]
FPS = int(args[1]) if len(args) > 1 else 30
data = json.load(open(os.path.join(SONG, "hits.json")))
hits = data["hits"]
PRE = 0.6                 # seconds of pre-roll: the marble drops in from the sky
TAIL = 1.6                # seconds after the landing
G = 46.0                  # toy-world gravity: ~0.5 unit hops at an eighth note
HMAX = 1.3                # long held notes: lower gravity so the arc floats instead of rocketing up
R_MARBLE = 0.2

SIDE_X = 2.4              # house centre distance from the street's centre line
SPACING = 2.0             # house pitch along the street
HOUSE_W, HOUSE_D, HOUSE_H, ROOF_H = 1.4, 1.4, 1.1, 0.6
TREE_X, TREE_R, TREE_Z = 1.35, 0.42, 1.2
PASTELS = [(1.0, 0.52, 0.68), (0.42, 0.84, 0.68), (0.48, 0.68, 1.0), (1.0, 0.82, 0.42), (0.70, 0.55, 1.0)]   # saturated: the snow mutes them

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene = bpy.context.scene


# --------------------------------------------------------------- materials --
def attr_node(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = "OBJECT"
    a.attribute_name = name
    return a


def material(name, colour, rough=0.45, coat=0.0, glow_prop=None, glow_colour=None, glow_peak=1.6,
             metallic=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Transmission Weight"].default_value = transmission
    if transmission:
        b.inputs["IOR"].default_value = 1.5
        m.surface_render_method = "DITHERED"
        if hasattr(m, "use_raytrace_refraction"):
            m.use_raytrace_refraction = True
    if glow_prop:
        a = attr_node(nt, glow_prop)
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = glow_peak
        nt.links.new(a.outputs["Fac"], mul.inputs[0])
        nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
        b.inputs["Emission Color"].default_value = (*(glow_colour or colour), 1)
    return m


M_ROOF = material("Roof snow", (0.93, 0.95, 1.0), rough=0.55, glow_prop="glow", glow_colour=(1.0, 0.9, 0.75), glow_peak=1.4)
M_TRIM = material("Trim", (0.97, 0.97, 0.97), rough=0.5)
M_WINDOW = material("Window", (0.06, 0.08, 0.14), rough=0.1, coat=1.0, glow_prop="lit",
                    glow_colour=(1.0, 0.70, 0.36), glow_peak=9.0)
M_CHIMNEY = material("Chimney", (0.80, 0.62, 0.62), rough=0.6)
M_LEAF = material("Frosted tree", (0.62, 0.86, 0.80), rough=0.6, glow_prop="glow", glow_colour=(1.0, 0.72, 0.30), glow_peak=0.7)   # warm gold: a white flash read as a second marble
M_TRUNK = material("Trunk", (0.35, 0.22, 0.14), rough=0.7)
M_LAWN = material("Snow", (0.88, 0.92, 1.0), rough=0.6)
M_ROAD = material("Road", (0.16, 0.17, 0.22), rough=0.35, coat=0.5)   # a little wet: the lit windows reflect
M_WALK = material("Sidewalk", (0.80, 0.84, 0.92), rough=0.5)
M_MARBLE = material("Snowball marble", (1.0, 1.0, 1.0), rough=0.15, coat=1.0, glow_prop="always",
                    glow_colour=(0.9, 0.95, 1.0), glow_peak=1.2)
M_CLOUD = material("Cloud", (0.70, 0.66, 0.85), rough=0.9)
M_PUFF = material("Puff", (1.0, 1.0, 1.0), rough=0.9)
M_DOOR_LIGHT = material("Door light", (1.0, 0.8, 0.5), glow_prop="lit", glow_colour=(1.0, 0.78, 0.45), glow_peak=6.0)
WALLS = [material(f"Wall {i}", c, rough=0.5) for i, c in enumerate(PASTELS)]


# ----------------------------------------------------------------- objects --
def box(name, loc, size, mat_):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bev = ob.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.02, 2
    ob.data.materials.append(mat_)
    return ob


def gable_roof(name, loc, w, d, h, mat_):
    """Prism roof, ridge along X (across the street), so each house is its own peak."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hw, hd = w / 2 + 0.08, d / 2 + 0.1
    v = [bm.verts.new(p) for p in ((-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0), (-hw, 0, h), (hw, 0, h))]
    for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat_)
    bev = ob.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.03, 3
    return ob


houses = {}          # (side, k) -> dict of parts


def house(side, k, colour_i, scale=1.0, goal=False):
    x = 0.0 if goal else side * SIDE_X
    y = 2.0 + k * SPACING
    w, d, h, rh = HOUSE_W * scale, HOUSE_D * scale, HOUSE_H * scale, ROOF_H * scale
    body = box(f"House_{side}_{k}", (x, y, h / 2), (w, d, h), WALLS[colour_i % len(WALLS)])
    roof = gable_roof(f"Roof_{side}_{k}", (x, y, h), w, d, rh, M_ROOF)
    roof["glow"] = 0.0
    chim = box(f"Chimney_{side}_{k}", (x + w * 0.25, y + d * 0.18, h + rh * 0.75), (0.2 * scale, 0.2 * scale, 0.55 * scale),
               M_CHIMNEY)
    # windows face the street (toward x=0); goal house windows face the camera (-Y)
    wins = []
    if goal:
        spots = [((-0.33 * w, -d / 2 - 0.01, h * 0.62), (0.26 * w, 0.02, 0.24 * h)),
                 ((0.33 * w, -d / 2 - 0.01, h * 0.62), (0.26 * w, 0.02, 0.24 * h))]
    else:
        face = -side * (w / 2 + 0.01)
        spots = [((face, -0.27 * d, h * 0.58), (0.02, 0.34 * d, 0.34 * h)),
                 ((face, 0.27 * d, h * 0.58), (0.02, 0.34 * d, 0.34 * h))]
    for off, size in spots:
        wn = box(f"Window_{side}_{k}", (x + off[0], y + off[1], off[2]), size, M_WINDOW)
        wn["lit"] = 0.0
        wins.append(wn)
    door = None
    if goal:
        door = box("Goal_door", (x, y - d / 2 - 0.012, 0.22 * h + 0.02), (0.24 * w, 0.02, 0.42 * h), M_DOOR_LIGHT)
        door["lit"] = 1.0
        box("Goal_porch", (x, y - d / 2 - 0.35, 0.05), (0.8 * w, 0.7, 0.1), M_TRIM)
    houses[(side, k)] = dict(body=body, roof=roof, chimney=chim, windows=wins, x=x, y=y,
                             ridge=Vector((x, y, h + rh)), chimney_top=Vector((chim.location.x, chim.location.y,
                                                                               h + rh * 0.75 + 0.275 * scale)),
                             door=door)
    return houses[(side, k)]


trees = {}


def tree(side, k):
    x, y = side * TREE_X, 2.0 + k * SPACING + SPACING / 2
    bpy.ops.mesh.primitive_uv_sphere_add(radius=TREE_R, location=(x, y, TREE_Z), segments=48, ring_count=24)
    crown = bpy.context.active_object
    crown.name = f"Tree_{side}_{k}"
    crown.data.materials.append(M_LEAF)
    bpy.ops.object.shade_smooth()
    crown["glow"] = 0.0
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=TREE_Z, location=(x, y, TREE_Z / 2), vertices=16)
    bpy.context.active_object.data.materials.append(M_TRUNK)
    trees[(side, k)] = dict(crown=crown, centre=Vector((x, y, TREE_Z)))
    return trees[(side, k)]


# -------------------------------------------------------------- the path ----
# hit pattern, one entry per note: ("roof"/"tree", side, k). Zigzag: four hops on
# one side, cross over a pair of trees, four on the other side...
N = len(hits)
TELEPORT = {i for i, h in enumerate(hits) if h.get("teleport")}   # into a chimney here, out 3 houses on at the next note
pattern = []
k = 0
side = -1
step = 0
while len(pattern) < N - 1:
    i = len(pattern)
    if i in TELEPORT:
        pattern.append(("chimney_in", side, k))
        pattern.append(("chimney_out", side, k + 3))
        k += 3
        continue
    phase = step % 6
    if phase in (0, 2):
        pattern.append(("roof", side, k))
    elif phase in (1, 3):
        pattern.append(("tree", side, k))
        k += 1
    elif phase == 4:
        pattern.append(("tree", side, k))
    else:
        side = -side
        pattern.append(("tree", side, k))
        k += 1
    step += 1
pattern = pattern[:N - 1]
last_k = max(p[2] for p in pattern) + 2
goal_k = last_k + 1

# build the street around the path
for kk in range(-2, goal_k):
    for s in (-1, 1):
        house(s, kk, kk * 2 + (0 if s < 0 else 1))
        tree(s, kk)
goal = house(0, goal_k, 3, scale=1.35, goal=True)
for wn in goal["windows"]:
    wn["lit"] = 1.0
street_len = 2.0 + goal_k * SPACING + 6
box("Road", (0, street_len / 2 - 6, -0.02), (2.0, street_len + 12, 0.04), M_ROAD)
for s in (-1, 1):
    box(f"Walk_{s}", (s * 1.35, street_len / 2 - 6, 0.0), (0.7, street_len + 12, 0.06), M_WALK)
    box(f"Lawn_{s}", (s * 6.0, street_len / 2 - 6, -0.03), (8.6, street_len + 12, 0.04), M_LAWN)
box("Lawn_end", (0, street_len + 8, -0.03), (24, 20, 0.04), M_LAWN)

# targets
pts, kinds, owners = [], [], []
for kind, s, kk in pattern:
    if kind == "roof":
        h = houses[(s, kk)]
        pts.append(h["ridge"] + Vector((0, 0, R_MARBLE)))
        owners.append(("house", (s, kk)))
    elif kind == "tree":
        t = trees[(s, kk)]
        pts.append(t["centre"] + Vector((0, 0, TREE_R + R_MARBLE)))
        owners.append(("tree", (s, kk)))
    else:
        h = houses[(s, kk)]
        pts.append(h["chimney_top"] + Vector((0, 0, R_MARBLE * 0.3)))
        owners.append(("house", (s, kk)))
    kinds.append(kind)
landing = Vector((goal["x"], goal["y"] - HOUSE_D * 1.35 / 2 - 0.35, 0.1 + R_MARBLE))
pts.append(landing)
kinds.append("landing")
owners.append(("goal", None))
times = [h["t"] for h in hits]
g_vec = Vector((0, 0, -G))


def seg_gravity(dt):
    return Vector((0, 0, -min(G, 8 * HMAX / (dt * dt))))


def solve_velocities():
    vs = []
    for i in range(len(pts) - 1):
        dt = times[i + 1] - times[i]
        vs.append((pts[i + 1] - pts[i] - 0.5 * seg_gravity(dt) * dt * dt) / dt)
    return vs


# treetop contact: move the contact point so the sphere normal bisects in/out velocity
for _ in range(4):
    vel = solve_velocities()
    for i in range(1, len(pts) - 1):
        if kinds[i] != "tree":
            continue
        dt_in = times[i] - times[i - 1]
        v_in = vel[i - 1] + seg_gravity(dt_in) * dt_in
        n = (vel[i] - v_in)
        if n.length < 1e-6:
            continue
        n.normalize()
        if n.z < 0.35:                       # keep contacts on the top half of the crown
            n.z = 0.35
            n.normalize()
        centre = trees[owners[i][1]]["centre"]
        pts[i] = centre + n * (TREE_R + R_MARBLE)
vel = solve_velocities()

# ----------------------------------------------------------------- marble ---
bpy.ops.mesh.primitive_uv_sphere_add(radius=R_MARBLE, segments=64, ring_count=32)
marble = bpy.context.active_object
marble.name = "Marble"
marble.data.materials.append(M_MARBLE)
marble["always"] = 1.0
bpy.ops.object.shade_smooth()

scene.render.fps = FPS
f_of = lambda t: 1 + round((t + PRE) * FPS)
end_t = times[-1] + TAIL
scene.frame_start, scene.frame_end = 1, f_of(end_t)


def pos_at(t):
    """Marble centre at song time t (s); None while hidden inside a chimney."""
    if t < times[0]:                                     # drop-in from the sky
        u = (t + PRE) / (times[0] + PRE)                 # the first hit can come a little after t=0
        start = pts[0] + Vector((0, -1.0, 6.0))
        return start.lerp(pts[0], u * u)
    for i in range(len(pts) - 1):
        if times[i] <= t < times[i + 1]:
            if kinds[i] == "chimney_in":
                return None
            dt = t - times[i]
            return pts[i] + vel[i] * dt + 0.5 * seg_gravity(times[i + 1] - times[i]) * dt * dt
    # after landing: roll toward the door and stop on the porch
    u = min(1.0, (t - times[-1]) / 0.8)
    return pts[-1] + Vector((0, 0.45 * (1 - (1 - u) ** 2), 0))


cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.data.lens = 32
scene.collection.objects.link(cam)
scene.camera = cam
track = []
for f in range(scene.frame_start, scene.frame_end + 1):
    t = (f - 1) / FPS - PRE
    p = pos_at(t)
    hidden = p is None
    if hidden:                                            # inside a chimney: keep it below that roof
        j = max(k for k in range(len(times)) if times[k] <= t and kinds[k] == "chimney_in")
        p = pts[j] - Vector((0, 0, 0.6))
    marble.location = p
    marble.keyframe_insert("location", frame=f)
    marble.hide_render = hidden
    marble.keyframe_insert("hide_render", frame=f)
    track.append(Vector(p))

# camera: behind and above, smoothed along the marble's progress; always sees the goal
smooth = []
for i in range(len(track)):
    w = track[max(0, i - 12): i + 13]
    smooth.append(sum(w, Vector()) / len(w))
for f, sp in zip(range(scene.frame_start, scene.frame_end + 1), smooth):
    cam.location = Vector((sp.x * 0.6, sp.y - 4.8, 3.7))      # follow the marble across the street, above the trees
    target = Vector((sp.x * 0.55, sp.y + 2.6, 1.2))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

# --------------------------------------------------------------- hit fx -----
def pulse(ob, prop, f, peak=1.0, fade=0.35):
    ob[prop] = 0.0
    ob.keyframe_insert(f'["{prop}"]', frame=f - 1)
    ob[prop] = peak
    ob.keyframe_insert(f'["{prop}"]', frame=f)
    ob[prop] = 0.0
    ob.keyframe_insert(f'["{prop}"]', frame=f + fade * FPS)


def squash(ob, f, amt=0.12):
    base = ob.scale.copy()
    for df, s in ((-1, 1.0), (0, 1 - amt), (3, 1 + amt * 0.4), (6, 1.0)):
        ob.scale = base * s
        ob.keyframe_insert("scale", frame=f + df)
    ob.scale = base


def light_windows(h, f):
    for wn in h["windows"]:
        wn["lit"] = 0.0
        wn.keyframe_insert('["lit"]', frame=f - 1)
        wn["lit"] = 1.0
        wn.keyframe_insert('["lit"]', frame=f)


for i, (kind, owner) in enumerate(zip(kinds, owners)):
    f = f_of(times[i])
    if owner[0] == "house":
        h = houses[owner[1]]
        pulse(h["roof"], "glow", f)
        light_windows(h, f)
    elif owner[0] == "tree":
        t = trees[owner[1]]
        pulse(t["crown"], "glow", f)
        squash(t["crown"], f)
        # the house beside the tree lights up too (progress along the street)
        light_windows(houses[owner[1]], f)
    if kind == "chimney_out":
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.25, subdivisions=3, location=pts[i] + Vector((0, 0, 0.15)))
        puff = bpy.context.active_object
        puff.name = "Puff"
        puff.data.materials.append(M_PUFF)
        bpy.ops.object.shade_smooth()
        for df, s in ((-2, 0.0), (0, 0.6), (4, 1.4), (10, 0.0)):
            puff.scale = (s, s, s)
            puff.keyframe_insert("scale", frame=f + df)
# the finale: every window on the street lights up on the landing note
f_land = f_of(times[-1])
for h in houses.values():
    for wn in h["windows"]:
        if wn.animation_data is None or wn["lit"] < 0.5:
            wn["lit"] = 0.0
            wn.keyframe_insert('["lit"]', frame=f_land - 1)
            wn["lit"] = 1.0
            wn.keyframe_insert('["lit"]', frame=f_land + 2)

# ------------------------------------------------------------- sky + light --
world = bpy.data.worlds.new("Blue hour")
world.use_nodes = True
nt = world.node_tree
bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (1.0, 0.62, 0.55, 1)        # peach horizon
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.08, 0.12, 0.38, 1)       # deep blue zenith
mid = ramp.color_ramp.elements.new(0.45)
mid.color = (0.55, 0.45, 0.78, 1)                                 # lavender band
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 0.24
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.8
scene.world = world
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 1.6, 0.3, (1.0, 0.80, 0.65)
sun.rotation_euler = Vector((0.45, 1.0, -0.55)).normalized().to_track_quat("-Z", "Y").to_euler()   # low, from behind-left of the camera
scene.collection.objects.link(sun)
# round clouds above the far street
import random
random.seed(7)
for c in range(7):
    cx, cy, cz = random.uniform(-7, 7), random.uniform(18, street_len + 10), random.uniform(7, 10)
    for b in range(4):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.9, 1.5),
                                             location=(cx + b * 1.1 - 1.6, cy, cz + random.uniform(-0.3, 0.3)),
                                             segments=32, ring_count=16)
        bpy.context.active_object.data.materials.append(M_CLOUD)
        bpy.ops.object.shade_smooth()

# --------------------------------------------------------------- render -----
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.use_raytracing = True
scene.eevee.taa_render_samples = 64
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.25
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -0.3
scene.use_nodes = True
tree_nt = scene.node_tree
rl = next(n for n in tree_nt.nodes if n.type == "R_LAYERS")
comp = next(n for n in tree_nt.nodes if n.type == "COMPOSITE")
glare = tree_nt.nodes.new("CompositorNodeGlare")
glare.glare_type, glare.quality = "BLOOM", "HIGH"
tree_nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
tree_nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
# sound: the arrangement starts PRE seconds in, so the first note meets the first roof
seq = scene.sequence_editor_create()
seq.strips.new_sound("Song", os.path.join(SONG, "song.wav"), channel=1, frame_start=f_of(0.0))
out = os.path.join(SONG, "street_song.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"street song: {N} hits, {len(houses)} houses, frames {scene.frame_end}, saved {out}")
