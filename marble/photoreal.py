"""Photoreal pass for a finished course (after add_strike_fx + apply_background):
Cycles on the GPU, a real studio HDRI in the reflections, depth of field, and a
night backdrop of out-of-focus fairy lights instead of the flat wall.

Why (user, 2026-12-12, on Snowman v2): "the background just kind of looks a
little bit bland and low definition … the notes could look more HD or like 4K
… when I'm watching these videos it literally looks like it's too real to be
true." EEVEE's raster look reads as "game"; path tracing gives real glass on
the marble, real metal reflections and soft contact shadows. Bokeh lights give
the background depth and detail without competing with the instruments.

    blender.exe -b course_final.blend --python marble/photoreal.py -- <out.blend> [samples] [fstop]

Needs ~/hdri/ph/studio_small_09_2k.exr (Poly Haven, CC0):
    https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/studio_small_09_2k.exr
"""
import math
import os
import random
import subprocess
import sys

import bmesh
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
SAMPLES = int(args[1]) if len(args) > 1 else 128  # 48 left denoiser blotches in the glass; 128 = clean
# Non-physical f-stop on purpose: at Marble Studio's camera distance a real f/2.8
# blurred the background lights ~4 px (they read as sharp stars, test 2026-12-12).
FSTOP = float(args[2]) if len(args) > 2 else 1.0   # 0.5 softened keys right next to the marble
HDRI = subprocess.run(["wslpath", "-w", os.path.expanduser("~/hdri/ph/studio_small_09_2k.exr")],
                      capture_output=True, text=True).stdout.strip() if os.name != "nt" else None
if not HDRI:   # running in Windows Blender: build the WSL path by hand
    HDRI = r"\\wsl.localhost\Ubuntu\home\lm1\hdri\ph\studio_small_09_2k.exr"
# 4th arg: LIGHT = "xmas" (default since v8) lights + reflects with Poly Haven's
# christmas_photo_studio_01_4k.exr (CC0): a real warm room with a tree and a
# fireplace. The instruments look photographed in it ("is this really the best we
# could do?", stills 2026-12-12); the plain studio HDRI looked like a render.
# 5th arg: PALETTE for what the camera sees: "warm" (dark amber + golden halo,
# matches the room light) or "navy" (the v5-v7 look).
LIGHT = args[3] if len(args) > 3 else "xmas"
PALETTE = args[4] if len(args) > 4 else "warm"
if LIGHT == "xmas":
    HDRI = r"\\wsl.localhost\Ubuntu\home\lm1\hdri\ph\christmas_photo_studio_01_4k.exr"
PALETTES = {"navy": ((0.002, 0.003, 0.010), (0.018, 0.030, 0.080), (0.35, 0.5, 1.0)),
            "warm": ((0.004, 0.002, 0.001), (0.045, 0.022, 0.010), (1.0, 0.62, 0.30))}
BG0, BG1, HALO_RGB = PALETTES[PALETTE]
sc = bpy.context.scene

# ---- Cycles on the GPU (OptiX), adaptive sampling + OptiX denoiser
sc.render.engine = "CYCLES"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cycles_gpu  # noqa: E402
cycles_gpu.enable(sc)          # also called by render_course.py: the device is a per-session preference
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True
# OpenImageDenoise, ACCURATE prefilter, HIGH quality, on the GPU: the OptiX
# denoiser left a sandy speckle on rough metal that shimmered in motion ("the
# keys look like they have static", user 2026-12-12). Measured on a glockenspiel
# crop (high-pass std): OptiX 128 spp 4.57, OptiX 512 spp 3.10, OIDN 128 spp 2.94
# at ~1 s more per frame. Grain was render noise, not texture.
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
sc.cycles.denoising_prefilter = "ACCURATE"
sc.cycles.denoising_quality = "HIGH"
if hasattr(sc.cycles, "denoising_use_gpu"):
    sc.cycles.denoising_use_gpu = True
