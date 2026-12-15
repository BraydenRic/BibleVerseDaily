"""Blender 4.5 Cycles OptiX scene for deckhalls/ — Emerald-Crystal & Ruby-Gold Christmas Holly Wreath.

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
bell_pos = d["bell_pos"]          # (16, 3)
bell_ang = d["bell_ang"]          # (16,)
star_pos = d["star_pos"]          # (T, 3)
bell_glow = d["bell_glow"]        # (T, 16)
wreath_flare = d["wreath_flare"]  # (T,)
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

# Warm midnight holiday studio (w_bg_env Strength=0.05 + visible_glossy=False -> zero floor glare!)
world = bpy.data.worlds.new("HolidayWreathWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.005, 0.004, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.05
else:
    w_bg_env.inputs["Color"].default_value = (0.04, 0.06, 0.05, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.08
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.50, 1.05)
cam_ob.rotation_euler = (math.radians(87.0), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldWarmKey", (4.2, -4.6, 4.4), (math.radians(52), 0.0, math.radians(38)), 580.0, (1.0, 0.86, 0.50), 3.8),
    ("EmeraldRim",  (-4.6, 2.6, 3.8), (math.radians(66), 0.0, math.radians(-128)), 440.0, (0.28, 0.96, 0.56), 4.2),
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
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -1.95))
fl = bpy.context.active_object
fl.name = "ObsidianFloor"
mat_fl = bpy.data.materials.new("MatObsidian")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.004, 0.007, 0.005, 1.0)
fb.inputs["Metallic"].default_value = 0.24
fb.inputs["Roughness"].default_value = 0.045
fb.inputs["Coat Weight"].default_value = 1.0
fb.inputs["Coat Roughness"].default_value = 0.025
fl.data.materials.append(mat_fl)

# Materials: Brushed Gold, Faceted Emerald Holly Leaves, Glowing Ruby Holly Berries
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.95, 0.74, 0.24, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.18

mat_em = bpy.data.materials.new("MatEmeraldHolly")
mat_em.use_nodes = True
eb = mat_em.node_tree.nodes["Principled BSDF"]
eb.inputs["Base Color"].default_value = (0.06, 0.68, 0.28, 1.0)
eb.inputs["Metallic"].default_value = 0.28
eb.inputs["Roughness"].default_value = 0.07
eb.inputs["Transmission Weight"].default_value = 0.68
eb.inputs["Coat Weight"].default_value = 1.0
eb.inputs["Emission Color"].default_value = (0.06, 0.74, 0.30, 1.0)
eb.inputs["Emission Strength"].default_value = 0.48

mat_ruby = bpy.data.materials.new("MatRubyBerry")
mat_ruby.use_nodes = True
rb = mat_ruby.node_tree.nodes["Principled BSDF"]
rb.inputs["Base Color"].default_value = (0.96, 0.10, 0.16, 1.0)
rb.inputs["Metallic"].default_value = 0.22
rb.inputs["Roughness"].default_value = 0.06
rb.inputs["Transmission Weight"].default_value = 0.62
rb.inputs["Coat Weight"].default_value = 1.0
rb.inputs["Emission Color"].default_value = (0.98, 0.12, 0.18, 1.0)
rb.inputs["Emission Strength"].default_value = 1.45

# 1. Twin Braided Brushed-Gold Wreath Hoops
for rad, z_off in [(1.62, 0.05), (1.36, 0.05)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=0.048, location=(0.0, 0.0, 0.0))
    hoop = bpy.context.active_object
    hoop.rotation_euler = (math.radians(90), 0.0, 0.0)
    hoop.location = (0.0, 0.06, z_off)
    hoop.data.materials.append(mat_gold)

# 2. 48 Sculpted Faceted Emerald Crystal Holly Leaves fanned around the wreath!
for k in range(48):
    ang = 2.0 * math.pi * k / 48.0
    r_leaf = 1.49 + 0.14 * (1 if k % 2 == 0 else -1)
    lx = r_leaf * math.cos(ang)
    lz = 0.05 + r_leaf * math.sin(ang)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.18, location=(0.0, 0.0, 0.0))
    lf = bpy.context.active_object
    lf.scale = (0.55, 0.22, 1.55)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    tilt = 0.42 if k % 2 == 0 else -0.42
    lf.rotation_euler = (0.15, ang + math.pi * 0.5 + tilt, 0.0)
    lf.location = (lx, 0.08 + 0.04 * (k % 2), lz)
    lf.data.materials.append(mat_em)

# 3. 16 Ruby Berry Clusters (3 berries each between bells) + Festive Crown Ruby Crystal Bow!
for k in range(16):
    ang = 2.0 * math.pi * (k + 0.5) / 16.0
    bx = 1.50 * math.cos(ang)
    bz = 0.05 + 1.50 * math.sin(ang)
    for dx, dz in [(-0.06, 0.04), (0.06, 0.04), (0.0, -0.05)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.058, location=(bx + dx, -0.05, bz + dz))
        bpy.context.active_object.data.materials.append(mat_ruby)

# Festive Ruby Crystal Ribbon Bow at Crown (top of wreath)
for sgn in (-1.0, 1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.075, location=(0.0, 0.0, 0.0))
    bow = bpy.context.active_object
    bow.scale = (1.35, 0.55, 0.85)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bow.rotation_euler = (math.radians(90), sgn * math.radians(18), 0.0)
    bow.location = (sgn * 0.34, -0.14, 1.72)
    bow.data.materials.append(mat_ruby)

# 4. 16 Faceted Crystal Christmas Chime Bells around the wreath!
bell_mats = []
for i in range(N_BELLS):
    p = bell_pos[i]
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.145, radius2=0.052, depth=0.28, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.name = f"Bell_{i:02d}"
    ob.location = (float(p[0]), float(p[1]), float(p[2]))

    # Little golden clapper sphere underneath each bell
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.042, location=(float(p[0]), float(p[1]), float(p[2]) - 0.14))
    bpy.context.active_object.data.materials.append(mat_gold)

    mat = bpy.data.materials.new(f"MatBell_{i:02d}")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    # Alternate jewel gold and ruby-gold bells!
    bcol = (1.00, 0.78, 0.24, 1.0) if (i % 2 == 0) else (0.98, 0.22, 0.26, 1.0)
    bs.inputs["Base Color"].default_value = bcol
    bs.inputs["Metallic"].default_value = 0.45
    bs.inputs["Roughness"].default_value = 0.07
    bs.inputs["Transmission Weight"].default_value = 0.55
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = bcol
    bs.inputs["Emission Strength"].default_value = 0.38
    ob.data.materials.append(mat)
    bell_mats.append((bs, bcol))

# 5. Blazing Christmas Star-Comet + Warm Golden Point Light
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.145, location=(0.0, 0.0, 0.0))
star_ob = bpy.context.active_object
star_ob.name = "ChristmasStar"
mat_star = bpy.data.materials.new("MatStar")
mat_star.use_nodes = True
sb = mat_star.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (1.0, 0.88, 0.38, 1.0)
sb.inputs["Emission Color"].default_value = (1.0, 0.82, 0.28, 1.0)
sb.inputs["Emission Strength"].default_value = 9.5
star_ob.data.materials.append(mat_star)

pl_d = bpy.data.lights.new("StarLight", "POINT")
pl_d.energy = 220.0
pl_d.color = (1.0, 0.84, 0.40)
pl_d.shadow_soft_size = 0.24
pl_ob = bpy.data.objects.new("StarLight", pl_d)
scene.collection.objects.link(pl_ob)

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    p = star_pos[f]
    wf = float(wreath_flare[f])
    star_ob.location = (float(p[0]), float(p[1]), float(p[2]))
    star_ob.rotation_euler = (0.0, f * 0.06, f * 0.08)
    pl_ob.location = (float(p[0]), float(p[1]) - 0.15, float(p[2]))
    pl_d.energy = 210.0 + 320.0 * wf

    eb.inputs["Emission Strength"].default_value = 0.45 + 1.15 * wf
    rb.inputs["Emission Strength"].default_value = 1.45 + 1.30 * wf

    for i in range(N_BELLS):
        g = float(bell_glow[f, i])
        bs, bcol = bell_mats[i]
        bs.inputs["Emission Color"].default_value = (
            bcol[0] * (1.0 - 0.3 * g) + 1.0 * 0.3 * g,
            bcol[1] * (1.0 - 0.3 * g) + 0.84 * 0.3 * g,
            bcol[2] * (1.0 - 0.3 * g) + 0.32 * 0.3 * g,
            1.0,
        )
        bs.inputs["Emission Strength"].default_value = 0.35 + 2.75 * g

    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.20 * math.sin(ph), -10.50 + 0.22 * math.cos(ph), 1.05 + 0.06 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
