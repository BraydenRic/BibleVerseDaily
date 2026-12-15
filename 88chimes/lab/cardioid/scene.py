"""Blender 4.5 Cycles OptiX scene for cardioid/ — 96 Straight Laser Silk Chords Weaving Golden Cardioid & Lotus!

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
R_RING = float(d["r_ring"])
pin_pos = d["pin_pos"]  # (96, 3)
ch_p0 = d["ch_p0"]      # (F, 96, 3)
ch_p1 = d["ch_p1"]      # (F, 96, 3)
ch_rgb = d["ch_rgb"]    # (96, 3)
N_PINS = len(pin_pos)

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
sc.view_settings.exposure = 0.08

# Deep velvet pitch-obsidian gallery void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.002, 0.009, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.45
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.3, 0.42)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.34)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Luxury Brushed-Gold String-Art Medallion Bezel + 96 Diamond Pin Studs!
m_gold = bpy.data.materials.new("MedallionGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.08, minor_radius=0.032, major_segments=120, minor_segments=18, location=(0, 0, -0.04))
ob_r1 = bpy.context.active_object; ob_r1.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_r1.data.materials.append(m_gold)
bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.17, minor_radius=0.012, major_segments=120, minor_segments=14, location=(0, 0, -0.04))
ob_r2 = bpy.context.active_object; ob_r2.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_r2.data.materials.append(m_gold)

# 96 Tiny Sparkling Pin Studs along circle perimeter (Mesh-to-Points!)
m_pin = bpy.data.materials.new("PinGold")
m_pin.use_nodes = True
bp = m_pin.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (1.00, 0.92, 0.62, 1.0)
bp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.44, 1.0)
bp.inputs["Emission Strength"].default_value = 2.6
pmesh = bpy.data.meshes.new("PinPts"); pmesh.from_pydata(pin_pos.tolist(), [], [])
pob = bpy.data.objects.new("PinPts", pmesh); sc.collection.objects.link(pob)
gnp = pob.modifiers.new("Pins", "NODES")
ngp = bpy.data.node_groups.new("PinsGN", "GeometryNodeTree"); gnp.node_group = ngp
ngp.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ngp.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ngp.nodes.new("NodeGroupInput"); no = ngp.nodes.new("NodeGroupOutput")
m2p = ngp.nodes.new("GeometryNodeMeshToPoints"); m2p.inputs["Radius"].default_value = 0.022
sm = ngp.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = m_pin
ngp.links.new(ni.outputs["Geometry"], m2p.inputs["Mesh"])
ngp.links.new(m2p.outputs["Points"], sm.inputs["Geometry"])
ngp.links.new(sm.outputs["Geometry"], no.inputs["Geometry"])

# 96 Razor-Sharp Glowing Silk-Laser Straight Chords (single GN CurveToMesh / Mesh-Edges -> Tube = ultra-fast!)
# Build 1 mesh with 96 disjoint 2-vertex edges + per-vertex color attribute!
m_ch = bpy.data.materials.new("LaserSilkChords")
m_ch.use_nodes = True
cn, cl = m_ch.node_tree.nodes, m_ch.node_tree.links
bc = cn["Principled BSDF"]
ac = cn.new("ShaderNodeAttribute"); ac.attribute_name = "col"
cl.new(ac.outputs["Color"], bc.inputs["Base Color"])
cl.new(ac.outputs["Color"], bc.inputs["Emission Color"])
bc.inputs["Emission Strength"].default_value = 2.8

verts0 = []
edges0 = []
cols0 = []
for i in range(N_PINS):
    verts0.append(tuple(ch_p0[0, i]))
    verts0.append(tuple(ch_p1[0, i]))
    edges0.append((2 * i, 2 * i + 1))
    c = (float(ch_rgb[i, 0]), float(ch_rgb[i, 1]), float(ch_rgb[i, 2]), 1.0)
    cols0.extend([c, c])

mesh_ch = bpy.data.meshes.new("ChordsMesh")
mesh_ch.from_pydata(verts0, edges0, [])
mesh_ch.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_ch.attributes["col"].data.foreach_set("color", np.array(cols0, dtype=np.float32).ravel())
ob_ch = bpy.data.objects.new("ChordsObj", mesh_ch)
sc.collection.objects.link(ob_ch)

gnc = ob_ch.modifiers.new("ChordTubes", "NODES")
ngc = bpy.data.node_groups.new("ChordTubesGN", "GeometryNodeTree"); gnc.node_group = ngc
ngc.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ngc.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nic = ngc.nodes.new("NodeGroupInput"); noc = ngc.nodes.new("NodeGroupOutput")
m2c = ngc.nodes.new("GeometryNodeMeshToCurve")
prof = ngc.nodes.new("GeometryNodeCurvePrimitiveCircle"); prof.inputs["Resolution"].default_value = 6; prof.inputs["Radius"].default_value = 0.0085
c2m = ngc.nodes.new("GeometryNodeCurveToMesh")
smc = ngc.nodes.new("GeometryNodeSetMaterial"); smc.inputs["Material"].default_value = m_ch
ngc.links.new(nic.outputs["Geometry"], m2c.inputs["Mesh"])
ngc.links.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
ngc.links.new(prof.outputs["Curve"], c2m.inputs["Profile Curve"])
ngc.links.new(c2m.outputs["Mesh"], smc.inputs["Geometry"])
ngc.links.new(smc.outputs["Geometry"], noc.inputs["Geometry"])

# Subtle warm gold frame highlight light
ld = bpy.data.lights.new("Key", "AREA")
ld.energy = 160; ld.size = 4.2; ld.color = (1.00, 0.90, 0.72)
lo = bpy.data.objects.new("Key", ld); sc.collection.objects.link(lo)
lo.location = (2.8, -5.0, 3.2)
lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()

vbuf = np.zeros((2 * N_PINS, 3), dtype=np.float32)

for f in frame_list:
    vbuf[0::2] = ch_p0[f]
    vbuf[1::2] = ch_p1[f]
    mesh_ch.vertices.foreach_set("co", vbuf.ravel())
    mesh_ch.update()
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
