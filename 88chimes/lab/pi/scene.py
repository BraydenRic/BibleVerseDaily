"""Blender 4.5 Cycles OptiX scene for pi/ — Translucent Crystal Wheel Unrolling Molten-Gold π Ribbon!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
UNIT = float(d["unit"])
X0 = float(d["x0"])
R_WHEEL = float(d["r_wheel"])
RULER_Z = float(d["ruler_z"])
wheel_x = d["wheel_x"]      # (F,)
wheel_rot = d["wheel_rot"]  # (F,)
rib_pts = d["rib_pts"]      # (F, 121, 3)
tick_glow = d["tick_glow"]  # (F, 5)
tick_vals = d["tick_vals"]  # (5,)
N_VERTS = rib_pts.shape[1]

if "-" in frames_arg:
    a, b = map(int, frames_arg.split("-"))
    frame_list = list(range(a, b + 1))
else:
    frame_list = [int(x) for x in frames_arg.split(",")]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = True
sc.cycles.device = "GPU"
sc.cycles.samples = spp
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = scale_pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.14

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.011, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.50
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean straight-on museum textbook proof framing — ruler & wheel crystal clear below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.18)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("PiGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.81, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_obs = bpy.data.materials.new("RulerObsidian")
m_obs.use_nodes = True
bo = m_obs.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (0.014, 0.018, 0.028, 1.0)
bo.inputs["Metallic"].default_value = 0.16
bo.inputs["Roughness"].default_value = 0.14
bo.inputs["Coat Weight"].default_value = 0.65

# Luxury Machined Obsidian & Gold Number-Line Ruler Beam (spanning -0.25 to pi+0.25!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
ob_bar = bpy.context.active_object
ob_bar.scale = (3.88, 0.42, 0.18)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bev = ob_bar.modifiers.new("Bevel", "BEVEL"); bev.width = 0.03; bev.segments = 3
ob_bar.location = (0.0, 0.0, RULER_Z - 0.09)
bpy.ops.object.shade_smooth(); ob_bar.data.materials.append(m_obs)

# Gold ruler lip rail
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
ob_lip = bpy.context.active_object
ob_lip.scale = (3.92, 0.44, 0.032)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
ob_lip.location = (0.0, 0.0, RULER_Z)
ob_lip.data.materials.append(m_gold)

# 5 Glowing Milestone Tick Pillars along the ruler: 0, 1, 2, 3, and π (3.14159)!
tick_bsdfs = []
for ti, tv in enumerate(tick_vals):
    mt = bpy.data.materials.new(f"Tick_{ti}")
    mt.use_nodes = True
    bt = mt.node_tree.nodes["Principled BSDF"]
    col = (1.00, 0.84, 0.30, 1.0) if ti == 4 else (0.28, 0.88, 1.00, 1.0)
    bt.inputs["Base Color"].default_value = col
    bt.inputs["Emission Color"].default_value = col
    bt.inputs["Emission Strength"].default_value = 0.65
    tick_bsdfs.append(bt)

    tx = X0 + float(tv) * UNIT
    h_tk = 0.36 if ti == 4 else 0.22
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.024 if ti == 4 else 0.018, depth=h_tk,
                                        location=(tx, -0.22, RULER_Z - 0.09 - 0.5 * h_tk))
    bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(mt)
    # Glowing crystal milestone diamond bead right below each tick!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.056 if ti == 4 else 0.042,
                                         location=(tx, -0.22, RULER_Z - 0.09 - h_tk))
    bpy.ops.object.shade_smooth(); bpy.context.active_object.data.materials.append(mt)

# Fine 1/10th brushed-gold ruler millimeter graduations from 0 -> 3.2!
for sub in range(33):
    sx = X0 + (sub * 0.1) * UNIT
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    gt = bpy.context.active_object
    gt.scale = (0.010, 0.02, 0.09 if (sub % 5 == 0) else 0.05)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    gt.location = (sx, -0.215, RULER_Z - 0.08)
    gt.data.materials.append(m_gold)

# Rolling Translucent Sapphire-Crystal & Brushed-Gold Diameter-1.0 Wheel!
wheel_root = bpy.data.objects.new("PiWheelRoot", None)
sc.collection.objects.link(wheel_root)

m_glass = bpy.data.materials.new("SapphireWheel")
m_glass.use_nodes = True
bgl = m_glass.node_tree.nodes["Principled BSDF"]
bgl.inputs["Base Color"].default_value = (0.14, 0.46, 0.96, 1.0)
bgl.inputs["Metallic"].default_value = 0.16
bgl.inputs["Roughness"].default_value = 0.05
bgl.inputs["Transmission Weight"].default_value = 0.72
bgl.inputs["IOR"].default_value = 1.54
bgl.inputs["Coat Weight"].default_value = 1.0

# Solid crystal disc body + outer brushed-gold tire rim + gleaming vertical Diameter=1.0 bar + 4 spokes!
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=R_WHEEL - 0.018, depth=0.14, location=(0, 0, 0))
w_disc = bpy.context.active_object; w_disc.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth()
w_disc.data.materials.append(m_glass); w_disc.parent = wheel_root

bpy.ops.mesh.primitive_torus_add(major_radius=R_WHEEL, minor_radius=0.024, major_segments=96, minor_segments=16, location=(0, 0, 0))
w_rim = bpy.context.active_object; w_rim.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth()
w_rim.data.materials.append(m_gold); w_rim.parent = wheel_root

# 4 brushed-gold spokes + blazing cyan contact marker dot at bottom of wheel (so 360° roll is unmistakably visible!)
for k in range(4):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.016, depth=R_WHEEL * 1.96, location=(0, 0, 0))
    sp = bpy.context.active_object; sp.rotation_euler = (0.0, k * math.pi / 4.0, 0.0); bpy.ops.object.shade_smooth()
    sp.data.materials.append(m_gold); sp.parent = wheel_root

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.075, location=(0, -0.04, 0))
hub = bpy.context.active_object; bpy.ops.object.shade_smooth(); hub.data.materials.append(m_gold); hub.parent = wheel_root

m_dot = bpy.data.materials.new("WheelPinDot")
m_dot.use_nodes = True
bdt = m_dot.node_tree.nodes["Principled BSDF"]
bdt.inputs["Base Color"].default_value = (0.30, 0.96, 1.00, 1.0)
bdt.inputs["Emission Color"].default_value = (0.24, 0.94, 1.00, 1.0)
bdt.inputs["Emission Strength"].default_value = 6.5
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.062, location=(0, -0.07, -R_WHEEL))
pin_d = bpy.context.active_object; bpy.ops.object.shade_smooth(); pin_d.data.materials.append(m_dot); pin_d.parent = wheel_root

# Blazing Molten-Gold Unrolling Circumference Ribbon (GN MeshToCurve -> Tube, exact continuous peeling!)
m_rib = bpy.data.materials.new("PiGoldRibbon")
m_rib.use_nodes = True
brib = m_rib.node_tree.nodes["Principled BSDF"]
brib.inputs["Base Color"].default_value = (1.00, 0.88, 0.36, 1.0)
brib.inputs["Metallic"].default_value = 0.65
brib.inputs["Roughness"].default_value = 0.08
brib.inputs["Emission Color"].default_value = (1.00, 0.82, 0.28, 1.0)
brib.inputs["Emission Strength"].default_value = 5.4

edges_r = [(k, k + 1) for k in range(N_VERTS - 1)]
mesh_rib = bpy.data.meshes.new("PiRibbonMesh")
mesh_rib.from_pydata(rib_pts[0].tolist(), edges_r, [])
ob_rib = bpy.data.objects.new("PiRibbon", mesh_rib)
sc.collection.objects.link(ob_rib)

gnr = ob_rib.modifiers.new("RibTube", "NODES")
ngr = bpy.data.node_groups.new("RibTubeGN", "GeometryNodeTree"); gnr.node_group = ngr
ngr.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ngr.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nir = ngr.nodes.new("NodeGroupInput"); nor = ngr.nodes.new("NodeGroupOutput")
m2c = ngr.nodes.new("GeometryNodeMeshToCurve")
prof = ngr.nodes.new("GeometryNodeCurvePrimitiveCircle"); prof.inputs["Resolution"].default_value = 10; prof.inputs["Radius"].default_value = 0.030
c2m = ngr.nodes.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
smr = ngr.nodes.new("GeometryNodeSetMaterial"); smr.inputs["Material"].default_value = m_rib
ngr.links.new(nir.outputs["Geometry"], m2c.inputs["Mesh"])
ngr.links.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
ngr.links.new(prof.outputs["Curve"], c2m.inputs["Profile Curve"])
ngr.links.new(c2m.outputs["Mesh"], smr.inputs["Geometry"])
ngr.links.new(smr.outputs["Geometry"], nor.inputs["Geometry"])

# Museum math-gallery lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.2, -5.0, 3.6), (0, 0, -0.2), 250, 3.8, (1.00, 0.90, 0.72)),
    ("FillBlue", (-3.4, -4.6, 2.2), (0, 0, -0.2), 185, 4.2, (0.72, 0.88, 1.00)),
    ("BackRim",  ( 0.0,  4.8, 2.8), (0, 0,  0.0), 195, 4.2, (1.00, 0.88, 0.66)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    wheel_root.location = (float(wheel_x[f]), 0.0, RULER_Z + R_WHEEL + 0.04)
    # Positive roll right around Y axis = clockwise from -Y view -> positive rotation_euler Y!
    wheel_root.rotation_euler = (0.0, float(wheel_rot[f]), 0.0)
    mesh_rib.vertices.foreach_set("co", rib_pts[f].ravel())
    mesh_rib.update()
    for ti in range(5):
        tick_bsdfs[ti].inputs["Emission Strength"].default_value = 0.65 + 6.5 * float(tick_glow[f, ti])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
