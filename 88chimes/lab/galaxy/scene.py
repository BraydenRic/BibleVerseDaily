"""Blender 4.5 Cycles OptiX scene for galaxy/ — 1,000-Star 3D Golden Spiral Milky Way Galaxy Formation!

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
pos = d["pos"]              # (F, 1000, 3)
rad = d["rad"]              # (F, 1000)
star_rgb = d["star_rgb"]    # (1000, 3)
emit = d["emit"]            # (F, 1000)
core_glow = d["core_glow"]  # (F,)
TOTAL = len(pos)
N_STARS = pos.shape[1]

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

# Deep cosmic pitch-velvet void + subtle studio reflections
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
w_bg_refl.inputs["Strength"].default_value = 0.42
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Deep-Space Observatory Framing — entire 2.15-radius tilted Milky Way galaxy cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.45, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Delicate brushed-gold cosmic observatory astrolabe bezel framing the birth of the galaxy!
m_gold = bpy.data.materials.new("GalaxyGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16
bpy.ops.mesh.primitive_torus_add(major_radius=2.24, minor_radius=0.028, major_segments=120, minor_segments=18, location=(0, 0, 0))
ob_rim = bpy.context.active_object; ob_rim.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_rim.data.materials.append(m_gold)

# Blazing Molten-Gold Galactic Core Nucleus!
m_core = bpy.data.materials.new("GalacticNucleus")
m_core.use_nodes = True
b_core = m_core.node_tree.nodes["Principled BSDF"]
b_core.inputs["Base Color"].default_value = (1.00, 0.90, 0.56, 1.0)
b_core.inputs["Emission Color"].default_value = (1.00, 0.86, 0.44, 1.0)
b_core.inputs["Emission Strength"].default_value = 1.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.16, location=(0, 0, 0))
ob_core = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_core.data.materials.append(m_core)

# 1,000 Luminous Thermal-Colored Galaxy Stars (Native Cycles Mesh-to-Points!)
m_st = bpy.data.materials.new("GalaxyStars")
m_st.use_nodes = True
sn, sl = m_st.node_tree.nodes, m_st.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Roughness"].default_value = 0.08
na_col = sn.new("ShaderNodeAttribute"); na_col.attribute_name = "col"
na_em = sn.new("ShaderNodeAttribute"); na_em.attribute_name = "emit"
sl.new(na_col.outputs["Color"], sbs.inputs["Base Color"])
sl.new(na_col.outputs["Color"], sbs.inputs["Emission Color"])
sl.new(na_em.outputs["Fac"], sbs.inputs["Emission Strength"])

me_s = bpy.data.meshes.new("StarsCloud")
me_s.from_pydata([(0.0, 0.0, 0.0)] * N_STARS, [], [])
me_s.attributes.new("rad", "FLOAT", "POINT")
me_s.attributes.new("col", "FLOAT_COLOR", "POINT")
me_s.attributes.new("emit", "FLOAT", "POINT")
ob_s = bpy.data.objects.new("StarsCloud", me_s); sc.collection.objects.link(ob_s)
mod_s = ob_s.modifiers.new("GN", "NODES")
nt_s = bpy.data.node_groups.new("NT_Galaxy", "GeometryNodeTree")
mod_s.node_group = nt_s
nt_s.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_s.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt_s.nodes.new("NodeGroupInput"), nt_s.nodes.new("NodeGroupOutput")
nm2p = nt_s.nodes.new("GeometryNodeMeshToPoints")
nrad = nt_s.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
nsm = nt_s.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m_st
nt_s.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt_s.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
nt_s.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
nt_s.links.new(nsm.outputs["Geometry"], no.inputs[0])

rgba = np.ones((N_STARS, 4), dtype=np.float32)
rgba[:, :3] = star_rgb
me_s.attributes["col"].data.foreach_set("color", rgba.ravel())

for f in frame_list:
    sc.frame_set(f)
    me_s.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", rad[f].astype(np.float32))
    me_s.attributes["emit"].data.foreach_set("value", emit[f].astype(np.float32))
    me_s.update()

    cg = float(core_glow[f])
    b_core.inputs["Emission Strength"].default_value = cg
    sc_c = 0.55 + 0.65 * min(1.0, cg / 4.5)
    ob_core.scale = (sc_c, sc_c, sc_c)

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
