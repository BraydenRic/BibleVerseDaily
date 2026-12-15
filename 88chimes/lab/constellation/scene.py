"""Blender 4.5 Cycles OptiX scene for constellation/ — 36 Glowing Diamond Stars Connecting Into a Celestial Butterfly!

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
edges = d["edges"]            # (46, 2)
star_pos = d["star_pos"]      # (F, 36, 3)
star_rgb = d["star_rgb"]      # (36, 3)
star_emit = d["star_emit"]    # (F, 36)
edge_prog = d["edge_prog"]    # (F, 46)
edge_glow = d["edge_glow"]    # (F, 46)
comet_pos = d["comet_pos"]    # (F, 3)
comet_rad = d["comet_rad"]    # (F,)
N_STARS = star_pos.shape[1]
N_EDGES = len(edges)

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

# Deep midnight celestial vault + subtle studio speculars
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
w_bg_refl.inputs["Strength"].default_value = 0.42
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean vertical planetarium framing — entire astrolabe bezel & 36-star butterfly cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.50)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.36)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Brushed-gold celestial astrolabe ring + subtle compass tick marks!
m_gold = bpy.data.materials.new("AstroGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

bpy.ops.mesh.primitive_torus_add(major_radius=2.24, minor_radius=0.025, major_segments=120, minor_segments=18, location=(0, 0.15, -0.06))
ob_rim = bpy.context.active_object; ob_rim.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_rim.data.materials.append(m_gold)
bpy.ops.mesh.primitive_torus_add(major_radius=2.04, minor_radius=0.010, major_segments=120, minor_segments=12, location=(0, 0.15, -0.06))
ob_rim2 = bpy.context.active_object; ob_rim2.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_rim2.data.materials.append(m_gold)

# 12 tiny brushed-gold zodiac astrolabe degree markers around the bezel!
for k in range(12):
    a = k * (2.0 * math.pi / 12.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.014, depth=0.16,
                                        location=(2.14 * math.cos(a), 0.15, -0.06 + 2.14 * math.sin(a)))
    tk = bpy.context.active_object
    tk.rotation_euler = (0.0, math.pi / 2 - a, 0.0)
    tk.data.materials.append(m_gold)

# Subtle twinkling background deep-space star dust (180 distant pinprick stars behind astrolabe)
rng_bg = np.random.default_rng(8864)
bg_pts = []
for _ in range(160):
    a = rng_bg.uniform(0, 2 * math.pi)
    r = math.sqrt(rng_bg.uniform(0.05, 1.0)) * 2.12
    bg_pts.append((r * math.cos(a), float(rng_bg.uniform(0.55, 1.45)), -0.06 + r * math.sin(a)))
m_bgst = bpy.data.materials.new("BgStars")
m_bgst.use_nodes = True
bbs = m_bgst.node_tree.nodes["Principled BSDF"]
bbs.inputs["Base Color"].default_value = (0.78, 0.88, 1.00, 1.0)
bbs.inputs["Emission Color"].default_value = (0.72, 0.84, 1.00, 1.0)
bbs.inputs["Emission Strength"].default_value = 1.4
mesh_bg = bpy.data.meshes.new("BgStarMesh")
mesh_bg.from_pydata(bg_pts, [], [])
ob_bg = bpy.data.objects.new("BgStarCloud", mesh_bg)
sc.collection.objects.link(ob_bg)
gn_bg = ob_bg.modifiers.new("BgPts", "NODES")
ng_bg = bpy.data.node_groups.new("BgPtsGN", "GeometryNodeTree")
gn_bg.node_group = ng_bg
ng_bg.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng_bg.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni_b = ng_bg.nodes.new("NodeGroupInput"); no_b = ng_bg.nodes.new("NodeGroupOutput")
m2p_b = ng_bg.nodes.new("GeometryNodeMeshToPoints"); m2p_b.inputs["Radius"].default_value = 0.016
sm_b = ng_bg.nodes.new("GeometryNodeSetMaterial"); sm_b.inputs["Material"].default_value = m_bgst
ng_bg.links.new(ni_b.outputs["Geometry"], m2p_b.inputs["Mesh"])
ng_bg.links.new(m2p_b.outputs["Points"], sm_b.inputs["Geometry"])
ng_bg.links.new(sm_b.outputs["Geometry"], no_b.inputs["Geometry"])

# 36 Faceted Diamond-Crystal Constellation Stars!
star_obs = []
star_bsdfs = []
for i in range(N_STARS):
    ms = bpy.data.materials.new(f"Star_{i}")
    ms.use_nodes = True
    bs = ms.node_tree.nodes["Principled BSDF"]
    rgb = star_rgb[i]
    bs.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bs.inputs["Roughness"].default_value = 0.05
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bs.inputs["Emission Strength"].default_value = 1.8
    star_bsdfs.append(bs)
    r_st = 0.088 if i in (0, 4, 21, 32, 35) else 0.064
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r_st, location=tuple(star_pos[0, i]))
    os_ = bpy.context.active_object; os_.data.materials.append(ms)
    star_obs.append(os_)

# 46 Glowing Golden Constellation Laser Struts!
beam_obs = []
beam_bsdfs = []
for e in range(N_EDGES):
    me = bpy.data.materials.new(f"Beam_{e}")
    me.use_nodes = True
    be = me.node_tree.nodes["Principled BSDF"]
    is_inner = (e >= 36)
    col = (0.32, 0.90, 1.00, 1.0) if is_inner else (1.00, 0.82, 0.34, 1.0)
    be.inputs["Base Color"].default_value = col
    be.inputs["Emission Color"].default_value = col
    be.inputs["Emission Strength"].default_value = 0.0
    beam_bsdfs.append(be)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.017 if not is_inner else 0.013, depth=1.0, location=(0, 0, -9.0))
    ob_e = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_e.data.materials.append(me)
    beam_obs.append(ob_e)

# Blazing Golden Star-Comet Head zipping from star to star!
m_com = bpy.data.materials.new("StarComet")
m_com.use_nodes = True
bc = m_com.node_tree.nodes["Principled BSDF"]
bc.inputs["Base Color"].default_value = (1.00, 0.96, 0.72, 1.0)
bc.inputs["Emission Color"].default_value = (1.00, 0.86, 0.36, 1.0)
bc.inputs["Emission Strength"].default_value = 8.5
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.0, location=(0, 0, 0))
ob_com = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_com.data.materials.append(m_com)

# Subtle warm astrolabe rim light
ld = bpy.data.lights.new("AstroKey", "AREA")
ld.energy = 140; ld.size = 4.0; ld.color = (1.00, 0.92, 0.76)
lo = bpy.data.objects.new("AstroKey", ld)
sc.collection.objects.link(lo)
lo.location = (2.8, -5.0, 3.2)
lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()

z_up = Vector((0.0, 0.0, 1.0))

for f in frame_list:
    # Update 36 star locations & glow
    for i in range(N_STARS):
        star_obs[i].location = tuple(star_pos[f, i])
        star_bsdfs[i].inputs["Emission Strength"].default_value = float(star_emit[f, i])

    # Update 46 golden laser constellation struts cleanly along segment [A -> A + prog*(B - A)]!
    for e in range(N_EDGES):
        prog = float(edge_prog[f, e])
        if prog <= 0.005:
            beam_obs[e].location = (0.0, 0.0, -9.0)
            beam_obs[e].scale = (0.001, 0.001, 0.001)
            beam_bsdfs[e].inputs["Emission Strength"].default_value = 0.0
        else:
            a, b = int(edges[e, 0]), int(edges[e, 1])
            va = Vector(star_pos[f, a])
            vb = Vector(star_pos[f, b])
            v_end = va.lerp(vb, prog)
            diff = v_end - va
            L = diff.length
            if L < 1e-4:
                beam_obs[e].location = (0.0, 0.0, -9.0)
            else:
                beam_obs[e].location = (va + v_end) * 0.5
                beam_obs[e].rotation_euler = z_up.rotation_difference(diff.normalized()).to_euler()
                beam_obs[e].scale = (1.0, 1.0, L)
                beam_bsdfs[e].inputs["Emission Strength"].default_value = float(edge_glow[f, e])

    # Update comet head
    ob_com.location = tuple(comet_pos[f])
    cr = float(comet_rad[f])
    ob_com.scale = (cr, cr, cr)

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
