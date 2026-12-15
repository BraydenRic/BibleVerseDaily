"""Blender 4.5 Cycles OptiX scene for hourglass/ — 3D Luxury 180°-Flipping Crystal & Brushed-Gold Hourglass!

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
pos = d["pos"]                # (F, 600, 3)
rad = d["rad"]                # (F, 600)
grain_rgb = d["grain_rgb"]    # (600, 3)
emit = d["emit"]              # (F, 600)
flip_ang = d["flip_ang"]
neck_flash = d["neck_flash"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(pos)
N_GRAINS = pos.shape[1]


def bulb_r(z_abs):
    u = min(1.0, max(0.0, z_abs) / 1.12)
    r = 0.13 + 0.84 * (math.sin(0.5 * math.pi * u) ** 1.42)
    if z_abs > 1.25:
        taper = (z_abs - 1.25) / 0.43
        r *= (1.0 - 0.12 * taper * taper)
    return r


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
sc.cycles.transmission_bounces = 6
sc.cycles.transparent_max_bounces = 6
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

# Pitch-velvet luxury horology chamber + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.006, 0.015, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.62
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Tall 9:16 portrait luxury framing — entire 3.6-tall hourglass + 180° rotation arc framed cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.80, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.2, -5.2, 4.6), 230.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.2, -1.5, 2.5), 175.0, 3.0, (0.48, 0.86, 1.00)),
    ("RimR", (5.2, -1.5, -2.5), 165.0, 2.8, (1.00, 0.74, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Rotating Hourglass Root (flips smoothly 0 -> pi around Y axis!)
hg_root = bpy.data.objects.new("HourglassRoot", None)
sc.collection.objects.link(hg_root)

m_gold = bpy.data.materials.new("HourglassGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Crystal-clear architectural thin-walled blown glass bulbs (pure bmesh + glossy Fresnel rim without hiding pearls!)
m_glass = bpy.data.materials.new("BlownGlass")
m_glass.use_nodes = True
gn, gl = m_glass.node_tree.nodes, m_glass.node_tree.links
gn.clear()
g_out = gn.new("ShaderNodeOutputMaterial")
g_tr = gn.new("ShaderNodeBsdfTransparent")
g_tr.inputs["Color"].default_value = (0.96, 0.98, 1.00, 1.0)
g_gl = gn.new("ShaderNodeBsdfGlossy")
g_gl.inputs["Color"].default_value = (0.86, 0.94, 1.00, 1.0)
g_gl.inputs["Roughness"].default_value = 0.04
g_lw = gn.new("ShaderNodeLayerWeight")
g_lw.inputs["Blend"].default_value = 0.24
g_mix = gn.new("ShaderNodeMixShader")
gl.new(g_lw.outputs["Facing"], g_mix.inputs["Fac"])
gl.new(g_tr.outputs["BSDF"], g_mix.inputs[1])
gl.new(g_gl.outputs["BSDF"], g_mix.inputs[2])
gl.new(g_mix.outputs["Shader"], g_out.inputs["Surface"])

bm_g = bmesh.new()
N_SEG = 72
z_pts = np.linspace(-1.66, 1.66, 54)
rings = []
for zv in z_pts:
    rv = bulb_r(abs(float(zv))) + 0.025
    rings.append([bm_g.verts.new((rv * math.cos(2 * math.pi * k / N_SEG),
                                  rv * math.sin(2 * math.pi * k / N_SEG), float(zv))) for k in range(N_SEG)])
for j in range(len(rings) - 1):
    r0, r1 = rings[j], rings[j + 1]
    for k in range(N_SEG):
        k2 = (k + 1) % N_SEG
        bm_g.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
me_g = bpy.data.meshes.new("GlassBulbs"); bm_g.to_mesh(me_g); bm_g.free()
ob_g = bpy.data.objects.new("GlassBulbs", me_g); sc.collection.objects.link(ob_g)
for p in me_g.polygons:
    p.use_smooth = True
ob_g.data.materials.append(m_glass)
ob_g.parent = hg_root

# Top & Bottom Turned Brushed-Gold Caps + Beveled Rim Rings + 4 Diagonal Gold Pillars (100% symmetric!)
for sz in (-1.72, 1.72):
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=1.12, depth=0.11, location=(0, 0, sz))
    cap = bpy.context.active_object; bpy.ops.object.shade_smooth(); cap.data.materials.append(m_gold); cap.parent = hg_root
    bpy.ops.mesh.primitive_torus_add(major_radius=1.13, minor_radius=0.042, major_segments=96, minor_segments=18, location=(0, 0, sz))
    rim = bpy.context.active_object; bpy.ops.object.shade_smooth(); rim.data.materials.append(m_gold); rim.parent = hg_root

for k in range(4):
    ang = math.radians(45.0 + 90.0 * k)
    px, py = 1.03 * math.cos(ang), 1.03 * math.sin(ang)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.036, depth=3.44, location=(px, py, 0.0))
    pil = bpy.context.active_object; bpy.ops.object.shade_smooth(); pil.data.materials.append(m_gold); pil.parent = hg_root
    for sz in (-1.15, 0.0, 1.15):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=10, radius=0.056, location=(px, py, sz))
        bead = bpy.context.active_object; bpy.ops.object.shade_smooth(); bead.data.materials.append(m_gold); bead.parent = hg_root

# Glowing Molten-Gold Waist Neck Collar Ring at Z = 0!
m_neck = bpy.data.materials.new("NeckGold")
m_neck.use_nodes = True
bnk = m_neck.node_tree.nodes["Principled BSDF"]
bnk.inputs["Base Color"].default_value = (1.00, 0.84, 0.36, 1.0)
bnk.inputs["Metallic"].default_value = 0.96
bnk.inputs["Roughness"].default_value = 0.12
bnk.inputs["Emission Color"].default_value = (1.00, 0.82, 0.30, 1.0)
bnk.inputs["Emission Strength"].default_value = 0.5
bpy.ops.mesh.primitive_torus_add(major_radius=0.185, minor_radius=0.028, major_segments=64, minor_segments=18, location=(0, 0, 0))
ob_nk = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_nk.data.materials.append(m_neck); ob_nk.parent = hg_root

# 600 Luminous Crystal-Sand Pearls (Native Cycles Mesh-to-Points Cloud with per-grain RGB & glow!)
m_gr = bpy.data.materials.new("CrystalSand")
m_gr.use_nodes = True
gn2, gl2 = m_gr.node_tree.nodes, m_gr.node_tree.links
gbs = gn2["Principled BSDF"]
gbs.inputs["Metallic"].default_value = 0.22
gbs.inputs["Roughness"].default_value = 0.06
gbs.inputs["Coat Weight"].default_value = 1.0
na_col = gn2.new("ShaderNodeAttribute"); na_col.attribute_name = "col"
na_em = gn2.new("ShaderNodeAttribute"); na_em.attribute_name = "emit"
gl2.new(na_col.outputs["Color"], gbs.inputs["Base Color"])
gl2.new(na_col.outputs["Color"], gbs.inputs["Emission Color"])
gl2.new(na_em.outputs["Fac"], gbs.inputs["Emission Strength"])

me_p = bpy.data.meshes.new("SandCloud")
me_p.from_pydata([(0.0, 0.0, 0.0)] * N_GRAINS, [], [])
me_p.attributes.new("rad", "FLOAT", "POINT")
me_p.attributes.new("col", "FLOAT_COLOR", "POINT")
me_p.attributes.new("emit", "FLOAT", "POINT")
ob_p = bpy.data.objects.new("SandCloud", me_p); sc.collection.objects.link(ob_p)
mod_p = ob_p.modifiers.new("GN", "NODES")
nt_p = bpy.data.node_groups.new("NT_Sand", "GeometryNodeTree")
mod_p.node_group = nt_p
nt_p.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_p.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt_p.nodes.new("NodeGroupInput"), nt_p.nodes.new("NodeGroupOutput")
nm2p = nt_p.nodes.new("GeometryNodeMeshToPoints")
nrad = nt_p.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
nsm = nt_p.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m_gr
nt_p.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt_p.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
nt_p.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
nt_p.links.new(nsm.outputs["Geometry"], no.inputs[0])

rgba = np.ones((N_GRAINS, 4), dtype=np.float32)
rgba[:, :3] = grain_rgb
me_p.attributes["col"].data.foreach_set("color", rgba.ravel())

# Time's-Up Golden Sparks Cloud (220 spheres!)
m_sp = bpy.data.materials.new("SandSparks")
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

for f in frame_list:
    sc.frame_set(f)
    hg_root.rotation_euler = (0.0, float(flip_ang[f]), 0.0)
    bnk.inputs["Emission Strength"].default_value = 0.45 + 4.4 * float(neck_flash[f])

    me_p.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    me_p.attributes["rad"].data.foreach_set("value", rad[f].astype(np.float32))
    me_p.attributes["emit"].data.foreach_set("value", emit[f].astype(np.float32))
    me_p.update()

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
