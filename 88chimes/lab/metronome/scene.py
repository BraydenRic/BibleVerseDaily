"""Blender 4.5 Cycles OptiX scene for metronome/ — 32 crystal metronomes on a floating rolling glass board.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Luxury physical physics-lab centerpiece:
- Mirror-polished dark marble tabletop
- 2 crystal rolling cylinders with inlaid gold stripes (visibly rolling with board motion!)
- Floating beveled obsidian-glass platform gliding smoothly left & right
- 32 tapered brushed-gold & crystal metronome pyramids with glowing swinging sapphire->gold pendulum needles!
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
grid_xy = d["grid_xy"]        # (32, 2)
angles = d["angles"]          # (T, 32)
board_x = d["board_x"]        # (T,)
roller_rot = d["roller_rot"]  # (T,)
r_roller = float(d["r_roller"])
sync_pct = d["sync_pct"]      # (T,)
tick_flash = d["tick_flash"]  # (T, 32)
N_MET = len(grid_xy)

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

# Clean dark velvet physics-gallery backdrop + Studio HDRI reflections
world = bpy.data.worlds.new("LabWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.004, 0.006, 0.014, 1.0)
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

# Elevated 3/4 portrait hero camera so BOTH rolling cylinders AND all 4x8=32 swinging pendulums are crystal clear!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 52.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.8, 3.65)
cam_ob.rotation_euler = (math.radians(69.5), 0.0, 0.0)
scene.camera = cam_ob

# Crisp studio luxury lighting
for name, loc, rot, energy, col, sz in [
    ("KeyWarm",  (4.5, -5.2, 5.5),  (math.radians(48), 0.0, math.radians(36)), 640.0, (1.0, 0.88, 0.66), 4.0),
    ("RimCyan",  (-5.2, 2.8, 4.2),  (math.radians(60), 0.0, math.radians(-125)), 460.0, (0.42, 0.78, 1.0), 4.5),
    ("FrontRim", (0.0, -6.0, 1.4),  (math.radians(80), 0.0, 0.0), 220.0, (0.95, 0.90, 0.82), 3.6),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

# Shared luxury materials
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.74, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Coat Weight"].default_value = 0.7

mat_obsidian = bpy.data.materials.new("MatObsidian")
mat_obsidian.use_nodes = True
ob = mat_obsidian.node_tree.nodes["Principled BSDF"]
ob.inputs["Base Color"].default_value = (0.012, 0.016, 0.028, 1.0)
ob.inputs["Metallic"].default_value = 0.28
ob.inputs["Roughness"].default_value = 0.06
ob.inputs["Coat Weight"].default_value = 1.0
ob.inputs["Coat Roughness"].default_value = 0.02

mat_glass = bpy.data.materials.new("MatCrystalRoller")
mat_glass.use_nodes = True
glb = mat_glass.node_tree.nodes["Principled BSDF"]
glb.inputs["Base Color"].default_value = (0.72, 0.88, 1.0, 1.0)
glb.inputs["Roughness"].default_value = 0.05
glb.inputs["IOR"].default_value = 1.54
glb.inputs["Transmission Weight"].default_value = 0.86
glb.inputs["Coat Weight"].default_value = 1.0

mat_body = bpy.data.materials.new("MatMetBody")
mat_body.use_nodes = True
mb = mat_body.node_tree.nodes["Principled BSDF"]
mb.inputs["Base Color"].default_value = (0.04, 0.05, 0.09, 1.0)
mb.inputs["Metallic"].default_value = 0.65
mb.inputs["Roughness"].default_value = 0.20
mb.inputs["Coat Weight"].default_value = 0.9

# 1. Mirror tabletop base at Z = -1.10
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
table_ob = bpy.context.active_object
table_ob.scale = (9.0, 6.0, 0.14)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
table_ob.location = (0.0, 0.0, -1.17)
table_ob.data.materials.append(mat_obsidian)

# 2. TWO CRYSTAL ROLLING CYLINDERS resting on tabletop (Z_center = -1.10 + r_roller)
# Each cylinder has 4 inlaid brushed-gold stripes so viewers CLEARLY SEE them rolling!!
Z_TABLE = -1.10
Z_ROLLER = Z_TABLE + r_roller
Z_BOARD_BOT = Z_TABLE + 2.0 * r_roller
rollers = []
for rx_base in [-1.25, 1.25]:
    r_piv = bpy.data.objects.new(f"RollerPiv_{rx_base:+.2f}", None)
    scene.collection.objects.link(r_piv)
    r_piv.location = (rx_base, 0.0, Z_ROLLER)
    rollers.append((r_piv, rx_base))

    # Cylinder lying along Y axis (depth=2.55)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r_roller, depth=2.55, location=(0.0, 0.0, 0.0))
    cyl = bpy.context.active_object
    cyl.parent = r_piv
    cyl.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.shade_smooth()
    cyl.data.materials.append(mat_glass)

    # Gold end-cap trim rings + 4 axial marker stripes so rolling rotation is unmistakable!
    for y_end in [-1.27, 1.27]:
        bpy.ops.mesh.primitive_torus_add(major_radius=r_roller, minor_radius=0.018, major_segments=32, minor_segments=10, location=(0.0, 0.0, 0.0))
        tr = bpy.context.active_object
        tr.parent = r_piv
        tr.location = (0.0, y_end, 0.0)
        tr.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        tr.data.materials.append(mat_gold)
    for k_st in range(4):
        ang = k_st * math.pi * 0.5
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
        st = bpy.context.active_object
        st.scale = (0.022, 2.52, 0.022)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        st.parent = r_piv
        st.location = (r_roller * math.cos(ang), 0.0, r_roller * math.sin(ang))
        st.data.materials.append(mat_gold)

# 3. FLOATING BOARD PIVOT (moves smoothly in X = board_x[f] atop the 2 rolling cylinders!)
board_piv = bpy.data.objects.new("FloatingBoard", None)
scene.collection.objects.link(board_piv)
board_piv.location = (0.0, 0.0, Z_BOARD_BOT)

BOARD_THICK = 0.09
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
plank = bpy.context.active_object
plank.scale = (4.35, 2.50, BOARD_THICK)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
plank.parent = board_piv
plank.location = (0.0, 0.0, 0.5 * BOARD_THICK)
plank.data.materials.append(mat_glass)

# Brushed gold trim bezel framing the floating glass plank!
for bx_s, by_s, sx, sy in [
    (0.0, -1.26, 4.38, 0.04), (0.0, 1.26, 4.38, 0.04),
    (-2.18, 0.0, 0.04, 2.54), (2.18, 0.0, 0.04, 2.54),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    fr = bpy.context.active_object
    fr.scale = (sx, sy, BOARD_THICK + 0.015)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    fr.parent = board_piv
    fr.location = (bx_s, by_s, 0.5 * BOARD_THICK)
    fr.data.materials.append(mat_gold)

# 4. ALL 32 LUXURY METRONOMES mounted on the floating glass board!
pend_pivots = []
tip_bsdfs = []

for i in range(N_MET):
    mx, my = float(grid_xy[i, 0]), float(grid_xy[i, 1])
    # Slight tiered riser height from front row -> back row so EVERY row peeks clearly above the row in front!
    row_i = i // 8
    z_base = BOARD_THICK + row_i * 0.14

    # Sleek obsidian pedestal riser for back rows
    if row_i > 0:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
        riser = bpy.context.active_object
        riser.scale = (0.34, 0.28, row_i * 0.14)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        riser.parent = board_piv
        riser.location = (mx, my, BOARD_THICK + 0.5 * row_i * 0.14)
        riser.data.materials.append(mat_obsidian)

    # Classic tapered metronome pyramid housing
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.175, radius2=0.055, depth=0.46, location=(0.0, 0.0, 0.0))
    body = bpy.context.active_object
    body.parent = board_piv
    body.location = (mx, my, z_base + 0.23)
    body.rotation_euler = (0.0, 0.0, math.radians(45.0))
    body.data.materials.append(mat_body)

    # Gold metronome faceplate strip
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    face = bpy.context.active_object
    face.scale = (0.08, 0.02, 0.36)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    face.parent = board_piv
    face.location = (mx, my - 0.105, z_base + 0.22)
    face.data.materials.append(mat_gold)

    # Swinging pendulum needle pivot (mounted right in front of the faceplate!)
    pp = bpy.data.objects.new(f"PendPiv_{i:02d}", None)
    scene.collection.objects.link(pp)
    pp.parent = board_piv
    pp.location = (mx, my - 0.135, z_base + 0.09)
    pend_pivots.append(pp)

    # Brushed gold needle shaft
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.011, depth=0.52, location=(0.0, 0.0, 0.0))
    rod = bpy.context.active_object
    rod.parent = pp
    rod.location = (0.0, 0.0, 0.26)
    rod.data.materials.append(mat_gold)

    # Glowing faceted crystal pendulum bob/weight near top of needle!
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.058, location=(0.0, 0.0, 0.0))
    bob = bpy.context.active_object
    bob.parent = pp
    bob.location = (0.0, 0.0, 0.44)
    bpy.ops.object.shade_smooth()

    mt = bpy.data.materials.new(f"MatBob_{i:02d}")
    mt.use_nodes = True
    tb = mt.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value = (0.35, 0.85, 1.0, 1.0)
    tb.inputs["Roughness"].default_value = 0.08
    tb.inputs["Coat Weight"].default_value = 1.0
    tb.inputs["Emission Color"].default_value = (0.25, 0.82, 1.0, 1.0)
    tb.inputs["Emission Strength"].default_value = 2.0
    bob.data.materials.append(mt)
    tip_bsdfs.append(tb)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    bx = float(board_x[f])
    rr = float(roller_rot[f])
    sp = float(sync_pct[f])
    ang = angles[f]
    fl = tick_flash[f]

    # Glide floating board smoothly on the 2 rolling crystal cylinders!
    board_piv.location = (bx, 0.0, Z_BOARD_BOT)
    for r_piv, rx0 in rollers:
        # Cylinder center moves at half the board displacement (exact pure rolling physics: v_cyl = 0.5 * v_board!)
        r_piv.location = (rx0 + 0.5 * bx, 0.0, Z_ROLLER)
        r_piv.rotation_euler = (0.0, rr * 0.5, 0.0)

    # Swing all 32 pendulums & transition glowing tips from electric cyan (chaos) -> blazing 24K gold (100% sync!)
    for i in range(N_MET):
        pend_pivots[i].rotation_euler = (0.0, float(ang[i]), 0.0)
        g_fl = float(fl[i])
        # Color blends smoothly cyan -> warm liquid gold as sync -> 100%!
        r_c = 0.18 + 0.82 * (sp ** 1.3)
        g_c = 0.84 - 0.10 * (sp ** 1.3)
        b_c = 1.00 - 0.86 * (sp ** 1.3)
        tip_bsdfs[i].inputs["Base Color"].default_value = (r_c, g_c, b_c, 1.0)
        tip_bsdfs[i].inputs["Emission Color"].default_value = (r_c, g_c, b_c, 1.0)
        tip_bsdfs[i].inputs["Emission Strength"].default_value = 1.8 + 4.8 * g_fl + 1.8 * sp


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
