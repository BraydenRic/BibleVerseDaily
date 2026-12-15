"""Blender 4.5 Cycles OptiX scene for golden/ — 260-Crystal Golden Angle (137.508°) Astrolabe!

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
pos = d["pos"]              # (F, 260, 3)
seed_rad = d["seed_rad"]    # (260,)
base_rgb = d["base_rgb"]    # (260, 3)
emit = d["emit"]            # (F, 260)
angles = d["angles"]        # (F,)
lock_glow = d["lock_glow"]  # (F,)
TOTAL = len(pos)
N_SEEDS = pos.shape[1]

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

# Deep midnight obsidian gallery world + HDRI reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.006, 0.008, 0.015, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.58
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean hero frontal medallion framing with crisp breathing space below top HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.85, 0.85)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.72)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Sculpted jewelry lights (visible_glossy=False to keep obsidian plate spotless!)
for name, loc, energy, size, col in [
    ("Key",  (3.6, -4.8, 4.4), 210.0, 3.0, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, -2.0, 2.2), 160.0, 3.0, (0.55, 0.86, 1.00)),
    ("RimR", (4.8, -2.0, -2.5), 150.0, 2.8, (1.00, 0.72, 0.42)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Brushed Gold Astrolabe Bezel & Dark Velvet Obsidian Medallion Backing Disc
m_gold = bpy.data.materials.new("AstrolabeGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16
bg.inputs["Emission Color"].default_value = (1.00, 0.82, 0.32, 1.0)
bg.inputs["Emission Strength"].default_value = 0.08

m_disc = bpy.data.materials.new("ObsidianDisc")
m_disc.use_nodes = True
bd = m_disc.node_tree.nodes["Principled BSDF"]
bd.inputs["Base Color"].default_value = (0.012, 0.014, 0.022, 1.0)
bd.inputs["Metallic"].default_value = 0.25
bd.inputs["Roughness"].default_value = 0.28

bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=2.04, depth=0.14, location=(0.0, 0.08, 0.0))
disc = bpy.context.active_object
disc.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
bpy.ops.object.shade_smooth()
disc.data.materials.append(m_disc)

# Double brushed-gold astrolabe bezel rings
for r_maj, r_min, y_pos in [(2.05, 0.045, -0.02), (2.16, 0.018, 0.02)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min, major_segments=120, minor_segments=20, location=(0.0, y_pos, 0.0))
    ob = bpy.context.active_object
    ob.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(m_gold)

# 36 Brushed-Gold Compass Degree Ticks around the outer astrolabe rim!
for k in range(36):
    ang = k * (2.0 * math.pi / 36.0)
    is_maj = (k % 3 == 0)
    r_tk = 2.11
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(r_tk * math.cos(ang), -0.02, r_tk * math.sin(ang)))
    tk = bpy.context.active_object
    tk.scale = (0.095 if is_maj else 0.055, 0.024, 0.018 if is_maj else 0.012)
    tk.rotation_euler = (0.0, -ang, 0.0)
    tk.data.materials.append(m_gold)

# Faceted Jewel Seed Prototype instanced across all 260 seeds via Geometry Nodes!
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1.0, location=(0, 0, 0))
seed_proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
sc.collection.objects.unlink(seed_proto)

s_mat = bpy.data.materials.new("SeedJewel")
s_mat.use_nodes = True
sn, sl = s_mat.node_tree.nodes, s_mat.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Metallic"].default_value = 0.22
sbs.inputs["Roughness"].default_value = 0.06
sbs.inputs["Coat Weight"].default_value = 1.0
sbs.inputs["Coat Roughness"].default_value = 0.02
s_col = sn.new("ShaderNodeAttribute"); s_col.attribute_type = "INSTANCER"; s_col.attribute_name = "scol"
s_emi = sn.new("ShaderNodeAttribute"); s_emi.attribute_type = "INSTANCER"; s_emi.attribute_name = "semi"
sl.new(s_col.outputs["Color"], sbs.inputs["Base Color"])
sl.new(s_col.outputs["Color"], sbs.inputs["Emission Color"])
sl.new(s_emi.outputs["Fac"], sbs.inputs["Emission Strength"])
seed_proto.data.materials.append(s_mat)

seed_me = bpy.data.meshes.new("SeedCloud")
seed_ob = bpy.data.objects.new("SeedCloud", seed_me)
sc.collection.objects.link(seed_ob)
sm = seed_ob.modifiers.new("GN", "NODES")
snt = bpy.data.node_groups.new("SeedGN", "GeometryNodeTree")
sm.node_group = snt
snt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
snt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
si, so = snt.nodes.new("NodeGroupInput"), snt.nodes.new("NodeGroupOutput")
soi = snt.nodes.new("GeometryNodeObjectInfo"); soi.inputs["Object"].default_value = seed_proto
sr_a = snt.nodes.new("GeometryNodeInputNamedAttribute"); sr_a.data_type = "FLOAT"; sr_a.inputs["Name"].default_value = "srad"
siop = snt.nodes.new("GeometryNodeInstanceOnPoints")
snt.links.new(si.outputs[0], siop.inputs["Points"])
snt.links.new(soi.outputs["Geometry"], siop.inputs["Instance"])
snt.links.new(sr_a.outputs["Attribute"], siop.inputs["Scale"])
snt.links.new(siop.outputs["Instances"], so.inputs[0])

# Precompute RGBA static base colors
rgba_base = np.ones((N_SEEDS, 4), dtype=np.float32)
rgba_base[:, :3] = base_rgb
gold_col = np.array([1.00, 0.82, 0.28], dtype=np.float32)


for f in frame_list:
    lg = float(lock_glow[f])
    bg.inputs["Emission Strength"].default_value = 0.08 + 0.62 * lg

    # Slightly warm jewel hues toward radiant gold during the golden-angle lock-in!
    rgba = rgba_base.copy()
    if lg > 0.01:
        rgba[:, :3] = base_rgb * (1.0 - 0.18 * lg) + gold_col[None, :] * (0.18 * lg)

    seed_me.clear_geometry()
    seed_me.from_pydata(pos[f].tolist(), [], [])
    seed_me.attributes.new("srad", "FLOAT", "POINT").data.foreach_set("value", seed_rad)
    seed_me.attributes.new("scol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    seed_me.attributes.new("semi", "FLOAT", "POINT").data.foreach_set("value", emit[f].astype(np.float32))
    seed_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
