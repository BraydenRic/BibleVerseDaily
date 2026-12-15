"""Blender 4.5 Cycles OptiX scene for duel/ ("every rally gets faster · Gold vs Cyan").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Two gleaming curved neon paddles (Gold on left, Cyan on right) orbiting inside a brushed-gold
ring, rallying a blazing plasma pearl with 8x sub-frame liquid-light trails into blistering
speed until Gold shatters Cyan's paddle into 360 crystal sparks!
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
R_PAD = float(d["r_pad"])
PAD_HALF = float(d["pad_half"])
BALL_R = float(d["ball_r"])
T_WIN = float(d["t_win"])
RET_START = int(d["ret_start"])
POS = d["pos"]
A_GOLD = d["a_gold"]
A_CYAN = d["a_cyan"]
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_C = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_c"]

PAL = np.array([
    [1.00, 0.80, 0.28],  # 0 GOLD
    [0.18, 0.90, 1.00],  # 1 CYAN
], np.float32)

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
w_bg.inputs["Strength"].default_value = 0.36
hdri_path = r"C:\Users\brays\AppData\Local\Temp\duel\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.02, 0.02, 0.04, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep obsidian arena backdrop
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
ramp.color_ramp.elements[0].color = (0.004, 0.004, 0.012, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.022, 0.020, 0.044, 1.0)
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

# Outer brushed-gold arena ring + subtle center court dashed gold divider!
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.20

bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.022, minor_radius=0.015,
                                 major_segments=128, minor_segments=18,
                                 rotation=(math.pi / 2, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.data.polygons.foreach_set("use_smooth", [True] * len(ring_ob.data.polygons))
ring_ob.data.materials.append(gold_mat)


def make_paddle(name, rgb, r, half_a, tube_r=0.028):
    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0)
    bs.inputs["Metallic"].default_value = 0.25
    bs.inputs["Roughness"].default_value = 0.08
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bs.inputs["Emission Strength"].default_value = 1.8

    segs_a, segs_t = 28, 18
    angs = np.linspace(-half_a, half_a, segs_a + 1)
    thetas = np.linspace(0, 2 * math.pi, segs_t, endpoint=False)
    verts, faces = [], []
    for a in angs:
        ca, sa = math.cos(a), math.sin(a)
        for th in thetas:
            rr = r + tube_r * math.cos(th)
            verts.append((rr * ca, tube_r * math.sin(th), rr * sa))
    for i in range(segs_a):
        r0, r1 = i * segs_t, (i + 1) * segs_t
        for j in range(segs_t):
            jn = (j + 1) % segs_t
            faces.append((r0 + j, r0 + jn, r1 + jn, r1 + j))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for ca_a in (-half_a, half_a):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=tube_r * 1.05,
                                             location=(r * math.cos(ca_a), 0.0, r * math.sin(ca_a)))
        cap = bpy.context.active_object
        cap.data.materials.append(mat)
        cap.parent = ob
    return ob


pad_gold = make_paddle("PadGold", PAL[0], R_PAD, PAD_HALF)
pad_cyan = make_paddle("PadCyan", PAL[1], R_PAD, PAD_HALF)

# Blazing pearl-white plasma orb
orb_mat = bpy.data.materials.new("PlasmaOrb")
orb_mat.use_nodes = True
obs = orb_mat.node_tree.nodes["Principled BSDF"]
obs.inputs["Base Color"].default_value = (1.0, 0.96, 0.88, 1.0)
obs.inputs["Roughness"].default_value = 0.06
obs.inputs["Coat Weight"].default_value = 1.0
obs.inputs["Emission Color"].default_value = (1.0, 0.92, 0.72, 1.0)
obs.inputs["Emission Strength"].default_value = 2.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=BALL_R)
orb = bpy.context.active_object
orb.data.polygons.foreach_set("use_smooth", [True] * len(orb.data.polygons))
orb.data.materials.append(orb_mat)

# Point cloud for silky 8x neon trails & sparks
pt_mesh = bpy.data.meshes.new("Pts_M")
pt_ob = bpy.data.objects.new("Pts", pt_mesh)
sc.collection.objects.link(pt_ob)
pt_mat = bpy.data.materials.new("Pts_Mat")
pt_mat.use_nodes = True
pn, pl = pt_mat.node_tree.nodes, pt_mat.node_tree.links
pbs = pn["Principled BSDF"]
pbs.inputs["Roughness"].default_value = 0.10
a_col = pn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = pn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
pl.new(a_col.outputs["Color"], pbs.inputs["Base Color"])
pl.new(a_col.outputs["Color"], pbs.inputs["Emission Color"])
pl.new(a_glo.outputs["Fac"], pbs.inputs["Emission Strength"])
pt_mod = pt_ob.modifiers.new("PtsGN", "NODES")
pt_ng = bpy.data.node_groups.new("Pts_GN", "GeometryNodeTree")
pt_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
pt_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = pt_ng.nodes, pt_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2p = gn.new("GeometryNodeMeshToPoints")
pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = pt_mat
gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
pt_mod.node_group = pt_ng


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
    pad_gold.rotation_euler = (0.0, -float(A_GOLD[fr]), 0.0)
    pad_cyan.rotation_euler = (0.0, -float(A_CYAN[fr]), 0.0)

    # Shatter Cyan paddle cleanly on match-point hit, re-forge during return!
    if t >= T_WIN and fr < RET_START + 25:
        cs = max(0.0, 1.0 - (t - T_WIN) / 0.14)
        pad_cyan.hide_render = cs < 0.02
        pad_cyan.scale = (cs, cs, cs)
    elif fr >= RET_START + 25:
        u_in = min(1.0, (fr - (RET_START + 25)) / max(1, (TOTAL - 1 - (RET_START + 25))))
        cs = 1.0 - (1.0 - u_in) ** 3
        pad_cyan.hide_render = cs < 0.02
        pad_cyan.scale = (cs, cs, cs)
    else:
        pad_cyan.hide_render = False
        pad_cyan.scale = (1.0, 1.0, 1.0)

    orb.location = (float(POS[fr, 0]), 0.0, float(POS[fr, 1]))

    # 8x sub-frame liquid-light trail colored by current direction (Gold shooting right vs Cyan shooting left!)
    pts, rads, cols, glos = [], [], [], []
    TLEN = 12
    SUB_S = 8
    for back in range(TLEN):
        f_hi = fr - back
        f_lo = f_hi - 1
        if f_lo < 0:
            continue
        p1, p0 = POS[f_hi], POS[f_lo]
        tcol = PAL[0] if (p1[0] - p0[0]) >= 0 else PAL[1]
        for s in range(SUB_S):
            frac = s / SUB_S
            age = (back + frac) / TLEN
            px = p1[0] * (1 - frac) + p0[0] * frac
            pz = p1[1] * (1 - frac) + p0[1] * frac
            pts.append((float(px), 0.015 + 0.012 * age, float(pz)))
            rads.append(BALL_R * 0.72 * ((1.0 - age) ** 1.35))
            cols.append(tcol * (1.0 - 0.50 * age))
            glos.append(2.8 * (1.0 - age))

    # Active impact & shatter sparks
    dt_s = t - SP_T
    m = (dt_s >= 0.0) & (dt_s < SP_LIFE)
    if np.any(m):
        dm = dt_s[m]
        u = dm / SP_LIFE[m]
        drag = (1.0 - np.exp(-2.2 * dm)) / 2.2
        sx = SP_X[m] + SP_VX[m] * drag
        sz = SP_Z[m] + SP_VZ[m] * drag
        for k in range(len(sx)):
            pts.append((float(sx[k]), -0.03, float(sz[k])))
            rads.append(float(SP_R[m][k] * (1.0 - u[k] * u[k])))
            cols.append(PAL[int(SP_C[m][k])] * (1.0 - 0.3 * u[k]))
            glos.append(float(4.0 * (1.0 - u[k])))

    pt_mesh.clear_geometry()
    if pts:
        pt_mesh.from_pydata(pts, [], [])
        pt_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", np.array(rads, np.float32))
        pt_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(glos, np.float32))
        rgba = np.ones((len(cols), 4), np.float32); rgba[:, :3] = np.array(cols, np.float32)
        pt_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    pt_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
