"""Blender 4.5 Cycles OptiX scene for spirograph/ — "3 gears · 1 unbroken crystal mandala".

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Precision luxury brass & sapphire-crystal mechanical spirograph ring + rolling toothed planetary gears
weaving a glowing 12-petal rainbow-gold crystal lace mandala in real time!
"""
import colorsys
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
R_OUT = float(d["R"])
R_IN = float(d["r"])
R_IN2 = float(d["r2"])
curve_xz = d["curve_xz"]          # (641, 2)
gear_center = d["gear_center"]    # (T, 2)
gear_spin = d["gear_spin"]        # (T,)
pen_xz = d["pen_xz"]              # (T, 2)
gear2_center = d["gear2_center"]  # (T, 2)
gear2_spin = d["gear2_spin"]      # (T,)
draw_frac = d["draw_frac"]        # (T,)
fade_arr = d["fade_arr"]          # (T,)
N_SEGS = len(curve_xz) - 1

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
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 5

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.25

world = bpy.data.worlds.new("SpiroWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.003, 0.005, 0.013, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.55
else:
    w_bg_env.inputs["Color"].default_value = (0.14, 0.16, 0.22, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.55
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Mechanism centered at Z = -0.58 cleanly BELOW top HUD!
Z_CENTER = -0.58
root = bpy.data.objects.new("SpiroRoot", None)
scene.collection.objects.link(root)
root.location = (0.0, 0.0, Z_CENTER)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.2, 0.15)
cam_ob.rotation_euler = (math.radians(86.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldKey", (4.5, -5.8, 4.4), (math.radians(52), 0.0, math.radians(38)), 580.0, (1.0, 0.88, 0.62), 4.2),
    ("CyanRim", (-4.8, -4.2, -3.2), (math.radians(108), 0.0, math.radians(-38)), 380.0, (0.34, 0.78, 1.0), 4.4),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.74, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Coat Weight"].default_value = 0.8

mat_glass_g = bpy.data.materials.new("MatCrystalGear")
mat_glass_g.use_nodes = True
gg = mat_glass_g.node_tree.nodes["Principled BSDF"]
gg.inputs["Base Color"].default_value = (0.42, 0.78, 1.0, 1.0)
gg.inputs["Roughness"].default_value = 0.06
gg.inputs["IOR"].default_value = 1.54
gg.inputs["Transmission Weight"].default_value = 0.88
gg.inputs["Coat Weight"].default_value = 1.0

mat_obs = bpy.data.materials.new("MatObsidian")
mat_obs.use_nodes = True
ob = mat_obs.node_tree.nodes["Principled BSDF"]
ob.inputs["Base Color"].default_value = (0.008, 0.012, 0.024, 1.0)
ob.inputs["Metallic"].default_value = 0.25
ob.inputs["Roughness"].default_value = 0.06
ob.inputs["Coat Weight"].default_value = 1.0

# 1. Dark circular obsidian backing plate behind the spirograph!
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=R_OUT + 0.26, depth=0.08, location=(0.0, 0.0, 0.0))
plate = bpy.context.active_object
plate.parent = root
plate.location = (0.0, 0.12, 0.0)
plate.rotation_euler = (math.radians(90.0), 0.0, 0.0)
bpy.ops.object.shade_smooth()
plate.data.materials.append(mat_obs)

# 2. Outer Brushed-Gold Stationary Ring Gear (torus + 48 crisp inward gear teeth!)
bpy.ops.mesh.primitive_torus_add(major_radius=R_OUT + 0.12, minor_radius=0.11, major_segments=96, minor_segments=16, location=(0.0, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.parent = root
ring_ob.location = (0.0, 0.0, 0.0)
ring_ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
bpy.ops.object.shade_smooth()
ring_ob.data.materials.append(mat_gold)

for k in range(48):
    ang = k * (2.0 * math.pi / 48.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    t_ob = bpy.context.active_object
    t_ob.scale = (0.08, 0.14, 0.045)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    t_ob.parent = root
    t_ob.location = ((R_OUT + 0.01) * math.cos(ang), 0.0, (R_OUT + 0.01) * math.sin(ang))
    t_ob.rotation_euler = (0.0, -ang, 0.0)
    t_ob.data.materials.append(mat_gold)


def build_gear(name, radius, n_teeth, mat_disc, y_off):
    piv = bpy.data.objects.new(name, None)
    scene.collection.objects.link(piv)
    piv.parent = root
    piv.location = (0.0, y_off, 0.0)

    # Outer crystal ring rim
    bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.06, minor_radius=0.055, major_segments=48, minor_segments=12, location=(0.0, 0.0, 0.0))
    rim = bpy.context.active_object
    rim.parent = piv
    rim.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.shade_smooth()
    rim.data.materials.append(mat_disc)

    # 6 delicate brushed-gold radial spokes + center hub!
    for s_i in range(6):
        ang = s_i * (math.pi / 3.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
        sp = bpy.context.active_object
        sp.scale = (radius * 1.80, 0.03, 0.025)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        sp.parent = piv
        sp.rotation_euler = (0.0, -ang, 0.0)
        sp.data.materials.append(mat_gold)

    # Outer gear teeth!
    for k in range(n_teeth):
        ang = k * (2.0 * math.pi / n_teeth)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
        tb = bpy.context.active_object
        tb.scale = (0.075, 0.08, 0.042)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        tb.parent = piv
        tb.location = (radius * math.cos(ang), 0.0, radius * math.sin(ang))
        tb.rotation_euler = (0.0, -ang, 0.0)
        tb.data.materials.append(mat_gold)
    return piv


# 3. Two translucent crystal planetary gears rolling smoothly inside the outer brushed-gold ring!
gear1_piv = build_gear("PlanetGear1", R_IN, 20, mat_glass_g, -0.02)
gear2_piv = build_gear("PlanetGear2", R_IN2 * 0.52, 14, mat_glass_g, 0.05)

# 4. Vectorized 640-segment Luminous Rainbow-Gold Crystal Mandala Ribbon!
CUBE_V = np.array([
    [-1, -1, -1], [ 1, -1, -1], [ 1,  1, -1], [-1,  1, -1],
    [-1, -1,  1], [ 1, -1,  1], [ 1,  1,  1], [-1,  1,  1],
], dtype=np.float32) * 0.5
CUBE_F = [
    (0, 1, 2, 3), (4, 7, 6, 5),
    (0, 4, 5, 1), (2, 6, 7, 3),
    (0, 3, 7, 4), (1, 5, 6, 2),
]

lace_mesh = bpy.data.meshes.new("LaceMesh")
lace_ob = bpy.data.objects.new("CrystalMandala", lace_mesh)
scene.collection.objects.link(lace_ob)
lace_ob.parent = root

l_faces = []
for i in range(N_SEGS):
    o = i * 8
    for q in CUBE_F:
        l_faces.append((o + q[0], o + q[1], o + q[2], o + q[3]))
lace_mesh.from_pydata(np.zeros((N_SEGS * 8, 3), dtype=np.float32).tolist(), [], l_faces)
lace_col_attr = lace_mesh.color_attributes.new(name="lace_col", type="FLOAT_COLOR", domain="POINT")

mat_lace = bpy.data.materials.new("MatLace")
mat_lace.use_nodes = True
nt_l = mat_lace.node_tree
nt_l.nodes.clear()
o_l = nt_l.nodes.new("ShaderNodeOutputMaterial")
bs_l = nt_l.nodes.new("ShaderNodeBsdfPrincipled")
bs_l.inputs["Roughness"].default_value = 0.08
bs_l.inputs["Coat Weight"].default_value = 1.0
a_lc = nt_l.nodes.new("ShaderNodeAttribute")
a_lc.attribute_name = "lace_col"
nt_l.links.new(a_lc.outputs["Color"], bs_l.inputs["Base Color"])
nt_l.links.new(a_lc.outputs["Color"], bs_l.inputs["Emission Color"])
bs_l.inputs["Emission Strength"].default_value = 4.2
nt_l.links.new(bs_l.outputs["BSDF"], o_l.inputs["Surface"])
lace_ob.data.materials.append(mat_lace)

# Radiant spectrum along all 640 mandala segments (gold -> cyan -> amethyst -> rose -> gold!)
SEG_RGB = np.zeros((N_SEGS, 3), dtype=np.float32)
for i in range(N_SEGS):
    u = i / float(N_SEGS)
    h = (0.12 + 0.92 * u) % 1.0
    SEG_RGB[i] = colorsys.hsv_to_rgb(h, 0.85, 1.0)

P0 = curve_xz[:-1]
P1 = curve_xz[1:]
D_S = P1 - P0
L_S = np.linalg.norm(D_S, axis=1, keepdims=True) + 1e-6
U_S = D_S / L_S
N_S = np.stack([-U_S[:, 1], U_S[:, 0]], axis=-1)
U3 = np.stack([U_S[:, 0], np.zeros(N_SEGS), U_S[:, 1]], axis=-1).astype(np.float32)
N3 = np.stack([N_S[:, 0], np.zeros(N_SEGS), N_S[:, 1]], axis=-1).astype(np.float32)
Y3 = np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (N_SEGS, 1))
MID_XZ = 0.5 * (P0 + P1)

# Blazing Stylus Pen Jewel Orb mounted at exact pen_xz!
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.082, location=(0.0, 0.0, 0.0))
pen_ob = bpy.context.active_object
pen_ob.parent = root
bpy.ops.object.shade_smooth()
mat_pen = bpy.data.materials.new("MatPen")
mat_pen.use_nodes = True
mat_pen.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.90, 0.48, 1.0)
mat_pen.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 14.0
pen_ob.data.materials.append(mat_pen)

SEG_IDX = np.arange(N_SEGS, dtype=np.float32)
os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    # Update planetary gears
    g1x, g1z = float(gear_center[f, 0]), float(gear_center[f, 1])
    gear1_piv.location = (g1x, -0.02, g1z)
    gear1_piv.rotation_euler = (0.0, -float(gear_spin[f]), 0.0)

    g2x, g2z = float(gear2_center[f, 0]), float(gear2_center[f, 1])
    gear2_piv.location = (g2x, 0.05, g2z)
    gear2_piv.rotation_euler = (0.0, -float(gear2_spin[f]), 0.0)

    # Update blazing pen stylus orb
    px, pz = float(pen_xz[f, 0]), float(pen_xz[f, 1])
    pen_ob.location = (px, -0.10, pz)

    # Update drawn crystal mandala curve!
    df = float(draw_frac[f])
    fd = float(fade_arr[f])
    head = df * N_SEGS
    vis = (SEG_IDX < head).astype(np.float32)
    l_eff = (L_S[:, 0] + 0.028) * vis
    w_eff = 0.036 * vis
    d_eff = 0.034 * vis

    c3 = np.stack([MID_XZ[:, 0], np.where(vis > 0.5, -0.095, 0.12), MID_XZ[:, 1]], axis=-1).astype(np.float32)
    v_lace = (
        c3[:, None, :]
        + U3[:, None, :] * (CUBE_V[None, :, 0:1] * l_eff[:, None, None])
        + Y3[:, None, :] * (CUBE_V[None, :, 1:2] * d_eff[:, None, None])
        + N3[:, None, :] * (CUBE_V[None, :, 2:3] * w_eff[:, None, None])
    )
    lace_mesh.vertices.foreach_set("co", v_lace.astype(np.float32).ravel())
    lace_mesh.update()

    # Highlight newest segments near the blazing stylus!
    boost = 1.0 + 0.75 * np.exp(-np.maximum(0.0, head - SEG_IDX) / 14.0)
    cols = np.zeros((N_SEGS, 4), dtype=np.float32)
    cols[:, :3] = SEG_RGB * (fd * boost[:, None])
    cols[:, 3] = 1.0
    lace_col_attr.data.foreach_set("color", np.repeat(cols, 8, axis=0).ravel())


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