sc.cycles.max_bounces = 6
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 8
sc.cycles.caustics_reflective = False   # caustics cost time and only add fireflies here
sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 0.5           # tames fireflies from the glass marble's caustics
sc.cycles.sample_clamp_indirect = 8.0
sc.render.use_persistent_data = True  # keeps the BVH between frames: much faster animation renders

# ---- colour: AgX for photographic highlights (the glow + lights roll off softly)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.0

# ---- world: the HDRI lights + reflects; the camera never sees it (deep night colour instead)
world = bpy.data.worlds.new("Photo World")
world.use_nodes = True
nt = world.node_tree
N = nt.nodes
for n in list(N):
    if n.type != "OUTPUT_WORLD":
        N.remove(n)
out = next(n for n in N if n.type == "OUTPUT_WORLD")
env = N.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(HDRI)
mapping = N.new("ShaderNodeMapping")
mapping.inputs["Rotation"].default_value = (0, 0, math.radians(180 if LIGHT == "xmas" else 200))
tc = N.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
studio = N.new("ShaderNodeBackground")
studio.inputs["Strength"].default_value = 1.0
nt.links.new(env.outputs["Color"], studio.inputs["Color"])
# what the camera sees: a deep night gradient in SCREEN space (Window coords),
# lighter navy near the top, near-black at the bottom, darker corners
night = N.new("ShaderNodeBackground")
night.inputs["Strength"].default_value = 1.0
win = N.new("ShaderNodeTexCoord")
sep = N.new("ShaderNodeSeparateXYZ")
nt.links.new(win.outputs["Window"], sep.inputs["Vector"])
grad = N.new("ShaderNodeValToRGB")
grad.color_ramp.elements[0].color = (*BG0, 1)
grad.color_ramp.elements[1].color = (*BG1, 1)
nt.links.new(sep.outputs["Y"], grad.inputs["Fac"])
dist = N.new("ShaderNodeVectorMath")
dist.operation = "DISTANCE"
dist.inputs[1].default_value = (0.5, 0.55, 0.0)
nt.links.new(win.outputs["Window"], dist.inputs[0])
vig = N.new("ShaderNodeMapRange")
vig.inputs["From Min"].default_value = 0.25
vig.inputs["From Max"].default_value = 0.8
vig.inputs["To Min"].default_value = 1.0
vig.inputs["To Max"].default_value = 0.35
nt.links.new(dist.outputs["Value"], vig.inputs["Value"])
shade = N.new("ShaderNodeMix")
shade.data_type = "RGBA"
shade.blend_type = "MULTIPLY"
shade.inputs["Factor"].default_value = 1.0
nt.links.new(grad.outputs["Color"], shade.inputs[6])
nt.links.new(vig.outputs["Result"], shade.inputs[7])
nt.links.new(shade.outputs[2], night.inputs["Color"])
lp = N.new("ShaderNodeLightPath")
mix = N.new("ShaderNodeMixShader")
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
nt.links.new(studio.outputs["Background"], mix.inputs[1])
nt.links.new(night.outputs["Background"], mix.inputs[2])
nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
sc.world = world

# ---- lights: softboxes reflect only (Cycles: no diffuse ray visibility), the sun stays soft
for ob in bpy.data.objects:
    if ob.name.startswith("BG_Softbox"):
        ob.visible_diffuse = False
        ob.data.energy *= 0.6 * (0.5 if LIGHT == "xmas" else 1.0)
    if ob.name == "BG_Sun":
        ob.data.energy = 3.5 * (0.5 if LIGHT == "xmas" else 1.0)
        ob.data.angle = math.radians(8)

# ---- backdrop: hide the flat wall, put a deep night plane far behind + fairy lights
wall = bpy.data.objects.get("MMS_Wall")
if wall:
    wall.hide_render = True
