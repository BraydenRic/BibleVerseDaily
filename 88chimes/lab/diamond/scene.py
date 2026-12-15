"""Blender 4.5 Cycles OptiX scene for diamond/ — Milestone #75: Coal to 50,000 ATM Brilliant-Cut Crystal Diamond!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
pos = d["pos"]              # (F, 240, 3)
rgb = d["rgb"]              # (F, 240, 3)
rad = d["rad"]              # (F, 240)
emit = d["emit"]            # (F, 240)
ring_scale = d["ring_scale"]# (F,)
core_scale = d["core_scale"]# (F,)
dia_yaw = d["dia_yaw"]      # (F,)
N = pos.shape[1]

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
sc.cycles.transmission_bounces = 5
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

# Pitch-dark royal jewelry vault + crisp studio HDRI reflections!
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.009, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.65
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
cam_ob.location = (0.0, -10.8, 0.45)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.34)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Compressing Brushed-Gold Hydraulic Pressure Ring!
m_gold = bpy.data.materials.new("HydraulicGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

bpy.ops.mesh.primitive_torus_add(major_radius=2.14, minor_radius=0.036, major_segments=120, minor_segments=18, location=(0, 0, -0.04))
ob_ring = bpy.context.active_object; ob_ring.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_ring.data.materials.append(m_gold)

# Solid Sculpted Faceted 3D Round Brilliant-Cut Crystal Diamond Core (blooms inside the 240 lattice facets at 50,000 ATM!)
def make_brilliant_diamond_mesh():
    bm = bmesh.new()
    NS = 16
    v_culet = bm.verts.new((0.0, 0.0, -1.22))
    v_top_c = bm.verts.new((0.0, 0.0,  0.76))
    r_girdle = [bm.verts.new((1.22 * math.cos(2*math.pi*k/NS), 1.22 * math.sin(2*math.pi*k/NS), 0.30)) for k in range(NS)]
    r_table  = [bm.verts.new((0.66 * math.cos(2*math.pi*k/NS), 0.66 * math.sin(2*math.pi*k/NS), 0.76)) for k in range(NS)]
    for k in range(NS):
        k2 = (k + 1) % NS
        bm.faces.new((v_culet, r_girdle[k2], r_girdle[k]))
        bm.faces.new((r_girdle[k], r_girdle[k2], r_table[k2], r_table[k]))
        bm.faces.new((v_top_c, r_table[k], r_table[k2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("BrilliantCoreMesh")
    bm.to_mesh(m); bm.free()
    return m


m_core = bpy.data.materials.new("BrilliantDiamondCore")
m_core.use_nodes = True
bc = m_core.node_tree.nodes["Principled BSDF"]
bc.inputs["Base Color"].default_value = (0.90, 0.97, 1.00, 1.0)
bc.inputs["Metallic"].default_value = 0.05
bc.inputs["Roughness"].default_value = 0.02
bc.inputs["Transmission Weight"].default_value = 0.94
bc.inputs["IOR"].default_value = 2.417  # REAL DIAMOND REFRACTIVE INDEX (2.417)!!
bc.inputs["Coat Weight"].default_value = 1.0
bc.inputs["Emission Color"].default_value = (0.72, 0.94, 1.00, 1.0)
bc.inputs["Emission Strength"].default_value = 0.45

ob_core = bpy.data.objects.new("BrilliantCore", make_brilliant_diamond_mesh())
sc.collection.objects.link(ob_core)
ob_core.data.materials.append(m_core)

# 240 Faceted Carbon-to-Magma-to-Diamond Crystal Lattice Shards (GN Instance on Points!)
m_sh = bpy.data.materials.new("CarbonDiamondShards")
m_sh.use_nodes = True
sn, sl = m_sh.node_tree.nodes, m_sh.node_tree.links
bs = sn["Principled BSDF"]
bs.inputs["Metallic"].default_value = 0.25
bs.inputs["Roughness"].default_value = 0.08
bs.inputs["Coat Weight"].default_value = 1.0
ac = sn.new("ShaderNodeAttribute"); ac.attribute_name = "col"; ac.attribute_type = "INSTANCER"
ae = sn.new("ShaderNodeAttribute"); ae.attribute_name = "emit"; ae.attribute_type = "INSTANCER"
sl.new(ac.outputs["Color"], bs.inputs["Base Color"])
sl.new(ac.outputs["Color"], bs.inputs["Emission Color"])
sl.new(ae.outputs["Fac"], bs.inputs["Emission Strength"])

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, -20.0))
proto = bpy.context.active_object
proto.data.materials.append(m_sh)
proto.hide_render = True; proto.hide_viewport = True

mesh_d = bpy.data.meshes.new("DiamondPts")
mesh_d.from_pydata(pos[0].tolist(), [], [])
mesh_d.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_d.attributes.new("emit", "FLOAT", "POINT")
mesh_d.attributes.new("rad", "FLOAT", "POINT")
ob_d = bpy.data.objects.new("DiamondPts", mesh_d)
sc.collection.objects.link(ob_d)

gn = ob_d.modifiers.new("DiaInst", "NODES")
ng = bpy.data.node_groups.new("DiaInstGN", "GeometryNodeTree")
gn.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
oinf = ng.nodes.new("GeometryNodeObjectInfo"); oinf.inputs["Object"].default_value = proto
rin = ng.nodes.new("GeometryNodeInputNamedAttribute"); rin.data_type = "FLOAT"; rin.inputs["Name"].default_value = "rad"
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
ng.links.new(ni.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oinf.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(rin.outputs["Attribute"], iop.inputs["Scale"])
ng.links.new(iop.outputs["Instances"], no.inputs["Geometry"])

# High-contrast jewelry diamond fire lighting (warm gold + glacial cyan + prism violet rim!)
for name, loc, tgt, energy, sz, col in [
    ("KeyDiamond", ( 3.4, -5.0, 3.8), (0, 0, 0), 320, 3.2, (1.00, 0.96, 0.90)),
    ("FireCyan",   (-3.6, -4.4, 2.2), (0, 0, 0), 210, 3.6, (0.60, 0.90, 1.00)),
    ("FireRose",   ( 0.0,  4.8, 3.0), (0, 0, 0), 220, 4.0, (0.98, 0.78, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

col_buf = np.ones((N, 4), dtype=np.float32)

for f in frame_list:
    rs = float(ring_scale[f])
    ob_ring.scale = (rs, rs, rs)

    cs = float(core_scale[f])
    if cs <= 0.01:
        ob_core.scale = (0.0001, 0.0001, 0.0001)
    else:
        ob_core.scale = (cs, cs, cs)
        ob_core.rotation_euler = (math.radians(14.0), 0.0, float(dia_yaw[f]))

    mesh_d.vertices.foreach_set("co", pos[f].ravel())
    col_buf[:, :3] = rgb[f]
    mesh_d.attributes["col"].data.foreach_set("color", col_buf.ravel())
    mesh_d.attributes["rad"].data.foreach_set("value", rad[f])
    mesh_d.attributes["emit"].data.foreach_set("value", emit[f])
    mesh_d.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
