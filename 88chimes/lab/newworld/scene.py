"""Blender 4.5 Cycles OptiX scene for newworld/ — Sunset Horizon Crystal Harp (Dvorak New World Largo).

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
chime_base = d["chime_base"]
chime_top = d["chime_top"]
orb_pos = d["orb_pos"]
chime_glow = d["chime_glow"]
horizon_flare = d["horizon_flare"]
TOTAL, N_CHIMES = chime_glow.shape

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

# Solid deep twilight obsidian env (ZERO HDRI softbox glare on water mirror!)
world = bpy.data.worlds.new("NewWorldSky")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.004, 0.003, 0.012, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
w_bg_env.inputs["Color"].default_value = (0.02, 0.015, 0.04, 1.0)
w_bg_env.inputs["Strength"].default_value = 0.05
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
cam_ob.location = (0.0, -9.8, 0.55)
cam_ob.rotation_euler = (math.radians(86.2), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("SunsetGoldKey", (4.5, -5.0, 4.4), (math.radians(52), 0.0, math.radians(38)), 600.0, (1.0, 0.72, 0.34), 3.8),
    ("TwilightRim",   (-4.6, 2.4, 3.8), (math.radians(66), 0.0, math.radians(-128)), 440.0, (0.38, 0.52, 1.0), 4.2),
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

# Jet-Black Obsidian Horizon Mirror Floor
bpy.ops.mesh.primitive_plane_add(size=26.0, location=(0.0, 0.0, -1.72))
fl = bpy.context.active_object
fl.name = "HorizonMirror"
mat_fl = bpy.data.materials.new("MatHorizonMirror")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.004, 0.004, 0.009, 1.0)
fb.inputs["Metallic"].default_value = 0.25
fb.inputs["Roughness"].default_value = 0.04
fb.inputs["Coat Weight"].default_value = 1.0
fb.inputs["Coat Roughness"].default_value = 0.02
fl.data.materials.append(mat_fl)

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.95, 0.72, 0.24, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.18

# Curved Brushed-Gold Sunset Base Arc & Rising Golden Horizon Half-Sun Ring behind chimes!
cd = bpy.data.curves.new("BaseArc", "CURVE")
cd.dimensions = "3D"
cd.bevel_depth = 0.065
cd.bevel_resolution = 8
sp = cd.splines.new("POLY")
sp.points.add(N_CHIMES - 1)
for i in range(N_CHIMES):
    p = chime_base[i]
    sp.points[i].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
co = bpy.data.objects.new("BaseArc", cd)
scene.collection.objects.link(co)
co.data.materials.append(mat_gold)

# Glowing Sunset Horizon Ring rising cleanly behind the crystal chimes
bpy.ops.mesh.primitive_torus_add(major_radius=1.78, minor_radius=0.032, major_segments=96, minor_segments=12, location=(0.0, 0.0, 0.0))
sun_ring = bpy.context.active_object
sun_ring.name = "HorizonRing"
sun_ring.rotation_euler = (math.radians(90), 0.0, 0.0)
sun_ring.location = (0.0, 0.95, -1.35)
mat_ring = bpy.data.materials.new("MatSunsetRing")
mat_ring.use_nodes = True
rb = mat_ring.node_tree.nodes["Principled BSDF"]
rb.inputs["Base Color"].default_value = (1.0, 0.64, 0.22, 1.0)
rb.inputs["Emission Color"].default_value = (1.0, 0.58, 0.18, 1.0)
rb.inputs["Emission Strength"].default_value = 0.9
sun_ring.data.materials.append(mat_ring)

# 14 Faceted Crystal Horizon Chime Columns + Gold Caps & Pedestals
chime_mats = []
for i in range(N_CHIMES):
    b = chime_base[i]
    t_p = chime_top[i]
    h = float(t_p[2] - b[2])
    mid_z = 0.5 * (float(b[2]) + float(t_p[2]))

    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.078, depth=h, location=(float(b[0]), float(b[1]), mid_z))
    ob = bpy.context.active_object
    ob.name = f"Chime_{i:02d}"

    for cz in (float(b[2]) + 0.04, float(t_p[2]) - 0.03):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.095, depth=0.075, location=(float(b[0]), float(b[1]), cz))
        bpy.context.active_object.data.materials.append(mat_gold)

    mat = bpy.data.materials.new(f"MatChime_{i:02d}")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    u = i / (N_CHIMES - 1)
    # Warm sunset gradient: deep twilight coral-violet edges -> molten amber-gold center!
    c_mid = 1.0 - abs(u * 2.0 - 1.0)
    bcol = (0.92, 0.34 + 0.44 * c_mid, 0.48 - 0.28 * c_mid, 1.0)
    bs.inputs["Base Color"].default_value = bcol
    bs.inputs["Metallic"].default_value = 0.28
    bs.inputs["Roughness"].default_value = 0.06
    bs.inputs["Transmission Weight"].default_value = 0.72
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = bcol
    bs.inputs["Emission Strength"].default_value = 0.35
    ob.data.materials.append(mat)
    chime_mats.append((bs, bcol))

# Warm Sunset Pearl Orb + Point Light
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.145, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
orb_ob.name = "SunsetOrb"
mat_orb = bpy.data.materials.new("MatOrb")
mat_orb.use_nodes = True
ob_bs = mat_orb.node_tree.nodes["Principled BSDF"]
ob_bs.inputs["Base Color"].default_value = (1.0, 0.84, 0.40, 1.0)
ob_bs.inputs["Emission Color"].default_value = (1.0, 0.76, 0.26, 1.0)
ob_bs.inputs["Emission Strength"].default_value = 9.0
orb_ob.data.materials.append(mat_orb)

pl_d = bpy.data.lights.new("OrbLight", "POINT")
pl_d.energy = 240.0
pl_d.color = (1.0, 0.76, 0.34)
pl_d.shadow_soft_size = 0.26
pl_ob = bpy.data.objects.new("OrbLight", pl_d)
scene.collection.objects.link(pl_ob)

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    p = orb_pos[f]
    hf = float(horizon_flare[f])
    orb_ob.location = (float(p[0]), float(p[1]), float(p[2]))
    pl_ob.location = (float(p[0]), float(p[1]) - 0.15, float(p[2]))
    pl_d.energy = 220.0 + 300.0 * hf
    rb.inputs["Emission Strength"].default_value = 0.85 + 2.4 * hf

    for i in range(N_CHIMES):
        g = float(chime_glow[f, i])
        bs, bcol = chime_mats[i]
        bs.inputs["Emission Color"].default_value = (
            bcol[0] * (1.0 - 0.4 * g) + 1.0 * 0.4 * g,
            bcol[1] * (1.0 - 0.4 * g) + 0.78 * 0.4 * g,
            bcol[2] * (1.0 - 0.4 * g) + 0.24 * 0.4 * g,
            1.0,
        )
        bs.inputs["Emission Strength"].default_value = 0.32 + 2.55 * g

    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.18 * math.sin(ph), -9.80 + 0.22 * math.cos(ph), 0.55 + 0.06 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
