"""Blender 4.5 Cycles OptiX scene for honeycomb/ — 169-Cell 3D Golden Crystal Honeycomb Sculpture!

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
hex_xy = d["hex_xy"]          # (169, 2)
hex_rgb = d["hex_rgb"]        # (169, 3)
hex_h = d["hex_h"]            # (F, 169)
hex_emit = d["hex_emit"]      # (F, 169)
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(hex_h)
N_HEX = len(hex_xy)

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

# Velvety midnight-obsidian background + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.005, 0.012, 1.0)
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

# Elevated 48° Architectural Gallery Angle — entire 169-hex crystal beehive cleanly framed with black margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -7.85, 8.65)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.45)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -4.5, 7.2), 230.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 3.0, 5.2), 165.0, 3.0, (0.44, 0.86, 1.00)),
    ("RimR", (5.0,  3.0, 4.8), 165.0, 2.8, (1.00, 0.72, 0.32)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Sculpted Hexagonal Brushed-Gold Outer Gallery Frame & Finite Dark Obsidian Mirror Tray (ZERO gray horizon band!)
m_gold = bpy.data.materials.new("HoneyGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Finite hexagonal dark obsidian mirror tray right under the 169 honeycomb cells!
bm_tray = bmesh.new()
R_TRAY = 2.18
v_t = [bm_tray.verts.new((R_TRAY * math.cos(k * math.pi / 3), R_TRAY * math.sin(k * math.pi / 3), 0.0)) for k in range(6)]
v_b = [bm_tray.verts.new((R_TRAY * math.cos(k * math.pi / 3), R_TRAY * math.sin(k * math.pi / 3), -0.14)) for k in range(6)]
bm_tray.faces.new(v_t)
bm_tray.faces.new(v_b[::-1])
for k in range(6):
    k2 = (k + 1) % 6
    bm_tray.faces.new((v_b[k], v_b[k2], v_t[k2], v_t[k]))
bmesh.ops.bevel(bm_tray, geom=bm_tray.edges[:], offset=0.03, segments=3, affect="EDGES")
me_tray = bpy.data.meshes.new("HexTray"); bm_tray.to_mesh(me_tray); bm_tray.free()
ob_tray = bpy.data.objects.new("HexTray", me_tray); sc.collection.objects.link(ob_tray)
m_tray = bpy.data.materials.new("ObsidianTray")
m_tray.use_nodes = True
bt = m_tray.node_tree.nodes["Principled BSDF"]
bt.inputs["Base Color"].default_value = (0.008, 0.008, 0.016, 1.0)
bt.inputs["Metallic"].default_value = 0.14
bt.inputs["Roughness"].default_value = 0.16
bt.inputs["Coat Weight"].default_value = 0.42
ob_tray.data.materials.append(m_tray)

# Brushed-gold hexagonal outer rim framing the tray
for k in range(6):
    k2 = (k + 1) % 6
    p0 = Vector((R_TRAY * math.cos(k * math.pi / 3), R_TRAY * math.sin(k * math.pi / 3), 0.01))
    p1 = Vector((R_TRAY * math.cos(k2 * math.pi / 3), R_TRAY * math.sin(k2 * math.pi / 3), 0.01))
    dv = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.045, depth=dv.length + 0.05, location=(p0 + p1) * 0.5)
    ed = bpy.context.active_object; ed.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.shade_smooth(); ed.data.materials.append(m_gold)

# Single Beveled Pointy-Top Hexagonal Crystal Column Prototype (pure bmesh, anchored Z in [0, 1]!)
bm_hex = bmesh.new()
R_CELL = 0.130
bot = [bm_hex.verts.new((R_CELL * math.cos(k * math.pi / 3 + math.pi / 6), R_CELL * math.sin(k * math.pi / 3 + math.pi / 6), 0.0)) for k in range(6)]
top = [bm_hex.verts.new((R_CELL * math.cos(k * math.pi / 3 + math.pi / 6), R_CELL * math.sin(k * math.pi / 3 + math.pi / 6), 1.0)) for k in range(6)]
bm_hex.faces.new(bot[::-1])
bm_hex.faces.new(top)
for k in range(6):
    k2 = (k + 1) % 6
    bm_hex.faces.new((bot[k], bot[k2], top[k2], top[k]))
bmesh.ops.bevel(bm_hex, geom=bm_hex.edges[:], offset=0.014, segments=2, affect="EDGES")
me_proto = bpy.data.meshes.new("HexCellProto"); bm_hex.to_mesh(me_proto); bm_hex.free()
ob_proto = bpy.data.objects.new("HexCellProto", me_proto)

# Geometry Nodes Instancer for all 169 Beveled Crystal Hexagons with per-instance RGB, height Z & emission!
m_hex = bpy.data.materials.new("CrystalHoneyMat")
m_hex.use_nodes = True
hn, hl = m_hex.node_tree.nodes, m_hex.node_tree.links
hbs = hn["Principled BSDF"]
hbs.inputs["Metallic"].default_value = 0.16
hbs.inputs["Roughness"].default_value = 0.06
hbs.inputs["Transmission Weight"].default_value = 0.18
hbs.inputs["Coat Weight"].default_value = 1.0
na_hc = hn.new("ShaderNodeAttribute"); na_hc.attribute_name = "col"; na_hc.attribute_type = "INSTANCER"
na_he = hn.new("ShaderNodeAttribute"); na_he.attribute_name = "emit"; na_he.attribute_type = "INSTANCER"
hl.new(na_hc.outputs["Color"], hbs.inputs["Base Color"])
hl.new(na_hc.outputs["Color"], hbs.inputs["Emission Color"])
hl.new(na_he.outputs["Fac"], hbs.inputs["Emission Strength"])
ob_proto.data.materials.append(m_hex)

me_grid = bpy.data.meshes.new("HexGridPts")
me_grid.from_pydata([(float(hex_xy[i, 0]), float(hex_xy[i, 1]), 0.0) for i in range(N_HEX)], [], [])
me_grid.attributes.new("col", "FLOAT_COLOR", "POINT")
me_grid.attributes.new("emit", "FLOAT", "POINT")
me_grid.attributes.new("scl", "FLOAT_VECTOR", "POINT")
ob_grid = bpy.data.objects.new("HexGridPts", me_grid); sc.collection.objects.link(ob_grid)

mod = ob_grid.modifiers.new("GN", "NODES")
nt = bpy.data.node_groups.new("NT_Honeycomb", "GeometryNodeTree")
mod.node_group = nt
nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
noi = nt.nodes.new("GeometryNodeObjectInfo"); noi.inputs["Object"].default_value = ob_proto
nscl = nt.nodes.new("GeometryNodeInputNamedAttribute"); nscl.data_type = "FLOAT_VECTOR"; nscl.inputs["Name"].default_value = "scl"
niop = nt.nodes.new("GeometryNodeInstanceOnPoints")
nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
nt.links.new(nm2p.outputs["Points"], niop.inputs["Points"])
nt.links.new(noi.outputs["Geometry"], niop.inputs["Instance"])
nt.links.new(nscl.outputs["Attribute"], niop.inputs["Scale"])
nt.links.new(niop.outputs["Instances"], no.inputs[0])

# Golden Nectar Sparks Cloud (220 spheres!)
m_sp = bpy.data.materials.new("HoneySparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.42, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.36, 1.0)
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

rgba = np.ones((N_HEX, 4), dtype=np.float32)
rgba[:, :3] = hex_rgb
me_grid.attributes["col"].data.foreach_set("color", rgba.ravel())

for f in frame_list:
    sc.frame_set(f)
    hh = hex_h[f]
    scl = np.zeros((N_HEX, 3), dtype=np.float32)
    vis = hh > 0.005
    scl[vis, 0] = 1.0
    scl[vis, 1] = 1.0
    scl[vis, 2] = hh[vis]
    me_grid.attributes["scl"].data.foreach_set("vector", scl.ravel())
    me_grid.attributes["emit"].data.foreach_set("value", hex_emit[f].astype(np.float32))
    me_grid.update()

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
