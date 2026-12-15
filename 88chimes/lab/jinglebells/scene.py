"""Blender 4.5 Cycles OptiX scene for jinglebells/ — Royal Brushed-Gold Sleigh Arch & 12 Crystal Sleigh Bells.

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
arch_pts = d["arch_pts"]          # (12, 3)
bell_pos = d["bell_pos"]          # (12, 3)
star_pos = d["star_pos"]          # (T, 3)
bell_glow = d["bell_glow"]        # (T, 12)
bell_swing = d["bell_swing"]      # (T, 12)
sleigh_flare = d["sleigh_flare"]  # (T,)
snow_x0 = d["snow_x0"]
snow_y0 = d["snow_y0"]
snow_z0 = d["snow_z0"]
snow_ph = d["snow_ph"]
TOTAL, N_BELLS = bell_glow.shape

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

# Solid deep midnight-winter studio (ZERO HDRI softbox glare on ice mirror!)
world = bpy.data.worlds.new("SleighNightWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.004, 0.014, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
w_bg_env.inputs["Color"].default_value = (0.02, 0.03, 0.06, 1.0)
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
cam_ob.location = (0.0, -9.8, 0.65)
cam_ob.rotation_euler = (math.radians(85.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("HolidayGold", (4.4, -4.8, 4.4), (math.radians(52), 0.0, math.radians(38)), 600.0, (1.0, 0.84, 0.44), 3.8),
    ("WinterIce",   (-4.6, 2.4, 3.8), (math.radians(66), 0.0, math.radians(-128)), 480.0, (0.48, 0.82, 1.0), 4.2),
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

# Obsidian Winter Ice Mirror Floor
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -1.68))
fl = bpy.context.active_object
fl.name = "IceMirrorFloor"
mat_fl = bpy.data.materials.new("MatIceMirror")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.003, 0.005, 0.012, 1.0)
fb.inputs["Metallic"].default_value = 0.25
fb.inputs["Roughness"].default_value = 0.035
fb.inputs["Coat Weight"].default_value = 1.0
fl.data.materials.append(mat_fl)

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.95, 0.74, 0.26, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16

# 1. Sculpted Royal Brushed-Gold Sleigh Archway + Twin Side Pillars
cd = bpy.data.curves.new("SleighArch", "CURVE")
cd.dimensions = "3D"
cd.bevel_depth = 0.068
cd.bevel_resolution = 8
sp = cd.splines.new("POLY")
sp.points.add(N_BELLS - 1)
for i in range(N_BELLS):
    p = arch_pts[i]
    sp.points[i].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
co = bpy.data.objects.new("SleighArch", cd)
scene.collection.objects.link(co)
co.data.materials.append(mat_gold)

for idx_end in (0, N_BELLS - 1):
    pe = arch_pts[idx_end]
    h_p = float(pe[2]) - (-1.68)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.065, depth=h_p, location=(float(pe[0]), float(pe[1]), -1.68 + 0.5 * h_p))
    bpy.context.active_object.data.materials.append(mat_gold)

# 2. 12 Articulated Swinging Crystal Sleigh Bells (Pivot at arch point -> ribbon cord + faceted bell + gold clapper!)
bell_pivs = []
bell_mats = []
for i in range(N_BELLS):
    pa = arch_pts[i]
    piv = bpy.data.objects.new(f"BellPiv_{i:02d}", None)
    scene.collection.objects.link(piv)
    piv.location = (float(pa[0]), float(pa[1]), float(pa[2]))

    # Thin golden suspension cord
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.012, depth=0.30, location=(0.0, 0.0, -0.15))
    cord = bpy.context.active_object
    cord.data.materials.append(mat_gold)
    cord.parent = piv

    # Sculpted crystal sleigh-bell dome + flared skirt
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.145, radius2=0.055, depth=0.28, location=(0.0, 0.0, -0.42))
    bell = bpy.context.active_object
    bell.parent = piv

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.044, location=(0.0, 0.0, -0.56))
    clap = bpy.context.active_object
    clap.data.materials.append(mat_gold)
    clap.parent = piv

    mat = bpy.data.materials.new(f"MatBell_{i:02d}")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    # Festive ruby-crimson, 24K gold & glacier-ice bells!
    PALETTE = [
        (0.96, 0.14, 0.22, 1.0),  # Ruby Christmas Red
        (1.00, 0.78, 0.24, 1.0),  # 24K Gold
        (0.42, 0.86, 1.00, 1.0),  # Winter Glacier Ice
    ]
    bcol = PALETTE[i % 3]
    bs.inputs["Base Color"].default_value = bcol
    bs.inputs["Metallic"].default_value = 0.45
    bs.inputs["Roughness"].default_value = 0.06
    bs.inputs["Transmission Weight"].default_value = 0.58
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = bcol
    bs.inputs["Emission Strength"].default_value = 0.40
    bell.data.materials.append(mat)
    bell_pivs.append(piv)
    bell_mats.append((bs, bcol))

# 3. Blazing Golden Sleigh-Star Orb + Point Light
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.135, location=(0.0, 0.0, 0.0))
star_ob = bpy.context.active_object
star_ob.name = "SleighStar"
mat_star = bpy.data.materials.new("MatSleighStar")
mat_star.use_nodes = True
sb = mat_star.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (1.0, 0.88, 0.40, 1.0)
sb.inputs["Emission Color"].default_value = (1.0, 0.82, 0.28, 1.0)
sb.inputs["Emission Strength"].default_value = 9.5
star_ob.data.materials.append(mat_star)

pl_d = bpy.data.lights.new("StarLight", "POINT")
pl_d.energy = 220.0
pl_d.color = (1.0, 0.84, 0.42)
pl_d.shadow_soft_size = 0.24
pl_ob = bpy.data.objects.new("StarLight", pl_d)
scene.collection.objects.link(pl_ob)

# 4. 60 Twinkling Falling Crystal Snowflakes!
mat_snow = bpy.data.materials.new("MatSnow")
mat_snow.use_nodes = True
snb = mat_snow.node_tree.nodes["Principled BSDF"]
snb.inputs["Base Color"].default_value = (0.86, 0.94, 1.0, 1.0)
snb.inputs["Emission Color"].default_value = (0.82, 0.92, 1.0, 1.0)
snb.inputs["Emission Strength"].default_value = 2.8
snow_obs = []
for k in range(len(snow_x0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.028, location=(0.0, 0.0, 0.0))
    so = bpy.context.active_object
    so.data.materials.append(mat_snow)
    snow_obs.append(so)

os.makedirs(OUT_DIR, exist_ok=True)
H_SNOW = 4.2

for f in FRAME_LIST:
    scene.frame_set(f)
    p = star_pos[f]
    sf = float(sleigh_flare[f])
    star_ob.location = (float(p[0]), float(p[1]), float(p[2]))
    star_ob.rotation_euler = (0.0, f * 0.07, f * 0.09)
    pl_ob.location = (float(p[0]), float(p[1]) - 0.15, float(p[2]))
    pl_d.energy = 210.0 + 300.0 * sf

    for i in range(N_BELLS):
        g = float(bell_glow[f, i])
        sw = float(bell_swing[f, i])
        bell_pivs[i].rotation_euler = (0.0, sw, 0.0)
        bs, bcol = bell_mats[i]
        bs.inputs["Emission Color"].default_value = (
            bcol[0] * (1.0 - 0.35 * g) + 1.0 * 0.35 * g,
            bcol[1] * (1.0 - 0.35 * g) + 0.84 * 0.35 * g,
            bcol[2] * (1.0 - 0.35 * g) + 0.34 * 0.35 * g,
            1.0,
        )
        bs.inputs["Emission Strength"].default_value = 0.38 + 2.65 * g

    u_all = f / TOTAL
    for k, so in enumerate(snow_obs):
        z = -1.6 + ((float(snow_z0[k]) + 1.6 - u_all * H_SNOW) % H_SNOW)
        x = float(snow_x0[k]) + 0.14 * math.sin(2.0 * math.pi * u_all * 2.0 + float(snow_ph[k]))
        so.location = (x, float(snow_y0[k]), z)

    ph = 2.0 * math.pi * u_all
    cam_ob.location = (0.18 * math.sin(ph), -9.80 + 0.22 * math.cos(ph), 0.65 + 0.06 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
