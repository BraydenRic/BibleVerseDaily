"""Blender 4.5 Cycles OptiX scene for mirror/ — 1x -> 64x Iridescent Crystal Kaleidoscope Mandala!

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
pos = d["pos"]              # (F, 1408, 3)
rad = d["rad"]              # (F, 1408)
rgb = d["rgb"]              # (F, 1408, 3)
fold_flash = d["fold_flash"]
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
sc.view_settings.exposure = 0.06

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.005, 0.006, 0.015, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.56
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean gallery bezel framing (zero clipping, generous headroom below HUD!)
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.55, 0.78)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.62)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 4.5), 210.0, 3.0, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, -2.0, 2.2), 160.0, 3.0, (0.50, 0.86, 1.00)),
    ("RimR", (4.8, -2.0, -2.5), 150.0, 2.8, (1.00, 0.66, 0.88)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Brushed-Gold Kaleidoscope Gallery Bezel & Dark Velvet Mirror Disc
m_gold = bpy.data.materials.new("KaleidoGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15
bg.inputs["Emission Color"].default_value = (1.00, 0.82, 0.34, 1.0)
bg.inputs["Emission Strength"].default_value = 0.10

for r_maj, r_min, yp in [(1.98, 0.048, 0.0), (2.09, 0.018, 0.03)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min, major_segments=120, minor_segments=20, location=(0, yp, 0))
    ob = bpy.context.active_object; ob.rotation_euler = (math.pi / 2.0, 0, 0); bpy.ops.object.shade_smooth()
    ob.data.materials.append(m_gold)

bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=1.96, depth=0.10, location=(0.0, 0.34, 0.0))
disc = bpy.context.active_object; disc.rotation_euler = (math.pi / 2.0, 0, 0); bpy.ops.object.shade_smooth()
md = bpy.data.materials.new("KaleidoBack")
md.use_nodes = True
bd = md.node_tree.nodes["Principled BSDF"]
bd.inputs["Base Color"].default_value = (0.005, 0.006, 0.014, 1.0)
bd.inputs["Metallic"].default_value = 0.06
bd.inputs["Roughness"].default_value = 0.10
bd.inputs["Specular IOR Level"].default_value = 0.06
bd.inputs["Coat Weight"].default_value = 0.0
disc.data.materials.append(md)

# Native Cycles Mesh-to-Points Glowing Crystal Kaleidoscope Cloud (1,408 spheres -> blazing fast!)
k_mat = bpy.data.materials.new("KaleidoMat")
k_mat.use_nodes = True
kn, kl = k_mat.node_tree.nodes, k_mat.node_tree.links
kbs = kn["Principled BSDF"]
kbs.inputs["Metallic"].default_value = 0.18
kbs.inputs["Roughness"].default_value = 0.05
kbs.inputs["Coat Weight"].default_value = 1.0
kbs.inputs["Emission Strength"].default_value = 2.6
k_ca = kn.new("ShaderNodeAttribute"); k_ca.attribute_type = "GEOMETRY"; k_ca.attribute_name = "kcol"
kl.new(k_ca.outputs["Color"], kbs.inputs["Base Color"])
kl.new(k_ca.outputs["Color"], kbs.inputs["Emission Color"])

k_me = bpy.data.meshes.new("KaleidoCloud")
k_ob = bpy.data.objects.new("KaleidoCloud", k_me)
sc.collection.objects.link(k_ob)
km = k_ob.modifiers.new("GN", "NODES")
knt = bpy.data.node_groups.new("KaleidoGN", "GeometryNodeTree")
km.node_group = knt
knt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
knt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ki, ko = knt.nodes.new("NodeGroupInput"), knt.nodes.new("NodeGroupOutput")
m2p = knt.nodes.new("GeometryNodeMeshToPoints")
kra = knt.nodes.new("GeometryNodeInputNamedAttribute"); kra.data_type = "FLOAT"; kra.inputs["Name"].default_value = "krad"
ksm = knt.nodes.new("GeometryNodeSetMaterial"); ksm.inputs["Material"].default_value = k_mat
knt.links.new(ki.outputs[0], m2p.inputs["Mesh"])
knt.links.new(kra.outputs["Attribute"], m2p.inputs["Radius"])
knt.links.new(m2p.outputs["Points"], ksm.inputs["Geometry"])
knt.links.new(ksm.outputs["Geometry"], ko.inputs[0])


for f in frame_list:
    fl = float(fold_flash[f])
    bg.inputs["Emission Strength"].default_value = 0.10 + 1.80 * fl
    kbs.inputs["Emission Strength"].default_value = 2.1 + 1.4 * fl

    k_me.clear_geometry()
    k_me.from_pydata(pos[f].tolist(), [], [])
    k_me.attributes.new("krad", "FLOAT", "POINT").data.foreach_set("value", rad[f].astype(np.float32))
    rgba = np.ones((N_PTS, 4), dtype=np.float32)
    rgba[:, :3] = rgb[f]
    k_me.attributes.new("kcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    k_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
