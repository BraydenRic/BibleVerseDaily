"""Blender 4.5 Cycles OptiX scene for eclipse/ — Total Solar Eclipse, Diamond Ring & Pearl-Gold Corona.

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
sun_z = float(d["sun_z"])
r_sun = float(d["r_sun"])
moon_pos = d["moon_pos"]
coverage = d["coverage"]
diamond_str = d["diamond_str"]
diamond_side = d["diamond_side"]
corona_str = d["corona_str"]
sun_dim = d["sun_dim"]
star_xyz = d["star_xyz"]
star_rad = d["star_rad"]
ray_ang = d["ray_ang"]
ray_len = d["ray_len"]
TOTAL = len(coverage)
N_RAYS = len(ray_ang)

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
scene.view_settings.exposure = 0.20

# Pure cosmic void background (stars brighten dramatically as Totality hits!)
world = bpy.data.worlds.new("EclipseWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.003, 0.010, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
w_bg_env.inputs["Color"].default_value = (0.01, 0.015, 0.03, 1.0)
w_bg_env.inputs["Strength"].default_value = 0.06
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
cam_ob.location = (0.0, -11.65, 0.72)
cam_ob.rotation_euler = (math.radians(88.5), 0.0, 0.0)
scene.camera = cam_ob

# Subtle rim light for Moon dark-side silhouette sculpting (visible_glossy=False)
ld = bpy.data.lights.new("EarthshineRim", "AREA")
ld.energy = 140.0
ld.color = (0.28, 0.44, 0.82)
ld.size = 4.0
lo = bpy.data.objects.new("EarthshineRim", ld)
scene.collection.objects.link(lo)
lo.location = (-3.2, -4.5, 2.2)
lo.rotation_euler = (math.radians(65), 0.0, math.radians(-38))
lo.visible_glossy = False

# 1. Molten-Gold Procedural Textured Solar Sphere! (Noise-modulated plasma granulation so it stays fiery rich gold under AgX!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r_sun, location=(0.0, 0.0, sun_z))
sun_ob = bpy.context.active_object
sun_ob.name = "SolarSphere"
mat_sun = bpy.data.materials.new("MatSun")
mat_sun.use_nodes = True
sn = mat_sun.node_tree.nodes
sl = mat_sun.node_tree.links
s_bs = sn["Principled BSDF"]
tex_coord = sn.new("ShaderNodeTexCoord")
noise = sn.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 5.5
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.62
ramp = sn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.30
ramp.color_ramp.elements[0].color = (0.95, 0.24, 0.02, 1.0)   # deep molten orange-amber
ramp.color_ramp.elements[1].position = 0.72
ramp.color_ramp.elements[1].color = (1.00, 0.80, 0.22, 1.0)   # brilliant solar gold
sl.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
sl.new(noise.outputs["Fac"], ramp.inputs["Fac"])
sl.new(ramp.outputs["Color"], s_bs.inputs["Base Color"])
sl.new(ramp.outputs["Color"], s_bs.inputs["Emission Color"])
s_bs.inputs["Emission Strength"].default_value = 1.85
sun_ob.data.materials.append(mat_sun)

# 2. Inner Golden Solar Chromosphere Halo Ring (blazing fiery gold ring hugging Moon rim at Totality!)
bpy.ops.mesh.primitive_torus_add(major_radius=r_sun + 0.055, minor_radius=0.058, major_segments=96, minor_segments=16, location=(0.0, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.name = "CoronaRing"
ring_ob.rotation_euler = (math.radians(90), 0.0, 0.0)
ring_ob.location = (0.0, -0.15, sun_z)
mat_ring = bpy.data.materials.new("MatCoronaRing")
mat_ring.use_nodes = True
rb = mat_ring.node_tree.nodes["Principled BSDF"]
rb.inputs["Base Color"].default_value = (1.0, 0.86, 0.42, 1.0)
rb.inputs["Emission Color"].default_value = (1.0, 0.82, 0.34, 1.0)
rb.inputs["Emission Strength"].default_value = 3.8
ring_ob.data.materials.append(mat_ring)

# 3. 48 Sculpted 3D Solar Corona Streamer Rays (bloom 360-deg during Totality!)
corona_piv = bpy.data.objects.new("CoronaPivot", None)
scene.collection.objects.link(corona_piv)
corona_piv.location = (0.0, 0.22, sun_z)

mat_cor_gold = bpy.data.materials.new("MatCorGold")
mat_cor_gold.use_nodes = True
cgb = mat_cor_gold.node_tree.nodes["Principled BSDF"]
cgb.inputs["Base Color"].default_value = (1.0, 0.86, 0.56, 1.0)
cgb.inputs["Emission Color"].default_value = (1.0, 0.84, 0.50, 1.0)
cgb.inputs["Emission Strength"].default_value = 2.6

mat_cor_pear = bpy.data.materials.new("MatCorPearl")
mat_cor_pear.use_nodes = True
cpb = mat_cor_pear.node_tree.nodes["Principled BSDF"]
cpb.inputs["Base Color"].default_value = (0.68, 0.84, 1.0, 1.0)
cpb.inputs["Emission Color"].default_value = (0.58, 0.80, 1.0, 1.0)
cpb.inputs["Emission Strength"].default_value = 2.2

for i in range(N_RAYS):
    ang = float(ray_ang[i])
    L = float(ray_len[i])
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.068, radius2=0.002, depth=L, location=(0.0, 0.0, 0.0))
    ray = bpy.context.active_object
    ray.scale = (1.0, 0.22, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # Orient outward from solar limb
    r_mid = r_sun - 0.05 + 0.5 * L
    ray.location = (r_mid * math.cos(ang), 0.0, r_mid * math.sin(ang))
    ray.rotation_euler = (0.0, math.pi * 0.5 - ang, 0.0)
    ray.data.materials.append(mat_cor_gold if (i % 2 == 0) else mat_cor_pear)
    ray.parent = corona_piv

# 4. Dark Sculpted Obsidian Moon Sphere (slightly smaller angular radius? No, exact 1.09 * r_sun at Y=-1.45 so it cleanly eclipses!)
# Perspective check: Camera at Y=-10.2. Sun at Y=0 (dist=10.2, angular r = 1.24/10.2 = 0.1216).
# Moon at Y=-1.45 (dist=8.75). To match angular radius 0.1235 (just covering Sun + leaving blazing corona ring!),
# Moon radius = 0.1235 * 8.75 = 1.080!
R_MOON = 1.085
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=R_MOON, location=(3.75, -1.45, sun_z))
moon_ob = bpy.context.active_object
moon_ob.name = "ObsidianMoon"
mat_moon = bpy.data.materials.new("MatMoon")
mat_moon.use_nodes = True
mb = mat_moon.node_tree.nodes["Principled BSDF"]
mb.inputs["Base Color"].default_value = (0.006, 0.008, 0.016, 1.0)
mb.inputs["Metallic"].default_value = 0.08
mb.inputs["Roughness"].default_value = 0.85
moon_ob.data.materials.append(mat_moon)

# 5. Blazing 4-Point DIAMOND RING Flash Object at solar limb!
diam_piv = bpy.data.objects.new("DiamondRing", None)
scene.collection.objects.link(diam_piv)
mat_diam = bpy.data.materials.new("MatDiamond")
mat_diam.use_nodes = True
db = mat_diam.node_tree.nodes["Principled BSDF"]
db.inputs["Base Color"].default_value = (1.0, 0.96, 0.80, 1.0)
db.inputs["Emission Color"].default_value = (1.0, 0.92, 0.65, 1.0)
db.inputs["Emission Strength"].default_value = 12.0

bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.14, location=(0.0, 0.0, 0.0))
dc = bpy.context.active_object
dc.data.materials.append(mat_diam)
dc.parent = diam_piv
for rot_y, sc_z in [(0.0, 1.0), (math.pi * 0.5, 0.95), (math.pi * 0.25, 0.55), (-math.pi * 0.25, 0.55)]:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.055, location=(0.0, 0.0, 0.0))
    dr = bpy.context.active_object
    dr.scale = (0.55, 0.40, 10.5 * sc_z)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    dr.rotation_euler = (0.0, rot_y, 0.0)
    dr.data.materials.append(mat_diam)
    dr.parent = diam_piv

# 6. Background Stars (brighten dramatically during Totality!)
mat_star = bpy.data.materials.new("MatCosmicStar")
mat_star.use_nodes = True
stb = mat_star.node_tree.nodes["Principled BSDF"]
stb.inputs["Base Color"].default_value = (0.88, 0.92, 1.0, 1.0)
stb.inputs["Emission Color"].default_value = (0.84, 0.92, 1.0, 1.0)
stb.inputs["Emission Strength"].default_value = 0.6
for i in range(len(star_xyz)):
    p = star_xyz[i]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=float(star_rad[i]), location=(float(p[0]), float(p[1]), float(p[2])))
    bpy.context.active_object.data.materials.append(mat_star)

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    mp = moon_pos[f]
    moon_ob.location = (float(mp[0]), float(mp[1]), float(mp[2]))
    cs = float(corona_str[f])
    ds = float(diamond_str[f])
    dside = float(diamond_side[f])
    sd = float(sun_dim[f])

    # Gentle solar plasma rotation
    sun_ob.rotation_euler = (0.0, 0.0, 2.0 * math.pi * (f / TOTAL) * 0.25)

    # Stars emerge brightly as sky darkens into Totality!
    stb.inputs["Emission Strength"].default_value = 0.45 + 3.6 * cs
    w_bg_cam.inputs["Color"].default_value = (0.002 + 0.003 * (1.0 - sd), 0.003 + 0.004 * (1.0 - sd), 0.010 + 0.016 * (1.0 - sd), 1.0)

    # Corona ring + 48 streamer rays bloom cleanly at Totality!
    rb.inputs["Emission Strength"].default_value = 0.65 + 4.4 * cs
    if cs > 0.03:
        corona_piv.hide_render = False
        sc_c = 0.72 + 0.34 * cs
        corona_piv.scale = (sc_c, 1.0, sc_c)
        corona_piv.rotation_euler = (0.0, 0.14 * math.sin(2.0 * math.pi * f / TOTAL), 0.0)
        cgb.inputs["Emission Strength"].default_value = 3.0 * cs
        cpb.inputs["Emission Strength"].default_value = 2.4 * cs
        for ch in corona_piv.children:
            ch.hide_render = False
    else:
        for ch in corona_piv.children:
            ch.hide_render = True

    # Diamond Ring flash at 2nd and 3rd contact!
    if ds > 0.05:
        diam_piv.location = (dside * (r_sun + 0.02), -0.55, sun_z + 0.10 * dside)
        sc_d = 0.30 + 1.05 * ds
        diam_piv.scale = (sc_d, sc_d, sc_d)
        db.inputs["Emission Strength"].default_value = 12.5 * ds
        for ch in diam_piv.children:
            ch.hide_render = False
    else:
        for ch in diam_piv.children:
            ch.hide_render = True

    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.14 * math.sin(ph), -11.65 + 0.20 * math.cos(ph), 0.72 + 0.05 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
