"""Blender 4.5 Cycles OptiX scene for brahms/ — Suspended Golden Crescent Moon & Hanging Crystal Star Mobile!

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
star_pos = d["star_pos"]    # (F, 7, 3)
star_rgb = d["star_rgb"]    # (7, 3)
star_glow = d["star_glow"]  # (F, 7)
orb_pos = d["orb_pos"]      # (F, 3)
moon_sway = d["moon_sway"]  # (F,)
N_STARS = star_pos.shape[1]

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

# Deep velvet midnight twilight sky
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.003, 0.004, 0.014, 1.0)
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

# Clean vertical framing — Golden Crescent Moon & Hanging Crystal Stars cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.2, 0.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.18)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

m_gold = bpy.data.materials.new("LullabyGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.99, 0.82, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

m_thread = bpy.data.materials.new("GoldThread")
m_thread.use_nodes = True
bt = m_thread.node_tree.nodes["Principled BSDF"]
bt.inputs["Base Color"].default_value = (1.00, 0.86, 0.46, 1.0)
bt.inputs["Metallic"].default_value = 0.92
bt.inputs["Roughness"].default_value = 0.22
bt.inputs["Emission Color"].default_value = (1.00, 0.82, 0.36, 1.0)
bt.inputs["Emission Strength"].default_value = 0.45

# Swaying Mobile Pivot Empty at (0, 0, 1.35) — safely below HUD!
pivot = bpy.data.objects.new("MobilePivot", None)
pivot.location = (0.0, 0.0, 1.35)
sc.collection.objects.link(pivot)

# Sculpted 3D Brushed-Gold Crescent Moon Cradle Arch (parametric beveled curved crescent!)
curve_m = bpy.data.curves.new("CrescentMoon", "CURVE")
curve_m.dimensions = "3D"
curve_m.bevel_depth = 0.12
curve_m.bevel_resolution = 10
curve_m.use_fill_caps = True
spl = curve_m.splines.new("POLY")
N_MC = 64
spl.points.add(N_MC - 1)
for k in range(N_MC):
    u = k / (N_MC - 1)
    # Sweeping crescent smile arch hanging gracefully beneath pivot (x in [-1.65, +1.65], z from +0.50 down to +0.18)!
    ang = math.radians(-155.0 + 130.0 * u)  # lower smiling crescent arc!
    x = 1.62 * math.cos(ang)
    z = 0.50 + 0.58 * math.sin(ang)  # relative to pivot at Z=1.35 -> world Z ~ 1.25 down to 0.77? Wait: let's keep below Z=1.20!
    # World Z of moon: tips at Z = +1.05, belly at Z = +0.46! (pivot is at Z=1.35 -> local z in [-0.89, -0.30]!)
    lx = -1.62 + 3.24 * u
    lz = -0.84 + 0.44 * ((2.0 * u - 1.0) ** 2)
    spl.points[k].co = (lx, 0.0, lz, 1.0)
    # Taper radius cleanly to razor-sharp crescent moon tips!
    spl.points[k].radius = 0.15 + 0.92 * (math.sin(u * math.pi) ** 0.75)
ob_moon = bpy.data.objects.new("CrescentMoon", curve_m)
sc.collection.objects.link(ob_moon)
ob_moon.data.materials.append(m_gold)
ob_moon.parent = pivot

# Delicate brushed-gold starlight halo ring behind the mobile!
bpy.ops.mesh.primitive_torus_add(major_radius=2.22, minor_radius=0.022, major_segments=120, minor_segments=16, location=(0, 0.45, -0.15))
ob_halo = bpy.context.active_object; ob_halo.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_halo.data.materials.append(m_gold)


def make_3d_star_mesh(name, r_out=0.22, r_in=0.095, thick=0.085):
    """Build a crisp faceted 5-pointed 3D diamond crystal star with bmesh!"""
    bm = bmesh.new()
    v_front = bm.verts.new((0.0, -thick, 0.0))
    v_back = bm.verts.new((0.0, thick, 0.0))
    ring = []
    for k in range(10):
        ang = math.pi / 2.0 + k * (2.0 * math.pi / 10.0)
        r = r_out if (k % 2 == 0) else r_in
        ring.append(bm.verts.new((r * math.cos(ang), 0.0, r * math.sin(ang))))
    for k in range(10):
        k2 = (k + 1) % 10
        bm.faces.new((v_front, ring[k], ring[k2]))
        bm.faces.new((v_back, ring[k2], ring[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


# 7 Faceted Hanging Crystal Stars + Golden Suspension Threads!
star_obs = []
star_bsdfs = []
thread_obs = []
star_mesh = make_3d_star_mesh("CrystalStarProto")

for i in range(N_STARS):
    ms = bpy.data.materials.new(f"LullabyStar_{i}")
    ms.use_nodes = True
    bs = ms.node_tree.nodes["Principled BSDF"]
    rgb = star_rgb[i]
    bs.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bs.inputs["Metallic"].default_value = 0.14
    bs.inputs["Roughness"].default_value = 0.06
    bs.inputs["Transmission Weight"].default_value = 0.62
    bs.inputs["IOR"].default_value = 1.54
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Emission Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bs.inputs["Emission Strength"].default_value = 0.25
    star_bsdfs.append(bs)

    ob_s = bpy.data.objects.new(f"Star_{i}", star_mesh.copy())
    sc.collection.objects.link(ob_s)
    ob_s.location = tuple(star_pos[0, i])
    ob_s.data.materials.append(ms)
    star_obs.append(ob_s)

    # Golden thread connecting crescent moon arch directly down to each crystal star!
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.009, depth=1.0, location=(0, 0, 0))
    ob_t = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_t.data.materials.append(m_thread)
    thread_obs.append(ob_t)

# Dreamy Luminous Fairy-Pearl Orb gliding between the crystal stars!
m_orb = bpy.data.materials.new("FairyPearl")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.68, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.86, 0.42, 1.0)
bo.inputs["Emission Strength"].default_value = 6.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.115, location=tuple(orb_pos[0]))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Subtle distant twinkling twilight stars behind the moon mobile
rng_bg = np.random.default_rng(8865)
bg_pts = []
for _ in range(120):
    a = rng_bg.uniform(0, 2 * math.pi)
    r = math.sqrt(rng_bg.uniform(0.08, 1.0)) * 2.10
    bg_pts.append((r * math.cos(a), float(rng_bg.uniform(0.75, 1.65)), -0.15 + r * math.sin(a)))
m_bg = bpy.data.materials.new("NightDust")
m_bg.use_nodes = True
bbg = m_bg.node_tree.nodes["Principled BSDF"]
bbg.inputs["Base Color"].default_value = (0.85, 0.90, 1.00, 1.0)
bbg.inputs["Emission Color"].default_value = (0.78, 0.86, 1.00, 1.0)
bbg.inputs["Emission Strength"].default_value = 1.6
mesh_bg = bpy.data.meshes.new("NightDustMesh"); mesh_bg.from_pydata(bg_pts, [], [])
ob_bg = bpy.data.objects.new("NightDust", mesh_bg); sc.collection.objects.link(ob_bg)
gn_bg = ob_bg.modifiers.new("DustPts", "NODES")
ng_bg = bpy.data.node_groups.new("DustPtsGN", "GeometryNodeTree")
gn_bg.node_group = ng_bg
ng_bg.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng_bg.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni_b = ng_bg.nodes.new("NodeGroupInput"); no_b = ng_bg.nodes.new("NodeGroupOutput")
m2p_b = ng_bg.nodes.new("GeometryNodeMeshToPoints"); m2p_b.inputs["Radius"].default_value = 0.015
sm_b = ng_bg.nodes.new("GeometryNodeSetMaterial"); sm_b.inputs["Material"].default_value = m_bg
ng_bg.links.new(ni_b.outputs["Geometry"], m2p_b.inputs["Mesh"])
ng_bg.links.new(m2p_b.outputs["Points"], sm_b.inputs["Geometry"])
ng_bg.links.new(sm_b.outputs["Geometry"], no_b.inputs["Geometry"])

# Warm moonlit nursery 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.0, -5.0, 3.5), (0, 0, -0.1), 220, 3.6, (1.00, 0.90, 0.72)),
    ("FillMoon", (-3.4, -4.5, 2.2), (0, 0, -0.1), 175, 4.0, (0.76, 0.88, 1.00)),
    ("BackRim",  ( 0.0,  4.4, 2.6), (0, 0,  0.0), 170, 4.0, (0.94, 0.88, 1.00)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

z_up = Vector((0.0, 0.0, 1.0))

for f in frame_list:
    sw = float(moon_sway[f])
    pivot.rotation_euler = (0.0, sw, 0.0)
    ob_orb.location = tuple(orb_pos[f])
    cs, ss = math.cos(sw), math.sin(sw)
    for i in range(N_STARS):
        p_star = Vector(star_pos[f, i])
        star_obs[i].location = p_star
        star_obs[i].rotation_euler = (0.0, 0.0, 0.35 * math.sin(2.0 * math.pi * f / len(star_pos) + i))
        star_bsdfs[i].inputs["Emission Strength"].default_value = 0.25 + 5.8 * float(star_glow[f, i])

        # Compute exact rotated attachment point on crescent moon belly!
        u = i / (N_STARS - 1)
        lx = -1.50 + 3.00 * u
        lz = -0.84 + 0.44 * ((2.0 * u - 1.0) ** 2)
        ax = lx * cs + lz * ss  # note rotation_euler Y maps x' = x*cos + z*sin, z' = -x*sin + z*cos!
        az = 1.35 + (-lx * ss + lz * cs)
        va = Vector((ax, 0.0, az))
        vb = p_star + Vector((0.0, 0.0, 0.16))
        diff = vb - va
        L = max(diff.length, 0.05)
        thread_obs[i].location = (va + vb) * 0.5
        thread_obs[i].rotation_euler = z_up.rotation_difference(diff.normalized()).to_euler()
        thread_obs[i].scale = (1.0, 1.0, L)

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
