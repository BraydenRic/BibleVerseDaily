"""Blender 4.5 Cycles OptiX scene for chaos/ ("120 pendulums · 0.0001 deg apart").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

120 articulated glowing rainbow double pendulums pivoting from a gleaming brushed-gold pin
inside a dark sapphire studio, rendered via Geometry Nodes CurveToMesh + MeshToPoints with
silky trailing butterfly neon light arcs!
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
N_PEND = int(d["n_pend"])
COLS = d["cols"]         # (120, 3)
P1 = d["p1"]             # (F, 120, 2)
P2 = d["p2"]             # (F, 120, 2)
TOTAL = len(P1)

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
w_bg.inputs["Strength"].default_value = 0.34
hdri_path = r"C:\Users\brays\AppData\Local\Temp\chaos\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.015, 0.015, 0.035, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep midnight-obsidian studio backdrop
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
ramp.color_ramp.elements[0].color = (0.002, 0.003, 0.010, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.014, 0.018, 0.044, 1.0)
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

# Gleaming brushed-gold outer reference halo + center pivot jewel pin!
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.16
gbs.inputs["Coat Weight"].default_value = 0.30

bpy.ops.mesh.primitive_torus_add(major_radius=1.03, minor_radius=0.014, major_segments=128, minor_segments=18,
                                 rotation=(math.pi / 2, 0.0, 0.0))
halo_ob = bpy.context.active_object
halo_ob.data.polygons.foreach_set("use_smooth", [True] * len(halo_ob.data.polygons))
halo_ob.data.materials.append(gold_mat)

bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.042, location=(0.0, -0.02, 0.0))
pin_ob = bpy.context.active_object
pin_ob.data.polygons.foreach_set("use_smooth", [True] * len(pin_ob.data.polygons))
pin_ob.data.materials.append(gold_mat)

# Glowing pendulum arm & trail shader
glow_mat = bpy.data.materials.new("PendGlow")
glow_mat.use_nodes = True
gn_m, gl_m = glow_mat.node_tree.nodes, glow_mat.node_tree.links
gbs_m = gn_m["Principled BSDF"]
gbs_m.inputs["Roughness"].default_value = 0.10
a_col = gn_m.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = gn_m.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
gl_m.new(a_col.outputs["Color"], gbs_m.inputs["Base Color"])
gl_m.new(a_col.outputs["Color"], gbs_m.inputs["Emission Color"])
gl_m.new(a_glo.outputs["Fac"], gbs_m.inputs["Emission Strength"])

# Arms via Geometry Nodes CurveToMesh (razor-sharp continuous rods!)
arm_mesh = bpy.data.meshes.new("Arms_M")
arm_ob = bpy.data.objects.new("Arms", arm_mesh)
sc.collection.objects.link(arm_ob)
am_mod = arm_ob.modifiers.new("ArmsGN", "NODES")
am_ng = bpy.data.node_groups.new("Arms_GN", "GeometryNodeTree")
am_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
am_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = am_ng.nodes, am_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 6
c_prof.inputs["Radius"].default_value = 0.0058
c2m = gn.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = glow_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
am_mod.node_group = am_ng

# Glowing tip bobs + silky neon trails via MeshToPoints!
bob_mesh = bpy.data.meshes.new("Bobs_M")
bob_ob = bpy.data.objects.new("Bobs", bob_mesh)
sc.collection.objects.link(bob_ob)
bm_mod = bob_ob.modifiers.new("BobsGN", "NODES")
bm_ng = bpy.data.node_groups.new("Bobs_GN", "GeometryNodeTree")
bm_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
bm_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
bgn, bgl = bm_ng.nodes, bm_ng.links
bgi, bgo = bgn.new("NodeGroupInput"), bgn.new("NodeGroupOutput")
m2p = bgn.new("GeometryNodeMeshToPoints")
pr = bgn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
bsm = bgn.new("GeometryNodeSetMaterial"); bsm.inputs["Material"].default_value = glow_mat
bgl.new(bgi.outputs["Geometry"], m2p.inputs["Mesh"])
bgl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
bgl.new(m2p.outputs["Points"], bsm.inputs["Geometry"])
bgl.new(bsm.outputs["Geometry"], bgo.inputs["Geometry"])
bm_mod.node_group = bm_ng


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


# Slight Z-stagger along camera depth Y so all 120 glowing rainbow arms layer cleanly!
Y_LAYER = np.linspace(-0.04, 0.04, N_PEND, dtype=np.float32)

for fr in parse_frames(FRAMES):
    # 1) Build 120 double-pendulum arms (3 verts & 2 edges per pendulum!)
    verts, edges, v_cols, v_glos = [], [], [], []
    p1_f, p2_f = P1[fr], P2[fr]
    for i in range(N_PEND):
        yy = float(Y_LAYER[i])
        vi = len(verts)
        verts.append((0.0, yy, 0.0))
        verts.append((float(p1_f[i, 0]), yy, float(p1_f[i, 1])))
        verts.append((float(p2_f[i, 0]), yy, float(p2_f[i, 1])))
        edges.append((vi, vi + 1))
        edges.append((vi + 1, vi + 2))
        c = COLS[i]
        v_cols.extend([c * 0.75, c, c])
        v_glos.extend([0.70, 1.05, 1.45])

    arm_mesh.clear_geometry()
    arm_mesh.from_pydata(verts, edges, [])
    arm_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(v_glos, np.float32))
    rgba_a = np.ones((len(v_cols), 4), np.float32); rgba_a[:, :3] = np.array(v_cols, np.float32)
    arm_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_a.ravel())
    arm_mesh.update()

    # 2) Build glowing tip spheres + elbow joints + 6-frame smooth butterfly trails!
    b_pts, b_rads, b_cols, b_glos = [], [], [], []
    # Main tip bobs
    for i in range(N_PEND):
        yy = float(Y_LAYER[i]) - 0.015
        b_pts.append((float(p2_f[i, 0]), yy, float(p2_f[i, 1])))
        b_rads.append(0.022)
        b_cols.append(COLS[i] * 0.75 + np.array([1.0, 0.96, 0.90], np.float32) * 0.25)
        b_glos.append(2.5)
        # Smaller mid-joint jewel
        b_pts.append((float(p1_f[i, 0]), yy, float(p1_f[i, 1])))
        b_rads.append(0.011)
        b_cols.append(COLS[i])
        b_glos.append(1.5)

    # Trailing silk light wisps for every 3rd pendulum (40 vivid ribbon streaks across the spectrum!)
    TLEN = 7
    SUB_S = 2
    for i in range(0, N_PEND, 3):
        yy = float(Y_LAYER[i]) + 0.025
        for back in range(TLEN):
            f_hi = (fr - back) % TOTAL
            f_lo = (fr - back - 1) % TOTAL
            q1, q0 = P2[f_hi, i], P2[f_lo, i]
            if np.linalg.norm(q1 - q0) > 0.25:
                continue
            for s in range(SUB_S):
                frac = s / SUB_S
                age = (back + frac) / TLEN
                px = q1[0] * (1 - frac) + q0[0] * frac
                pz = q1[1] * (1 - frac) + q0[1] * frac
                b_pts.append((float(px), yy, float(pz)))
                b_rads.append(0.013 * ((1.0 - age) ** 1.3))
                b_cols.append(COLS[i] * (1.0 - 0.55 * age))
                b_glos.append(1.8 * (1.0 - age))

    bob_mesh.clear_geometry()
    bob_mesh.from_pydata(b_pts, [], [])
    bob_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", np.array(b_rads, np.float32))
    bob_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(b_glos, np.float32))
    rgba_b = np.ones((len(b_cols), 4), np.float32); rgba_b[:, :3] = np.array(b_cols, np.float32)
    bob_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_b.ravel())
    bob_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
