"""Blender 4.5 Cycles OptiX scene for lightning/ — Brushed-Gold Tesla Coil Plasma Chamber!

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
TOP_Z = float(d["top_z"])
BOT_Z = float(d["bot_z"])
seg_p0 = d["seg_p0"]              # (N, 3)
seg_p1 = d["seg_p1"]              # (N, 3)
seg_prog = d["seg_prog"]          # (F, N)
seg_rad = d["seg_rad"]            # (F, N)
seg_emit = d["seg_emit"]          # (F, N)
seg_gold_mix = d["seg_gold_mix"]  # (F, N)
orb_glow = d["orb_glow"]          # (F,)
N_SEG = len(seg_p0)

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

# Pitch-dark storm-midnight laboratory void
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
cam_ob.location = (0.0, -11.4, 0.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.14)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Brushed Gold Tesla Toroids + Glowing Collector Core
m_gold = bpy.data.materials.new("TeslaGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_core = bpy.data.materials.new("TeslaCore")
m_core.use_nodes = True
bc = m_core.node_tree.nodes["Principled BSDF"]
bc.inputs["Base Color"].default_value = (0.45, 0.92, 1.00, 1.0)
bc.inputs["Emission Color"].default_value = (0.36, 0.88, 1.00, 1.0)
bc.inputs["Emission Strength"].default_value = 3.5

# Top Emitter Tesla Toroid (safely below HUD!) & Bottom Ground Collector Pedestal!
bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.078, major_segments=64, minor_segments=20, location=(0, 0, TOP_Z + 0.08))
ob_t1 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_t1.data.materials.append(m_gold)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.14, location=(0, 0, TOP_Z))
ob_c1 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_c1.data.materials.append(m_core)

bpy.ops.mesh.primitive_torus_add(major_radius=0.44, minor_radius=0.088, major_segments=64, minor_segments=20, location=(0, 0, BOT_Z - 0.12))
ob_t2 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_t2.data.materials.append(m_gold)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.17, location=(0, 0, BOT_Z))
ob_c2 = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_c2.data.materials.append(m_core)

# Sleek brushed-gold outer plasma cage framing the discharge gap!
bpy.ops.mesh.primitive_torus_add(major_radius=1.96, minor_radius=0.020, major_segments=96, minor_segments=14, location=(0, 0, TOP_Z + 0.08))
bpy.context.active_object.data.materials.append(m_gold)
bpy.ops.mesh.primitive_torus_add(major_radius=1.96, minor_radius=0.020, major_segments=96, minor_segments=14, location=(0, 0, BOT_Z - 0.12))
bpy.context.active_object.data.materials.append(m_gold)

# Shared cylinder mesh for all lightning plasma segments (individual material per segment for blazing return stroke!)
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=1.0, depth=1.0, location=(0, 0, -20.0))
cyl_proto = bpy.context.active_object; bpy.ops.object.shade_smooth()
cyl_mesh = cyl_proto.data; bpy.data.objects.remove(cyl_proto)

seg_obs = []
seg_bsdfs = []
z_up = Vector((0.0, 0.0, 1.0))
seg_rots = []
seg_lens = []
for i in range(N_SEG):
    va = Vector(seg_p0[i]); vb = Vector(seg_p1[i])
    diff = vb - va
    L = max(float(diff.length), 1e-4)
    rot = z_up.rotation_difference(diff.normalized()).to_euler()
    seg_rots.append(rot); seg_lens.append(L)

    ms = bpy.data.materials.new(f"Bolt_{i}")
    ms.use_nodes = True
    bs = ms.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.28, 0.88, 1.00, 1.0)
    bs.inputs["Emission Color"].default_value = (0.28, 0.88, 1.00, 1.0)
    bs.inputs["Emission Strength"].default_value = 0.0
    seg_bsdfs.append(bs)

    ob = bpy.data.objects.new(f"Bolt_{i}", cyl_mesh.copy())
    sc.collection.objects.link(ob)
    ob.data.materials.append(ms)
    ob.rotation_euler = rot
    seg_obs.append(ob)

# Tesla laboratory rim lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.2, -5.0, 3.0), (0, 0, -0.2), 200, 3.6, (1.00, 0.90, 0.72)),
    ("FillCyan", (-3.4, -4.4, 1.6), (0, 0, -0.2), 160, 4.0, (0.62, 0.88, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

COL_CYAN = np.array([0.24, 0.86, 1.00], dtype=np.float32)
COL_GOLD = np.array([1.00, 0.88, 0.42], dtype=np.float32)

for f in frame_list:
    og = float(orb_glow[f])
    bc.inputs["Emission Strength"].default_value = og
    if og > 4.0:
        bc.inputs["Emission Color"].default_value = (1.00, 0.88, 0.44, 1.0)
    else:
        bc.inputs["Emission Color"].default_value = (0.34, 0.88, 1.00, 1.0)

    for i in range(N_SEG):
        p = float(seg_prog[f, i])
        if p <= 0.005:
            seg_obs[i].location = (0.0, 0.0, -9.0)
            seg_obs[i].scale = (0.001, 0.001, 0.001)
            seg_bsdfs[i].inputs["Emission Strength"].default_value = 0.0
        else:
            va = Vector(seg_p0[i]); vb = Vector(seg_p1[i])
            vend = va.lerp(vb, p)
            seg_obs[i].location = (va + vend) * 0.5
            r = float(seg_rad[f, i])
            seg_obs[i].scale = (r, r, seg_lens[i] * p)
            gm = float(seg_gold_mix[f, i])
            c = COL_CYAN * (1.0 - gm) + COL_GOLD * gm
            seg_bsdfs[i].inputs["Base Color"].default_value = (float(c[0]), float(c[1]), float(c[2]), 1.0)
            seg_bsdfs[i].inputs["Emission Color"].default_value = (float(c[0]), float(c[1]), float(c[2]), 1.0)
            seg_bsdfs[i].inputs["Emission Strength"].default_value = float(seg_emit[f, i])

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