keys = [o for o in bpy.data.objects if "MMS_T" in o.keys()]
pts = [o.matrix_world.translation for o in keys]
x0, x1 = min(p.x for p in pts) - 9, max(p.x for p in pts) + 9
z0, z1 = min(p.z for p in pts) - 12, max(p.z for p in pts) + 10

# (No backdrop plane: a lit plane read as a flat wall with a hard edge, test 2026-12-12.
# The camera sees the world's night gradient instead.)

random.seed(7)
WARM = [(1.0, 0.72, 0.38), (1.0, 0.80, 0.50), (1.0, 0.62, 0.30), (1.0, 0.86, 0.66)]
ACCENT = [(0.45, 0.65, 1.0), (1.0, 0.45, 0.45), (0.55, 1.0, 0.70)]
light_mats = []
# dim enough that each out-of-focus disc stays see-through (at 18 they clipped to
# solid cream balls); three brightness tiers so the field has depth
TIERS = (1.6, 3.2, 6.0)
PALETTE = [(c, k) for c in WARM + ACCENT for k in TIERS]
for i, (c, k) in enumerate(PALETTE):
    m = bpy.data.materials.new(f"Fairy {i}")
    m.use_nodes = True
    m.node_tree.nodes.remove(m.node_tree.nodes["Principled BSDF"])
    em = m.node_tree.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*c, 1)
    em.inputs["Strength"].default_value = k
    m.node_tree.links.new(em.outputs["Emission"], m.node_tree.nodes["Material Output"].inputs["Surface"])
    light_mats.append(m)
bm = bmesh.new()
# far behind (8-32) so depth of field turns them into soft bokeh discs; the
# region widens with depth to fill the camera's view at that distance
# Background "B" (user + A/B stills, 2026-12-12): a FEW big soft lights far back.
# Hundreds of small soft dots (+ snow) read as grain/dust and made the whole
# frame look low quality ("the background … just looks fuzzy").
count = int((x1 - x0 + 10) * (z1 - z0 + 6) * 0.012)
for _ in range(count):
    y = random.uniform(22.0, 40.0)
    centre = Vector((random.uniform(x0 - 5, x1 + 5), y, random.uniform(z0 - 4, z1 + 4)))
    geom = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(0.25, 0.45))
    for v in geom["verts"]:
        v.co += centre
    ci = random.randrange(len(WARM)) if random.random() < 0.85 else len(WARM) + random.randrange(len(ACCENT))
    mi = ci * len(TIERS) + random.choices(range(len(TIERS)), weights=(5, 3, 1))[0]
    for f in {f for v in geom["verts"] for f in v.link_faces}:
        f.material_index = mi
me = bpy.data.meshes.new("Fairy Lights")
bm.to_mesh(me)
bm.free()
fairy = bpy.data.objects.new("Fairy Lights", me)
BOKEH = False   # user 2026-12-12: "the dots in the background don't look the best" -> off; the halo below stays
for m in light_mats:
    fairy.data.materials.append(m)
fairy.visible_diffuse = False      # they read as distant lights, not as lamps lighting the keys
fairy.visible_shadow = False
sc.collection.objects.link(fairy)
fairy.hide_render = not BOKEH

