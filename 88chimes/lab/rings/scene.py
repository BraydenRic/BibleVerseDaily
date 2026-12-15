"""Blender 4.5 Cycles OptiX scene for rings/ — 12 Nested 3D Golden Gimbal Gyroscope Rings & Portal Alignment!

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
ring_r = d["ring_r"]
ring_rgb = d["ring_rgb"]
rot_x = d["rot_x"]
rot_z = d["rot_z"]
ring_emit = d["ring_emit"]
portal_glow = d["portal_glow"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(rot_x)
N_RINGS = len(ring_r)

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

# Deep obsidian cosmic astrolabe sky + crisp studio HDRI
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
w_bg_refl.inputs["Strength"].default_value = 0.62
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean front-facing cosmic astrolabe framing — entire 1.98-radius tumbling gimbal sphere framed below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.85, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",   (4.2, -5.5, 4.8), 240.0, 3.2, (1.00, 0.94, 0.84)),
    ("Front", (0.0, -7.2, 0.6), 160.0, 4.2, (0.98, 0.94, 0.88)),
    ("RimL",  (-5.0, 2.5, 3.5), 170.0, 3.0, (0.42, 0.86, 1.00)),
    ("RimR",  (5.0,  2.5, -3.0), 170.0, 2.8, (1.00, 0.74, 0.34)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("GimbalGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

# Outer stationary brushed-gold gallery compass frame (r = 2.12, sits coplanar facing camera!)
bpy.ops.mesh.primitive_torus_add(major_radius=2.14, minor_radius=0.036, major_segments=120, minor_segments=18, location=(0, 0, 0))
outer = bpy.context.active_object; outer.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); outer.data.materials.append(m_gold)

# 12 Nested Dual-Torus Gimbal Rings (Outer brushed-gold structural ring + Inner glowing jewel crystal core!)
ring_roots = []
ring_bsdfs = []
for i in range(N_RINGS):
    root = bpy.data.objects.new(f"Gimbal_{i}", None)
    sc.collection.objects.link(root)

    rr = float(ring_r[i])
    col = tuple(float(c) for c in ring_rgb[i])
    mj = bpy.data.materials.new(f"RingJewel_{i}")
    mj.use_nodes = True
    bj = mj.node_tree.nodes["Principled BSDF"]
    bj.inputs["Base Color"].default_value = (*col, 1.0)
    bj.inputs["Metallic"].default_value = 0.25
    bj.inputs["Roughness"].default_value = 0.06
    bj.inputs["Coat Weight"].default_value = 1.0
    bj.inputs["Emission Color"].default_value = (*col, 1.0)
    bj.inputs["Emission Strength"].default_value = 0.40

    # Structural brushed-gold torus oriented face-on in XZ plane at root rotation (0, 0, 0)!
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.030, major_segments=96, minor_segments=16, location=(0, 0, 0))
    t_gold = bpy.context.active_object; t_gold.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth()
    t_gold.data.materials.append(m_gold); t_gold.parent = root

    # Luminous jewel crystal inner ring inlaid just inside the gold ring!
    bpy.ops.mesh.primitive_torus_add(major_radius=rr - 0.032, minor_radius=0.017, major_segments=96, minor_segments=14, location=(0, 0, 0))
    t_jew = bpy.context.active_object; t_jew.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth()
    t_jew.data.materials.append(mj); t_jew.parent = root

    ring_roots.append(root)
    ring_bsdfs.append(bj)

# Central Blazing Portal Diamond Sphere (ignites intensely at 100% PORTAL ALIGNED!)
m_core = bpy.data.materials.new("PortalCore")
m_core.use_nodes = True
b_core = m_core.node_tree.nodes["Principled BSDF"]
b_core.inputs["Base Color"].default_value = (0.76, 0.94, 1.00, 1.0)
b_core.inputs["Roughness"].default_value = 0.03
b_core.inputs["Coat Weight"].default_value = 1.0
b_core.inputs["Emission Color"].default_value = (0.80, 0.95, 1.00, 1.0)
b_core.inputs["Emission Strength"].default_value = 0.35
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.22, location=(0, 0, 0))
ob_core = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_core.data.materials.append(m_core)

# Portal Celebration Sparks Cloud (260 golden-cyan spheres!)
m_sp = bpy.data.materials.new("PortalSparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.48, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.42, 1.0)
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
    for i in range(N_RINGS):
        ring_roots[i].rotation_euler = (float(rot_x[f, i]), 0.0, float(rot_z[f, i]))
        ring_bsdfs[i].inputs["Emission Strength"].default_value = float(ring_emit[f, i])

    pg = float(portal_glow[f])
    b_core.inputs["Emission Strength"].default_value = 0.35 + 5.2 * pg
    sc_c = 0.72 + 0.55 * min(1.0, pg)
    ob_core.scale = (sc_c, sc_c, sc_c)

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
