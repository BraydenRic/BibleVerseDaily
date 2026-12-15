"""Blender 4.5 Cycles OptiX scene for newton/ — 7-Crystal Brushed-Gold Luxury Newton's Cradle!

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
pos = d["pos"]              # (F, 7, 3)
theta = d["theta"]          # (F, 7)
glow = d["glow"]            # (F, 7)
pivot_x = d["pivot_x"]      # (7,)
Z_PIVOT = float(d["z_pivot"])
R_BALL = float(d["r_ball"])
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(pos)
N_BALLS = pos.shape[1]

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
sc.cycles.transmission_bounces = 5
sc.cycles.transparent_max_bounces = 5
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

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.006, 0.008, 0.016, 1.0)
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

# Clean hero gallery framing (wide enough to capture full ±0.75 rad swings with lush margins!)
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -13.80, 2.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 1.80)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.2, -5.5, 5.5), 240.0, 3.2, (1.00, 0.94, 0.86)),
    ("RimL", (-5.2, 2.5, 3.8), 165.0, 3.0, (0.55, 0.86, 1.00)),
    ("RimR", (5.2,  2.5, 3.8), 165.0, 3.0, (1.00, 0.68, 0.85)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Luxury Brushed-Gold Cradle Arch Frame + Finite Mirror-Obsidian Base Plinth (ZERO gray horizon!)
m_gold = bpy.data.materials.new("CradleGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

m_wire = bpy.data.materials.new("GoldWire")
m_wire.use_nodes = True
bw = m_wire.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (0.98, 0.84, 0.48, 1.0)
bw.inputs["Metallic"].default_value = 0.96
bw.inputs["Roughness"].default_value = 0.12

# Sleek beveled dark obsidian mirror base plinth sitting cleanly beneath the balls (z = -0.35)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.42))
base = bpy.context.active_object
base.scale = (4.85, 1.85, 0.16)
bpy.ops.object.transform_apply(scale=True)
bevb = base.modifiers.new("Bevel", "BEVEL"); bevb.width = 0.025; bevb.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
m_base = bpy.data.materials.new("ObsidianPlinth")
m_base.use_nodes = True
bb = m_base.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.004, 0.006, 0.012, 1.0)
bb.inputs["Metallic"].default_value = 0.12
bb.inputs["Roughness"].default_value = 0.24
bb.inputs["Coat Weight"].default_value = 0.14
bb.inputs["Specular IOR Level"].default_value = 0.12
base.data.materials.append(m_base)

# Brushed-gold trim rail framing the obsidian plinth
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.50))
trim = bpy.context.active_object
trim.scale = (4.92, 1.92, 0.05)
bpy.ops.object.transform_apply(scale=True)
trim.data.materials.append(m_gold)

# Front & Back brushed-gold horizontal suspension rails + 4 corner vertical pillars!
RAIL_Y = 0.56
RAIL_HALF_X = 2.18
for sy in (-RAIL_Y, +RAIL_Y):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.036, depth=RAIL_HALF_X * 2.0 + 0.06, location=(0.0, sy, Z_PIVOT))
    bar = bpy.context.active_object
    bar.rotation_euler = (0.0, math.pi / 2.0, 0.0)
    bpy.ops.object.shade_smooth()
    bar.data.materials.append(m_gold)
    for sx in (-RAIL_HALF_X, +RAIL_HALF_X):
        col_h = Z_PIVOT + 0.35
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.038, depth=col_h, location=(sx, sy, Z_PIVOT - col_h * 0.5))
        pil = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        pil.data.materials.append(m_gold)
        # Decorative gold finial orb on top corners
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.062, location=(sx, sy, Z_PIVOT))
        fin = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        fin.data.materials.append(m_gold)

# 7 Saturated Rainbow Jewel Crystal Pendulum Spheres + V-shaped hairline gold wires!
BALL_COLS = [
    (0.98, 0.14, 0.44),  # 0: ruby rose
    (1.00, 0.44, 0.12),  # 1: vivid tangerine
    (1.00, 0.78, 0.14),  # 2: molten gold
    (0.10, 0.90, 0.62),  # 3: emerald jade (CENTER!)
    (0.08, 0.80, 1.00),  # 4: electric cyan
    (0.24, 0.42, 1.00),  # 5: royal sapphire
    (0.62, 0.20, 1.00),  # 6: deep amethyst
]

ball_objs = []
ball_bsdfs = []
wire_pairs = []   # (front_wire, back_wire) per ball

for i in range(N_BALLS):
    px = float(pivot_x[i])
    col = BALL_COLS[i]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=R_BALL, location=(px, 0.0, 0.2))
    bob = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(f"JewelBall_{i}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.24
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.36
    bob.data.materials.append(m)
    ball_objs.append(bob)
    ball_bsdfs.append(b)

    # V-wires connecting (px, ±RAIL_Y, Z_PIVOT) down to ball top socket!
    pair = []
    for sy in (-RAIL_Y, +RAIL_Y):
        cd = bpy.data.curves.new(f"Wire_{i}_{sy}", "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.0085
        cd.bevel_resolution = 4
        sp = cd.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (px, sy, Z_PIVOT, 1.0)
        sp.points[1].co = (px, 0.0, 0.2, 1.0)
        wo = bpy.data.objects.new(f"Wire_{i}_{sy}", cd)
        sc.collection.objects.link(wo)
        wo.data.materials.append(m_wire)
        pair.append(sp)
    wire_pairs.append(pair)

# Golden Impact Sparkles GN Cloud!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, 0))
sp_proto = bpy.context.active_object
sc.collection.objects.unlink(sp_proto)

m_sp = bpy.data.materials.new("SparkGold")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.84, 0.36, 1.0)
bsp.inputs["Emission Strength"].default_value = 4.6
sp_proto.data.materials.append(m_sp)

sp_me = bpy.data.meshes.new("SparkCloud")
sp_me.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
sp_me.attributes.new("rad", "FLOAT", "POINT")
sp_ob = bpy.data.objects.new("SparkCloud", sp_me)
sc.collection.objects.link(sp_ob)
sm = sp_ob.modifiers.new("GN", "NODES")
snt = bpy.data.node_groups.new("SparkGN", "GeometryNodeTree")
sm.node_group = snt
snt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
snt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
si, so = snt.nodes.new("NodeGroupInput"), snt.nodes.new("NodeGroupOutput")
sm2p = snt.nodes.new("GeometryNodeMeshToPoints")
soi = snt.nodes.new("GeometryNodeObjectInfo"); soi.inputs["Object"].default_value = sp_proto
sra = snt.nodes.new("GeometryNodeInputNamedAttribute"); sra.data_type = "FLOAT"; sra.inputs["Name"].default_value = "rad"
siop = snt.nodes.new("GeometryNodeInstanceOnPoints")
snt.links.new(si.outputs[0], sm2p.inputs["Mesh"])
snt.links.new(sm2p.outputs["Points"], siop.inputs["Points"])
snt.links.new(soi.outputs["Geometry"], siop.inputs["Instance"])
snt.links.new(sra.outputs["Attribute"], siop.inputs["Scale"])
snt.links.new(siop.outputs["Instances"], so.inputs[0])


for f in frame_list:
    for i in range(N_BALLS):
        p = pos[f, i]
        th = float(theta[f, i])
        g = float(glow[f, i])
        ball_objs[i].location = (float(p[0]), float(p[1]), float(p[2]))
        ball_bsdfs[i].inputs["Emission Strength"].default_value = 0.34 + 2.65 * g
        # Top socket of sphere along radial wire direction
        top_x = float(p[0]) - R_BALL * math.sin(th)
        top_z = float(p[2]) + R_BALL * math.cos(th)
        for sp in wire_pairs[i]:
            sp.points[1].co = (top_x, 0.0, top_z, 1.0)

    sp_me.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    sp_me.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    sp_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
