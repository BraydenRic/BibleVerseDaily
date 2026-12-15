"""Blender 4.5 Cycles OptiX scene for lissajous/ — 3D Glowing Iridescent Musical Harmony Lissajous Knot!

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
pos = d["pos"]            # (F, 480, 3)
rad = d["rad"]            # (F, 480)
pt_rgb = d["pt_rgb"]      # (480, 3)
emit = d["emit"]          # (F, 480)
orb_pos = d["orb_pos"]    # (F, 3)
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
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
sc.view_settings.exposure = 0.08

# Velvety midnight-indigo oscilloscope gallery sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.005, 0.014, 1.0)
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

# Luxury Oscilloscope Gallery Portrait Framing — brushed-gold square reticle + 3D ribbon cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.55, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -5.2, 4.6), 220.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 2.5, 3.2), 165.0, 3.0, (0.44, 0.86, 1.00)),
    ("RimR", (5.0,  2.5, -2.8), 165.0, 2.8, (1.00, 0.72, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Delicate brushed-gold circular & crosshair harmonic scope bezel behind the 3D crystal ribbon!
m_gold = bpy.data.materials.new("ScopeGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

bpy.ops.mesh.primitive_torus_add(major_radius=2.04, minor_radius=0.032, major_segments=120, minor_segments=18, location=(0, 0.65, 0))
r_out = bpy.context.active_object; r_out.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); r_out.data.materials.append(m_gold)
# Hairline golden X & Z scope axes behind the curve
for rot_a in [(0, math.pi / 2, 0), (0, 0, 0)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.008, depth=4.04, location=(0, 0.72, 0))
    ax = bpy.context.active_object; ax.rotation_euler = rot_a; ax.data.materials.append(m_gold)

# 480-Bead Continuous Iridescent Crystal Ribbon (Native Cycles Mesh-to-Points!)
m_rib = bpy.data.materials.new("LissajousRibbon")
m_rib.use_nodes = True
rn, rl = m_rib.node_tree.nodes, m_rib.node_tree.links
rbs = rn["Principled BSDF"]
rbs.inputs["Metallic"].default_value = 0.20
rbs.inputs["Roughness"].default_value = 0.05
rbs.inputs["Coat Weight"].default_value = 1.0
na_col = rn.new("ShaderNodeAttribute"); na_col.attribute_name = "col"
na_em = rn.new("ShaderNodeAttribute"); na_em.attribute_name = "emit"
rl.new(na_col.outputs["Color"], rbs.inputs["Base Color"])
rl.new(na_col.outputs["Color"], rbs.inputs["Emission Color"])
rl.new(na_em.outputs["Fac"], rbs.inputs["Emission Strength"])

me_r = bpy.data.meshes.new("RibbonCloud")
me_r.from_pydata([(0.0, 0.0, 0.0)] * N_PTS, [], [])
me_r.attributes.new("rad", "FLOAT", "POINT")
me_r.attributes.new("col", "FLOAT_COLOR", "POINT")
me_r.attributes.new("emit", "FLOAT", "POINT")
ob_r = bpy.data.objects.new("RibbonCloud", me_r); sc.collection.objects.link(ob_r)
mod_r = ob_r.modifiers.new("GN", "NODES")
nt_r = bpy.data.node_groups.new("NT_Ribbon", "GeometryNodeTree")
mod_r.node_group = nt_r
nt_r.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_r.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt_r.nodes.new("NodeGroupInput"), nt_r.nodes.new("NodeGroupOutput")
nm2p = nt_r.nodes.new("GeometryNodeMeshToPoints")
nrad = nt_r.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
nsm = nt_r.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m_rib
nt_r.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt_r.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
nt_r.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
nt_r.links.new(nsm.outputs["Geometry"], no.inputs[0])

# Blazing White-Gold Harmonic Tracer Bead!
m_orb = bpy.data.materials.new("HarmonicOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.96, 0.84, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.92, 0.66, 1.0)
bo.inputs["Emission Strength"].default_value = 5.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.095, location=(0, 0, 0))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

# Golden Sparks Cloud (200 spheres!)
m_sp = bpy.data.materials.new("HarmonicSparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.46, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.40, 1.0)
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

rgba = np.ones((N_PTS, 4), dtype=np.float32)
rgba[:, :3] = pt_rgb
me_r.attributes["col"].data.foreach_set("color", rgba.ravel())

for f in frame_list:
    sc.frame_set(f)
    me_r.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    me_r.attributes["rad"].data.foreach_set("value", rad[f].astype(np.float32))
    me_r.attributes["emit"].data.foreach_set("value", emit[f].astype(np.float32))
    me_r.update()

    ob_orb.location = tuple(float(v) for v in orb_pos[f])

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
