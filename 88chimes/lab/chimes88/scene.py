"""Blender 4.5 Cycles OptiX scene for chimes88/ — MILESTONE #88 FLAGSHIP (@88chimes).

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Monumental 3-turn ascending golden-ratio helical concert harp of EXACTLY 88 faceted crystal chimes:
- 88 physically graduated refractive crystal chime tubes with brushed-gold suspension caps
- Continuous brushed-gold helical harp spine linking all 88 chimes
- Glossy obsidian mirror stage reflecting the entire 88-chime jewel spiral!
- Molten-gold comet striker orb + blazing diamond climax beam on 88/88 GRAND CHORD!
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
chime_pos = d["chime_pos"]      # (88, 3)
theta_k = d["theta_k"]          # (88,)
radius_k = d["radius_k"]        # (88,)
z_top_k = d["z_top_k"]          # (88,)
len_k = d["len_k"]              # (88,)
chime_glow = d["chime_glow"]    # (T, 88)
chime_swing = d["chime_swing"]  # (T, 88)
orb_pos = d["orb_pos"]          # (T, 3)
orb_glow = d["orb_glow"]        # (T,)
beam_glow = d["beam_glow"]      # (T,)
cam_yaw = d["cam_yaw"]          # (T,)
N_CHIMES = int(d["n_chimes"])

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

# Royal midnight obsidian velvet world + crisp Studio HDRI specular glint
world = bpy.data.worlds.new("CathedralWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.003, 0.004, 0.012, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.45
else:
    w_bg_env.inputs["Color"].default_value = (0.10, 0.12, 0.20, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.5
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Orbiting camera rig looking at the 88-chime spiral centerpiece!
cam_pivot = bpy.data.objects.new("CamPivot", None)
scene.collection.objects.link(cam_pivot)
cam_pivot.location = (0.0, 0.0, -0.35)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.parent = cam_pivot
cam_ob.location = (0.0, -10.4, 1.45)
cam_ob.rotation_euler = (math.radians(82.5), 0.0, 0.0)
scene.camera = cam_ob

# Luxury studio concert lighting attached to camera pivot for consistent rim highlights!
for name, loc, rot, energy, col, sz in [
    ("KeyGold",  (4.6, -5.5, 4.8),  (math.radians(52), 0.0, math.radians(38)), 560.0, (1.0, 0.84, 0.55), 4.2),
    ("RimBlue",  (-5.0, 3.0, 3.6),  (math.radians(66), 0.0, math.radians(-122)), 420.0, (0.38, 0.72, 1.0), 4.6),
    ("CrownTop", (0.0, 0.0, 6.2),   (0.0, 0.0, 0.0), 260.0, (1.0, 0.94, 0.82), 3.4),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.parent = cam_pivot
    lo.location = loc
    lo.rotation_euler = rot

# 1. Mirror-polished obsidian amphitheater floor stage reflecting all 88 glowing chimes!
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=4.8, depth=0.12, location=(0.0, 0.0, 0.0))
floor_ob = bpy.context.active_object
floor_ob.name = "ObsidianStage"
floor_ob.location = (0.0, 0.0, -2.52)
bpy.ops.object.shade_smooth()
mat_floor = bpy.data.materials.new("MatObsidian")
mat_floor.use_nodes = True
fb = mat_floor.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.008, 0.010, 0.022, 1.0)
fb.inputs["Metallic"].default_value = 0.25
fb.inputs["Roughness"].default_value = 0.06
fb.inputs["Coat Weight"].default_value = 1.0
fb.inputs["Coat Roughness"].default_value = 0.02
floor_ob.data.materials.append(mat_floor)

# Brushed gold concentric inlay rings on stage floor
mat_gold = bpy.data.materials.new("MatBrushedGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.74, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Coat Weight"].default_value = 0.7

for r_ring in [1.15, 2.08, 2.75]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r_ring, minor_radius=0.016, major_segments=96, minor_segments=12, location=(0.0, 0.0, 0.0))
    ro = bpy.context.active_object
    ro.location = (0.0, 0.0, -2.455)
    bpy.ops.object.shade_smooth()
    ro.data.materials.append(mat_gold)

# 2. Continuous brushed-gold 3-turn helical harp spine suspending all 88 chimes!
curve_data = bpy.data.curves.new("HelixSpine", type="CURVE")
curve_data.dimensions = "3D"
curve_data.bevel_depth = 0.024
curve_data.bevel_resolution = 4
sp = curve_data.splines.new("POLY")
sp.points.add(N_CHIMES - 1)
for k in range(N_CHIMES):
    x = float(radius_k[k] * math.cos(theta_k[k]))
    y = float(radius_k[k] * math.sin(theta_k[k]))
    z = float(z_top_k[k] + 0.04)
    sp.points[k].co = (x, y, z, 1.0)
spine_ob = bpy.data.objects.new("HelixSpine", curve_data)
scene.collection.objects.link(spine_ob)
spine_ob.data.materials.append(mat_gold)


def jewel_rgb(u):
    # Royal 88-chime spectrum: Cobalt (0.64) -> Sapphire (0.56) -> Cyan (0.50) -> Emerald (0.42) -> Gold (0.12) -> Rose-Diamond (0.92 -> white)
    if u < 0.45:
        t = u / 0.45
        h = 0.64 - 0.16 * t
        s = 0.88 - 0.06 * t
        v = 1.0
    elif u < 0.80:
        t = (u - 0.45) / 0.35
        h = 0.48 - 0.36 * t  # turquoise -> emerald -> molten gold!
        s = 0.86
        v = 1.0
    else:
        t = (u - 0.80) / 0.20
        # Molten gold -> champagne rose -> blazing pure white diamond on #88!
        r = 1.0
        g = 0.78 + 0.22 * t
        b = 0.30 + 0.70 * t
        return (r, g, b)
    return colorsys.hsv_to_rgb(h % 1.0, s, v)


# 3. EXACTLY 88 FACETED CRYSTAL CHIME TUBES (each hangs from its top pivot so it swings realistically when struck!)
chime_pivots = []
chime_bsdfs = []
chime_base_cols = []

for k in range(N_CHIMES):
    u = k / (N_CHIMES - 1.0)
    col = jewel_rgb(u)
    chime_base_cols.append(col)

    # Top suspension pivot at (x_k, y_k, z_top_k)
    piv = bpy.data.objects.new(f"ChimePivot_{k:02d}", None)
    scene.collection.objects.link(piv)
    piv.location = (
        float(radius_k[k] * math.cos(theta_k[k])),
        float(radius_k[k] * math.sin(theta_k[k])),
        float(z_top_k[k]),
    )
    piv.rotation_euler = (0.0, 0.0, float(theta_k[k]))
    chime_pivots.append(piv)

    # Faceted 8-sided crystal chime tube extending downward from pivot (0 -> -len_k)!
    Lk = float(len_k[k])
    rad_k = float(0.044 - 0.014 * u)  # bass thicker, treble slender diamond!
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=rad_k, depth=Lk, location=(0.0, 0.0, 0.0))
    tube = bpy.context.active_object
    tube.name = f"Chime_{k:02d}"
    tube.parent = piv
    tube.location = (0.0, 0.0, -0.5 * Lk)  # hangs cleanly from top suspension point!

    # Gold suspension cap collar at top of tube
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=rad_k * 1.18, depth=0.045, location=(0.0, 0.0, 0.0))
    cap = bpy.context.active_object
    cap.name = f"Cap_{k:02d}"
    cap.parent = piv
    cap.location = (0.0, 0.0, -0.01)
    cap.data.materials.append(mat_gold)

    # Individual jewel crystal shader with dynamic emission flare!
    mc = bpy.data.materials.new(f"MatChime_{k:02d}")
    mc.use_nodes = True
    bsdf = mc.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (col[0] * 0.85 + 0.15, col[1] * 0.85 + 0.15, col[2] * 0.85 + 0.15, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.56
    bsdf.inputs["Transmission Weight"].default_value = 0.78
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.25
    tube.data.materials.append(mc)
    chime_bsdfs.append(bsdf)

# 4. Luminous Molten-Gold Striker Comet Orb!
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.135, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
orb_ob.name = "StrikerOrb"
bpy.ops.object.shade_smooth()
mat_orb = bpy.data.materials.new("MatOrb")
mat_orb.use_nodes = True
orb_bsdf = mat_orb.node_tree.nodes["Principled BSDF"]
orb_bsdf.inputs["Base Color"].default_value = (1.0, 0.90, 0.55, 1.0)
orb_bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.36, 1.0)
orb_bsdf.inputs["Emission Strength"].default_value = 18.0
orb_ob.data.materials.append(mat_orb)

# Dynamic point light inside orb so it illuminates nearby crystal tubes realistically!
orb_ld = bpy.data.lights.new("OrbLight", "POINT")
orb_ld.color = (1.0, 0.86, 0.45)
orb_ld.energy = 120.0
orb_ld.shadow_soft_size = 0.18
orb_lo = bpy.data.objects.new("OrbLight", orb_ld)
scene.collection.objects.link(orb_lo)
orb_lo.parent = orb_ob

# 5. Grand Chord Diamond Center Beam Pillar (ignites on 88/88 finale — stays cleanly below top HUD!)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.075, depth=3.35, location=(0.0, 0.0, 0.0))
beam_ob = bpy.context.active_object
beam_ob.name = "GrandBeam"
beam_ob.location = (0.0, 0.0, -0.78)
bpy.ops.object.shade_smooth()
mat_beam = bpy.data.materials.new("MatGrandBeam")
mat_beam.use_nodes = True
nt_b = mat_beam.node_tree
nt_b.nodes.clear()
o_b = nt_b.nodes.new("ShaderNodeOutputMaterial")
mix_b = nt_b.nodes.new("ShaderNodeMixShader")
tr_b = nt_b.nodes.new("ShaderNodeBsdfTransparent")
em_b = nt_b.nodes.new("ShaderNodeEmission")
em_b.inputs["Color"].default_value = (1.0, 0.92, 0.68, 1.0)
em_b.inputs["Strength"].default_value = 12.0
mix_b.inputs["Fac"].default_value = 0.0
nt_b.links.new(tr_b.outputs["BSDF"], mix_b.inputs[1])
nt_b.links.new(em_b.outputs["Emission"], mix_b.inputs[2])
nt_b.links.new(mix_b.outputs["Shader"], o_b.inputs["Surface"])
beam_ob.data.materials.append(mat_beam)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    cam_pivot.rotation_euler = (0.0, 0.0, float(cam_yaw[f]))

    cg = chime_glow[f]
    cs = chime_swing[f]
    for k in range(N_CHIMES):
        g = float(cg[k])
        col = chime_base_cols[k]
        # Unstruck chimes gleam subtly in sapphire-crystal ambient light; struck chimes ignite brilliantly!
        if g > 0.01:
            # Keep vibrant saturated sapphire/emerald/gold jewel hues without AgX white clipping!
            w = min(0.18, max(0.0, (g - 0.80) * 0.25))
            ec = (col[0] + (1.0 - col[0]) * w, col[1] + (1.0 - col[1]) * w, col[2] + (1.0 - col[2]) * w, 1.0)
            chime_bsdfs[k].inputs["Emission Color"].default_value = ec
            chime_bsdfs[k].inputs["Emission Strength"].default_value = 0.22 + 4.4 * g
        else:
            chime_bsdfs[k].inputs["Emission Color"].default_value = (*col, 1.0)
            chime_bsdfs[k].inputs["Emission Strength"].default_value = 0.22

        # Realistic pendulum strike swing radially outward around suspension pivot!
        chime_pivots[k].rotation_euler = (0.0, float(cs[k]), float(theta_k[k]))

    # Striker orb position + dynamic climax brilliance!
    op = orb_pos[f]
    og = float(orb_glow[f])
    orb_ob.location = (float(op[0]), float(op[1]), float(op[2]))
    sc_o = 0.85 + 0.45 * og
    orb_ob.scale = (sc_o, sc_o, sc_o)
    orb_bsdf.inputs["Emission Strength"].default_value = 14.0 * og
    orb_ld.energy = 110.0 * og

    # Grand finale central diamond spire beam!
    bg = float(beam_glow[f])
    if bg > 0.005:
        beam_ob.hide_render = False
        beam_ob.scale = (0.55 + 0.85 * bg, 0.55 + 0.85 * bg, 1.0)
        mix_b.inputs["Fac"].default_value = min(0.75, bg * 0.72)
        em_b.inputs["Strength"].default_value = 7.5 * bg
    else:
        beam_ob.hide_render = True


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
