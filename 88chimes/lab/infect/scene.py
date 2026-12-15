"""Blender 4.5 Cycles OptiX scene for infect/ ("every touch turns it to gold").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

200 spheres rendered via Geometry Nodes Mesh to Points inside a gleaming brushed-gold ring:
glossy jet-obsidian dark spheres turning instantly into incandescent brushed liquid-gold
upon every touch, with flash-halo bloom and sparkling gold dust!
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
R_RING = float(d["r_ring"])
BALL_R = float(d["ball_r"])
T_FULL = float(d["t_full"])
RET_START = int(d["ret_start"])
T_GOLD = d["t_gold"]     # (200,)
POS = d["pos"]           # (F, 200, 2)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"]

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
sc.view_settings.exposure = 0.12

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.48
hdri_path = r"C:\Users\brays\AppData\Local\Temp\infect\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.04, 0.04, 0.06, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep charcoal-velvet luxury backdrop
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.65, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.88
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.42, 0.42, 0.42)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.005, 0.006, 0.011, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.025, 0.028, 0.045, 1.0)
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


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 480, 2.8, (1.0, 0.96, 0.90))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 320, 2.4, (0.76, 0.86, 1.0))
add_area("Top", (0.0, -2.5, 3.8), (math.radians(32), 0, 0), 260, 2.2, (1.0, 0.98, 0.94))

# Gleaming brushed-gold ring enclosing the 200 spheres
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.18
gbs.inputs["Coat Weight"].default_value = 0.30
bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.015, minor_radius=0.022,
                                 major_segments=128, minor_segments=20,
                                 rotation=(math.pi / 2, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.data.polygons.foreach_set("use_smooth", [True] * len(ring_ob.data.polygons))
ring_ob.data.materials.append(gold_mat)

# Point cloud for the 200 spheres + golden conversion sparks with per-point Color, Metallic, and Glow!
cloud_mesh = bpy.data.meshes.new("Balls_M")
cloud_ob = bpy.data.objects.new("Balls", cloud_mesh)
sc.collection.objects.link(cloud_ob)

b_mat = bpy.data.materials.new("Balls_Mat")
b_mat.use_nodes = True
mn, ml = b_mat.node_tree.nodes, b_mat.node_tree.links
bs = mn["Principled BSDF"]
bs.inputs["Roughness"].default_value = 0.13
bs.inputs["Coat Weight"].default_value = 1.0
bs.inputs["Coat Roughness"].default_value = 0.04
a_col = mn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_met = mn.new("ShaderNodeAttribute"); a_met.attribute_name = "pmet"
a_glo = mn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
ml.new(a_col.outputs["Color"], bs.inputs["Base Color"])
ml.new(a_col.outputs["Color"], bs.inputs["Emission Color"])
ml.new(a_met.outputs["Fac"], bs.inputs["Metallic"])
ml.new(a_glo.outputs["Fac"], bs.inputs["Emission Strength"])

mod = cloud_ob.modifiers.new("Pts", "NODES")
ng = bpy.data.node_groups.new("Balls_GN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = ng.nodes, ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2p = gn.new("GeometryNodeMeshToPoints")
pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = b_mat
gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
mod.node_group = ng

DARK_COL = np.array([0.07, 0.09, 0.15], np.float32)
GOLD_COL = np.array([1.00, 0.78, 0.24], np.float32)
FLASH_COL = np.array([1.00, 0.94, 0.65], np.float32)


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


for fr in parse_frames(FRAMES):
    t = fr / FPS
    pts = np.stack([POS[fr, :, 0], np.zeros(len(POS[fr])), POS[fr, :, 1]], 1).astype(np.float32)
    rads = np.full(len(pts), BALL_R, np.float32)

    # Smooth conversion state per ball (plus sweeping reset wave during loop return!)
    if fr < RET_START + 20:
        dt_g = t - T_GOLD
        gold_u = np.where((T_GOLD >= 0) & (dt_g >= 0), np.clip(dt_g / 0.12, 0.0, 1.0), 0.0).astype(np.float32)
        gold_u[0] = 1.0
        flash = np.where((T_GOLD > 0.001) & (dt_g >= 0), np.exp(-dt_g / 0.14), 0.0).astype(np.float32)
        if t >= T_FULL:
            flash = np.maximum(flash, float(math.exp(-(t - T_FULL) / 0.28)) * 0.9)
    else:
        u_ret = (fr - (RET_START + 20)) / max(1, (TOTAL - 1 - (RET_START + 20)))
        # Sweeping horizontal wave washes balls 1..199 smoothly back to glossy obsidian while ball 0 stays gold!
        wave = np.clip((u_ret * 1.4 - (POS[fr, :, 1] + 1.0) * 0.25) * 3.0, 0.0, 1.0)
        gold_u = (1.0 - wave).astype(np.float32)
        gold_u[0] = 1.0
        flash = np.zeros(len(pts), np.float32)

    cols = DARK_COL[None, :] * (1.0 - gold_u[:, None]) + GOLD_COL[None, :] * gold_u[:, None]
    cols = cols * (1.0 - 0.5 * flash[:, None]) + FLASH_COL[None, :] * (0.5 * flash[:, None])
    mets = (0.35 + 0.60 * gold_u).astype(np.float32)
    glos = (0.0 + 0.42 * gold_u + 2.4 * flash).astype(np.float32)
    # Give Ball 0 extra radiant golden aura at start so viewers spot it in 0.1s!
    glos[0] = max(float(glos[0]), 1.35)
    rads = rads * (1.0 + 0.14 * flash)

    # Append active golden sparks
    dt_s = t - SP_T
    m = (dt_s >= 0.0) & (dt_s < SP_LIFE)
    if np.any(m):
        dm = dt_s[m]
        u = dm / SP_LIFE[m]
        drag = (1.0 - np.exp(-2.4 * dm)) / 2.4
        sx = SP_X[m] + SP_VX[m] * drag
        sz = SP_Z[m] + SP_VZ[m] * drag
        sy = np.full(len(sx), -0.04, np.float32)
        s_pts = np.stack([sx, sy, sz], 1).astype(np.float32)
        s_rads = (SP_R[m] * (1.0 - u * u)).astype(np.float32)
        s_cols = np.tile(FLASH_COL, (len(sx), 1))
        s_mets = np.full(len(sx), 0.2, np.float32)
        s_glos = (3.6 * (1.0 - u)).astype(np.float32)
        pts = np.vstack([pts, s_pts])
        rads = np.concatenate([rads, s_rads])
        cols = np.vstack([cols, s_cols])
        mets = np.concatenate([mets, s_mets])
        glos = np.concatenate([glos, s_glos])

    cloud_mesh.clear_geometry()
    cloud_mesh.from_pydata(pts.tolist(), [], [])
    cloud_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", rads)
    cloud_mesh.attributes.new("pmet", "FLOAT", "POINT").data.foreach_set("value", mets)
    cloud_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", glos)
    rgba = np.ones((len(cols), 4), np.float32); rgba[:, :3] = cols
    cloud_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    cloud_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
