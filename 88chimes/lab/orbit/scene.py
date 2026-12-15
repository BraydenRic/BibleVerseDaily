"""Blender 4.5 Cycles OptiX scene for orbit/ ("8 planets · wait for grand alignment").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Luxury golden Solar System Orrery: blazing brushed-gold Sun, 8 hairline gold orbital rings,
vertical golden meridian alignment bar, 8 glossy jewel planets with Saturn's tilted ring &
silky glowing orbital tails, culminating in a blazing vertical Grand Alignment laser beam!
"""
import math
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
DUR = float(d["dur"])
SYNC_T = float(d["sync_t"])
N_PLANETS = int(d["n_planets"])
R_ORBITS = d["r_orbits"]
P_RADS = d["p_rads"]
P_RGB = d["p_rgb"]
POS = d["pos"]           # (F, 8, 2)
CROSS = d["crossings"]   # (M, 2)
TOTAL = len(POS)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = SPP
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.025
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 4
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type != "CPU"

sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = SCALE
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.render.fps = FPS
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.14

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.34
hdri_path = r"C:\Users\brays\AppData\Local\Temp\orbit\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.015, 0.018, 0.04, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep cosmic-obsidian backdrop
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.65, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.90
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.42, 0.42, 0.42)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.002, 0.003, 0.012, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.016, 0.018, 0.048, 1.0)
bl.new(tc.outputs["Object"], mp.inputs["Vector"])
bl.new(mp.outputs["Vector"], gm.inputs["Vector"])
bl.new(gm.outputs["Fac"], ramp.inputs["Fac"])
bl.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bg_obj.data.materials.append(bg_mat)


def add_area(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 420, 2.6, (1.0, 0.95, 0.88))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 260, 2.2, (0.76, 0.88, 1.0))

# Hairline brushed-gold orbital tracks
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.22

for r in R_ORBITS:
    bpy.ops.mesh.primitive_torus_add(major_radius=float(r), minor_radius=0.0055,
                                     major_segments=128, minor_segments=12,
                                     location=(0.0, 0.04, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.materials.append(gold_mat)

# Vertical 12-o'clock golden chime meridian bar (lights up into a blazing beam at Grand Alignment!)
mer_mat = bpy.data.materials.new("Meridian")
mer_mat.use_nodes = True
mbs = mer_mat.node_tree.nodes["Principled BSDF"]
mbs.inputs["Base Color"].default_value = (1.0, 0.84, 0.42, 1.0)
mbs.inputs["Metallic"].default_value = 0.85
mbs.inputs["Roughness"].default_value = 0.14
mbs.inputs["Emission Color"].default_value = (1.0, 0.86, 0.46, 1.0)
mbs.inputs["Emission Strength"].default_value = 0.45

bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.0075, depth=1.02, location=(0.0, 0.025, 0.51))
mer_ob = bpy.context.active_object
mer_ob.data.polygons.foreach_set("use_smooth", [True] * len(mer_ob.data.polygons))
mer_ob.data.materials.append(mer_mat)

# Radiant Golden Sun at center (0, 0, 0)
sun_mat = bpy.data.materials.new("GoldSun")
sun_mat.use_nodes = True
sbs = sun_mat.node_tree.nodes["Principled BSDF"]
sbs.inputs["Base Color"].default_value = (1.0, 0.84, 0.36, 1.0)
sbs.inputs["Metallic"].default_value = 0.70
sbs.inputs["Roughness"].default_value = 0.12
sbs.inputs["Coat Weight"].default_value = 1.0
sbs.inputs["Emission Color"].default_value = (1.0, 0.78, 0.30, 1.0)
sbs.inputs["Emission Strength"].default_value = 1.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, radius=0.115)
sun_ob = bpy.context.active_object
sun_ob.data.polygons.foreach_set("use_smooth", [True] * len(sun_ob.data.polygons))
sun_ob.data.materials.append(sun_mat)

