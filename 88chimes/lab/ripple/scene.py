"""Blender 4.5 Cycles OptiX scene for ripple/ — 3-Source Standing-Wave Crystal Interference Pool!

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
pil_xy = d["pil_xy"]
src_xy = d["src_xy"]
pil_h = d["pil_h"]
pil_rgb = d["pil_rgb"]
pil_emit = d["pil_emit"]
src_z = d["src_z"]
src_emit = d["src_emit"]
TOTAL = len(pil_h)
N_PIL = len(pil_xy)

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

# Velvety deep-ocean midnight gallery + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.003, 0.006, 0.016, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.54
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Elevated 50° Pool Gallery Framing — entire 2.15-radius circular brushed-gold pool cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -7.85, 9.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.55)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -4.8, 7.6), 225.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 3.0, 5.2), 165.0, 3.0, (0.36, 0.86, 1.00)),
    ("RimR", (5.0,  3.0, 4.8), 160.0, 2.8, (1.00, 0.78, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Circular Brushed-Gold Pool Basin Rim & Dark Obsidian Base Disc!
m_gold = bpy.data.materials.new("PoolGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

bpy.ops.mesh.primitive_torus_add(major_radius=2.14, minor_radius=0.052, major_segments=128, minor_segments=22, location=(0, 0, 0.04))
rim = bpy.context.active_object; bpy.ops.object.shade_smooth(); rim.data.materials.append(m_gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.12, depth=0.14, location=(0, 0, -0.07))
base = bpy.context.active_object; bpy.ops.object.shade_smooth()
m_base = bpy.data.materials.new("PoolObsidian")
m_base.use_nodes = True
bb = m_base.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.005, 0.007, 0.016, 1.0)
bb.inputs["Metallic"].default_value = 0.16
bb.inputs["Roughness"].default_value = 0.20
base.data.materials.append(m_base)

# 3 Floating Golden Harmonic Wave Emitter Pearls hovering above the 3 equilateral interference sources!
src_obs = []
src_bsdfs = []
for s_i in range(3):
    ms = bpy.data.materials.new(f"SourceMat_{s_i}")
    ms.use_nodes = True
    bs = ms.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (1.00, 0.90, 0.56, 1.0)
    bs.inputs["Metallic"].default_value = 0.35
    bs.inputs["Roughness"].default_value = 0.04
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = (1.00, 0.86, 0.42, 1.0)
    bs.inputs["Emission Strength"].default_value = 0.5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.115, location=(float(src_xy[s_i, 0]), float(src_xy[s_i, 1]), 0.8))
    ob_sr = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_sr.data.materials.append(ms)
    src_obs.append(ob_sr)
    src_bsdfs.append(bs)

# Beveled Crystal Column Prototype (pure bmesh, anchored Z in [0, 1]!)
bm_p = bmesh.new()
bmesh.ops.create_cube(bm_p, size=1.0)
bmesh.ops.scale(bm_p, vec=(0.145, 0.145, 1.0), verts=bm_p.verts)
for v in bm_p.verts:
    v.co.z += 0.5
bmesh.ops.bevel(bm_p, geom=bm_p.edges[:], offset=0.018, segments=2, affect="EDGES")
me_proto = bpy.data.meshes.new("PillarProto"); bm_p.to_mesh(me_proto); bm_p.free()
ob_proto = bpy.data.objects.new("PillarProto", me_proto)

m_pil = bpy.data.materials.new("WaveCrystal")
m_pil.use_nodes = True
pn, pl = m_pil.node_tree.nodes, m_pil.node_tree.links
pbs = pn["Principled BSDF"]
pbs.inputs["Metallic"].default_value = 0.18
pbs.inputs["Roughness"].default_value = 0.06
pbs.inputs["Transmission Weight"].default_value = 0.16
pbs.inputs["Coat Weight"].default_value = 1.0
na_c = pn.new("ShaderNodeAttribute"); na_c.attribute_name = "col"; na_c.attribute_type = "INSTANCER"
na_e = pn.new("ShaderNodeAttribute"); na_e.attribute_name = "emit"; na_e.attribute_type = "INSTANCER"
pl.new(na_c.outputs["Color"], pbs.inputs["Base Color"])
pl.new(na_c.outputs["Color"], pbs.inputs["Emission Color"])
pl.new(na_e.outputs["Fac"], pbs.inputs["Emission Strength"])
ob_proto.data.materials.append(m_pil)

# Geometry Nodes Instancer for all 317 oscillating wave pillars!
me_pts = bpy.data.meshes.new("WavePts")
me_pts.from_pydata([(float(pil_xy[i, 0]), float(pil_xy[i, 1]), 0.0) for i in range(N_PIL)], [], [])
me_pts.attributes.new("col", "FLOAT_COLOR", "POINT")
me_pts.attributes.new("emit", "FLOAT", "POINT")
me_pts.attributes.new("scl", "FLOAT_VECTOR", "POINT")
ob_pts = bpy.data.objects.new("WavePts", me_pts); sc.collection.objects.link(ob_pts)

mod = ob_pts.modifiers.new("GN", "NODES")
nt = bpy.data.node_groups.new("NT_WavePool", "GeometryNodeTree")
mod.node_group = nt
nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
noi = nt.nodes.new("GeometryNodeObjectInfo"); noi.inputs["Object"].default_value = ob_proto
nscl = nt.nodes.new("GeometryNodeInputNamedAttribute"); nscl.data_type = "FLOAT_VECTOR"; nscl.inputs["Name"].default_value = "scl"
niop = nt.nodes.new("GeometryNodeInstanceOnPoints")
nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt.links.new(nm2p.outputs["Points"], niop.inputs["Points"])
nt.links.new(noi.outputs["Geometry"], niop.inputs["Instance"])
nt.links.new(nscl.outputs["Attribute"], niop.inputs["Scale"])
nt.links.new(niop.outputs["Instances"], no.inputs[0])

rgba_buf = np.ones((N_PIL, 4), dtype=np.float32)
scl_buf = np.ones((N_PIL, 3), dtype=np.float32)

for f in frame_list:
    sc.frame_set(f)
    scl_buf[:, 2] = pil_h[f].astype(np.float32)
    me_pts.attributes["scl"].data.foreach_set("vector", scl_buf.ravel())
    rgba_buf[:, :3] = pil_rgb[f]
    me_pts.attributes["col"].data.foreach_set("color", rgba_buf.ravel())
    me_pts.attributes["emit"].data.foreach_set("value", pil_emit[f].astype(np.float32))
    me_pts.update()

    for s_i in range(3):
        src_obs[s_i].location = (float(src_xy[s_i, 0]), float(src_xy[s_i, 1]), float(src_z[f, s_i]))
        src_bsdfs[s_i].inputs["Emission Strength"].default_value = float(src_emit[f, s_i])

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
