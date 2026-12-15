"""Blender 4.5 Cycles OptiX scene for spiral/ — 1,000-Star Relativistic Black Hole & Photon Ring!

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
pos = d["pos"]              # (F, 1000, 3)
rad = d["rad"]              # (F, 1000)
rgb = d["rgb"]              # (F, 1000, 3)
bh_pulse = d["bh_pulse"]    # (F,)
R_BH = float(d["r_bh"])
TOTAL = len(pos)
N_STARS = pos.shape[1]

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
sc.cycles.transmission_bounces = 3
sc.cycles.transparent_max_bounces = 3
sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = scale_pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.10

# Pitch-deep cosmic void world
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.008, 1.0)
w_bg.inputs["Strength"].default_value = 0.90
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Hero cosmic framing — black hole & full 2.4-radius tilted accretion disk framed with generous margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.45, 0.85)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.68)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Pitch-Black Absolute Light-Absorbing Event Horizon Sphere!
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=R_BH, location=(0.0, 0.0, 0.0))
bh_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
m_bh = bpy.data.materials.new("EventHorizon")
m_bh.use_nodes = True
bn = m_bh.node_tree.nodes
bl = m_bh.node_tree.links
bn.clear()
bo = bn.new("ShaderNodeOutputMaterial")
bh_hold = bn.new("ShaderNodeBsdfDiffuse")
bh_hold.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
bl.new(bh_hold.outputs["BSDF"], bo.inputs["Surface"])
bh_ob.data.materials.append(m_bh)

# Blazing Molten-Gold Einstein Lensing Photon Ring (facing camera around Event Horizon!) + Inner Tilted Accretion Halo!
def make_ring(name, r_maj, r_min, rot, col, emit_s):
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min, major_segments=128, minor_segments=24, location=(0, 0, 0))
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = rot
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    ob.data.materials.append(m)
    return ob, b


# Vertical Einstein gravitational-lensing halo ring framing the black shadow (iconic Gargantua silhouette!)
_, bsdf_einstein = make_ring("EinsteinRing", R_BH * 1.12, 0.022, (math.pi / 2.0, 0.0, 0.0), (1.00, 0.72, 0.22), 5.0)
# Subtle outer warm corona lensing ring
_, bsdf_corona = make_ring("CoronaRing", R_BH * 1.25, 0.010, (math.pi / 2.0, 0.0, 0.0), (1.00, 0.44, 0.16), 2.4)
# Tilted blazing Interstellar Gargantua equatorial accretion ring slicing horizontally across the black horizon!
_, bsdf_isco = make_ring("IscoRing", R_BH * 2.15, 0.022, (math.radians(16.0), math.radians(-12.0), 0.0), (1.00, 0.80, 0.32), 4.2)

# 1,000 Crystal Stars via fast Geometry Nodes Mesh-to-Points (native Cycles perfect glowing spheres!)
s_mat = bpy.data.materials.new("StarMat")
s_mat.use_nodes = True
sn, sl = s_mat.node_tree.nodes, s_mat.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Roughness"].default_value = 0.05
sbs.inputs["Emission Strength"].default_value = 4.2
s_ca = sn.new("ShaderNodeAttribute"); s_ca.attribute_type = "GEOMETRY"; s_ca.attribute_name = "scol"
sl.new(s_ca.outputs["Color"], sbs.inputs["Base Color"])
sl.new(s_ca.outputs["Color"], sbs.inputs["Emission Color"])

star_me = bpy.data.meshes.new("StarCloud")
star_ob = bpy.data.objects.new("StarCloud", star_me)
sc.collection.objects.link(star_ob)
sm = star_ob.modifiers.new("GN", "NODES")
snt = bpy.data.node_groups.new("StarGN", "GeometryNodeTree")
sm.node_group = snt
snt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
snt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
si, so = snt.nodes.new("NodeGroupInput"), snt.nodes.new("NodeGroupOutput")
m2p = snt.nodes.new("GeometryNodeMeshToPoints")
sra = snt.nodes.new("GeometryNodeInputNamedAttribute"); sra.data_type = "FLOAT"; sra.inputs["Name"].default_value = "srad"
ssm = snt.nodes.new("GeometryNodeSetMaterial"); ssm.inputs["Material"].default_value = s_mat
snt.links.new(si.outputs[0], m2p.inputs["Mesh"])
snt.links.new(sra.outputs["Attribute"], m2p.inputs["Radius"])
snt.links.new(m2p.outputs["Points"], ssm.inputs["Geometry"])
snt.links.new(ssm.outputs["Geometry"], so.inputs[0])


for f in frame_list:
    bp = float(bh_pulse[f])
    bsdf_einstein.inputs["Emission Strength"].default_value = 3.2 + 6.5 * bp
    bsdf_corona.inputs["Emission Strength"].default_value = 1.6 + 3.8 * bp
    bsdf_isco.inputs["Emission Strength"].default_value = 2.4 + 4.8 * bp

    star_me.clear_geometry()
    star_me.from_pydata(pos[f].tolist(), [], [])
    star_me.attributes.new("srad", "FLOAT", "POINT").data.foreach_set("value", rad[f].astype(np.float32))
    rgba = np.ones((N_STARS, 4), dtype=np.float32)
    rgba[:, :3] = rgb[f]
    star_me.attributes.new("scol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    star_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
