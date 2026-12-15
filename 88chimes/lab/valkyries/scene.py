"""Blender 4.5 Cycles OptiX scene for valkyries/ — Twin Brushed-Gold Valkyrie Winged Spear-Harp Arena.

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
spear_base = d["spear_base"]    # (24, 3)
spear_tip = d["spear_tip"]      # (24, 3)
orb_pos = d["orb_pos"]          # (T, 3)
spear_glow = d["spear_glow"]    # (T, 24)
arc_a = d["arc_a"]              # (T, 3)
arc_b = d["arc_b"]              # (T, 3)
arc_str = d["arc_str"]          # (T,)
wing_flare = d["wing_flare"]    # (T,)
TOTAL, N_SPEARS = spear_glow.shape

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

# Deep storm-obsidian world + ultra-low HDRI so glossy mirror floor stays jet-black!
world = bpy.data.worlds.new("ValkyrieWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.004, 0.012, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.05
else:
    w_bg_env.inputs["Color"].default_value = (0.04, 0.05, 0.12, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.08
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.65, 0.95)
cam_ob.rotation_euler = (math.radians(87.2), 0.0, 0.0)
scene.camera = cam_ob

# Glossy-safe Area lights (zero rectangular softbox glare on mirror floor!)
for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.4, -4.8, 4.6),  (math.radians(52), 0.0, math.radians(40)), 620.0, (1.0, 0.84, 0.44), 4.0),
    ("StormRim", (-4.8, 2.2, 4.2),  (math.radians(64), 0.0, math.radians(-128)), 480.0, (0.28, 0.56, 1.0), 4.4),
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

# Obsidian Mirror Floor
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -1.55))
fl = bpy.context.active_object
fl.name = "ObsidianFloor"
mat_fl = bpy.data.materials.new("MatObsidian")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.005, 0.006, 0.012, 1.0)
fb.inputs["Metallic"].default_value = 0.25
fb.inputs["Roughness"].default_value = 0.05
fb.inputs["Coat Weight"].default_value = 1.0
fb.inputs["Coat Roughness"].default_value = 0.03
fl.data.materials.append(mat_fl)

# Brushed 24K Gold Material
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.20

# Twin Sculpted Brushed-Gold Valkyrie Wing Spines (connecting spear bases on each wing)
for side_idx, rng in [(0, range(0, 12)), (1, range(12, 24))]:
    cd = bpy.data.curves.new(f"WingSpine_{side_idx}", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.058
    cd.bevel_resolution = 6
    sp = cd.splines.new("POLY")
    pts = [spear_base[i] for i in rng]
    sp.points.add(len(pts) - 1)
    for k, pt in enumerate(pts):
        sp.points[k].co = (float(pt[0]), float(pt[1]), float(pt[2]), 1.0)
    co = bpy.data.objects.new(f"WingSpine_{side_idx}", cd)
    scene.collection.objects.link(co)
    co.data.materials.append(mat_gold)

# Central Valkyrie Golden Crest Pedestal linking the two wings
bpy.ops.mesh.primitive_torus_add(major_radius=0.46, minor_radius=0.055, location=(0.0, 0.0, 0.0))
crest = bpy.context.active_object
crest.name = "ValkyrieCrest"
crest.rotation_euler = (math.radians(90), 0.0, 0.0)
crest.location = (0.0, 0.20, -1.08)
crest.data.materials.append(mat_gold)

# 24 Faceted Crystal Spear-Chimes + Brushed-Gold Hilts!
spear_mats = []
for i in range(N_SPEARS):
    p0 = Vector(spear_base[i])
    p1 = Vector(spear_tip[i])
    vec = p1 - p0
    L = vec.length
    mid = (p0 + p1) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())

    # Faceted hexagonal crystal blade spear
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.048, depth=L, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.name = f"Spear_{i:02d}"
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    ob.location = mid

    # Crystal spear tip cone
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.068, radius2=0.002, depth=0.22, location=(0.0, 0.0, 0.0))
    tip = bpy.context.active_object
    tip.name = f"SpearTip_{i:02d}"
    tip.rotation_mode = "QUATERNION"
    tip.rotation_quaternion = q
    tip.location = p1 + vec.normalized() * 0.09

    # Gold hilt collar at base
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.072, depth=0.14, location=(0.0, 0.0, 0.0))
    hilt = bpy.context.active_object
    hilt.name = f"Hilt_{i:02d}"
    hilt.rotation_mode = "QUATERNION"
    hilt.rotation_quaternion = q
    hilt.location = p0 + vec.normalized() * 0.06
    hilt.data.materials.append(mat_gold)

    mat = bpy.data.materials.new(f"MatSpear_{i:02d}")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    u = (i % 12) / 11.0
    # Rich sapphire-indigo idle -> blazing 24K gold-amber on strike!
    base_col = (0.14 + 0.52 * u, 0.36 + 0.36 * u, 0.92 - 0.55 * u, 1.0)
    bs.inputs["Base Color"].default_value = base_col
    bs.inputs["Metallic"].default_value = 0.25
    bs.inputs["Roughness"].default_value = 0.06
    bs.inputs["IOR"].default_value = 1.56
    bs.inputs["Transmission Weight"].default_value = 0.72
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = base_col
    bs.inputs["Emission Strength"].default_value = 0.25
    ob.data.materials.append(mat)
    tip.data.materials.append(mat)
    spear_mats.append((bs, base_col))

# Blazing Valkyrie Golden Orb + Point Light
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.145, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
orb_ob.name = "ValkyrieOrb"
mat_orb = bpy.data.materials.new("MatOrb")
mat_orb.use_nodes = True
ob_bs = mat_orb.node_tree.nodes["Principled BSDF"]
ob_bs.inputs["Base Color"].default_value = (1.0, 0.80, 0.28, 1.0)
ob_bs.inputs["Emission Color"].default_value = (1.0, 0.78, 0.24, 1.0)
ob_bs.inputs["Emission Strength"].default_value = 9.5
orb_ob.data.materials.append(mat_orb)

pl_d = bpy.data.lights.new("OrbLight", "POINT")
pl_d.energy = 260.0
pl_d.color = (1.0, 0.78, 0.30)
pl_d.shadow_soft_size = 0.25
pl_ob = bpy.data.objects.new("OrbLight", pl_d)
scene.collection.objects.link(pl_ob)

# Dynamic Lightning Crystal Arc between consecutive spear strikes (8 segments)
arc_cd = bpy.data.curves.new("LightningArc", "CURVE")
arc_cd.dimensions = "3D"
arc_cd.bevel_depth = 0.022
arc_cd.bevel_resolution = 4
arc_sp = arc_cd.splines.new("POLY")
arc_sp.points.add(8)
arc_ob = bpy.data.objects.new("LightningArc", arc_cd)
scene.collection.objects.link(arc_ob)
mat_arc = bpy.data.materials.new("MatArc")
mat_arc.use_nodes = True
ab_bs = mat_arc.node_tree.nodes["Principled BSDF"]
ab_bs.inputs["Base Color"].default_value = (1.0, 0.86, 0.42, 1.0)
ab_bs.inputs["Emission Color"].default_value = (1.0, 0.82, 0.34, 1.0)
ab_bs.inputs["Emission Strength"].default_value = 6.5
arc_ob.data.materials.append(mat_arc)

# Floating Golden Storm Halo Ring behind crest (flares during reveal!)
bpy.ops.mesh.primitive_torus_add(major_radius=1.65, minor_radius=0.028, location=(0.0, 0.0, 0.0))
halo_ob = bpy.context.active_object
halo_ob.name = "ValkyrieHalo"
halo_ob.rotation_euler = (math.radians(90), 0.0, 0.0)
halo_ob.location = (0.0, 0.65, 0.15)
mat_halo = bpy.data.materials.new("MatHalo")
mat_halo.use_nodes = True
hb = mat_halo.node_tree.nodes["Principled BSDF"]
hb.inputs["Base Color"].default_value = (1.0, 0.78, 0.24, 1.0)
hb.inputs["Metallic"].default_value = 0.85
hb.inputs["Roughness"].default_value = 0.14
hb.inputs["Emission Color"].default_value = (1.0, 0.74, 0.20, 1.0)
hb.inputs["Emission Strength"].default_value = 0.35
halo_ob.data.materials.append(mat_halo)

os.makedirs(OUT_DIR, exist_ok=True)
rng = np.random.default_rng(1856)

for f in FRAME_LIST:
    scene.frame_set(f)
    p = orb_pos[f]
    orb_ob.location = (float(p[0]), float(p[1]), float(p[2]))
    pl_ob.location = (float(p[0]), float(p[1]), float(p[2]))
    wf = float(wing_flare[f])
    pl_d.energy = 240.0 + 360.0 * wf

    # Update 24 crystal spears (AgX-safe rich gold-amber max 3.1 emission!)
    for i in range(N_SPEARS):
        g = float(spear_glow[f, i])
        bs, bcol = spear_mats[i]
        r = bcol[0] * (1.0 - g) + 1.00 * g
        gr = bcol[1] * (1.0 - g) + 0.74 * g
        bl = bcol[2] * (1.0 - g) + 0.18 * g
        bs.inputs["Emission Color"].default_value = (r, gr, bl, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.22 + 2.85 * g

    # Update dynamic lightning arc
    astr = float(arc_str[f])
    if astr > 0.04:
        arc_ob.hide_render = False
        pa = arc_a[f]
        pb = arc_b[f]
        arc_cd.bevel_depth = 0.026 * astr
        ab_bs.inputs["Emission Strength"].default_value = 5.5 * astr
        for k in range(9):
            u = k / 8.0
            pt = (1.0 - u) * pa + u * pb
            jitter = np.sin(np.pi * u) * 0.22
            ang = f * 1.9 + k * 2.3
            pt = pt + np.array([math.cos(ang) * jitter, -0.10 * np.sin(np.pi * u), math.sin(ang * 1.3) * jitter + 0.18 * np.sin(np.pi * u)])
            arc_sp.points[k].co = (float(pt[0]), float(pt[1]), float(pt[2]), 1.0)
    else:
        arc_ob.hide_render = True

    # Halo scale & subtle gold breath
    s_h = 0.85 + 0.35 * wf
    halo_ob.scale = (s_h, s_h, s_h)
    hb.inputs["Emission Strength"].default_value = 0.35 + 2.4 * wf

    # Subtle cinematic camera breath (exact seamless 1-cycle sinusoid)
    phase = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.18 * math.sin(phase), -10.65 + 0.25 * math.cos(phase), 0.95 + 0.08 * math.sin(phase))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
