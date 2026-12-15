"""Blender 4.5 Cycles OptiX scene for harmonograph/ — 3D Brushed-Gold Dual-Pendulum Harmonograph.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>
"""
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
curve_pts = d["curve_pts"]      # (960, 3)
pivot_l = d["pivot_l"]          # (3,)
pivot_r = d["pivot_r"]          # (3,)
stylus_pos = d["stylus_pos"]    # (T, 3)
bob_l_pos = d["bob_l_pos"]      # (T, 3)
bob_r_pos = d["bob_r_pos"]      # (T, 3)
draw_prog = d["draw_prog"]      # (T,)
lace_alpha = d["lace_alpha"]    # (T,)
glow_boost = d["glow_boost"]    # (T,)
TOTAL = len(draw_prog)
N_PTS = len(curve_pts)

if "," in FRAMES_ARG:
    FRAME_LIST = [int(x) for x in FRAMES_ARG.split(",") if x.strip()]
elif "-" in FRAMES_ARG:
    a, b = FRAMES_ARG.split("-")
    FRAME_LIST = list(range(int(a), int(b) + 1))
else:
    FRAME_LIST = [int(FRAMES_ARG)]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type in ("OPTIX", "CUDA")
scene.cycles.device = "GPU"
scene.cycles.samples = SPP
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPTIX"
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 4

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.25

# Pure midnight obsidian studio (ultra-low HDRI 0.04 so mirror stage stays jet-black!)
world = bpy.data.worlds.new("HarmonoWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.003, 0.008, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.04
else:
    w_bg_env.inputs["Color"].default_value = (0.05, 0.05, 0.08, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.06
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Elevated 3/4 view showing BOTH twin golden pendulums AND the entire luminous lace mandala below!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -7.8, 5.15)
cam_ob.rotation_euler = (math.radians(56.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("ChampagneKey", (4.2, -3.6, 6.2), (math.radians(38), 0.0, math.radians(42)), 580.0, (1.0, 0.88, 0.62), 3.6),
    ("RoseRim",      (-4.6, 2.8, 4.8), (math.radians(52), 0.0, math.radians(-128)), 420.0, (0.95, 0.56, 0.72), 4.0),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot
    lo.visible_glossy = False

# Circular Jet-Black Obsidian Mirror Table + Brushed-Gold Rim!
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=2.38, depth=0.16, location=(0.0, 0.0, -0.62))
tbl = bpy.context.active_object
tbl.name = "MirrorStage"
mat_tbl = bpy.data.materials.new("MatMirrorTable")
mat_tbl.use_nodes = True
tb = mat_tbl.node_tree.nodes["Principled BSDF"]
tb.inputs["Base Color"].default_value = (0.004, 0.004, 0.009, 1.0)
tb.inputs["Metallic"].default_value = 0.22
tb.inputs["Roughness"].default_value = 0.04
tb.inputs["Coat Weight"].default_value = 1.0
tb.inputs["Coat Roughness"].default_value = 0.02
tbl.data.materials.append(mat_tbl)

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.94, 0.74, 0.30, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.18

bpy.ops.mesh.primitive_torus_add(major_radius=2.38, minor_radius=0.055, location=(0.0, 0.0, -0.54))
rim = bpy.context.active_object
rim.name = "GoldTableRim"
rim.data.materials.append(mat_gold)

# Twin Brushed-Gold Pivot Towers (Left & Right)
for label, piv in [("Left", pivot_l), ("Right", pivot_r)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.055, depth=2.15, location=(float(piv[0]), float(piv[1]), 0.48))
    post = bpy.context.active_object
    post.name = f"Post_{label}"
    post.data.materials.append(mat_gold)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.11, location=(float(piv[0]), float(piv[1]), float(piv[2])))
    cap = bpy.context.active_object
    cap.name = f"PivotCap_{label}"
    cap.data.materials.append(mat_gold)

# Pendulum Rods + Faceted Crystal Counterweight Bobs + Articulated Linkage Rods
def make_rod(name, radius=0.024):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=1.0, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(mat_gold)
    return ob


def place_rod(ob, p0, p1):
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    L = max(1e-4, dv.length)
    ob.location = (v0 + v1) * 0.5
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
    ob.scale = (1.0, 1.0, L)


rod_l = make_rod("PendRodL", 0.026)
rod_r = make_rod("PendRodR", 0.026)
link_l = make_rod("LinkRodL", 0.018)
link_r = make_rod("LinkRodR", 0.018)

# Glowing Crystal Bobs (Rose-Gold left, Champagne-Cyan right)
bobs = []
for name, col in [("BobL", (1.0, 0.48, 0.62, 1.0)), ("BobR", (0.42, 0.86, 1.0, 1.0))]:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.22, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.name = name
    mat = bpy.data.materials.new(f"Mat{name}")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = col
    bs.inputs["Metallic"].default_value = 0.25
    bs.inputs["Roughness"].default_value = 0.05
    bs.inputs["Transmission Weight"].default_value = 0.78
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = col
    bs.inputs["Emission Strength"].default_value = 1.6
    ob.data.materials.append(mat)
    bobs.append(ob)

# Diamond Luminous Stylus Tip + Point Light
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.075, radius2=0.004, depth=0.28, location=(0.0, 0.0, 0.0))
sty_ob = bpy.context.active_object
sty_ob.name = "DiamondStylus"
sty_ob.rotation_euler = (math.radians(180), 0.0, 0.0)
mat_sty = bpy.data.materials.new("MatStylus")
mat_sty.use_nodes = True
sb = mat_sty.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (1.0, 0.90, 0.56, 1.0)
sb.inputs["Emission Color"].default_value = (1.0, 0.86, 0.46, 1.0)
sb.inputs["Emission Strength"].default_value = 10.5
sty_ob.data.materials.append(mat_sty)

