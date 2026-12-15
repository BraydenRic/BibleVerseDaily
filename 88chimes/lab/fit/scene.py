"""Blender 4.5 Cycles OptiX scene for fit/ — 25 Beveled Gemstone Tetris Blocks in a Brushed-Gold Showcase!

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
pos = d["pos"]              # (F, 100, 3)
scale = d["scale"]          # (F, 100)
emit = d["emit"]            # (F, 100)
mino_rgb = d["mino_rgb"]    # (100, 3)
perfect_flash = d["perfect_flash"]
CELL = float(d["cell"])
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(pos)
N_MINOS = pos.shape[1]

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
w_bg_refl.inputs["Strength"].default_value = 0.56
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Clean gallery framing — entire 10x10 brushed-gold well sits comfortably below top HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.20, 0.58)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.45)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 4.5), 220.0, 3.0, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, -2.0, 2.0), 160.0, 3.0, (0.55, 0.86, 1.00)),
    ("RimR", (4.8, -2.0, -2.5), 160.0, 2.8, (1.00, 0.72, 0.86)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Satin dark obsidian recessed showcase well backing (10x10 = 3.20 x 3.20!)
HALF = 1.60
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.22, 0.0))
back = bpy.context.active_object
back.scale = (HALF * 2.0 + 0.08, 0.12, HALF * 2.0 + 0.08)
mb = bpy.data.materials.new("WellBack")
mb.use_nodes = True
bb = mb.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.011, 0.013, 0.022, 1.0)
bb.inputs["Metallic"].default_value = 0.20
bb.inputs["Roughness"].default_value = 0.30
back.data.materials.append(mb)

# Brushed-Gold U-shaped Open-Top Showcase Frame (open top so crystal blocks drop cleanly in!)
m_gold = bpy.data.materials.new("WellGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15
bg.inputs["Emission Color"].default_value = (1.00, 0.84, 0.34, 1.0)
bg.inputs["Emission Strength"].default_value = 0.08

for loc, scl in [
    ((-HALF - 0.045, 0.02, 0.0), (0.085, 0.36, HALF * 2.0 + 0.12)),
    ((+HALF + 0.045, 0.02, 0.0), (0.085, 0.36, HALF * 2.0 + 0.12)),
    ((0.0, 0.02, -HALF - 0.045), (HALF * 2.0 + 0.175, 0.36, 0.085)),
]:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=scl, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.014, segments=2, affect="EDGES")
    me = bpy.data.meshes.new("RailM")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Rail", me)
    sc.collection.objects.link(ob)
    ob.location = loc
    ob.data.materials.append(m_gold)

# Subtle dark-gold hairline 10x10 recessed grid lines on the well back for precision visual clarity!
m_grid = bpy.data.materials.new("GridLine")
m_grid.use_nodes = True
bgr = m_grid.node_tree.nodes["Principled BSDF"]
bgr.inputs["Base Color"].default_value = (0.14, 0.12, 0.08, 1.0)
bgr.inputs["Metallic"].default_value = 0.85
bgr.inputs["Roughness"].default_value = 0.35
for k in range(1, 10):
    coord = -HALF + k * CELL
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(coord, 0.155, 0.0))
    lv = bpy.context.active_object; lv.scale = (0.008, 0.01, HALF * 2.0); lv.data.materials.append(m_grid)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.155, coord))
    lh = bpy.context.active_object; lh.scale = (HALF * 2.0, 0.01, 0.008); lh.data.materials.append(m_grid)

# Beveled Gemstone Crystal Mino Block Prototype (pure bmesh, zero artifacts!)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(CELL * 0.94, 0.24, CELL * 0.94), verts=bm.verts)
bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.022, segments=2, affect="EDGES")
me_proto = bpy.data.meshes.new("MinoProtoM")
bm.to_mesh(me_proto); bm.free()
mino_proto = bpy.data.objects.new("MinoProto", me_proto)
m_mino = bpy.data.materials.new("GemMino")
m_mino.use_nodes = True
mn, ml = m_mino.node_tree.nodes, m_mino.node_tree.links
mbs = mn["Principled BSDF"]
mbs.inputs["Metallic"].default_value = 0.18
mbs.inputs["Roughness"].default_value = 0.05
mbs.inputs["Coat Weight"].default_value = 1.0
mbs.inputs["Coat Roughness"].default_value = 0.02
m_ca = mn.new("ShaderNodeAttribute"); m_ca.attribute_type = "INSTANCER"; m_ca.attribute_name = "mcol"
m_ea = mn.new("ShaderNodeAttribute"); m_ea.attribute_type = "INSTANCER"; m_ea.attribute_name = "memi"
ml.new(m_ca.outputs["Color"], mbs.inputs["Base Color"])
ml.new(m_ca.outputs["Color"], mbs.inputs["Emission Color"])
ml.new(m_ea.outputs["Fac"], mbs.inputs["Emission Strength"])
mino_proto.data.materials.append(m_mino)

# GN instancer for all 100 crystal mino blocks
mino_me = bpy.data.meshes.new("MinoCloud")
mino_ob = bpy.data.objects.new("MinoCloud", mino_me)
sc.collection.objects.link(mino_ob)
mm = mino_ob.modifiers.new("GN", "NODES")
mnt = bpy.data.node_groups.new("MinoGN", "GeometryNodeTree")
mm.node_group = mnt
mnt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
mnt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
mi_n, mo_n = mnt.nodes.new("NodeGroupInput"), mnt.nodes.new("NodeGroupOutput")
moi = mnt.nodes.new("GeometryNodeObjectInfo"); moi.inputs["Object"].default_value = mino_proto
msa = mnt.nodes.new("GeometryNodeInputNamedAttribute"); msa.data_type = "FLOAT"; msa.inputs["Name"].default_value = "mscl"
miop = mnt.nodes.new("GeometryNodeInstanceOnPoints")
mnt.links.new(mi_n.outputs[0], miop.inputs["Points"])
mnt.links.new(moi.outputs["Geometry"], miop.inputs["Instance"])
mnt.links.new(msa.outputs["Attribute"], miop.inputs["Scale"])
mnt.links.new(miop.outputs["Instances"], mo_n.inputs[0])

# Golden celebration sparkles GN cloud
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, 0))
sp_proto = bpy.context.active_object
sc.collection.objects.unlink(sp_proto)
m_sp = bpy.data.materials.new("SparkGold")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.84, 0.34, 1.0)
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

rgba_base = np.ones((N_MINOS, 4), dtype=np.float32)
rgba_base[:, :3] = mino_rgb


for f in frame_list:
    pf = float(perfect_flash[f])
    bg.inputs["Emission Strength"].default_value = 0.08 + 2.4 * pf

    mino_me.clear_geometry()
    mino_me.from_pydata(pos[f].tolist(), [], [])
    mino_me.attributes.new("mscl", "FLOAT", "POINT").data.foreach_set("value", scale[f].astype(np.float32))
    mino_me.attributes.new("mcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_base.ravel())
    mino_me.attributes.new("memi", "FLOAT", "POINT").data.foreach_set("value", emit[f].astype(np.float32))
    mino_me.update()

    sp_me.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    sp_me.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    sp_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
