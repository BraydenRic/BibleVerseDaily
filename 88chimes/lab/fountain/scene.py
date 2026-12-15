"""Blender 4.5 Cycles OptiX scene for fountain/ — 3D Crystal Jewel Fireworks Over Midnight Mirror Lake!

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
pos = d["pos"]            # (F, 945, 3)
rad = d["rad"]            # (F, 945)
emit = d["emit"]          # (F, 945)
pt_rgb = d["pt_rgb"]      # (945, 3)
lake_glow = d["lake_glow"]
LAKE_Z = float(d["lake_z"])
TOTAL = len(pos)
N_PTS = pos.shape[1]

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

# Deep midnight velvet sky (pure dark obsidian navy) + zero glare on mirror lake!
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
w_bg_refl.inputs["Strength"].default_value = 0.28
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Elevated waterfront observatory framing — sky bursts fill middle cleanly below HUD, lake reflects below!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.15)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.10)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Midnight Mirror Lake with gentle concentric ripple normal (reflects colorful firework blooms cleanly!)
m_lake = bpy.data.materials.new("MirrorLake")
m_lake.use_nodes = True
ln, ll = m_lake.node_tree.nodes, m_lake.node_tree.links
bl = ln["Principled BSDF"]
bl.inputs["Base Color"].default_value = (0.004, 0.008, 0.020, 1.0)
bl.inputs["Metallic"].default_value = 0.10
bl.inputs["Roughness"].default_value = 0.06
bl.inputs["Specular IOR Level"].default_value = 0.25
bl.inputs["Coat Weight"].default_value = 0.55
bl.inputs["Coat Roughness"].default_value = 0.04
tcoord = ln.new("ShaderNodeTexCoord")
wave = ln.new("ShaderNodeTexWave")
wave.wave_type = "RINGS"
wave.rings_direction = "Z"
wave.inputs["Scale"].default_value = 5.5
wave.inputs["Distortion"].default_value = 1.2
bump = ln.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.045
bump.inputs["Distance"].default_value = 0.04
ll.new(tcoord.outputs["Object"], wave.inputs["Vector"])
ll.new(wave.outputs["Fac"], bump.inputs["Height"])
ll.new(bump.outputs["Normal"], bl.inputs["Normal"])

bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=3.10, depth=0.06, location=(0, 0, LAKE_Z - 0.03))
ob_lake = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_lake.data.materials.append(m_lake)

# Brushed-gold luxury fountain basin launcher pedestal at lake center!
m_gold = bpy.data.materials.new("FountainGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

bpy.ops.mesh.primitive_torus_add(major_radius=2.28, minor_radius=0.026, major_segments=120, minor_segments=18, location=(0, 0, LAKE_Z + 0.01))
ob_rim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_rim.data.materials.append(m_gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.22, depth=0.14, location=(0, 0, LAKE_Z + 0.06))
ob_noz = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_noz.data.materials.append(m_gold)
bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.024, major_segments=48, minor_segments=16, location=(0, 0, LAKE_Z + 0.13))
ob_nrim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_nrim.data.materials.append(m_gold)

# Glowing launcher core orb inside nozzle
m_core = bpy.data.materials.new("NozzleCore")
m_core.use_nodes = True
b_core = m_core.node_tree.nodes["Principled BSDF"]
b_core.inputs["Base Color"].default_value = (1.00, 0.88, 0.46, 1.0)
b_core.inputs["Emission Color"].default_value = (1.00, 0.84, 0.38, 1.0)
b_core.inputs["Emission Strength"].default_value = 2.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.12, location=(0, 0, LAKE_Z + 0.12))
ob_core = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_core.data.materials.append(m_core)

# 945 Native Cycles Mesh-to-Points Jewel Firework Sparks & Rockets!
m_sp = bpy.data.materials.new("FireworkSparks")
m_sp.use_nodes = True
sn, sl = m_sp.node_tree.nodes, m_sp.node_tree.links
bs = sn["Principled BSDF"]
bs.inputs["Roughness"].default_value = 0.08
bs.inputs["Metallic"].default_value = 0.15
bs.inputs["Coat Weight"].default_value = 0.90
a_col = sn.new("ShaderNodeAttribute"); a_col.attribute_name = "col"
a_em = sn.new("ShaderNodeAttribute"); a_em.attribute_name = "emit"
sl.new(a_col.outputs["Color"], bs.inputs["Base Color"])
sl.new(a_col.outputs["Color"], bs.inputs["Emission Color"])
sl.new(a_em.outputs["Fac"], bs.inputs["Emission Strength"])

mesh_sp = bpy.data.meshes.new("FireworkCloud")
mesh_sp.from_pydata(pos[0].tolist(), [], [])
mesh_sp.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_sp.attributes.new("emit", "FLOAT", "POINT")
mesh_sp.attributes.new("rad", "FLOAT", "POINT")
ob_sp = bpy.data.objects.new("FireworkCloud", mesh_sp)
sc.collection.objects.link(ob_sp)

col_flat = np.ones((N_PTS, 4), dtype=np.float32)
col_flat[:, :3] = pt_rgb
mesh_sp.attributes["col"].data.foreach_set("color", col_flat.ravel())

gn = ob_sp.modifiers.new("SparkPoints", "NODES")
ng = bpy.data.node_groups.new("SparkPointsGN", "GeometryNodeTree")
gn.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput")
no = ng.nodes.new("NodeGroupOutput")
m2p = ng.nodes.new("GeometryNodeMeshToPoints")
rad_in = ng.nodes.new("GeometryNodeInputNamedAttribute")
rad_in.data_type = "FLOAT"
rad_in.inputs["Name"].default_value = "rad"
smat = ng.nodes.new("GeometryNodeSetMaterial")
smat.inputs["Material"].default_value = m_sp
ng.links.new(ni.outputs["Geometry"], m2p.inputs["Mesh"])
ng.links.new(rad_in.outputs["Attribute"], m2p.inputs["Radius"])
ng.links.new(m2p.outputs["Points"], smat.inputs["Geometry"])
ng.links.new(smat.outputs["Geometry"], no.inputs["Geometry"])

# Subtle warm fountain rim accent light (keeps night sky pitch-black while lighting brushed-gold pedestal!)
l_d = bpy.data.lights.new("Key", "AREA")
l_d.energy = 110; l_d.size = 3.2; l_d.color = (1.0, 0.90, 0.72)
l_o = bpy.data.objects.new("Key", l_d)
sc.collection.objects.link(l_o)
l_o.location = (2.6, -4.6, 2.2)
l_o.rotation_euler = (Vector((0, 0, LAKE_Z)) - l_o.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    mesh_sp.vertices.foreach_set("co", pos[f].ravel())
    mesh_sp.attributes["rad"].data.foreach_set("value", rad[f])
    mesh_sp.attributes["emit"].data.foreach_set("value", emit[f])
    mesh_sp.update()
    b_core.inputs["Emission Strength"].default_value = 1.6 + 6.0 * float(lake_glow[f])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
