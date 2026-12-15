"""Blender 4.5 Cycles OptiX scene for tree/ — 3D Brushed-Gold Recursive Fractal Sakura Crystal Bonsai!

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
BASE_Z = float(d["base_z"])
b_p0 = d["b_p0"]          # (127, 3)
b_p1 = d["b_p1"]          # (127, 3)
b_rad = d["b_rad"]        # (127,)
b_prog = d["b_prog"]      # (F, 127)
bl_pos = d["bl_pos"]      # (128, 3)
bl_rad = d["bl_rad"]      # (128,)
bl_rgb = d["bl_rgb"]      # (128, 3)
bl_scale = d["bl_scale"]  # (F, 128)
bl_emit = d["bl_emit"]    # (F, 128)
tree_yaw = d["tree_yaw"]  # (F,)
N_B = len(b_rad)
N_BL = len(bl_rad)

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
sc.view_settings.exposure = 0.14

# Deep midnight botanical gallery void
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.002, 0.004, 0.010, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.50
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
cam_ob.location = (0.0, -11.2, 0.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.15)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Materials: Sculpted Brushed Gold Limbs + Glossy Obsidian Bonsai Pedestal
m_gold = bpy.data.materials.new("BonsaiGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

m_pot = bpy.data.materials.new("ObsidianPot")
m_pot.use_nodes = True
bp = m_pot.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.012, 0.015, 0.022, 1.0)
bp.inputs["Metallic"].default_value = 0.16
bp.inputs["Roughness"].default_value = 0.12
bp.inputs["Coat Weight"].default_value = 0.70

# Luxury Minimalist Obsidian & Gold Bonsai Planter Pedestal
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.18, depth=0.22, location=(0, 0, BASE_Z - 0.11))
ob_pot = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_pot.data.materials.append(m_pot)
bpy.ops.mesh.primitive_torus_add(major_radius=1.18, minor_radius=0.028, major_segments=96, minor_segments=16, location=(0, 0, BASE_Z))
ob_prim = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_prim.data.materials.append(m_gold)
# Glowing Golden Origin Seed resting at the base of the trunk!
m_seed = bpy.data.materials.new("GoldSeed")
m_seed.use_nodes = True
bse = m_seed.node_tree.nodes["Principled BSDF"]
bse.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bse.inputs["Emission Color"].default_value = (1.00, 0.82, 0.34, 1.0)
bse.inputs["Emission Strength"].default_value = 4.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.11, location=(0, 0, BASE_Z + 0.05))
ob_seed = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_seed.data.materials.append(m_seed)

# Tree Showcase Root Empty (gently rocks in 3D!)
tree_root = bpy.data.objects.new("TreeRoot", None)
sc.collection.objects.link(tree_root)

# 127 Brushed-Gold Tapered Fractal Limbs (shared mesh data for ultra-fast GPU update!)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.0, radius2=0.72, depth=1.0, location=(0, 0, -20.0))
limb_proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
limb_mesh = limb_proto.data
bpy.data.objects.remove(limb_proto)

limb_obs = []
z_up = Vector((0.0, 0.0, 1.0))
limb_rots = []
limb_lens = []
for i in range(N_B):
    va = Vector(b_p0[i]); vb = Vector(b_p1[i])
    diff = vb - va
    L = max(float(diff.length), 1e-4)
    rot = z_up.rotation_difference(diff.normalized()).to_euler()
    limb_rots.append(rot)
    limb_lens.append(L)
    ob = bpy.data.objects.new(f"Limb_{i}", limb_mesh)
    sc.collection.objects.link(ob)
    ob.data.materials.append(m_gold) if i == 0 else None
    ob.rotation_euler = rot
    ob.parent = tree_root
    limb_obs.append(ob)
limb_mesh.materials.append(m_gold)

# 128 Faceted Sakura-Rose & Gold Crystal Blossoms (GN Instance on Points — super crisp & fast!)
m_bl = bpy.data.materials.new("SakuraBlossoms")
m_bl.use_nodes = True
bn, bll = m_bl.node_tree.nodes, m_bl.node_tree.links
bbl = bn["Principled BSDF"]
bbl.inputs["Roughness"].default_value = 0.08
bbl.inputs["Coat Weight"].default_value = 1.0
ac = bn.new("ShaderNodeAttribute"); ac.attribute_name = "col"; ac.attribute_type = "INSTANCER"
ae = bn.new("ShaderNodeAttribute"); ae.attribute_name = "emit"; ae.attribute_type = "INSTANCER"
bll.new(ac.outputs["Color"], bbl.inputs["Base Color"])
bll.new(ac.outputs["Color"], bbl.inputs["Emission Color"])
bll.new(ae.outputs["Fac"], bbl.inputs["Emission Strength"])

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, -20.0))
bl_proto = bpy.context.active_object
bl_proto.data.materials.append(m_bl)
bl_proto.hide_render = True; bl_proto.hide_viewport = True

mesh_bl = bpy.data.meshes.new("BlossomPts")
mesh_bl.from_pydata(bl_pos.tolist(), [], [])
mesh_bl.attributes.new("col", "FLOAT_COLOR", "POINT")
mesh_bl.attributes.new("emit", "FLOAT", "POINT")
mesh_bl.attributes.new("scl", "FLOAT", "POINT")
ob_bl = bpy.data.objects.new("BlossomPts", mesh_bl)
sc.collection.objects.link(ob_bl)
ob_bl.parent = tree_root

cflat = np.ones((N_BL, 4), dtype=np.float32); cflat[:, :3] = bl_rgb
mesh_bl.attributes["col"].data.foreach_set("color", cflat.ravel())

gn = ob_bl.modifiers.new("BlossomInst", "NODES")
ng = bpy.data.node_groups.new("BlossomInstGN", "GeometryNodeTree")
gn.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
oinf = ng.nodes.new("GeometryNodeObjectInfo"); oinf.inputs["Object"].default_value = bl_proto
sin = ng.nodes.new("GeometryNodeInputNamedAttribute"); sin.data_type = "FLOAT"; sin.inputs["Name"].default_value = "scl"
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
ng.links.new(ni.outputs["Geometry"], iop.inputs["Points"])
ng.links.new(oinf.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(sin.outputs["Attribute"], iop.inputs["Scale"])
ng.links.new(iop.outputs["Instances"], no.inputs["Geometry"])

# Botanical conservatory 3-point lighting
for name, loc, tgt, energy, sz, col in [
    ("KeyWarm",  ( 3.4, -5.0, 3.6), (0, 0, -0.2), 260, 3.8, (1.00, 0.90, 0.72)),
    ("FillRose", (-3.6, -4.4, 2.2), (0, 0, -0.2), 175, 4.2, (0.96, 0.80, 0.92)),
    ("BackRim",  ( 0.0,  4.8, 3.0), (0, 0,  0.0), 210, 4.2, (1.00, 0.88, 0.66)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = sz; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

for f in frame_list:
    tree_root.rotation_euler = (0.0, 0.0, float(tree_yaw[f]))
    for i in range(N_B):
        p = float(b_prog[f, i])
        if p <= 0.005:
            limb_obs[i].location = (0.0, 0.0, -9.0)
            limb_obs[i].scale = (0.001, 0.001, 0.001)
        else:
            va = Vector(b_p0[i]); vb = Vector(b_p1[i])
            vend = va.lerp(vb, p)
            limb_obs[i].location = (va + vend) * 0.5
            r = float(b_rad[i]) * (0.35 + 0.65 * p)
            limb_obs[i].scale = (r, r, limb_lens[i] * p)
    mesh_bl.attributes["scl"].data.foreach_set("value", (bl_rad * bl_scale[f]).astype(np.float32))
    mesh_bl.attributes["emit"].data.foreach_set("value", bl_emit[f])
    mesh_bl.update()
    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
