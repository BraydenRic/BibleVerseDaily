"""Blender 4.5 Cycles OptiX scene for vortex/ — 3D Spun-Gold Hyperbolic Gravity-Well Funnel!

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
pos = d["pos"]                # (F, 120, 3)
rad = d["rad"]                # (F, 120)
ball_rgb = d["ball_rgb"]      # (120, 3)
ball_emit = d["ball_emit"]    # (F, 120)
throat_flash = d["throat_flash"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(pos)
N_BALLS = pos.shape[1]

R_RIM = 2.08
R_THROAT = 0.28


def funnel_z(r):
    return -1.48 / (r + 0.34) + 1.48 / (R_RIM + 0.34)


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
sc.view_settings.exposure = 0.08

# Velvety obsidian-indigo background + crisp studio HDRI reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.006, 0.014, 1.0)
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

# Elevated 43° Museum Macro Angle — frames the entire 2.08-radius golden funnel with plush black margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -8.55, 6.95)
cam_ob.rotation_euler = (Vector((0.0, 0.0, -0.15)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.2, -5.0, 6.8), 235.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.2, 3.0, 4.8), 165.0, 3.0, (0.45, 0.82, 1.00)),
    ("RimR", (5.2,  3.0, 4.4), 165.0, 2.8, (1.00, 0.76, 0.34)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Sculpted 3D Hyperbolic Gravity-Well Funnel (pure bmesh double-walled smooth shell!)
m_well = bpy.data.materials.new("ObsidianBronzeWell")
m_well.use_nodes = True
bw = m_well.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (0.032, 0.026, 0.022, 1.0)
bw.inputs["Metallic"].default_value = 0.76
bw.inputs["Roughness"].default_value = 0.15
bw.inputs["Coat Weight"].default_value = 0.45
bw.inputs["Specular IOR Level"].default_value = 0.32

bm = bmesh.new()
N_SEG = 96
N_RINGS = 36
r_vals = np.geomspace(R_THROAT, R_RIM, N_RINGS)
rings_in = []
for rv in r_vals:
    zv = funnel_z(float(rv))
    ring = [bm.verts.new((float(rv) * math.cos(2 * math.pi * k / N_SEG),
                          float(rv) * math.sin(2 * math.pi * k / N_SEG), zv)) for k in range(N_SEG)]
    rings_in.append(ring)
# Add short straight throat cylinder drop so center looks deep & bottomless
ring_deep = [bm.verts.new((R_THROAT * math.cos(2 * math.pi * k / N_SEG),
                           R_THROAT * math.sin(2 * math.pi * k / N_SEG), funnel_z(R_THROAT) - 0.65)) for k in range(N_SEG)]
rings_in.insert(0, ring_deep)

for j in range(len(rings_in) - 1):
    r0, r1 = rings_in[j], rings_in[j + 1]
    for k in range(N_SEG):
        k2 = (k + 1) % N_SEG
        bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))

me_well = bpy.data.meshes.new("FunnelWell")
bm.to_mesh(me_well); bm.free()
ob_well = bpy.data.objects.new("FunnelWell", me_well)
sc.collection.objects.link(ob_well)
for p in me_well.polygons:
    p.use_smooth = True
ob_well.data.materials.append(m_well)
solid = ob_well.modifiers.new("Solid", "SOLIDIFY")
solid.thickness = 0.055
solid.offset = -1.0

# Brushed-gold gallery rim & 5 precision elevation contour rings tracing the hyperbolic curve!
m_gold = bpy.data.materials.new("FunnelGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14
bg.inputs["Emission Color"].default_value = (1.00, 0.80, 0.32, 1.0)
bg.inputs["Emission Strength"].default_value = 0.08

# Bold outer bezel + 4 fine depth rings
for r_c, minor_r in [(R_RIM + 0.02, 0.052), (R_RIM + 0.12, 0.018), (1.58, 0.011), (1.12, 0.011), (0.70, 0.012)]:
    zc = funnel_z(min(r_c, R_RIM)) + (0.015 if r_c >= R_RIM else 0.005)
    bpy.ops.mesh.primitive_torus_add(major_radius=r_c, minor_radius=minor_r, major_segments=120, minor_segments=18, location=(0, 0, zc))
    ob = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob.data.materials.append(m_gold)

# Pulsing molten-gold throat vortex ring (blazes when marbles plunge & explodes at T_ZERO!)
m_throat = bpy.data.materials.new("ThroatGold")
m_throat.use_nodes = True
bt = m_throat.node_tree.nodes["Principled BSDF"]
bt.inputs["Base Color"].default_value = (1.00, 0.84, 0.36, 1.0)
bt.inputs["Metallic"].default_value = 0.96
bt.inputs["Roughness"].default_value = 0.12
bt.inputs["Emission Color"].default_value = (1.00, 0.80, 0.28, 1.0)
bt.inputs["Emission Strength"].default_value = 0.5
bpy.ops.mesh.primitive_torus_add(major_radius=R_THROAT + 0.01, minor_radius=0.026, major_segments=96, minor_segments=20, location=(0, 0, funnel_z(R_THROAT) + 0.01))
ob_th = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_th.data.materials.append(m_throat)

# 120 Glossy Jewel-Crystal Marbles (Native Cycles Mesh-to-Points sphere cloud with per-marble RGB & emit!)
m_ball = bpy.data.materials.new("VortexMarbles")
m_ball.use_nodes = True
bn, bl = m_ball.node_tree.nodes, m_ball.node_tree.links
bbs = bn["Principled BSDF"]
bbs.inputs["Metallic"].default_value = 0.18
bbs.inputs["Roughness"].default_value = 0.05
bbs.inputs["Coat Weight"].default_value = 1.0
bbs.inputs["Coat Roughness"].default_value = 0.03
na_col = bn.new("ShaderNodeAttribute"); na_col.attribute_name = "col"
na_em = bn.new("ShaderNodeAttribute"); na_em.attribute_name = "emit"
bl.new(na_col.outputs["Color"], bbs.inputs["Base Color"])
bl.new(na_col.outputs["Color"], bbs.inputs["Emission Color"])
bl.new(na_em.outputs["Fac"], bbs.inputs["Emission Strength"])

me_b = bpy.data.meshes.new("MarbleCloud")
me_b.from_pydata([(0.0, 0.0, 0.0)] * N_BALLS, [], [])
me_b.attributes.new("rad", "FLOAT", "POINT")
me_b.attributes.new("col", "FLOAT_COLOR", "POINT")
me_b.attributes.new("emit", "FLOAT", "POINT")
ob_b = bpy.data.objects.new("MarbleCloud", me_b)
sc.collection.objects.link(ob_b)
mod_b = ob_b.modifiers.new("GN", "NODES")
nt_b = bpy.data.node_groups.new("NT_Balls", "GeometryNodeTree")
mod_b.node_group = nt_b
nt_b.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_b.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt_b.nodes.new("NodeGroupInput"), nt_b.nodes.new("NodeGroupOutput")
nm2p = nt_b.nodes.new("GeometryNodeMeshToPoints")
nrad = nt_b.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
nsm = nt_b.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m_ball
nt_b.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt_b.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
nt_b.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
nt_b.links.new(nsm.outputs["Geometry"], no.inputs[0])

# Champagne-Gold Fountain Sparks Cloud (280 spheres!)
m_sp = bpy.data.materials.new("VortexSparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.45, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.40, 1.0)
bsp.inputs["Emission Strength"].default_value = 5.5
me_s = bpy.data.meshes.new("SparksCloud")
me_s.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
me_s.attributes.new("rad", "FLOAT", "POINT")
ob_s = bpy.data.objects.new("SparksCloud", me_s)
sc.collection.objects.link(ob_s)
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

rgba_flat = np.ones((N_BALLS, 4), dtype=np.float32)
rgba_flat[:, :3] = ball_rgb
rgba_flat = rgba_flat.ravel()
me_b.attributes["col"].data.foreach_set("color", rgba_flat)

for f in frame_list:
    sc.frame_set(f)
    me_b.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    me_b.attributes["rad"].data.foreach_set("value", rad[f].astype(np.float32))
    me_b.attributes["emit"].data.foreach_set("value", ball_emit[f].astype(np.float32))
    me_b.update()

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    tf = float(throat_flash[f])
    bt.inputs["Emission Strength"].default_value = 0.55 + 4.8 * tf

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
