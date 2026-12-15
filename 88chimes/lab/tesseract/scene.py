"""Blender 4.5 Cycles OptiX scene for tesseract/ — 4D Rotating Brushed-Gold & Cyan-Violet Hypercube!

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
edges = d["edges"]  # (32, 2)
v_pos = d["v_pos"]  # (F, 16, 3)
v_rad = d["v_rad"]  # (F, 16)
v_rgb = d["v_rgb"]  # (F, 16, 3)
e_rad = d["e_rad"]  # (F, 32)
e_rgb = d["e_rgb"]  # (F, 32, 3)
N_V = 16
N_E = 32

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
sc.view_settings.exposure = 0.12

# Deep 4th-dimensional cosmic void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.012, 1.0)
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

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.3, 0.42)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.34)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Delicate brushed-gold dimensional observatory bezel framing the 4D hypercube!
m_gold = bpy.data.materials.new("DimGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14
bpy.ops.mesh.primitive_torus_add(major_radius=2.16, minor_radius=0.022, major_segments=120, minor_segments=16, location=(0, 0.45, -0.06))
ob_rim = bpy.context.active_object; ob_rim.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_rim.data.materials.append(m_gold)

# 16 Luminous 4D Vertex Crystal Spheres!
v_obs = []
v_bsdfs = []
for i in range(N_V):
    mv = bpy.data.materials.new(f"Vert_{i}")
    mv.use_nodes = True
    bv = mv.node_tree.nodes["Principled BSDF"]
    bv.inputs["Metallic"].default_value = 0.30
    bv.inputs["Roughness"].default_value = 0.06
    bv.inputs["Coat Weight"].default_value = 1.0
    bv.inputs["Emission Strength"].default_value = 3.8
    v_bsdfs.append(bv)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1.0, location=tuple(v_pos[0, i]))
    ov = bpy.context.active_object; bpy.ops.object.shade_smooth(); ov.data.materials.append(mv)
    v_obs.append(ov)

# 32 Glowing 4D Hypercube Edge Struts!
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.0, depth=1.0, location=(0, 0, -20.0))
cyl_p = bpy.context.active_object; bpy.ops.object.shade_smooth()
cyl_m = cyl_p.data; bpy.data.objects.remove(cyl_p)

e_obs = []
e_bsdfs = []
for e in range(N_E):
    me = bpy.data.materials.new(f"Edge_{e}")
    me.use_nodes = True
    be = me.node_tree.nodes["Principled BSDF"]
    be.inputs["Metallic"].default_value = 0.45
    be.inputs["Roughness"].default_value = 0.10
    be.inputs["Emission Strength"].default_value = 3.2
    e_bsdfs.append(be)
    oe = bpy.data.objects.new(f"Edge_{e}", cyl_m.copy())
    sc.collection.objects.link(oe); oe.data.materials.append(me)
    e_obs.append(oe)

# Sci-fi museum showcase lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.2, -5.0, 3.4), (0, 0, 0), 220, 3.8, (1.00, 0.90, 0.72)),
    ("FillCyan", (-3.4, -4.6, 2.0), (0, 0, 0), 170, 4.0, (0.64, 0.90, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

z_up = Vector((0.0, 0.0, 1.0))

for f in frame_list:
    for i in range(N_V):
        v_obs[i].location = tuple(v_pos[f, i])
        r = float(v_rad[f, i])
        v_obs[i].scale = (r, r, r)
        c = v_rgb[f, i]
        v_bsdfs[i].inputs["Base Color"].default_value = (float(c[0]), float(c[1]), float(c[2]), 1.0)
        v_bsdfs[i].inputs["Emission Color"].default_value = (float(c[0]), float(c[1]), float(c[2]), 1.0)

    for e in range(N_E):
        a, b = int(edges[e, 0]), int(edges[e, 1])
        va = Vector(v_pos[f, a]); vb = Vector(v_pos[f, b])
        diff = vb - va
        L = max(float(diff.length), 1e-4)
        e_obs[e].location = (va + vb) * 0.5
        e_obs[e].rotation_euler = z_up.rotation_difference(diff.normalized()).to_euler()
        re = float(e_rad[f, e])
        e_obs[e].scale = (re, re, L)
        ce = e_rgb[f, e]
        e_bsdfs[e].inputs["Base Color"].default_value = (float(ce[0]), float(ce[1]), float(ce[2]), 1.0)
        e_bsdfs[e].inputs["Emission Color"].default_value = (float(ce[0]), float(ce[1]), float(ce[2]), 1.0)

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
