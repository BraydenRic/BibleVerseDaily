"""Blender 4.5 Cycles OptiX scene for moonlight/ (3D vibrating crystal harp playing Moonlight Sonata).

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

13 vertical shimmering harp strings stretched between curved brushed-gold top & bottom bridges
over a deep moonlit-indigo studio. Each plucked string physically vibrates in a real standing
sinusoidal wave and flares luminous sapphire-silver light as the moonlight pearl glides across!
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
N_STR = int(d["n_str"])
STR_X = d["str_x"]
STR_RGB = d["str_rgb"]
HIT_T = d["hit_t"]
NOTE_STR = d["note_str"]
POS = d["pos"]           # (F, 2)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_RGB = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_rgb"]

# Pre-index hit times per string
hits_by_s = [HIT_T[NOTE_STR == k] for k in range(N_STR)]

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
hdri_path = r"C:\Users\brays\AppData\Local\Temp\moonlight\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.015, 0.022, 0.055, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep moonlit-indigo velvet backdrop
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
ramp.color_ramp.elements[0].color = (0.002, 0.004, 0.016, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.016, 0.028, 0.075, 1.0)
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


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 430, 2.6, (0.92, 0.96, 1.0))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 280, 2.2, (0.68, 0.84, 1.0))

# Curved luxury brushed-gold top & bottom harp bridges (classical graceful S-arch!)
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.82, 0.40, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.16
gbs.inputs["Coat Weight"].default_value = 0.30


def bridge_z(x, top=True):
    # Graceful arched harp neck on top (taller on left bass, curving down gracefully to treble!)
    if top:
        return 0.96 - 0.18 * (x / 0.95) + 0.10 * math.cos(x * 2.1)
    return -0.96 + 0.08 * math.cos(x * 2.1)


def make_bridge(name, top=True):
    xs = np.linspace(-0.98, 0.98, 48)
    zs = [bridge_z(float(x), top) for x in xs]
    segs_t = 16
    thetas = np.linspace(0, 2 * math.pi, segs_t, endpoint=False)
    r_b = 0.026
    verts, faces = [], []
    for i in range(len(xs)):
        for th in thetas:
            verts.append((float(xs[i]), r_b * math.sin(th), zs[i] + r_b * math.cos(th)))
    for i in range(len(xs) - 1):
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
    ob.data.materials.append(gold_mat)
    # Brushed-gold end finials
    for ex, ez in ((xs[0], zs[0]), (xs[-1], zs[-1])):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.036, location=(float(ex), 0.0, ez))
        cap = bpy.context.active_object
        cap.data.materials.append(gold_mat)


make_bridge("TopBridge", True)
make_bridge("BotBridge", False)

# Luminous vibrating harp strings material & Geometry Nodes CurveToMesh!
str_mat = bpy.data.materials.new("HarpString")
str_mat.use_nodes = True
sn, sl = str_mat.node_tree.nodes, str_mat.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Metallic"].default_value = 0.45
sbs.inputs["Roughness"].default_value = 0.10
a_col = sn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = sn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
sl.new(a_col.outputs["Color"], sbs.inputs["Base Color"])
sl.new(a_col.outputs["Color"], sbs.inputs["Emission Color"])
sl.new(a_glo.outputs["Fac"], sbs.inputs["Emission Strength"])

str_mesh = bpy.data.meshes.new("Strings_M")
str_ob = bpy.data.objects.new("Strings", str_mesh)
sc.collection.objects.link(str_ob)
st_mod = str_ob.modifiers.new("StrGN", "NODES")
st_ng = bpy.data.node_groups.new("Str_GN", "GeometryNodeTree")
st_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
st_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = st_ng.nodes, st_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 8
c_prof.inputs["Radius"].default_value = 0.0075
c2m = gn.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = str_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
st_mod.node_group = st_ng

# Point cloud for moonlight pearl orb + silky ribbon + floating stardust sparks!
pt_mesh = bpy.data.meshes.new("Pts_M")
pt_ob = bpy.data.objects.new("Pts", pt_mesh)
sc.collection.objects.link(pt_ob)
pt_mod = pt_ob.modifiers.new("PtsGN", "NODES")
pt_ng = bpy.data.node_groups.new("Pts_GN", "GeometryNodeTree")
pt_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
pt_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
pgn, pgl = pt_ng.nodes, pt_ng.links
pgi, pgo = pgn.new("NodeGroupInput"), pgn.new("NodeGroupOutput")
m2p = pgn.new("GeometryNodeMeshToPoints")
pr = pgn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
psm = pgn.new("GeometryNodeSetMaterial"); psm.inputs["Material"].default_value = str_mat
pgl.new(pgi.outputs["Geometry"], m2p.inputs["Mesh"])
pgl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
pgl.new(m2p.outputs["Points"], psm.inputs["Geometry"])
pgl.new(psm.outputs["Geometry"], pgo.inputs["Geometry"])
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

    # 1) Build 13 physically vibrating harp strings!
    verts, edges, v_cols, v_glos = [], [], [], []
    SEGS_S = 28
    for k in range(N_STR):
        sx = float(STR_X[k])
        z_bot = bridge_z(sx, False)
        z_top = bridge_z(sx, True)
        # Age since most recent pluck (wrap-aware!)
        ages = (t - hits_by_s[k]) % DUR
        age = float(ages.min()) if len(ages) else 9.0
        amp = 0.042 * math.exp(-age / 0.42) * math.sin(age * (55.0 + k * 4.5))
        fl = math.exp(-age / 0.48)
        col = STR_RGB[k] * (0.45 + 0.55 * fl) + np.array([1.0, 0.96, 0.85], np.float32) * (0.35 * fl)
        glo = 0.35 + 3.4 * fl

        vi0 = len(verts)
        for j in range(SEGS_S + 1):
            u = j / float(SEGS_S)
            zz = z_bot + (z_top - z_bot) * u
            # Fundamental + 2nd harmonic standing wave fixed cleanly at top & bottom bridges!
            disp = amp * math.sin(u * math.pi)
            verts.append((sx + disp, 0.0, zz))
            v_cols.append(col)
            v_glos.append(glo)
        for j in range(SEGS_S):
            edges.append((vi0 + j, vi0 + j + 1))

    str_mesh.clear_geometry()
    str_mesh.from_pydata(verts, edges, [])
    str_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(v_glos, np.float32))
    rgba_s = np.ones((len(v_cols), 4), np.float32); rgba_s[:, :3] = np.array(v_cols, np.float32)
    str_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_s.ravel())
    str_mesh.update()

    # 2) Moonlight pearl orb + 6x silky ribbon + stardust sparks!
    pts, rads, cols, glos = [], [], [], []
    pts.append((float(POS[fr, 0]), -0.045, float(POS[fr, 1])))
    rads.append(0.046)
    cols.append(np.array([0.92, 0.96, 1.0], np.float32))
    glos.append(2.8)

    TLEN = 16
    SUB_S = 6
    c0 = np.array([0.85, 0.94, 1.0], np.float32)
    c1 = np.array([0.32, 0.56, 1.0], np.float32)
    for back in range(TLEN):
        f_hi = (fr - back) % TOTAL
        f_lo = (fr - back - 1) % TOTAL
        q1, q0 = POS[f_hi], POS[f_lo]
        for s in range(SUB_S):
            frac = s / SUB_S
            age = (back + frac) / TLEN
            px = q1[0] * (1 - frac) + q0[0] * frac
            pz = q1[1] * (1 - frac) + q0[1] * frac
            pts.append((float(px), -0.025 + 0.01 * age, float(pz)))
            rads.append(0.032 * ((1.0 - age) ** 1.35))
            cols.append((c0 * (1 - age) + c1 * age) * (1.0 - 0.5 * age))
            glos.append(2.2 * (1.0 - age))

    # Wrap-aware moonlit stardust
    for cyc in (-1, 0):
        dt_s = t - (SP_T + cyc * DUR)
        m = (dt_s >= 0.0) & (dt_s < SP_LIFE)
        if np.any(m):
            dm = dt_s[m]
            u = dm / SP_LIFE[m]
            drag = (1.0 - np.exp(-2.2 * dm)) / 2.2
            sx = SP_X[m] + SP_VX[m] * drag
            sz = SP_Z[m] + SP_VZ[m] * drag
            for k in range(len(sx)):
                pts.append((float(sx[k]), -0.04, float(sz[k])))
                rads.append(float(SP_R[m][k] * (1.0 - u[k] * u[k])))
                cols.append(SP_RGB[m][k] * (1.0 - 0.35 * u[k]))
                glos.append(float(3.6 * (1.0 - u[k])))

    pt_mesh.clear_geometry()
    pt_mesh.from_pydata(pts, [], [])
    pt_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", np.array(rads, np.float32))
    pt_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(glos, np.float32))
    rgba_p = np.ones((len(cols), 4), np.float32); rgba_p[:, :3] = np.array(cols, np.float32)
    pt_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_p.ravel())
    pt_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
