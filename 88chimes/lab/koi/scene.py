"""Blender 4.5 Cycles OptiX scene for koi/ — Twin Articulated 3D Crystal Koi Yin-Yang Zen Pond.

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
spine_pos = d["spine_pos"]    # (T, 2, 14, 3)
spine_tan = d["spine_tan"]    # (T, 2, 14, 3)
seg_rad = d["seg_rad"]        # (14,)
rip_pos = d["rip_pos"]        # (T, 10, 2)
rip_rad = d["rip_rad"]        # (T, 10)
rip_str = d["rip_str"]        # (T, 10)
rip_type = d["rip_type"]      # (10,)
orb_pos = d["orb_pos"]        # (T, 2, 3)
breath_val = d["breath_val"]  # (T,)
TOTAL, N_KOI, N_SEG, _ = spine_pos.shape
N_RIP = rip_rad.shape[1]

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
scene.view_settings.exposure = 0.22

# Ultra-pure jet-black Zen pond world (w_bg_env Strength = 0.02 so ZERO softbox glare on pond!)
world = bpy.data.worlds.new("ZenKoiWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.001, 0.002, 0.006, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.02
else:
    w_bg_env.inputs["Color"].default_value = (0.02, 0.03, 0.06, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.03
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Serene overhead 3/4 view showcasing the full Yin-Yang embrace in center-lower frame (clean HUD space!)
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -3.55, 7.65)
cam_ob.rotation_euler = (math.radians(24.0), 0.0, 0.0)
scene.camera = cam_ob

# Glossy-safe area lights (lo.visible_glossy = False so pond reflects ONLY the glowing koi!)
for name, loc, rot, energy, col, sz in [
    ("GoldKey", (3.8, -2.6, 6.2), (math.radians(26), 0.0, math.radians(38)), 520.0, (1.0, 0.86, 0.48), 3.6),
    ("JadeRim", (-3.8, 2.8, 5.6), (math.radians(34), 0.0, math.radians(-135)), 440.0, (0.34, 0.86, 0.96), 4.0),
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

# Jet-Black Obsidian Zen Mirror Pond
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.46))
pond = bpy.context.active_object
pond.name = "ZenMirrorPond"
mat_pond = bpy.data.materials.new("MatZenPond")
mat_pond.use_nodes = True
pb = mat_pond.node_tree.nodes["Principled BSDF"]
pb.inputs["Base Color"].default_value = (0.002, 0.004, 0.009, 1.0)
pb.inputs["Metallic"].default_value = 0.18
pb.inputs["Roughness"].default_value = 0.025
pb.inputs["Coat Weight"].default_value = 1.0
pb.inputs["Coat Roughness"].default_value = 0.015
pond.data.materials.append(mat_pond)

# Delicate Brushed-Gold Zen Circle Boundary Ring floating just above pond
mat_gold = bpy.data.materials.new("MatGoldRing")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.94, 0.74, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Emission Color"].default_value = (0.96, 0.72, 0.22, 1.0)
gb.inputs["Emission Strength"].default_value = 0.35

bpy.ops.mesh.primitive_torus_add(major_radius=2.12, minor_radius=0.028, location=(0.0, 0.0, -0.40))
zen_ring = bpy.context.active_object
zen_ring.name = "ZenBoundaryRing"
zen_ring.data.materials.append(mat_gold)

# Materials for Yang (24K liquid-gold + amber) and Yin (moonlight-cyan + sapphire-jade) Koi!
def make_koi_mat(name, col, em_col, em_str=2.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = col
    bs.inputs["Metallic"].default_value = 0.42
    bs.inputs["Roughness"].default_value = 0.06
    bs.inputs["IOR"].default_value = 1.56
    bs.inputs["Transmission Weight"].default_value = 0.68
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = em_col
    bs.inputs["Emission Strength"].default_value = em_str
    return m


mat_yang = make_koi_mat("MatYangKoi", (1.00, 0.74, 0.18, 1.0), (1.00, 0.68, 0.14, 1.0), 2.35)
mat_yang_fin = make_koi_mat("MatYangFin", (1.00, 0.50, 0.16, 1.0), (1.00, 0.46, 0.12, 1.0), 1.85)
mat_yin = make_koi_mat("MatYinKoi", (0.28, 0.86, 0.98, 1.0), (0.22, 0.80, 0.96, 1.0), 2.35)
mat_yin_fin = make_koi_mat("MatYinFin", (0.22, 0.94, 0.74, 1.0), (0.18, 0.88, 0.68, 1.0), 1.85)

koi_body_mats = [mat_yang, mat_yin]
koi_fin_mats = [mat_yang_fin, mat_yin_fin]

# Build 2 Articulated Crystal Koi: 14 faceted ovoid body segments + dorsal crest + 2 sweeping pectoral fins + forked ribbon tail!
koi_segs = [[], []]
koi_fins = [[], []]  # (fin_l, fin_r, tail_l, tail_r)
for ki in range(N_KOI):
    for s in range(N_SEG):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=float(seg_rad[s]), location=(0.0, 0.0, 0.0))
        ob = bpy.context.active_object
        ob.name = f"Koi{ki}_Seg{s:02d}"
        ob.scale = (0.95, 1.48, 0.82)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        ob.data.materials.append(koi_body_mats[ki])
        koi_segs[ki].append(ob)

    # Twin sweeping pectoral ribbon fins + twin flowing forked tail lobes (faceted crystal diamonds!)
    fin_specs = [
        (f"Koi{ki}_PecL", (0.22, 0.42, 0.035)),
        (f"Koi{ki}_PecR", (0.22, 0.42, 0.035)),
        (f"Koi{ki}_TailL", (0.14, 0.48, 0.045)),
        (f"Koi{ki}_TailR", (0.14, 0.48, 0.045)),
    ]
    for fname, fsc in fin_specs:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0.0, 0.0, 0.0))
        fob = bpy.context.active_object
        fob.name = fname
        fob.scale = fsc
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        fob.data.materials.append(koi_fin_mats[ki])
        koi_fins[ki].append(fob)

# 2 Glowing Yin-Yang Balance Orbs + Point Lights!
balance_orbs = []
point_lights = []
for ki, col in [(0, (0.28, 0.86, 1.0, 1.0)), (1, (1.00, 0.76, 0.22, 1.0))]:
    # Classic Yin-Yang contrast: Jade orb nested inside Gold Yang koi; Gold orb nested inside Jade Yin koi!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=0.145, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.name = f"BalanceOrb_{ki}"
    m = bpy.data.materials.new(f"MatOrb_{ki}")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = col
    bs.inputs["Emission Color"].default_value = col
    bs.inputs["Emission Strength"].default_value = 7.5
    ob.data.materials.append(m)
    balance_orbs.append(ob)

    pl_d = bpy.data.lights.new(f"KoiLight_{ki}", "POINT")
    pl_d.energy = 110.0
    pl_d.color = col[:3]
    pl_d.shadow_soft_size = 0.22
    pl_ob = bpy.data.objects.new(f"KoiLight_{ki}", pl_d)
    scene.collection.objects.link(pl_ob)
    point_lights.append(pl_ob)

# 10 Expanding Crystal Ripple Rings on pond surface
rip_objs = []
for rk in range(N_RIP):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.014, major_segments=48, minor_segments=8, location=(0.0, 0.0, -0.43))
    ro = bpy.context.active_object
    ro.name = f"Ripple_{rk:02d}"
    rm = bpy.data.materials.new(f"MatRipple_{rk:02d}")
    rm.use_nodes = True
    rbs = rm.node_tree.nodes["Principled BSDF"]
    col = (1.0, 0.78, 0.28, 1.0) if int(rip_type[rk]) == 0 else (0.34, 0.88, 1.0, 1.0)
    rbs.inputs["Base Color"].default_value = col
    rbs.inputs["Emission Color"].default_value = col
    rbs.inputs["Emission Strength"].default_value = 1.6
    ro.data.materials.append(rm)
    rip_objs.append((ro, rbs))

os.makedirs(OUT_DIR, exist_ok=True)
Y_AXIS = Vector((0.0, 1.0, 0.0))

for f in FRAME_LIST:
    scene.frame_set(f)
    b = float(breath_val[f])

    for ki in range(N_KOI):
        # Position & orient all 14 crystal spine segments
        for s in range(N_SEG):
            p = spine_pos[f, ki, s]
            tv = Vector(spine_tan[f, ki, s]).normalized()
            ob = koi_segs[ki][s]
            ob.location = (float(p[0]), float(p[1]), float(p[2]))
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = Y_AXIS.rotation_difference(tv)

        # Position swept pectoral fins at shoulder (seg 2)
        p_sh = Vector(spine_pos[f, ki, 2])
        t_sh = Vector(spine_tan[f, ki, 2]).normalized()
        right_sh = t_sh.cross(Vector((0.0, 0.0, 1.0))).normalized()
        for side_idx, sgn in [(0, -1.0), (1, 1.0)]:
            fin = koi_fins[ki][side_idx]
            fin.location = p_sh + right_sh * (sgn * 0.25) - t_sh * 0.08 + Vector((0.0, 0.0, -0.02))
            dir_v = (-t_sh * 0.72 + right_sh * (sgn * 0.69)).normalized()
            fin.rotation_mode = "QUATERNION"
            fin.rotation_quaternion = Y_AXIS.rotation_difference(dir_v)

        # Position flowing forked ribbon tail at seg 13
        p_tl = Vector(spine_pos[f, ki, N_SEG - 1])
        t_tl = Vector(spine_tan[f, ki, N_SEG - 1]).normalized()
        right_tl = t_tl.cross(Vector((0.0, 0.0, 1.0))).normalized()
        for t_idx, sgn in [(2, -1.0), (3, 1.0)]:
            tl = koi_fins[ki][t_idx]
            dir_v = (-t_tl * 0.88 + right_tl * (sgn * 0.46)).normalized()
            tl.location = p_tl + dir_v * 0.34
            tl.rotation_mode = "QUATERNION"
            tl.rotation_quaternion = Y_AXIS.rotation_difference(dir_v)

        # Update glowing Yin-Yang balance orb & koi light
        op = orb_pos[f, ki]
        balance_orbs[ki].location = (float(op[0]), float(op[1]), float(op[2]))
        point_lights[ki].location = (float(spine_pos[f, ki, 2, 0]), float(spine_pos[f, ki, 2, 1]), 0.35)

    # Update 10 expanding crystal ripples
    for rk in range(N_RIP):
        st = float(rip_str[f, rk])
        ro, rbs = rip_objs[rk]
        if st < 0.04:
            ro.hide_render = True
        else:
            ro.hide_render = False
            rr = float(rip_rad[f, rk])
            ro.location = (float(rip_pos[f, rk, 0]), float(rip_pos[f, rk, 1]), -0.43)
            ro.scale = (rr, rr, max(0.35, st))
            rbs.inputs["Emission Strength"].default_value = 2.4 * st

    # Gentle seamless Zen breathing camera sway
    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.18 * math.sin(ph), -3.55 - 0.16 * b, 7.65 + 0.14 * b)

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