pl_d = bpy.data.lights.new("StylusLight", "POINT")
pl_d.energy = 140.0
pl_d.color = (1.0, 0.84, 0.52)
pl_d.shadow_soft_size = 0.16
pl_ob = bpy.data.objects.new("StylusLight", pl_d)
scene.collection.objects.link(pl_ob)

# 3D Harmonograph Luminous Crystal Lace Ribbon Curve (bevel_factor_end animates 0 -> 1 cleanly!)
# Split into 3 color bands (outer rose-gold, mid warm champagne, inner jewel-gold) for rich depth!
lace_objs = []
bands = [
    ("LaceOuter", 0, N_PTS // 3 + 1,           (1.00, 0.52, 0.66, 1.0)),
    ("LaceMid",   N_PTS // 3, 2 * N_PTS // 3 + 1, (1.00, 0.78, 0.34, 1.0)),
    ("LaceInner", 2 * N_PTS // 3, N_PTS,       (0.46, 0.90, 1.00, 1.0)),
]
for bname, i0, i1, bcol in bands:
    cd = bpy.data.curves.new(bname, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.019
    cd.bevel_resolution = 4
    cd.use_map_taper = False
    sp = cd.splines.new("POLY")
    sub_pts = curve_pts[i0:i1]
    sp.points.add(len(sub_pts) - 1)
    for k, pt in enumerate(sub_pts):
        sp.points[k].co = (float(pt[0]), float(pt[1]), float(pt[2]), 1.0)
    co = bpy.data.objects.new(bname, cd)
    scene.collection.objects.link(co)
    mat = bpy.data.materials.new(f"Mat{bname}")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = bcol
    bs.inputs["Metallic"].default_value = 0.35
    bs.inputs["Roughness"].default_value = 0.08
    bs.inputs["Emission Color"].default_value = bcol
    bs.inputs["Emission Strength"].default_value = 2.4
    co.data.materials.append(mat)
    lace_objs.append((co, cd, bs, i0 / (N_PTS - 1), (i1 - 1) / (N_PTS - 1)))

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    sp = stylus_pos[f]
    bl = bob_l_pos[f]
    br = bob_r_pos[f]
    prog = float(draw_prog[f])
    alp = float(lace_alpha[f])
    gb_v = float(glow_boost[f])

    bobs[0].location = (float(bl[0]), float(bl[1]), float(bl[2]))
    bobs[1].location = (float(br[0]), float(br[1]), float(br[2]))
    place_rod(rod_l, pivot_l, bl)
    place_rod(rod_r, pivot_r, br)

    # Articulated linkage arms attach 42% down each pendulum rod to the diamond stylus!
    att_l = 0.58 * pivot_l + 0.42 * bl
    att_r = 0.58 * pivot_r + 0.42 * br
    sty_top = sp + np.array([0.0, 0.0, 0.15], np.float32)
    place_rod(link_l, att_l, sty_top)
    place_rod(link_r, att_r, sty_top)

    sty_ob.location = (float(sp[0]), float(sp[1]), float(sp[2]) + 0.14)
    pl_ob.location = (float(sp[0]), float(sp[1]), float(sp[2]) + 0.22)
    pl_d.energy = 110.0 + 180.0 * gb_v

    # Progressive reveal of the 3 jewel bands + clean alpha dissolve on seamless reset
    for co, cd, bs, u0, u1 in lace_objs:
        if alp < 0.02 or prog <= u0 + 1e-4:
            co.hide_render = True
        else:
            co.hide_render = False
            local_u = min(1.0, (prog - u0) / max(1e-5, u1 - u0))
            cd.bevel_factor_end = local_u
            cd.bevel_depth = 0.019 * alp
            bs.inputs["Emission Strength"].default_value = (2.15 + 1.10 * gb_v) * alp

    # Gentle seamless orbital camera breath
    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.35 * math.sin(ph), -7.85 + 0.25 * math.cos(ph), 5.15 + 0.10 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
