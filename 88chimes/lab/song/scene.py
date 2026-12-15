"""Blender 4.5 Cycles OptiX scene for song/ ("can you guess the song?" — Beethoven Fur Elise).

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Infinite vertical 3D crystal piano-key staircase with gleaming beveled jewel bars, a luminous
pearl-gold marble following exact parabolic gravity trajectories, 6x sub-frame liquid-light
ribbon, piano-hammer depression & flash on exact note onset, and seamless periodic camera wrap!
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
PERIOD_Z = float(d["period_z"])
BALL_R = float(d["ball_r"])
N_NOTES = int(d["n_notes"])
HIT_T = d["hit_t"]       # (N,)
KEY_X = d["key_x"]       # (N,)
KEY_Z = d["key_z"]       # (N,)
KEY_RGB = d["key_rgb"]   # (N, 3)
POS = d["pos"]           # (F, 2)
CAM_Z = d["cam_z"]       # (F,)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_RGB = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_rgb"]

# Build 3 periodic copies of keys (-1, 0, +1 cycles) so camera scrolling wraps 100% seamlessly!
ALL_KX, ALL_KZ, ALL_KT, ALL_RGB = [], [], [], []
for cyc in (-1, 0, 1):
    ALL_KX.append(KEY_X)
    ALL_KZ.append(KEY_Z - cyc * PERIOD_Z)
    ALL_KT.append(HIT_T + cyc * DUR)
    ALL_RGB.append(KEY_RGB)
ALL_KX = np.concatenate(ALL_KX)
ALL_KZ = np.concatenate(ALL_KZ)
ALL_KT = np.concatenate(ALL_KT)
ALL_RGB = np.vstack(ALL_RGB)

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
w_bg.inputs["Strength"].default_value = 0.40
hdri_path = r"C:\Users\brays\AppData\Local\Temp\song\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.025, 0.02, 0.055, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Camera (tracks smoothly downward along cam_z; slight 3D tilt shows beveled top faces of crystal bars!)
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 54.0
cam_d.shift_y = 0.05
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.rotation_euler = (math.radians(82), 0.0, 0.0)
sc.camera = cam

# Velvety midnight-violet concert hall backdrop (tracks cam_z so lighting stays completely invariant!)
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 1.85, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.88
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.36, 0.36, 0.36)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.005, 0.004, 0.015, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.032, 0.020, 0.068, 1.0)
bl.new(tc.outputs["Object"], mp.inputs["Vector"])
bl.new(mp.outputs["Vector"], gm.inputs["Vector"])
bl.new(gm.outputs["Fac"], ramp.inputs["Fac"])
bl.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bg_obj.data.materials.append(bg_mat)

# Lights parented to a rig that moves seamlessly with cam_z!
rig = bpy.data.objects.new("LightRig", None)
sc.collection.objects.link(rig)
bg_obj.parent = rig


def add_area(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    ob.parent = rig


add_area("Key", (-2.4, -3.2, 2.2), (math.radians(52), 0, math.radians(-35)), 450, 2.6, (1.0, 0.94, 0.86))
add_area("Rim", (2.6, -2.0, -1.6), (math.radians(118), 0, math.radians(40)), 290, 2.2, (0.72, 0.84, 1.0))
add_area("Top", (0.0, -2.2, 3.2), (math.radians(32), 0, 0), 220, 2.0, (1.0, 0.97, 0.92))

# Sleek beveled crystal piano bar prototype (unlinked -> instanced via Geometry Nodes!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
proto = bpy.context.active_object
proto.name = "KeyProto"
proto.scale = (0.28, 0.14, 0.044)
bpy.ops.object.transform_apply(scale=True)
bev = proto.modifiers.new("Bevel", "BEVEL")
bev.width = 0.009
bev.segments = 3
bpy.ops.object.modifier_apply(modifier="Bevel")
proto.data.polygons.foreach_set("use_smooth", [True] * len(proto.data.polygons))
sc.collection.objects.unlink(proto)

key_mat = bpy.data.materials.new("CrystalKey")
key_mat.use_nodes = True
kn, kl = key_mat.node_tree.nodes, key_mat.node_tree.links
kbs = kn["Principled BSDF"]
kbs.inputs["Metallic"].default_value = 0.25
kbs.inputs["Roughness"].default_value = 0.09
kbs.inputs["Coat Weight"].default_value = 1.0
kbs.inputs["Coat Roughness"].default_value = 0.03
k_col = kn.new("ShaderNodeAttribute"); k_col.attribute_type = "INSTANCER"; k_col.attribute_name = "pcol"
k_glo = kn.new("ShaderNodeAttribute"); k_glo.attribute_type = "INSTANCER"; k_glo.attribute_name = "pglo"
kl.new(k_col.outputs["Color"], kbs.inputs["Base Color"])
kl.new(k_col.outputs["Color"], kbs.inputs["Emission Color"])
kl.new(k_glo.outputs["Fac"], kbs.inputs["Emission Strength"])
proto.data.materials.append(key_mat)

# Geometry Nodes instancer for all visible crystal piano bars
keys_mesh = bpy.data.meshes.new("KeysCloud_M")
keys_ob = bpy.data.objects.new("KeysCloud", keys_mesh)
sc.collection.objects.link(keys_ob)
k_mod = keys_ob.modifiers.new("InstKeys", "NODES")
k_ng = bpy.data.node_groups.new("Keys_GN", "GeometryNodeTree")
k_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
k_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = k_ng.nodes, k_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
oi = gn.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = proto
iop = gn.new("GeometryNodeInstanceOnPoints")
gl.new(gi.outputs["Geometry"], iop.inputs["Points"])
gl.new(oi.outputs["Geometry"], iop.inputs["Instance"])
gl.new(iop.outputs["Instances"], go.inputs["Geometry"])
k_mod.node_group = k_ng

# Glowing pearl-gold hero marble
orb_mat = bpy.data.materials.new("HeroOrb")
orb_mat.use_nodes = True
obs = orb_mat.node_tree.nodes["Principled BSDF"]
obs.inputs["Base Color"].default_value = (1.0, 0.90, 0.62, 1.0)
obs.inputs["Metallic"].default_value = 0.30
obs.inputs["Roughness"].default_value = 0.06
obs.inputs["Coat Weight"].default_value = 1.0
obs.inputs["Emission Color"].default_value = (1.0, 0.82, 0.40, 1.0)
obs.inputs["Emission Strength"].default_value = 2.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=BALL_R)
orb = bpy.context.active_object
orb.data.polygons.foreach_set("use_smooth", [True] * len(orb.data.polygons))
orb.data.materials.append(orb_mat)


def make_point_cloud(name, emit_strength=3.2):
    mesh = bpy.data.meshes.new(name + "_M")
    ob = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bs = mn["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.12
    bs.inputs["Emission Strength"].default_value = emit_strength
    attr = mn.new("ShaderNodeAttribute"); attr.attribute_name = "pcol"
    ml.new(attr.outputs["Color"], bs.inputs["Base Color"])
    ml.new(attr.outputs["Color"], bs.inputs["Emission Color"])

    mod = ob.modifiers.new("Pts", "NODES")
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gn, gl = ng.nodes, ng.links
    gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
    m2p = gn.new("GeometryNodeMeshToPoints")
    pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
    sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
    gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
    gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
    gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
    mod.node_group = ng
    return ob


def update_cloud(ob, pts, rads, cols):
    mesh = ob.data
    mesh.clear_geometry()
    if len(pts) == 0:
        return
    mesh.from_pydata(pts.tolist(), [], [])
    mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", rads.astype(np.float32))
    rgba = np.ones((len(cols), 4), np.float32); rgba[:, :3] = cols
    mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    mesh.update()


trail_ob = make_point_cloud("Trails", emit_strength=2.4)
spark_ob = make_point_cloud("Sparks", emit_strength=3.8)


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
    cz = float(CAM_Z[fr])
    cam.location = (0.0, -5.15, cz + 0.65)
    rig.location = (0.0, 0.0, cz)

    mx, mz = float(POS[fr, 0]), float(POS[fr, 1])
    orb.location = (mx, 0.0, mz + BALL_R + 0.022)

    # Update all crystal piano bars near camera view (within +/- 3.2m of cz)
    vis = np.abs(ALL_KZ - cz) < 3.4
    kx_v, kz_v, kt_v, rgb_v = ALL_KX[vis], ALL_KZ[vis], ALL_KT[vis], ALL_RGB[vis]
    dt_k = t - kt_v
    hit_m = dt_k >= 0.0
    # Piano hammer depression & rebound on impact!
    dip = np.where(hit_m, -0.055 * np.exp(-dt_k / 0.14) * np.sin(np.minimum(dt_k / 0.05, 1.0) * math.pi * 0.5), 0.0)
    # Unhit keys: sleek dark jewel crystal (0.28); hit keys: bright blazing jewel flash decaying gently to 0.72!
    flash = np.where(hit_m, np.exp(-dt_k / 0.35), 0.0)
    glow = np.where(hit_m, 0.65 + 2.8 * flash, 0.24).astype(np.float32)
    cols_k = np.where(hit_m[:, None],
                      rgb_v * (1.0 - 0.35 * flash[:, None]) + np.array([1.0, 0.94, 0.72], np.float32) * (0.35 * flash[:, None]),
                      rgb_v * 0.42 + np.array([0.10, 0.12, 0.22], np.float32))
    pts_k = np.stack([kx_v, np.zeros(len(kx_v)), kz_v + dip], 1).astype(np.float32)

    keys_mesh.clear_geometry()
    keys_mesh.from_pydata(pts_k.tolist(), [], [])
    keys_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", glow)
    rgba_k = np.ones((len(cols_k), 4), np.float32); rgba_k[:, :3] = cols_k
    keys_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_k.ravel())
    keys_mesh.update()

    # 6x sub-frame liquid-light ribbon behind hero marble (wrap-aware!)
    t_pts, t_rads, t_cols = [], [], []
    TLEN = 18
    SUB_S = 6
    tcol0 = np.array([1.0, 0.84, 0.44], np.float32)
    tcol1 = np.array([1.0, 0.38, 0.68], np.float32)
    for back in range(TLEN):
        f_hi = fr - back
        f_lo = f_hi - 1
        # Wrap periodically into [-1, 0] cycle Z space!
        cyc_hi = f_hi // TOTAL
        cyc_lo = f_lo // TOTAL
        p1 = POS[f_hi % TOTAL].copy(); p1[1] -= cyc_hi * PERIOD_Z
        p0 = POS[f_lo % TOTAL].copy(); p0[1] -= cyc_lo * PERIOD_Z
        for s in range(SUB_S):
            frac = s / SUB_S
            age = (back + frac) / TLEN
            px = p1[0] * (1 - frac) + p0[0] * frac
            pz = p1[1] * (1 - frac) + p0[1] * frac + BALL_R + 0.022
            t_pts.append((px, 0.015 + 0.015 * age, pz))
            t_rads.append(BALL_R * 0.68 * ((1.0 - age) ** 1.35))
            c = tcol0 * (1.0 - age) + tcol1 * age
            t_cols.append(c * (1.0 - 0.50 * age))
    update_cloud(trail_ob, np.array(t_pts, np.float32), np.array(t_rads, np.float32), np.array(t_cols, np.float32))

    # Periodic impact sparks from current and previous cycle!
    sp_pts_l, sp_r_l, sp_c_l = [], [], []
    for cyc in (-1, 0):
        dt_s = t - (SP_T + cyc * DUR)
        m = (dt_s >= 0.0) & (dt_s < SP_LIFE)
        if np.any(m):
            dm = dt_s[m]
            u = dm / SP_LIFE[m]
            drag = (1.0 - np.exp(-2.4 * dm)) / 2.4
            sx = SP_X[m] + SP_VX[m] * drag
            sz = (SP_Z[m] - cyc * PERIOD_Z) + SP_VZ[m] * drag - 0.5 * 2.2 * dm * dm
            sy = -0.04 * (1.0 - u)
            sp_pts_l.append(np.stack([sx, sy, sz], 1).astype(np.float32))
            sp_r_l.append((SP_R[m] * (1.0 - u * u)).astype(np.float32))
            sp_c_l.append(SP_RGB[m] * (1.0 - 0.35 * u)[:, None])
    if sp_pts_l:
        update_cloud(spark_ob, np.vstack(sp_pts_l), np.concatenate(sp_r_l), np.vstack(sp_c_l))
    else:
        update_cloud(spark_ob, np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.float32))

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
