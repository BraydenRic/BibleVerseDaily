"""Blender 4.5 Cycles OptiX scene for canon/ (Pachelbel's Canon in D on a 3D golden chime star).

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

32 luminous crystal chime pegs around a brushed-gold ring; a pearl-sapphire marble traces
a glowing 32-point star web inside the ring as it kisses each peg on the exact beat of Canon
in D, lighting each crystal peg and weaving a luminous musical chord tapestry!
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
R_RING = float(d["r_ring"])
BALL_R = float(d["ball_r"])
N_NOTES = int(d["n_notes"])
BEAT_DT = float(d["beat_dt"])
HIT_T = d["hit_t"]
PEG_X, PEG_Z, PEG_RGB = d["peg_x"], d["peg_z"], d["peg_rgb"]
POS = d["pos"]           # (F, 2)
TOTAL = len(POS)
SP_T, SP_X, SP_Z = d["sp_t"], d["sp_x"], d["sp_z"]
SP_VX, SP_VZ, SP_R, SP_LIFE, SP_RGB = d["sp_vx"], d["sp_vz"], d["sp_r"], d["sp_life"], d["sp_rgb"]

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
hdri_path = r"C:\Users\brays\AppData\Local\Temp\canon\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.02, 0.025, 0.05, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep royal-sapphire velvet backdrop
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
ramp.color_ramp.elements[0].color = (0.004, 0.006, 0.018, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.018, 0.026, 0.068, 1.0)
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


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 430, 2.6, (1.0, 0.95, 0.88))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 280, 2.2, (0.72, 0.86, 1.0))

# Gleaming brushed-gold carillon ring
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.16
gbs.inputs["Coat Weight"].default_value = 0.30
bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.025, minor_radius=0.018,
                                 major_segments=128, minor_segments=20,
                                 rotation=(math.pi / 2, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.data.polygons.foreach_set("use_smooth", [True] * len(ring_ob.data.polygons))
ring_ob.data.materials.append(gold_mat)

# Shared luminous jewel material driven by per-point pcol + pglo!
glow_mat = bpy.data.materials.new("ChimeGlow")
glow_mat.use_nodes = True
gn_m, gl_m = glow_mat.node_tree.nodes, glow_mat.node_tree.links
gbs_m = gn_m["Principled BSDF"]
gbs_m.inputs["Metallic"].default_value = 0.15
gbs_m.inputs["Roughness"].default_value = 0.08
gbs_m.inputs["Coat Weight"].default_value = 1.0
a_col = gn_m.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = gn_m.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
gl_m.new(a_col.outputs["Color"], gbs_m.inputs["Base Color"])
gl_m.new(a_col.outputs["Color"], gbs_m.inputs["Emission Color"])
gl_m.new(a_glo.outputs["Fac"], gbs_m.inputs["Emission Strength"])

# Woven star-chord filaments via CurveToMesh!
web_mesh = bpy.data.meshes.new("Web_M")
web_ob = bpy.data.objects.new("Web", web_mesh)
sc.collection.objects.link(web_ob)
wm_mod = web_ob.modifiers.new("WebGN", "NODES")
wm_ng = bpy.data.node_groups.new("Web_GN", "GeometryNodeTree")
wm_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
wm_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = wm_ng.nodes, wm_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 6
c_prof.inputs["Radius"].default_value = 0.0055
c2m = gn.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = glow_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
wm_mod.node_group = wm_ng

# Point cloud for 32 crystal pegs + hero marble + silky trail + sparks!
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
psm = pgn.new("GeometryNodeSetMaterial"); psm.inputs["Material"].default_value = glow_mat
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

    # 1) Glowing musical star web: trailing 16 most-recent chords fade gracefully like harp strings!
    verts, edges, v_cols, v_glos = [], [], [], []
    # Smoothly draw chord from peg i -> peg (i+1)%32 fading smoothly with cyclic age!
    for i in range(N_NOTES):
        age = (t - float(HIT_T[i])) % DUR
        if age > 5.8:
            continue
        j = (i + 1) % N_NOTES
        frac = min(1.0, age / BEAT_DT)
        fade = math.exp(-max(0.0, age - BEAT_DT) / 2.2)
        p0 = np.array([PEG_X[i], PEG_Z[i]], np.float32)
        p1 = np.array([PEG_X[j], PEG_Z[j]], np.float32)
        pm = 0.5 * (p0 + p1) * 0.85
        # Sample 10 smooth points along Bezier chord up to frac!
        us = np.linspace(0.0, frac, 10)
        vi0 = len(verts)
        for u in us:
            pt = ((1 - u) ** 2) * p0 + 2 * (1 - u) * u * pm + (u ** 2) * p1
            verts.append((float(pt[0]), 0.035, float(pt[1])))
            v_cols.append(PEG_RGB[i] * fade)
            v_glos.append(2.0 * fade)
        for k in range(9):
            edges.append((vi0 + k, vi0 + k + 1))

    web_mesh.clear_geometry()
    if verts:
        web_mesh.from_pydata(verts, edges, [])
        web_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(v_glos, np.float32))
        rgba_w = np.ones((len(v_cols), 4), np.float32); rgba_w[:, :3] = np.array(v_cols, np.float32)
        web_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_w.ravel())
    web_mesh.update()

    # 2) Point cloud: 32 crystal rim pegs + hero orb + 6x silky ribbon + sparks!
    pts, rads, cols, glos = [], [], [], []
    # 32 rim crystal pegs (flare bright when struck!)
    for i in range(N_NOTES):
        age = (t - float(HIT_T[i])) % DUR
        fl = math.exp(-age / 0.42)
        pts.append((float(PEG_X[i]), -0.015, float(PEG_Z[i])))
        rads.append(0.024 + 0.015 * fl)
        cols.append(PEG_RGB[i] * (0.45 + 0.55 * fl) + np.array([1.0, 0.94, 0.72], np.float32) * (0.30 * fl))
        glos.append(0.35 + 3.2 * fl)

    # Hero pearl-gold marble
    pts.append((float(POS[fr, 0]), -0.025, float(POS[fr, 1])))
    rads.append(BALL_R)
    cols.append(np.array([1.0, 0.92, 0.68], np.float32))
    glos.append(2.2)

    # 6x silky liquid-gold ribbon trail (wrap-aware!)
    TLEN = 14
    SUB_S = 6
    tc0 = np.array([1.0, 0.86, 0.48], np.float32)
    tc1 = np.array([0.36, 0.84, 1.0], np.float32)
    for back in range(TLEN):
        f_hi = (fr - back) % TOTAL
        f_lo = (fr - back - 1) % TOTAL
        q1, q0 = POS[f_hi], POS[f_lo]
        for s in range(SUB_S):
            frac = s / SUB_S
            age = (back + frac) / TLEN
            px = q1[0] * (1 - frac) + q0[0] * frac
            pz = q1[1] * (1 - frac) + q0[1] * frac
            pts.append((float(px), 0.010 + 0.012 * age, float(pz)))
            rads.append(BALL_R * 0.68 * ((1.0 - age) ** 1.35))
            cols.append((tc0 * (1 - age) + tc1 * age) * (1.0 - 0.5 * age))
            glos.append(2.4 * (1.0 - age))

    # Wrap-aware sparks!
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
                pts.append((float(sx[k]), -0.03, float(sz[k])))
                rads.append(float(SP_R[m][k] * (1.0 - u[k] * u[k])))
                cols.append(SP_RGB[m][k] * (1.0 - 0.35 * u[k]))
                glos.append(float(3.8 * (1.0 - u[k])))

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
