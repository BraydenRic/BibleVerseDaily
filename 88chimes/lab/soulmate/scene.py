"""Blender 4.5 Cycles OptiX scene for soulmate/ — Chaos-to-Peace Golden Lotus Serenity Story!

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
pos = d["pos"]            # (F, 180, 3)
rad = d["rad"]            # (F, 180)
rgb = d["rgb"]            # (F, 180, 3)
emit = d["emit"]          # (F, 180)
orb_a = d["orb_a"]
orb_b = d["orb_b"]
orb_b_rad = d["orb_b_rad"]
wave_r = d["wave_r"]
wave_vis = d["wave_vis"]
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

# Velvety midnight-indigo gallery sky + crisp studio HDRI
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
w_bg_refl.inputs["Strength"].default_value = 0.54
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean Circular Medallion Framing — 2.02-radius gold halo framed cleanly below emotional story HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.55, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -5.2, 4.6), 220.0, 3.2, (1.00, 0.94, 0.86)),
    ("RimL", (-5.0, 2.5, 3.2), 165.0, 3.0, (0.36, 0.86, 1.00)),
    ("RimR", (5.0,  2.5, -2.8), 165.0, 2.8, (1.00, 0.74, 0.44)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("PeaceGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

bpy.ops.mesh.primitive_torus_add(major_radius=2.04, minor_radius=0.040, major_segments=120, minor_segments=18, location=(0, 0, 0))
outer = bpy.context.active_object; outer.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); outer.data.materials.append(m_gold)

# Expanding Golden Serenity Ripple Wave Torus!
m_wave = bpy.data.materials.new("SerenityWave")
m_wave.use_nodes = True
bw = m_wave.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (1.00, 0.88, 0.48, 1.0)
bw.inputs["Emission Color"].default_value = (1.00, 0.86, 0.40, 1.0)
bw.inputs["Emission Strength"].default_value = 0.0
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.016, major_segments=96, minor_segments=14, location=(0, -0.05, 0))
ob_wave = bpy.context.active_object; ob_wave.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_wave.data.materials.append(m_wave)

# Hero Orb A (warm rose-champagne) & Hero Orb B (calm radiant sapphire-gold!)
m_a = bpy.data.materials.new("OrbA")
m_a.use_nodes = True
ba = m_a.node_tree.nodes["Principled BSDF"]
ba.inputs["Base Color"].default_value = (1.00, 0.56, 0.68, 1.0)
ba.inputs["Roughness"].default_value = 0.04
ba.inputs["Coat Weight"].default_value = 1.0
ba.inputs["Emission Color"].default_value = (1.00, 0.58, 0.68, 1.0)
ba.inputs["Emission Strength"].default_value = 3.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.125, location=(0, 0, 0))
ob_a = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_a.data.materials.append(m_a)

m_b = bpy.data.materials.new("OrbB")
m_b.use_nodes = True
bb = m_b.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.48, 0.88, 1.00, 1.0)
bb.inputs["Roughness"].default_value = 0.04
bb.inputs["Coat Weight"].default_value = 1.0
bb.inputs["Emission Color"].default_value = (0.62, 0.92, 1.00, 1.0)
bb.inputs["Emission Strength"].default_value = 3.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(2.2, 0, 0))
ob_b = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_b.data.materials.append(m_b)

# 180 Transforming Chaos->Peace Crystal Pearls (Native Cycles Mesh-to-Points!)
m_pts = bpy.data.materials.new("ChaosPeacePearls")
m_pts.use_nodes = True
pn, pl = m_pts.node_tree.nodes, m_pts.node_tree.links
pbs = pn["Principled BSDF"]
pbs.inputs["Metallic"].default_value = 0.18
pbs.inputs["Roughness"].default_value = 0.06
pbs.inputs["Coat Weight"].default_value = 1.0
na_col = pn.new("ShaderNodeAttribute"); na_col.attribute_name = "col"
na_em = pn.new("ShaderNodeAttribute"); na_em.attribute_name = "emit"
pl.new(na_col.outputs["Color"], pbs.inputs["Base Color"])
pl.new(na_col.outputs["Color"], pbs.inputs["Emission Color"])
pl.new(na_em.outputs["Fac"], pbs.inputs["Emission Strength"])

me_p = bpy.data.meshes.new("PearlCloud")
me_p.from_pydata([(0.0, 0.0, 0.0)] * N_PTS, [], [])
me_p.attributes.new("rad", "FLOAT", "POINT")
me_p.attributes.new("col", "FLOAT_COLOR", "POINT")
me_p.attributes.new("emit", "FLOAT", "POINT")
ob_p = bpy.data.objects.new("PearlCloud", me_p); sc.collection.objects.link(ob_p)
mod_p = ob_p.modifiers.new("GN", "NODES")
nt_p = bpy.data.node_groups.new("NT_Pearls", "GeometryNodeTree")
mod_p.node_group = nt_p
nt_p.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_p.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt_p.nodes.new("NodeGroupInput"), nt_p.nodes.new("NodeGroupOutput")
nm2p = nt_p.nodes.new("GeometryNodeMeshToPoints")
nrad = nt_p.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
nsm = nt_p.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m_pts
nt_p.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt_p.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
nt_p.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
nt_p.links.new(nsm.outputs["Geometry"], no.inputs[0])

rgba_buf = np.ones((N_PTS, 4), dtype=np.float32)

for f in frame_list:
    sc.frame_set(f)
    me_p.vertices.foreach_set("co", pos[f].astype(np.float32).ravel())
    me_p.attributes["rad"].data.foreach_set("value", rad[f].astype(np.float32))
    rgba_buf[:, :3] = rgb[f]
    me_p.attributes["col"].data.foreach_set("color", rgba_buf.ravel())
    me_p.attributes["emit"].data.foreach_set("value", emit[f].astype(np.float32))
    me_p.update()

    ob_a.location = tuple(float(v) for v in orb_a[f])
    rb = float(orb_b_rad[f])
    if rb > 0.002:
        ob_b.hide_render = False
        ob_b.location = tuple(float(v) for v in orb_b[f])
        ob_b.scale = (rb, rb, rb)
    else:
        ob_b.hide_render = True

    wv = float(wave_vis[f])
    if wv > 0.02:
        ob_wave.hide_render = False
        wr = float(wave_r[f])
        ob_wave.scale = (wr, wr, wr)
        bw.inputs["Emission Strength"].default_value = 4.2 * wv
    else:
        ob_wave.hide_render = True

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
