"""Blender 4.5 Cycles OptiX scene for fractal/ — 1 -> 1,024 3D Crystal Sierpiński Tetrahedron Fractal!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
pos = d["pos"]            # (F, 1024, 3)
scl = d["scl"]            # (F, 1024)
emit = d["emit"]          # (F, 1024)
rgb_f = d["rgb_f"]        # (F, 1024, 3)
spin_z = d["spin_z"]      # (F,)
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(pos)
N_MAX = pos.shape[1]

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
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 5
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
sc.view_settings.exposure = 0.08

# Velvety deep-cosmos obsidian sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.005, 0.014, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.58
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Monumental 20° Elevated Sculpture Framing — entire rotating 3D Sierpiński Pyramid cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.85, 3.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.52)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.2, -5.0, 5.8), 235.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 2.8, 4.2), 170.0, 3.0, (0.42, 0.84, 1.00)),
    ("RimR", (5.0,  2.8, 3.6), 165.0, 2.8, (1.00, 0.68, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Sleek brushed-gold pedestal ring floating calmly beneath the pyramid (ZERO horizon band!)
m_gold = bpy.data.materials.new("FractalGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15
bpy.ops.mesh.primitive_torus_add(major_radius=1.98, minor_radius=0.024, major_segments=120, minor_segments=18, location=(0.0, 0.0, -0.78))
halo = bpy.context.active_object; bpy.ops.object.shade_smooth(); halo.data.materials.append(m_gold)

# Single Beveled Unit Regular Tetrahedron Prototype (pure bmesh, exact matching UNIT_V corners!)
S89 = math.sqrt(8.0 / 9.0)
S29 = math.sqrt(2.0 / 9.0)
S23 = math.sqrt(2.0 / 3.0)
bm_t = bmesh.new()
v0 = bm_t.verts.new((0.0,   0.0,   1.0))
v1 = bm_t.verts.new((S89,   0.0,  -1.0 / 3.0))
v2 = bm_t.verts.new((-S29,  S23,  -1.0 / 3.0))
v3 = bm_t.verts.new((-S29, -S23,  -1.0 / 3.0))
bm_t.faces.new((v0, v1, v2))
bm_t.faces.new((v0, v2, v3))
bm_t.faces.new((v0, v3, v1))
bm_t.faces.new((v1, v3, v2))
bmesh.ops.bevel(bm_t, geom=bm_t.edges[:], offset=0.045, segments=2, affect="EDGES")
me_proto = bpy.data.meshes.new("TetraProto"); bm_t.to_mesh(me_proto); bm_t.free()
ob_proto = bpy.data.objects.new("TetraProto", me_proto)

# Glossy Crystal Jewel Shader with per-instance RGB & emission!
m_tet = bpy.data.materials.new("FractalCrystal")
m_tet.use_nodes = True
tn, tl = m_tet.node_tree.nodes, m_tet.node_tree.links
tbs = tn["Principled BSDF"]
tbs.inputs["Metallic"].default_value = 0.24
tbs.inputs["Roughness"].default_value = 0.06
tbs.inputs["Transmission Weight"].default_value = 0.16
tbs.inputs["Coat Weight"].default_value = 1.0
na_c = tn.new("ShaderNodeAttribute"); na_c.attribute_name = "col"; na_c.attribute_type = "INSTANCER"
na_e = tn.new("ShaderNodeAttribute"); na_e.attribute_name = "emit"; na_e.attribute_type = "INSTANCER"
tl.new(na_c.outputs["Color"], tbs.inputs["Base Color"])
tl.new(na_c.outputs["Color"], tbs.inputs["Emission Color"])
tl.new(na_e.outputs["Fac"], tbs.inputs["Emission Strength"])
ob_proto.data.materials.append(m_tet)

# Geometry Nodes Instancer for up to 1,024 synchronized rotating 3D crystal tetrahedra!
me_pts = bpy.data.meshes.new("FractalPts")
me_pts.from_pydata([(0.0, 0.0, 0.0)] * N_MAX, [], [])
me_pts.attributes.new("col", "FLOAT_COLOR", "POINT")
me_pts.attributes.new("emit", "FLOAT", "POINT")
me_pts.attributes.new("scl", "FLOAT_VECTOR", "POINT")
me_pts.attributes.new("rot", "FLOAT_VECTOR", "POINT")
ob_pts = bpy.data.objects.new("FractalPts", me_pts); sc.collection.objects.link(ob_pts)

mod = ob_pts.modifiers.new("GN", "NODES")
nt = bpy.data.node_groups.new("NT_Fractal", "GeometryNodeTree")
mod.node_group = nt
nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
noi = nt.nodes.new("GeometryNodeObjectInfo"); noi.inputs["Object"].default_value = ob_proto
nscl = nt.nodes.new("GeometryNodeInputNamedAttribute"); nscl.data_type = "FLOAT_VECTOR"; nscl.inputs["Name"].default_value = "scl"
nrot = nt.nodes.new("GeometryNodeInputNamedAttribute"); nrot.data_type = "FLOAT_VECTOR"; nrot.inputs["Name"].default_value = "rot"
niop = nt.nodes.new("GeometryNodeInstanceOnPoints")
nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt.links.new(nm2p.outputs["Points"], niop.inputs["Points"])
nt.links.new(noi.outputs["Geometry"], niop.inputs["Instance"])
nt.links.new(nrot.outputs["Attribute"], niop.inputs["Rotation"])
nt.links.new(nscl.outputs["Attribute"], niop.inputs["Scale"])
nt.links.new(niop.outputs["Instances"], no.inputs[0])

# Celebration Golden Sparks Cloud (240 spheres!)
m_sp = bpy.data.materials.new("FractalSparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.38, 1.0)
bsp.inputs["Emission Strength"].default_value = 5.4
me_s = bpy.data.meshes.new("SparksCloud")
me_s.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
me_s.attributes.new("rad", "FLOAT", "POINT")
ob_s = bpy.data.objects.new("SparksCloud", me_s); sc.collection.objects.link(ob_s)
mod_s = ob_s.modifiers.new("GN", "NODES")
nt_s = bpy.data.node_groups.new("NT_Sparks", "GeometryNodeTree")
mod_s.node_group = nt_s
nt_s.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_s.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni2, no2 = nt_s.nodes.new("NodeGroupInput"), nt_s.nodes.new("NodeGroupOutput")
nm2p2 = nt_s.nodes.new("GeometryNodeMeshToPoints")
nrad2 = nt_s.nodes.new("GeometryNodeInputNamedAttribute"); nrad2.data_type = "FLOAT"; nrad2.inputs["Name"].default_value = "rad"
nsm2 = nt_s.nodes.new("GeometryNodeSetMaterial"); nsm2.inputs["Material"].default_value = m_sp
nt_s.links.new(ni2.outputs[0], nm2p2.inputs["Mesh"])
nt_s.links.new(nrad2.outputs["Attribute"], nm2p2.inputs["Radius"])
nt_s.links.new(nm2p2.outputs["Points"], nsm2.inputs["Geometry"])
nt_s.links.new(nsm2.outputs["Geometry"], no2.inputs[0])

rgba_buf = np.ones((N_MAX, 4), dtype=np.float32)
rot_buf = np.zeros((N_MAX, 3), dtype=np.float32)
scl_buf = np.zeros((N_MAX, 3), dtype=np.float32)

for f in frame_list:
    sc.frame_set(f)
    me_pts.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    ss = scl[f].astype(np.float32)
    scl_buf[:, 0] = ss
    scl_buf[:, 1] = ss
    scl_buf[:, 2] = ss
    me_pts.attributes["scl"].data.foreach_set("vector", scl_buf.ravel())

    rot_buf[:, 2] = float(spin_z[f])
    me_pts.attributes["rot"].data.foreach_set("vector", rot_buf.ravel())

    rgba_buf[:, :3] = rgb_f[f]
    me_pts.attributes["col"].data.foreach_set("color", rgba_buf.ravel())
    me_pts.attributes["emit"].data.foreach_set("value", emit[f].astype(np.float32))
    me_pts.update()

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