# 8 Jewel Planets (with Saturn ring on planet index 5!)
planets, p_mats = [], []
for k in range(N_PLANETS):
    m = bpy.data.materials.new(f"PlanMat_{k}")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*P_RGB[k], 1.0)
    bs.inputs["Metallic"].default_value = 0.14
    bs.inputs["Roughness"].default_value = 0.08
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Coat Roughness"].default_value = 0.03
    bs.inputs["Emission Color"].default_value = (*P_RGB[k], 1.0)
    bs.inputs["Emission Strength"].default_value = 0.85
    p_mats.append(bs)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=float(P_RADS[k]))
    ob = bpy.context.active_object
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.materials.append(m)
    if k == 5:
        bpy.ops.mesh.primitive_torus_add(major_radius=float(P_RADS[k]) * 1.65, minor_radius=0.0055,
                                         major_segments=48, minor_segments=10,
                                         rotation=(math.radians(65), math.radians(22), 0.0))
        sr = bpy.context.active_object
        sr.data.polygons.foreach_set("use_smooth", [True] * len(sr.data.polygons))
        sr.data.materials.append(gold_mat)
        sr.parent = ob
    planets.append(ob)

# Point cloud for silky glowing orbital ribbon trails!
t_mesh = bpy.data.meshes.new("Trails_M")
t_ob = bpy.data.objects.new("Trails", t_mesh)
sc.collection.objects.link(t_ob)
t_mat = bpy.data.materials.new("Trails_Mat")
t_mat.use_nodes = True
tn, tl = t_mat.node_tree.nodes, t_mat.node_tree.links
tbs = tn["Principled BSDF"]
tbs.inputs["Roughness"].default_value = 0.10
tbs.inputs["Emission Strength"].default_value = 2.2
ta = tn.new("ShaderNodeAttribute"); ta.attribute_name = "pcol"
tl.new(ta.outputs["Color"], tbs.inputs["Base Color"])
tl.new(ta.outputs["Color"], tbs.inputs["Emission Color"])

t_mod = t_ob.modifiers.new("Pts", "NODES")
t_ng = bpy.data.node_groups.new("Trails_GN", "GeometryNodeTree")
t_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
t_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = t_ng.nodes, t_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2p = gn.new("GeometryNodeMeshToPoints")
pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = t_mat
gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
t_mod.node_group = t_ng


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


# Pre-index crossing times per planet
cross_by_p = [CROSS[CROSS[:, 1] == k, 0] for k in range(N_PLANETS)]

for fr in parse_frames(FRAMES):
    t = fr / FPS
    # Grand Alignment pulse at SYNC_T (wrap-aware!)
    dt_sync = (t - SYNC_T) % DUR
    sync_fl = math.exp(-dt_sync / 0.45) if dt_sync < 1.5 else 0.0
    mbs.inputs["Emission Strength"].default_value = 0.45 + 6.5 * sync_fl
    mer_ob.scale = (1.0 + 1.8 * sync_fl, 1.0 + 1.8 * sync_fl, 1.0)
    sbs.inputs["Emission Strength"].default_value = 1.8 + 4.5 * sync_fl
    sc_s = 1.0 + 0.18 * sync_fl
    sun_ob.scale = (sc_s, sc_s, sc_s)

    # Update 8 planets + flare on 12-o'clock meridian crossing!
    for k in range(N_PLANETS):
        planets[k].location = (float(POS[fr, k, 0]), 0.0, float(POS[fr, k, 1]))
        ages = (t - cross_by_p[k]) % DUR
        min_age = float(ages.min()) if len(ages) else 9.0
        fl = math.exp(-min_age / 0.25)
        p_mats[k].inputs["Emission Strength"].default_value = 0.75 + 2.8 * fl + 1.8 * sync_fl
        ps = 1.0 + 0.24 * fl
        planets[k].scale = (ps, ps, ps)

    # 4x silky curved orbital tails behind all 8 planets (wrap-aware!)
    pts, rads, cols = [], [], []
    TLEN = 18
    SUB_S = 3
    for k in range(N_PLANETS):
        for back in range(TLEN):
            f_hi = (fr - back) % TOTAL
            f_lo = (fr - back - 1) % TOTAL
            q1, q0 = POS[f_hi, k], POS[f_lo, k]
            for s in range(SUB_S):
                frac = s / SUB_S
                age = (back + frac) / TLEN
                px = q1[0] * (1 - frac) + q0[0] * frac
                pz = q1[1] * (1 - frac) + q0[1] * frac
                pts.append((float(px), 0.015 + 0.01 * age, float(pz)))
                rads.append(float(P_RADS[k]) * 0.56 * ((1.0 - age) ** 1.45))
                cols.append(P_RGB[k] * (1.0 - 0.60 * age))

    t_mesh.clear_geometry()
    t_mesh.from_pydata(pts, [], [])
    t_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", np.array(rads, np.float32))
    rgba = np.ones((len(cols), 4), np.float32); rgba[:, :3] = np.array(cols, np.float32)
    t_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    t_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
