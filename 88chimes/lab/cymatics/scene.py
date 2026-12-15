"""Blender 4.5 Cycles OptiX scene for cymatics/ — 3D Luxury Golden Chladni Acoustic Resonance Plate!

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
pos = d["pos"]              # (F, 1600, 3)
rad = d["rad"]              # (F, 1600)
grain_rgb = d["grain_rgb"]  # (1600, 3)
emit = d["emit"]            # (F, 1600)
plate_glow = d["plate_glow"]
TOTAL = len(pos)
N_GRAINS = pos.shape[1]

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

# Velvety acoustic laboratory pitch-obsidian sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.005, 0.012, 1.0)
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

# Steep 62° Gallery Acoustic Plate Angle — crystal-clear view of sacred geometry Chladni patterns + 3D sand hops!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -5.35, 9.55)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.55)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -4.5, 8.0), 220.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 3.0, 5.5), 160.0, 3.0, (0.48, 0.84, 1.00)),
    ("RimR", (5.0,  3.0, 5.0), 160.0, 2.8, (1.00, 0.76, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Square Matte-Obsidian Chladni Acoustic Resonance Plate (3.44 x 3.44, ZERO specular blowout!)
bm_p = bmesh.new()
bmesh.ops.create_cube(bm_p, size=1.0)
bmesh.ops.scale(bm_p, vec=(3.44, 3.44, 0.14), verts=bm_p.verts)
bmesh.ops.bevel(bm_p, geom=bm_p.edges[:], offset=0.04, segments=3, affect="EDGES")
me_p = bpy.data.meshes.new("ChladniPlate"); bm_p.to_mesh(me_p); bm_p.free()
ob_p = bpy.data.objects.new("ChladniPlate", me_p); sc.collection.objects.link(ob_p)
ob_p.location = (0.0, 0.0, -0.07)

m_plate = bpy.data.materials.new("ObsidianAcousticPlate")
m_plate.use_nodes = True
bp = m_plate.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.008, 0.009, 0.016, 1.0)
bp.inputs["Metallic"].default_value = 0.18
bp.inputs["Roughness"].default_value = 0.22
bp.inputs["Specular IOR Level"].default_value = 0.18
ob_p.data.materials.append(m_plate)

# Brushed-Gold Square Chladni Acoustic Rim Frame & 4 Corner Brass Tuning Knobs + Center Driver Pin!
m_gold = bpy.data.materials.new("ChladniGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15
bg.inputs["Emission Color"].default_value = (1.00, 0.82, 0.34, 1.0)
bg.inputs["Emission Strength"].default_value = 0.12

R_F = 1.74
for (p0, p1) in [
    ((-R_F, -R_F, 0.01), (R_F, -R_F, 0.01)),
    ((R_F, -R_F, 0.01),  (R_F,  R_F, 0.01)),
    ((R_F,  R_F, 0.01),  (-R_F, R_F, 0.01)),
    ((-R_F, R_F, 0.01),  (-R_F, -R_F, 0.01)),
]:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.042, depth=dv.length + 0.05, location=(v0 + v1) * 0.5)
    ed = bpy.context.active_object; ed.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.shade_smooth(); ed.data.materials.append(m_gold)

for sx in (-R_F, R_F):
    for sy in (-R_F, R_F):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.088, depth=0.14, location=(sx, sy, 0.02))
        knob = bpy.context.active_object; bpy.ops.object.shade_smooth(); knob.data.materials.append(m_gold)

# Center Brushed-Gold Acoustic Transducer Stud (pulsing softly with frequency resonance!)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.075, depth=0.06, location=(0.0, 0.0, 0.015))
pin = bpy.context.active_object; bpy.ops.object.shade_smooth(); pin.data.materials.append(m_gold)

# 1,600 Sparkling Golden-Champagne Chladni Crystal Sand Grains (Native Cycles Mesh-to-Points!)
m_gr = bpy.data.materials.new("ChladniGoldSand")
m_gr.use_nodes = True
gn, gl = m_gr.node_tree.nodes, m_gr.node_tree.links
gbs = gn["Principled BSDF"]
gbs.inputs["Metallic"].default_value = 0.25
gbs.inputs["Roughness"].default_value = 0.08
gbs.inputs["Coat Weight"].default_value = 1.0
na_col = gn.new("ShaderNodeAttribute"); na_col.attribute_name = "col"
na_em = gn.new("ShaderNodeAttribute"); na_em.attribute_name = "emit"
gl.new(na_col.outputs["Color"], gbs.inputs["Base Color"])
gl.new(na_col.outputs["Color"], gbs.inputs["Emission Color"])
gl.new(na_em.outputs["Fac"], gbs.inputs["Emission Strength"])

me_s = bpy.data.meshes.new("SandCloud")
me_s.from_pydata([(0.0, 0.0, 0.02)] * N_GRAINS, [], [])
me_s.attributes.new("rad", "FLOAT", "POINT")
me_s.attributes.new("col", "FLOAT_COLOR", "POINT")
me_s.attributes.new("emit", "FLOAT", "POINT")
ob_s = bpy.data.objects.new("SandCloud", me_s); sc.collection.objects.link(ob_s)
mod_s = ob_s.modifiers.new("GN", "NODES")
nt_s = bpy.data.node_groups.new("NT_Chladni", "GeometryNodeTree")
mod_s.node_group = nt_s
nt_s.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_s.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt_s.nodes.new("NodeGroupInput"), nt_s.nodes.new("NodeGroupOutput")
nm2p = nt_s.nodes.new("GeometryNodeMeshToPoints")
nrad = nt_s.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
nsm = nt_s.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m_gr
nt_s.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt_s.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
nt_s.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
nt_s.links.new(nsm.outputs["Geometry"], no.inputs[0])

rgba = np.ones((N_GRAINS, 4), dtype=np.float32)
rgba[:, :3] = grain_rgb
me_s.attributes["col"].data.foreach_set("color", rgba.ravel())

for f in frame_list:
    sc.frame_set(f)
    me_s.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", rad[f].astype(np.float32))
    me_s.attributes["emit"].data.foreach_set("value", emit[f].astype(np.float32))
    me_s.update()

    bg.inputs["Emission Strength"].default_value = 0.10 + 0.45 * float(plate_glow[f])

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