# ---- soft blue glow behind the marble (background "S2", user's pick 2026-12-12):
# a camera-parented transparent plane 45 units back with a spherical emission
# gradient, so a gentle halo always sits behind the ball and the scene has sheen.
halo_mat = bpy.data.materials.new("Halo")
halo_mat.use_nodes = True
hn = halo_mat.node_tree
hn.nodes.remove(hn.nodes["Principled BSDF"])
h_em = hn.nodes.new("ShaderNodeEmission")
h_em.inputs["Color"].default_value = (*HALO_RGB, 1)
h_grad = hn.nodes.new("ShaderNodeTexGradient")
h_grad.gradient_type = "SPHERICAL"
h_tc = hn.nodes.new("ShaderNodeTexCoord")
h_map = hn.nodes.new("ShaderNodeMapping")
# softer, wider glow (user after Snowman, 2026-12-12: "a bit overpowering … maybe a tiny bit less
# noticeable, maybe more spread out for future"): radius 14 -> 22, falloff power 2 -> 1.6, and
# the emission scaled to 0.5 (HALO_GAIN)
HALO_RADIUS, HALO_POWER, HALO_GAIN = 22.0, 1.6, 0.5
h_map.inputs["Scale"].default_value = (1 / HALO_RADIUS,) * 3
hn.links.new(h_tc.outputs["Object"], h_map.inputs["Vector"])
hn.links.new(h_map.outputs["Vector"], h_grad.inputs["Vector"])
h_pow = hn.nodes.new("ShaderNodeMath")
h_pow.operation = "POWER"
h_pow.inputs[1].default_value = HALO_POWER
hn.links.new(h_grad.outputs["Fac"], h_pow.inputs[0])
h_gain = hn.nodes.new("ShaderNodeMath")
h_gain.operation = "MULTIPLY"
h_gain.inputs[1].default_value = HALO_GAIN
hn.links.new(h_pow.outputs[0], h_gain.inputs[0])
hn.links.new(h_gain.outputs[0], h_em.inputs["Strength"])
h_tr = hn.nodes.new("ShaderNodeBsdfTransparent")
h_mix = hn.nodes.new("ShaderNodeMixShader")
hn.links.new(h_pow.outputs[0], h_mix.inputs["Fac"])
hn.links.new(h_tr.outputs[0], h_mix.inputs[1])
hn.links.new(h_em.outputs[0], h_mix.inputs[2])
hn.links.new(h_mix.outputs[0], hn.nodes["Material Output"].inputs["Surface"])
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40.0)    # covers the wider halo
me = bpy.data.meshes.new("Halo")
bm.to_mesh(me)
bm.free()
halo = bpy.data.objects.new("Halo", me)
halo.data.materials.append(halo_mat)
sc.collection.objects.link(halo)
halo.parent = sc.camera
halo.matrix_parent_inverse.identity()
halo.location = (0, 0.5, -45.0)
halo.visible_diffuse = False
halo.visible_shadow = False
print(f"backdrop x {x0:.1f}..{x1:.1f} z {z0:.1f}..{z1:.1f}, {count} fairy lights")

# ---- gentle snowfall (Snowman): layers of small flakes in front of and behind the
# course, each layer falling at its own speed with a slow sideways sway. Depth of
# field blurs the near ones into soft discs, so they add depth without hiding keys.
fps = sc.render.fps / sc.render.fps_base
dur = (sc.frame_end - sc.frame_start) / fps
snow_mat = bpy.data.materials.new("Snow")
snow_mat.use_nodes = True
sb = snow_mat.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
sb.inputs["Roughness"].default_value = 0.6
sb.inputs["Emission Color"].default_value = (0.9, 0.95, 1.0, 1)
sb.inputs["Emission Strength"].default_value = 0.35      # stays readable against the night
SNOW = False   # v4 snow: dropped with the small bokeh (read as fuzz). Kept for a future try.
LAYERS = () if not SNOW else (  # y range (- = toward camera), density per unit^2, radius range, fall speed u/s
    ((-2.6, -1.2), 0.025, (0.018, 0.03), 0.85),
    ((0.8, 3.0), 0.10, (0.012, 0.022), 0.6),
    ((3.0, 7.0), 0.10, (0.015, 0.028), 0.4),
)
for li, ((ya, yb), dens, (ra, rb), speed) in enumerate(LAYERS):
    fall = speed * dur + 2
    sx0, sx1, sz0, sz1 = x0 - 5, x1 + 5, z0 - 6, z1 + 6 + fall
    bm = bmesh.new()
    n_flakes = int((sx1 - sx0) * (sz1 - sz0) * dens)
    for _ in range(n_flakes):
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(ra, rb))
        c = Vector((random.uniform(sx0, sx1), random.uniform(ya, yb), random.uniform(sz0, sz1)))
        for v in g["verts"]:
            v.co += c
    me = bpy.data.meshes.new(f"Snow {li}")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(f"Snow {li}", me)
    ob.data.materials.append(snow_mat)
    ob.visible_shadow = False
    sc.collection.objects.link(ob)
    ob.location = (0, 0, 0)
    ob.keyframe_insert("location", index=2, frame=sc.frame_start)
    ob.location = (0, 0, -speed * dur)
    ob.keyframe_insert("location", index=2, frame=sc.frame_end)
    ob.location = (0, 0, 0)
    ob.keyframe_insert("location", index=0, frame=sc.frame_start)
    fc_z = next(f for f in ob.animation_data.action.fcurves if f.data_path == "location" and f.array_index == 2)
    for kp in fc_z.keyframe_points:
        kp.interpolation = "LINEAR"
    fc_x = next(f for f in ob.animation_data.action.fcurves if f.data_path == "location" and f.array_index == 0)
    sway = fc_x.modifiers.new("NOISE")
    sway.scale, sway.strength, sway.phase = 90.0, 0.5, li * 13.0
    print(f"snow layer {li}: {n_flakes} flakes, y {ya}..{yb}, {speed} u/s")

