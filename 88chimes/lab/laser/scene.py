"""Blender 4.5 Cycles OptiX scene for laser/ ("every bounce splits the laser" 1 -> 128).

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Gleaming brushed-gold mirror ring enclosing razor-sharp glowing neon laser filaments &
luminous photon heads rendered cleanly via Geometry Nodes Mesh to Points!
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
T_COMP = float(d["t_complete"])
T_HOLD = float(d["t_hold"])
SEGS = d["segs"]         # (255, 10): gen, t0, t1, x0, z0, x1, z1, r, g, b
TOTAL = len(d["counts"])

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
hdri_path = r"C:\Users\brays\AppData\Local\Temp\laser\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.015, 0.018, 0.038, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep obsidian cosmic-black backdrop so razor-sharp neon laser chords pop like jewels!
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
ramp.color_ramp.elements[0].color = (0.002, 0.003, 0.008, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.014, 0.016, 0.038, 1.0)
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

# Gleaming brushed-gold mirror ring
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.16
gbs.inputs["Coat Weight"].default_value = 0.30
bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.016, minor_radius=0.022,
                                 major_segments=128, minor_segments=20,
                                 rotation=(math.pi / 2, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.data.polygons.foreach_set("use_smooth", [True] * len(ring_ob.data.polygons))
ring_ob.data.materials.append(gold_mat)

# Glowing laser beam tubes rendered cleanly as dense Geometry Nodes Mesh-to-Points + Photon Heads!
# Using Curve-to-Mesh on dynamic poly-curves produces razor-sharp continuous laser lines with zero dots!
beam_mat = bpy.data.materials.new("LaserBeam")
beam_mat.use_nodes = True
bn, bl = beam_mat.node_tree.nodes, beam_mat.node_tree.links
bbs = bn["Principled BSDF"]
bbs.inputs["Roughness"].default_value = 0.08
a_col = bn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = bn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
bl.new(a_col.outputs["Color"], bbs.inputs["Base Color"])
bl.new(a_col.outputs["Color"], bbs.inputs["Emission Color"])
bl.new(a_glo.outputs["Fac"], bbs.inputs["Emission Strength"])

beam_mesh = bpy.data.meshes.new("Beams_M")
beam_ob = bpy.data.objects.new("Beams", beam_mesh)
sc.collection.objects.link(beam_ob)
bm_mod = beam_ob.modifiers.new("BeamsGN", "NODES")
bm_ng = bpy.data.node_groups.new("Beams_GN", "GeometryNodeTree")
bm_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
bm_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = bm_ng.nodes, bm_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 6
c_prof.inputs["Radius"].default_value = 1.0
rad_a = gn.new("GeometryNodeInputNamedAttribute"); rad_a.data_type = "FLOAT"; rad_a.inputs["Name"].default_value = "prad"
set_r = gn.new("GeometryNodeSetCurveRadius")
c2m = gn.new("GeometryNodeCurveToMesh")
c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = beam_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], set_r.inputs["Curve"])
gl.new(rad_a.outputs["Attribute"], set_r.inputs["Radius"])
gl.new(set_r.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
bm_mod.node_group = bm_ng

# Glowing photon tips & mirror flash nodes
pt_mesh = bpy.data.meshes.new("Photons_M")
pt_ob = bpy.data.objects.new("Photons", pt_mesh)
sc.collection.objects.link(pt_ob)
pt_mod = pt_ob.modifiers.new("PtsGN", "NODES")
pt_ng = bpy.data.node_groups.new("Pts_GN", "GeometryNodeTree")
pt_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
pt_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
pgn, pgl = pt_ng.nodes, pt_ng.links
pgi, pgo = pgn.new("NodeGroupInput"), pgn.new("NodeGroupOutput")
m2p = pgn.new("GeometryNodeMeshToPoints")
pr = pgn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
psm = pgn.new("GeometryNodeSetMaterial"); psm.inputs["Material"].default_value = beam_mat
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
    t_col_start = T_COMP + T_HOLD
    in_col = t >= t_col_start
    u_col = min(1.0, (t - t_col_start) / max(0.1, (DUR - t_col_start))) if in_col else 0.0

    # Build active line segments for CurveToMesh (razor-sharp continuous neon lasers!)
    verts, edges, v_rads, v_cols, v_glos = [], [], [], [], []
    p_pts, p_rads, p_cols, p_glos = [], [], [], []

    for row in SEGS:
        gen = int(row[0])
        t0, t1 = float(row[1]), float(row[2])
        x0, z0, x1, z1 = float(row[3]), float(row[4]), float(row[5]), float(row[6])
        rgb = np.array([row[7], row[8], row[9]], np.float32)

        if t < t0:
            continue
        # Growth fraction along segment (0 -> 1)
        frac = min(1.0, (t - t0) / max(1e-4, t1 - t0))

        # During final collapse, generations retract smoothly in reverse (gen 7 -> gen 0)!
        if in_col:
            # gen 7 retracts first, gen 0 vanishes right at u_col = 1.0
            g_start = (7 - gen) * 0.085
            g_u = min(1.0, max(0.0, (u_col - g_start) / 0.36))
            frac = 1.0 - g_u * g_u
            if frac <= 0.01:
                continue

        ex = x0 + (x1 - x0) * frac
        ez = z0 + (z1 - z0) * frac
        # Slight Z-layering by generation so intersecting lasers gleam cleanly without z-fighting
        yy = -0.025 + gen * 0.006
        # Thicker bold beam for gen 0 -> ultra-fine filigree beams for gen 6-7 (128 beams!)
        rad = (0.014 if gen == 0 else (0.010 if gen <= 2 else (0.0065 if gen <= 4 else 0.0040)))
        if in_col:
            rad *= max(0.15, frac)
        # Climax harmonic star pulse at T_COMP!
        pulse = math.exp(-max(0.0, t - T_COMP) / 0.45) if (T_COMP <= t < t_col_start) else 0.0
        glo = (2.8 if frac < 1.0 else (1.35 + 2.2 * pulse)) * (0.95 - 0.06 * gen)

        vi = len(verts)
        verts.append((x0, yy, z0))
        verts.append((ex, yy, ez))
        edges.append((vi, vi + 1))
        v_rads.extend([rad, rad])
        v_cols.extend([rgb, rgb])
        v_glos.extend([glo, glo])

        # Luminous photon orb at the active moving tip (or mirror flash right after hit!)
        if not in_col and frac < 1.0:
            p_pts.append((ex, yy - 0.01, ez))
            p_rads.append(max(0.012, rad * 2.4))
            p_cols.append(rgb * 0.5 + np.array([1.0, 0.96, 0.84], np.float32) * 0.5)
            p_glos.append(4.2)
        elif not in_col and 0.0 <= (t - t1) < 0.22:
            fl = math.exp(-(t - t1) / 0.08)
            p_pts.append((x1, yy - 0.01, z1))
            p_rads.append(0.024 * fl)
            p_cols.append(np.array([1.0, 0.94, 0.72], np.float32))
            p_glos.append(5.0 * fl)

    beam_mesh.clear_geometry()
    if verts:
        beam_mesh.from_pydata(verts, edges, [])
        beam_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", np.array(v_rads, np.float32))
        beam_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(v_glos, np.float32))
        rgba = np.ones((len(v_cols), 4), np.float32); rgba[:, :3] = np.array(v_cols, np.float32)
        beam_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    beam_mesh.update()

    pt_mesh.clear_geometry()
    if p_pts:
        pt_mesh.from_pydata(p_pts, [], [])
        pt_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", np.array(p_rads, np.float32))
        pt_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(p_glos, np.float32))
        rgba_p = np.ones((len(p_cols), 4), np.float32); rgba_p[:, :3] = np.array(p_cols, np.float32)
        pt_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_p.ravel())
    pt_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
