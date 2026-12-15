"""Blender 4.5 Cycles OptiX scene for aurora/ — 12 Shimmering 3D Crystal Aurora Borealis Ribbons Over Mirror Fjord!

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
pos = d["pos"]          # (F, 1440, 3)
rad = d["rad"]          # (F, 1440)
emit = d["emit"]        # (F, 1440)
pt_rgb = d["pt_rgb"]    # (1440, 3)
LAKE_Z = float(d["lake_z"])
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

# Deep Arctic Polar Night Sky + minimal studio specular
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.004, 0.011, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.22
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
cam_ob.location = (0.0, -11.4, 0.15)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.12)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Glossy Dark Glacial Mirror Fjord (reflects green/cyan/violet northern lights vividly!)
m_lake = bpy.data.materials.new("ArcticLake")
m_lake.use_nodes = True
ln, ll = m_lake.node_tree.nodes, m_lake.node_tree.links
bl = ln["Principled BSDF"]
bl.inputs["Base Color"].default_value = (0.003, 0.007, 0.016, 1.0)
bl.inputs["Metallic"].default_value = 0.12
bl.inputs["Roughness"].default_value = 0.05
bl.inputs["Specular IOR Level"].default_value = 0.28
bl.inputs["Coat Weight"].default_value = 0.65
bl.inputs["Coat Roughness"].default_value = 0.04
tc = ln.new("ShaderNodeTexCoord")
wv = ln.new("ShaderNodeTexWave")
wv.wave_type = "BANDS"; wv.bands_direction = "Y"
wv.inputs["Scale"].default_value = 7.5; wv.inputs["Distortion"].default_value = 1.8
bp = ln.new("ShaderNodeBump")
bp.inputs["Strength"].default_value = 0.032; bp.inputs["Distance"].default_value = 0.03
ll.new(tc.outputs["Object"], wv.inputs["Vector"])
ll.new(wv.outputs["Fac"], bp.inputs["Height"])
ll.new(bp.outputs["Normal"], bl.inputs["Normal"])

m_gold = bpy.data.materials.new("FjordGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.80, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.16, depth=0.05, location=(0, 0, LAKE_Z - 0.03))
ob_l = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_l.data.materials.append(m_lake)
bpy.ops.mesh.primitive_torus_add(major_radius=2.16, minor_radius=0.025, major_segments=120, minor_segments=18, location=(0, 0, LAKE_Z))
ob_r = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_r.data.materials.append(m_gold)

# Sculpted Minimalist Obsidian-Crystal Mountain Silhouette Peaks along far rim of mirror fjord!
m_mtn = bpy.data.materials.new("ObsidianPeak")
m_mtn.use_nodes = True
bm = m_mtn.node_tree.nodes["Principled BSDF"]
bm.inputs["Base Color"].default_value = (0.015, 0.022, 0.038, 1.0)
bm.inputs["Metallic"].default_value = 0.25
bm.inputs["Roughness"].default_value = 0.22
bm.inputs["Coat Weight"].default_value = 0.60
for mx, my, mr, mh in [(-1.25, 1.15, 0.62, 0.82), (-0.42, 1.48, 0.72, 1.02), (0.55, 1.38, 0.68, 0.92), (1.32, 1.10, 0.56, 0.74)]:
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=mr, radius2=0.01, depth=mh, location=(mx, my, LAKE_Z + 0.5 * mh - 0.02))
    ob_m = bpy.context.active_object; ob_m.data.materials.append(m_mtn)

# 1,440 Luminous Aurora Borealis Crystal Filaments (Native Cycles Mesh-to-Points — blazing speed & glow!)
m_au = bpy.data.materials.new("AuroraGlow")
m_au.use_nodes = True
an, al = m_au.node_tree.nodes, m_au.node_tree.links
ba = an["Principled BSDF"]
ba.inputs["Roughness"].default_value = 0.10
a_col = an.new("ShaderNodeAttribute"); a_col.attribute_name = "col"
a_em = an.new("ShaderNodeAttribute"); a_em.attribute_name = "emit"
al.new(a_col.outputs["Color"], ba.inputs["Base Color"])
al.new(a_col.outputs["Color"], ba.inputs["Emission Color"])
al.new(a_em.outputs["Fac"], ba.inputs["Emission Strength"])

mesh_au = bpy.data.meshes.new("AuroraCloud")
mesh_au.from_pydata(pos[0].tolist(), [], [])
mesh_au.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_au.attributes.new("emit", "FLOAT", "POINT")
mesh_au.attributes.new("rad", "FLOAT", "POINT")
ob_au = bpy.data.objects.new("AuroraCloud", mesh_au)
sc.collection.objects.link(ob_au)

col_flat = np.ones((N_PTS, 4), dtype=np.float32)
col_flat[:, :3] = pt_rgb
mesh_au.attributes["col"].data.foreach_set("color", col_flat.ravel())

gn = ob_au.modifiers.new("AuroraPts", "NODES")
ng = bpy.data.node_groups.new("AuroraPtsGN", "GeometryNodeTree")
gn.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
m2p = ng.nodes.new("GeometryNodeMeshToPoints")
rad_in = ng.nodes.new("GeometryNodeInputNamedAttribute"); rad_in.data_type = "FLOAT"; rad_in.inputs["Name"].default_value = "rad"
sm = ng.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = m_au
ng.links.new(ni.outputs["Geometry"], m2p.inputs["Mesh"])
ng.links.new(rad_in.outputs["Attribute"], m2p.inputs["Radius"])
ng.links.new(m2p.outputs["Points"], sm.inputs["Geometry"])
ng.links.new(sm.outputs["Geometry"], no.inputs["Geometry"])

# Subtle cool Arctic moon rim light for brushed gold bezel & mountain silhouettes
ld = bpy.data.lights.new("ArcticRim", "AREA")
ld.energy = 115; ld.size = 3.8; ld.color = (0.76, 0.96, 1.00)
lo = bpy.data.objects.new("ArcticRim", ld)
sc.collection.objects.link(lo)
lo.location = (2.6, -4.8, 2.5)
lo.rotation_euler = (Vector((0, 0, LAKE_Z)) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    mesh_au.vertices.foreach_set("co", pos[f].ravel())
    mesh_au.attributes["rad"].data.foreach_set("value", rad[f])
    mesh_au.attributes["emit"].data.foreach_set("value", emit[f])
    mesh_au.update()
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