# ---- rim light: a soft box BEHIND the course aimed back at the camera, so every
# instrument gets a bright outline against the night (product-shot lighting)
rim = bpy.data.objects.new("Rim Light", bpy.data.lights.new("Rim Light", "AREA"))
rim.data.shape = "RECTANGLE"
rim.data.size, rim.data.size_y = 8.0, 3.0
rim.data.energy = 900.0
rim.data.color = (0.85, 0.9, 1.0)
rim.visible_camera = False
sc.collection.objects.link(rim)
rim.parent = sc.camera
rim.matrix_parent_inverse.identity()
rim.location = (0.0, 3.5, -11.0)                    # camera space: above and behind the course plane
rim.rotation_euler = (Vector((0, 0, -6.0)) - Vector(rim.location)).to_track_quat("-Z", "Y").to_euler()   # area lights shine along -Z

# ---- camera: depth of field focused on the marble
cam = sc.camera
marble = bpy.data.objects.get("Hero Marble")
cam.data.dof.use_dof = True
cam.data.dof.focus_object = marble
cam.data.dof.aperture_fstop = FSTOP
cam.data.dof.aperture_blades = 7
cam.data.dof.aperture_rotation = math.radians(10)

# ---- instruments: real-world wear on every glossy surface (v9, "can't we make
# them better?"): faint smudges + sparse micro-scratches in the roughness. Perfectly
# clean CG surfaces are a big part of what reads as "rendered".
def _wear(m, b):
    nt = m.node_tree
    N = nt.nodes
    base_r = b.inputs["Roughness"].default_value
    tc = N.new("ShaderNodeTexCoord")
    smudge = N.new("ShaderNodeTexNoise")
    smudge.inputs["Scale"].default_value = 3.5
    smudge.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], smudge.inputs["Vector"])
    sm = N.new("ShaderNodeMapRange")                       # patches, not an even haze
    sm.inputs["From Min"].default_value, sm.inputs["From Max"].default_value = 0.5, 0.75
    sm.inputs["To Min"].default_value, sm.inputs["To Max"].default_value = 0.0, 0.09
    nt.links.new(smudge.outputs["Fac"], sm.inputs["Value"])
    vor = N.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 22.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    sc_ = N.new("ShaderNodeMapRange")                      # thin bright lines = scratches
    sc_.inputs["From Min"].default_value, sc_.inputs["From Max"].default_value = 0.0, 0.012
    sc_.inputs["To Min"].default_value, sc_.inputs["To Max"].default_value = 0.14, 0.0
    nt.links.new(vor.outputs["Distance"], sc_.inputs["Value"])
    mask = N.new("ShaderNodeTexNoise")
    mask.inputs["Scale"].default_value = 1.5
    nt.links.new(tc.outputs["Object"], mask.inputs["Vector"])
    mk = N.new("ShaderNodeMapRange")                       # scratches only in some areas
    mk.inputs["From Min"].default_value, mk.inputs["From Max"].default_value = 0.55, 0.7
    nt.links.new(mask.outputs["Fac"], mk.inputs["Value"])
    scm = N.new("ShaderNodeMath"); scm.operation = "MULTIPLY"
    nt.links.new(sc_.outputs["Result"], scm.inputs[0]); nt.links.new(mk.outputs["Result"], scm.inputs[1])
    add1 = N.new("ShaderNodeMath"); add1.operation = "ADD"
    nt.links.new(sm.outputs["Result"], add1.inputs[0])
    add1.inputs[1].default_value = 0.0   # micro-scratches OFF: thin lines flickered as "static" in motion (user 2026-12-12)
    add2 = N.new("ShaderNodeMath"); add2.operation = "ADD"; add2.inputs[1].default_value = base_r
    add2.use_clamp = True
    nt.links.new(add1.outputs[0], add2.inputs[0])
    nt.links.new(add2.outputs[0], b.inputs["Roughness"])


