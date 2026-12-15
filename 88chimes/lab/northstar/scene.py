"""Blender 4.5 Cycles OptiX scene for northstar/ — 3D Celestial Gold Compass & Polaris North Star.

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
needle_ang = d["needle_ang"]
gimbal_a = d["gimbal_a"]
gimbal_b = d["gimbal_b"]
lock_str = d["lock_str"]
star_flare = d["star_flare"]
star_xyz = d["star_xyz"]
star_rad = d["star_rad"]
dipper = d["dipper"]
TOTAL = len(needle_ang)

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

# Deep celestial midnight sapphire sky
world = bpy.data.worlds.new("CelestialWorld")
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
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.30
else:
    w_bg_env.inputs["Color"].default_value = (0.06, 0.09, 0.18, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.30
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
cam_ob.location = (0.0, -10.80, 0.98)
cam_ob.rotation_euler = (math.radians(88.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.4, -5.0, 4.4), (math.radians(52), 0.0, math.radians(38)), 560.0, (1.0, 0.86, 0.48), 3.8),
    ("StarRim",  (-4.6, 2.8, 3.8), (math.radians(66), 0.0, math.radians(-128)), 420.0, (0.32, 0.68, 1.0), 4.2),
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

# Materials
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.95, 0.74, 0.26, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16

mat_sapph = bpy.data.materials.new("MatSapphire")
mat_sapph.use_nodes = True
sb = mat_sapph.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.08, 0.22, 0.62, 1.0)
sb.inputs["Metallic"].default_value = 0.28
sb.inputs["Roughness"].default_value = 0.06
sb.inputs["Transmission Weight"].default_value = 0.72
sb.inputs["Coat Weight"].default_value = 1.0
sb.inputs["Emission Color"].default_value = (0.14, 0.44, 0.96, 1.0)
sb.inputs["Emission Strength"].default_value = 0.55

mat_north_tip = bpy.data.materials.new("MatNorthTip")
mat_north_tip.use_nodes = True
nb = mat_north_tip.node_tree.nodes["Principled BSDF"]
nb.inputs["Base Color"].default_value = (1.0, 0.78, 0.24, 1.0)
nb.inputs["Metallic"].default_value = 0.65
nb.inputs["Roughness"].default_value = 0.08
nb.inputs["Emission Color"].default_value = (1.0, 0.76, 0.20, 1.0)
nb.inputs["Emission Strength"].default_value = 2.4

mat_south_tip = bpy.data.materials.new("MatSouthTip")
mat_south_tip.use_nodes = True
stb = mat_south_tip.node_tree.nodes["Principled BSDF"]
stb.inputs["Base Color"].default_value = (0.28, 0.56, 0.96, 1.0)
stb.inputs["Metallic"].default_value = 0.75
stb.inputs["Roughness"].default_value = 0.14
stb.inputs["Emission Color"].default_value = (0.22, 0.48, 0.92, 1.0)
stb.inputs["Emission Strength"].default_value = 0.65

# Compass center lowered to Z=-0.45 so Polaris North Star (+2.05) crowns cleanly below HUD!
COMP_Z = -0.45

# 1. Outer Ornate Brushed-Gold Compass Bezel + Deep Sapphire Dial Plate + 2 Rotating Gimbal Rings
bpy.ops.mesh.primitive_torus_add(major_radius=1.42, minor_radius=0.075, location=(0.0, 0.0, 0.0))
bezel = bpy.context.active_object
bezel.rotation_euler = (math.radians(90), 0.0, 0.0)
bezel.location = (0.0, 0.0, COMP_Z)
bezel.data.materials.append(mat_gold)

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.36, depth=0.06, location=(0.0, 0.0, 0.0))
dial = bpy.context.active_object
dial.rotation_euler = (math.radians(90), 0.0, 0.0)
dial.location = (0.0, 0.12, COMP_Z)
dial.data.materials.append(mat_sapph)

bpy.ops.mesh.primitive_torus_add(major_radius=1.62, minor_radius=0.032, location=(0.0, 0.0, 0.0))
gim1 = bpy.context.active_object
gim1.location = (0.0, 0.0, COMP_Z)
gim1.data.materials.append(mat_gold)

bpy.ops.mesh.primitive_torus_add(major_radius=1.78, minor_radius=0.024, location=(0.0, 0.0, 0.0))
gim2 = bpy.context.active_object
gim2.location = (0.0, 0.0, COMP_Z)
gim2.data.materials.append(mat_gold)

# 2. 12 Gold Cardinal/Degree Tick Markers + Sculpted 8-Point Golden Compass Rose Star
for k in range(12):
    ang = 2.0 * math.pi * k / 12.0
    is_card = (k % 3 == 0)
    r_m = 1.24 if is_card else 1.28
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.072 if is_card else 0.038, location=(0.0, 0.0, 0.0))
    mk = bpy.context.active_object
    mk.scale = (0.7, 0.4, 1.5 if is_card else 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mk.rotation_euler = (0.0, -ang + math.pi * 0.5, 0.0)
    mk.location = (r_m * math.cos(ang), -0.02, COMP_Z + r_m * math.sin(ang))
    mk.data.materials.append(mat_north_tip if k == 3 else mat_gold)  # k=3 is North (+Z)!

# 3. Articulated Rotating Compass Needle Pivot (Parent Empty at (0, -0.08, COMP_Z))
needle_piv = bpy.data.objects.new("NeedlePivot", None)
scene.collection.objects.link(needle_piv)
needle_piv.location = (0.0, -0.10, COMP_Z)

# North Diamond Blade (+Z)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.14, radius2=0.004, depth=1.18, location=(0.0, 0.0, 0.0))
n_blade = bpy.context.active_object
n_blade.scale = (1.0, 0.35, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
n_blade.location = (0.0, 0.0, 0.59)
n_blade.data.materials.append(mat_north_tip)
n_blade.parent = needle_piv

# South Diamond Blade (-Z)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.14, radius2=0.004, depth=1.18, location=(0.0, 0.0, 0.0))
s_blade = bpy.context.active_object
s_blade.scale = (1.0, 0.35, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
s_blade.rotation_euler = (math.radians(180), 0.0, 0.0)
s_blade.location = (0.0, 0.0, -0.59)
s_blade.data.materials.append(mat_south_tip)
s_blade.parent = needle_piv

# Center Jeweled Cap
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.14, location=(0.0, -0.12, COMP_Z))
cap = bpy.context.active_object
cap.data.materials.append(mat_gold)

# 4. Blazing Golden POLARIS NORTH STAR (4-point 3D crystal starburst at dipper[0] = (0, 0.25, 2.05)!)
polaris_piv = bpy.data.objects.new("PolarisStar", None)
scene.collection.objects.link(polaris_piv)
polaris_piv.location = (float(dipper[0, 0]), float(dipper[0, 1]), float(dipper[0, 2]))

mat_pol = bpy.data.materials.new("MatPolaris")
mat_pol.use_nodes = True
pb = mat_pol.node_tree.nodes["Principled BSDF"]
pb.inputs["Base Color"].default_value = (1.0, 0.88, 0.42, 1.0)
pb.inputs["Emission Color"].default_value = (1.0, 0.84, 0.32, 1.0)
pb.inputs["Emission Strength"].default_value = 6.5

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.12, location=(0.0, 0.0, 0.0))
pcore = bpy.context.active_object
pcore.data.materials.append(mat_pol)
pcore.parent = polaris_piv

# 4 elongated golden crystal star-rays
for rot_y, sc_z in [(0.0, 1.0), (math.pi * 0.5, 0.82), (math.pi * 0.25, 0.48), (-math.pi * 0.25, 0.48)]:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.055, location=(0.0, 0.0, 0.0))
    ray = bpy.context.active_object
    ray.scale = (0.65, 0.45, 7.2 * sc_z)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ray.rotation_euler = (0.0, rot_y, 0.0)
    ray.data.materials.append(mat_pol)
    ray.parent = polaris_piv

# Little Dipper Constellation Guide Stars + Thin Golden Constellation Lines
mat_const = bpy.data.materials.new("MatConst")
mat_const.use_nodes = True
cb = mat_const.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (0.72, 0.88, 1.0, 1.0)
cb.inputs["Emission Color"].default_value = (0.65, 0.84, 1.0, 1.0)
cb.inputs["Emission Strength"].default_value = 3.2

for k in range(1, len(dipper)):
    pt = dipper[k]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.048, location=(float(pt[0]), float(pt[1]), float(pt[2])))
    bpy.context.active_object.data.materials.append(mat_const)

cd = bpy.data.curves.new("DipperLine", "CURVE")
cd.dimensions = "3D"
cd.bevel_depth = 0.008
sp = cd.splines.new("POLY")
sp.points.add(len(dipper) - 1)
for k, pt in enumerate(dipper):
    sp.points[k].co = (float(pt[0]), float(pt[1]), float(pt[2]), 1.0)
dl_ob = bpy.data.objects.new("DipperLine", cd)
scene.collection.objects.link(dl_ob)
dl_ob.data.materials.append(mat_const)

# Golden Lock-On Alignment Beam (connects Compass North Tip -> Polaris at T_LOCK!)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.032, depth=1.35, location=(0.0, 0.06, 1.38))
beam_ob = bpy.context.active_object
beam_ob.name = "PolarisBeam"
mat_beam = bpy.data.materials.new("MatBeam")
mat_beam.use_nodes = True
bb = mat_beam.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (1.0, 0.82, 0.28, 1.0)
bb.inputs["Emission Color"].default_value = (1.0, 0.78, 0.24, 1.0)
bb.inputs["Emission Strength"].default_value = 4.2
beam_ob.data.materials.append(mat_beam)

# Background Crystal Starfield
mat_bgstar = bpy.data.materials.new("MatBgStar")
mat_bgstar.use_nodes = True
bsb = mat_bgstar.node_tree.nodes["Principled BSDF"]
bsb.inputs["Base Color"].default_value = (0.86, 0.92, 1.0, 1.0)
bsb.inputs["Emission Color"].default_value = (0.82, 0.90, 1.0, 1.0)
bsb.inputs["Emission Strength"].default_value = 2.6
for i in range(len(star_xyz)):
    p = star_xyz[i]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=float(star_rad[i]), location=(float(p[0]), float(p[1]), float(p[2])))
    bpy.context.active_object.data.materials.append(mat_bgstar)

# Polaris Warm Point Light
pl_d = bpy.data.lights.new("PolarisLight", "POINT")
pl_d.energy = 180.0
pl_d.color = (1.0, 0.84, 0.42)
pl_d.shadow_soft_size = 0.25
pl_ob = bpy.data.objects.new("PolarisLight", pl_d)
scene.collection.objects.link(pl_ob)
pl_ob.location = (0.0, -0.35, 1.95)

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    ang = float(needle_ang[f])
    lk = float(lock_str[f])
    sf = float(star_flare[f])

    # Rotate compass needle cleanly around Y-axis (camera looks along +Y)
    needle_piv.rotation_euler = (0.0, ang, 0.0)
    gim1.rotation_euler = (math.radians(90) + float(gimbal_a[f]), float(gimbal_b[f]), 0.0)
    gim2.rotation_euler = (math.radians(90) - float(gimbal_b[f]), -float(gimbal_a[f]), 0.0)

    # Polaris scale & luminous pulse
    sc_p = 0.68 + 0.65 * sf
    polaris_piv.scale = (sc_p, sc_p, sc_p)
    pb.inputs["Emission Strength"].default_value = 3.2 + 5.8 * sf
    pl_d.energy = 120.0 + 360.0 * sf
    nb.inputs["Emission Strength"].default_value = 1.6 + 2.2 * lk
    sb.inputs["Emission Strength"].default_value = 0.12 + 0.20 * lk

    # Lock-on golden alignment beam between Compass North and Polaris
    if lk > 0.05:
        beam_ob.hide_render = False
        beam_ob.scale = (0.4 + 0.9 * lk, 0.4 + 0.9 * lk, 1.0)
        bb.inputs["Emission Strength"].default_value = 4.0 * lk
    else:
        beam_ob.hide_render = True

    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.18 * math.sin(ph), -10.80 + 0.22 * math.cos(ph), 0.98 + 0.06 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
