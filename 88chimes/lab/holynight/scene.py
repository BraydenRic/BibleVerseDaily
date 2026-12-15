"""Blender 4.5 Cycles OptiX scene for holynight/ — Cathedral Stained-Glass Arch & Star of Bethlehem!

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
BASE_Z = float(d["base_z"])
lan_pos = d["lan_pos"]    # (8, 3)
lan_h = d["lan_h"]        # (8,)
lan_rgb = d["lan_rgb"]    # (8, 3)
orb_pos = d["orb_pos"]    # (F, 3)
lan_glow = d["lan_glow"]  # (F, 8)
star_glow = d["star_glow"]# (F,)
N_LAN = len(lan_h)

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
sc.view_settings.exposure = 0.14

# Deep Christmas Eve Cathedral Midnight Sky
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.004, 0.015, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.48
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
cam_ob.location = (0.0, -11.4, 0.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.18)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("CathedralGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.81, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Gothic Cathedral Pointed Arch Window Frame + Sill Bar (peaks at Z=+1.16 safely below HUD!)
curve_a = bpy.data.curves.new("GothicArch", "CURVE")
curve_a.dimensions = "3D"; curve_a.bevel_depth = 0.036; curve_a.bevel_resolution = 8
spl = curve_a.splines.new("POLY")
NA = 56; spl.points.add(NA - 1)
for k in range(NA):
    u = k / (NA - 1)
    ang = math.pi * u
    x = -1.96 * math.cos(ang)
    # Classic pointed gothic lancet arch profile!
    z = BASE_Z + 2.58 * (math.sin(ang) ** 0.72)
    spl.points[k].co = (x, 0.08, z, 1.0)
ob_arch = bpy.data.objects.new("GothicArch", curve_a)
sc.collection.objects.link(ob_arch); ob_arch.data.materials.append(m_gold)

# Horizontal golden cathedral sill plinth
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
ob_sill = bpy.context.active_object
ob_sill.scale = (4.10, 0.24, 0.10)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
ob_sill.location = (0.0, 0.08, BASE_Z - 0.05)
ob_sill.data.materials.append(m_gold)

# Blazing Sculpted 8-Pointed Star of Bethlehem crowning the cathedral arch apex (at Z=+0.78)!
def make_8star_mesh():
    bm = bmesh.new()
    vf = bm.verts.new((0.0, -0.07, 0.0))
    vb = bm.verts.new((0.0,  0.07, 0.0))
    ring = []
    for k in range(16):
        ang = math.pi / 2.0 + k * (2.0 * math.pi / 16.0)
        r = (0.36 if (k % 4 == 0) else 0.24) if (k % 2 == 0) else 0.09
        ring.append(bm.verts.new((r * math.cos(ang), 0.0, r * math.sin(ang))))
    for k in range(16):
        k2 = (k + 1) % 16
        bm.faces.new((vf, ring[k], ring[k2]))
        bm.faces.new((vb, ring[k2], ring[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("StarBethlehemMesh"); bm.to_mesh(m); bm.free()
    return m


m_star = bpy.data.materials.new("StarBethlehem")
m_star.use_nodes = True
bst = m_star.node_tree.nodes["Principled BSDF"]
bst.inputs["Base Color"].default_value = (1.00, 0.94, 0.68, 1.0)
bst.inputs["Emission Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bst.inputs["Emission Strength"].default_value = 3.5
ob_star = bpy.data.objects.new("StarBethlehem", make_8star_mesh())
sc.collection.objects.link(ob_star)
ob_star.location = (0.0, 0.08, 0.72)
ob_star.data.materials.append(m_star)

# 8 Stained-Glass Jewel Crystal Cathedral Lancet Chimes!
lan_bsdfs = []
for k in range(N_LAN):
    ml = bpy.data.materials.new(f"Lancet_{k}")
    ml.use_nodes = True
    bl = ml.node_tree.nodes["Principled BSDF"]
    rgb = lan_rgb[k]
    bl.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bl.inputs["Metallic"].default_value = 0.14
    bl.inputs["Roughness"].default_value = 0.06
    bl.inputs["Transmission Weight"].default_value = 0.62
    bl.inputs["IOR"].default_value = 1.54
    bl.inputs["Coat Weight"].default_value = 1.0
    bl.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bl.inputs["Emission Strength"].default_value = 0.35
    lan_bsdfs.append(bl)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    ob = bpy.context.active_object
    ob.scale = (0.28, 0.09, float(lan_h[k]))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = ob.modifiers.new("Bevel", "BEVEL"); bev.width = 0.024; bev.segments = 3
    ob.location = tuple(lan_pos[k])
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(ml)

    # Golden gothic capstone diamond atop each stained-glass lancet!
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.16, radius2=0.01, depth=0.22,
                                    location=(float(lan_pos[k, 0]), 0.0, BASE_Z + float(lan_h[k]) + 0.11))
    cap = bpy.context.active_object; cap.rotation_euler = (0, 0, math.pi / 4); cap.data.materials.append(m_gold)

# Radiant Celestial Angel-Pearl Orb gliding across the stained-glass cathedral lancets!
m_orb = bpy.data.materials.new("AngelOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.95, 0.72, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.88, 0.46, 1.0)
bo.inputs["Emission Strength"].default_value = 6.5
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.125, location=tuple(orb_pos[0]))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Candlelit cathedral lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyCandle", ( 3.2, -5.0, 3.4), (0, 0, -0.2), 240, 3.8, (1.00, 0.88, 0.66)),
    ("FillNight", (-3.4, -4.6, 2.2), (0, 0, -0.2), 165, 4.2, (0.72, 0.86, 1.00)),
    ("BackRose",  ( 0.0,  4.4, 2.6), (0, 0,  0.0), 190, 4.4, (1.00, 0.90, 0.76)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    ob_orb.location = tuple(orb_pos[f])
    bst.inputs["Emission Strength"].default_value = float(star_glow[f])
    for k in range(N_LAN):
        lan_bsdfs[k].inputs["Emission Strength"].default_value = 0.35 + 5.8 * float(lan_glow[f, k])
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