for m in bpy.data.materials:
    if not m.use_nodes or not m.name.startswith("K2 "):
        continue
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or b.inputs["Roughness"].is_linked:
        continue
    if b.inputs["Roughness"].default_value < 0.35:      # glossy only (felt / velvet stay as they are)
        _wear(m, b)

# short shutter: the camera tracks the marble, so a long one smeared every key
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.15

# ---- the marble: clean clear glass with a candy-red ribbon (Marble Studio's own
# swirl + air bubbles turned into grimy white flecks under path tracing)
def _bsdf(name):
    m = bpy.data.materials.get(name)
    if not (m and m.use_nodes):
        return None, None
    return m, next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _replace_with_principled(name, **vals):
    m = bpy.data.materials.get(name)
    if m is None:
        return
    m.use_nodes = True
    nt2 = m.node_tree
    b = nt2.nodes.new("ShaderNodeBsdfPrincipled")
    for k, v in vals.items():
        b.inputs[k].default_value = v
    # Marble Studio's marble has SEPARATE Cycles and EEVEE outputs: wire every one
    # (only the active EEVEE output got the new glass at first, Cycles kept the swirl)
    for out2 in [n for n in nt2.nodes if n.type == "OUTPUT_MATERIAL"]:
        nt2.links.new(b.outputs["BSDF"], out2.inputs["Surface"])
        for l in list(out2.inputs["Volume"].links):
            nt2.links.remove(l)


_replace_with_principled("MMS_Marble_Mat", **{"Base Color": (1, 1, 1, 1), "Roughness": 0.0,
                                              "Transmission Weight": 1.0, "IOR": 1.52})
# candy-red ribbon; a faint self-glow so it stays red through the glass in the
# dark scene (without it the ribbon rendered grey, stills 2026-12-12)
_replace_with_principled("MMS_Marble_Ribbon_Mat", **{"Base Color": (0.85, 0.04, 0.08, 1), "Roughness": 0.2,
                                                     "Coat Weight": 1.0, "Coat Roughness": 0.02,
                                                     "Emission Color": (0.9, 0.05, 0.08, 1),
                                                     "Emission Strength": 0.6})
_replace_with_principled("MMS_Marble_Air_Mat", **{"Base Color": (1, 1, 1, 1), "Roughness": 0.0,
                                                  "Transmission Weight": 1.0, "IOR": 1.0, "Alpha": 0.0})
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("photoreal ->", OUT)
