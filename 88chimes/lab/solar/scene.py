"""Blender 4.5 Cycles OptiX scene for solar/ — Royal Museum Brass-Gold 8-Planet Orrery & Grand Alignment!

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
TILT = float(d["tilt"])
orbit_r = d["orbit_r"]        # (8,)
p_rad = d["p_rad"]            # (8,)
p_rgb = d["p_rgb"]            # (8, 3)
p_pos = d["p_pos"]            # (F, 8, 3)
align_glow = d["align_glow"]  # (F,)
saturn_rot = d["saturn_rot"]  # (F,)
N_P = len(orbit_r)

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

# Deep cosmic velvet observatory sky
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.003, 0.010, 1.0)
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
cam_ob.location = (0.0, -11.6, 0.48)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.34)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Hairline Brushed Brass-Gold Orbital Rings & Blazing Molten-Gold Sun!
m_gold = bpy.data.materials.new("OrreryGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

m_sun = bpy.data.materials.new("MoltenSun")
m_sun.use_nodes = True
bsun = m_sun.node_tree.nodes["Principled BSDF"]
bsun.inputs["Base Color"].default_value = (1.00, 0.90, 0.48, 1.0)
bsun.inputs["Emission Color"].default_value = (1.00, 0.82, 0.30, 1.0)
bsun.inputs["Emission Strength"].default_value = 5.5

# Blazing Central Sun Sphere!
bpy.ops.mesh.primitive_uv_sphere_add(segments=42, ring_count=24, radius=0.24, location=(0, 0, -0.04))
ob_sun = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_sun.data.materials.append(m_sun)

# 8 Hairline Concentric Brushed-Gold Orbital Rings (tilted matching TILT = 28°!)
for k in range(N_P):
    bpy.ops.mesh.primitive_torus_add(major_radius=float(orbit_r[k]), minor_radius=0.011 if k < 7 else 0.020,
                                     major_segments=120, minor_segments=12, location=(0, 0, -0.04))
    rg = bpy.context.active_object
    rg.rotation_euler = (math.pi / 2.0 + TILT, 0.0, 0.0)
    bpy.ops.object.shade_smooth()
    rg.data.materials.append(m_gold)

# Golden Grand-Alignment Laser Syzygy Beam (ignites straight up through all 8 planets at t=9.12s!)
m_beam = bpy.data.materials.new("SyzygyBeam")
m_beam.use_nodes = True
bbm = m_beam.node_tree.nodes["Principled BSDF"]
bbm.inputs["Base Color"].default_value = (1.00, 0.94, 0.62, 1.0)
bbm.inputs["Emission Color"].default_value = (1.00, 0.88, 0.42, 1.0)
bbm.inputs["Emission Strength"].default_value = 0.0

beam_dir = Vector((0.0, -math.sin(TILT), math.cos(TILT)))
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.022, depth=2.36,
                                    location=Vector((0, 0, -0.04)) + beam_dir * 1.18)
ob_beam = bpy.context.active_object
ob_beam.rotation_euler = Vector((0, 0, 1)).rotation_difference(beam_dir).to_euler()
bpy.ops.object.shade_smooth()
ob_beam.data.materials.append(m_beam)

# Subtle background cosmic star dust
rng_bg = np.random.default_rng(8879)
bg_pts = []
for _ in range(150):
    a = rng_bg.uniform(0, 2 * math.pi)
    r = math.sqrt(rng_bg.uniform(0.10, 1.0)) * 2.28
    bg_pts.append((r * math.cos(a), float(rng_bg.uniform(1.0, 2.0)), -0.04 + r * math.sin(a)))
m_st = bpy.data.materials.new("BgStars")
m_st.use_nodes = True
bst = m_st.node_tree.nodes["Principled BSDF"]
bst.inputs["Base Color"].default_value = (0.85, 0.92, 1.00, 1.0)
bst.inputs["Emission Color"].default_value = (0.80, 0.88, 1.00, 1.0)
bst.inputs["Emission Strength"].default_value = 1.6
mesh_bg = bpy.data.meshes.new("StarBg"); mesh_bg.from_pydata(bg_pts, [], [])
ob_bg = bpy.data.objects.new("StarBg", mesh_bg); sc.collection.objects.link(ob_bg)
gnb = ob_bg.modifiers.new("StPts", "NODES")
ngb = bpy.data.node_groups.new("StPtsGN", "GeometryNodeTree"); gnb.node_group = ngb
ngb.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ngb.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nib = ngb.nodes.new("NodeGroupInput"); nob = ngb.nodes.new("NodeGroupOutput")
m2pb = ngb.nodes.new("GeometryNodeMeshToPoints"); m2pb.inputs["Radius"].default_value = 0.015
smb = ngb.nodes.new("GeometryNodeSetMaterial"); smb.inputs["Material"].default_value = m_st
ngb.links.new(nib.outputs["Geometry"], m2pb.inputs["Mesh"])
ngb.links.new(m2pb.outputs["Points"], smb.inputs["Geometry"])
ngb.links.new(smb.outputs["Geometry"], nob.inputs["Geometry"])

# 8 Sculpted Gemstone Planets (including Saturn's iconic tilted concentric golden rings!)
p_obs = []
p_bsdfs = []
saturn_ring_ob = None
for k in range(N_P):
    mp = bpy.data.materials.new(f"Planet_{k}")
    mp.use_nodes = True
    bp = mp.node_tree.nodes["Principled BSDF"]
    rgb = p_rgb[k]
    bp.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bp.inputs["Metallic"].default_value = 0.22
    bp.inputs["Roughness"].default_value = 0.08
    bp.inputs["Coat Weight"].default_value = 1.0
    bp.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bp.inputs["Emission Strength"].default_value = 1.6
    p_bsdfs.append(bp)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=float(p_rad[k]), location=tuple(p_pos[0, k]))
    op = bpy.context.active_object; bpy.ops.object.shade_smooth(); op.data.materials.append(mp)
    p_obs.append(op)

    if k == 5:
        # Saturn's iconic tilted gleaming golden crystal rings parented directly to Saturn!!
        m_sr = bpy.data.materials.new("SaturnRings")
        m_sr.use_nodes = True
        bsr = m_sr.node_tree.nodes["Principled BSDF"]
        bsr.inputs["Base Color"].default_value = (1.00, 0.88, 0.56, 1.0)
        bsr.inputs["Metallic"].default_value = 0.85
        bsr.inputs["Roughness"].default_value = 0.14
        bsr.inputs["Emission Color"].default_value = (1.00, 0.86, 0.48, 1.0)
        bsr.inputs["Emission Strength"].default_value = 1.4
        bpy.ops.mesh.primitive_torus_add(major_radius=float(p_rad[k]) * 1.72, minor_radius=0.018,
                                         major_segments=64, minor_segments=12, location=(0, 0, 0))
        sr1 = bpy.context.active_object
        sr1.scale = (1.0, 1.0, 0.28)
        sr1.rotation_euler = (math.radians(66.0), math.radians(22.0), 0.0)
        bpy.ops.object.shade_smooth()
        sr1.data.materials.append(m_sr)
        sr1.parent = op

# Planetarium showcase lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.4, -5.0, 3.6), (0, 0, 0), 220, 4.0, (1.00, 0.90, 0.72)),
    ("FillBlue", (-3.4, -4.6, 2.0), (0, 0, 0), 160, 4.2, (0.72, 0.88, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    ag = float(align_glow[f])
    bsun.inputs["Emission Strength"].default_value = 5.5 + 6.5 * ag
    bbm.inputs["Emission Strength"].default_value = 8.5 * ag
    ob_beam.scale = (0.001 + 1.15 * ag, 0.001 + 1.15 * ag, 1.0) if ag > 0.02 else (0.0001, 0.0001, 0.0001)
    for k in range(N_P):
        p_obs[k].location = tuple(p_pos[f, k])
        p_bsdfs[k].inputs["Emission Strength"].default_value = 1.6 + 4.8 * ag
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
