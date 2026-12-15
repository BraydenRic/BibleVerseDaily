"""Blender 4.5 Cycles OptiX scene for maze/ — 17x17 Raised Brushed-Gold Crystal Labyrinth!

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
CELL = float(d["cell"])
wall_xy = d["wall_xy"]
corr_xy = d["corr_xy"]
path_xy = d["path_xy"]
start_xy = d["start_xy"]
goal_xy = d["goal_xy"]
tile_rgb = d["tile_rgb"]
tile_emit = d["tile_emit"]
gold_prog = d["gold_prog"]
gold_tail = d["gold_tail"]
orb_pos = d["orb_pos"]
orb_scale = d["orb_scale"]
goal_burst = d["goal_burst"]
TOTAL = len(tile_emit)
N_CORR = len(corr_xy)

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

# Midnight architectural studio world + crisp HDRI reflections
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
w_bg_refl.inputs["Strength"].default_value = 0.55
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Elevated architectural museum angle (~66 deg pitch) showing crisp 3D depth on golden maze walls!
# Maze spans [-1.83, +1.83] in X & Y -> shifted cleanly below top header!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_d.shift_y = 0.072
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -4.45, 9.55)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.0)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

# Clean architectural lights (visible_glossy=False to keep dark obsidian floor silky spotless!)
for name, loc, energy, size, col in [
    ("Key",  (3.8, -3.5, 6.5), 220.0, 3.0, (1.00, 0.94, 0.84)),
    ("RimL", (-4.8, 3.2, 4.5), 165.0, 3.0, (0.55, 0.86, 1.00)),
    ("RimR", (4.2,  3.5, 4.0), 140.0, 2.8, (1.00, 0.78, 0.45)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Huge dark obsidian architectural floor
bpy.ops.mesh.primitive_plane_add(size=100.0, location=(0.0, 0.0, -0.02))
floor = bpy.context.active_object
mf = bpy.data.materials.new("ObsidianFloor")
mf.use_nodes = True
bf = mf.node_tree.nodes["Principled BSDF"]
bf.inputs["Base Color"].default_value = (0.006, 0.008, 0.016, 1.0)
bf.inputs["Metallic"].default_value = 0.16
bf.inputs["Roughness"].default_value = 0.22
floor.data.materials.append(mf)

# Brushed Antique Gold Maze Wall Material
m_gold = bpy.data.materials.new("MazeGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.94, 0.76, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.95
bg.inputs["Roughness"].default_value = 0.20

# Beveled Gold Wall Block Prototype (instanced across all wall cells via Geometry Nodes!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
wall_proto = bpy.context.active_object
wall_proto.scale = (CELL * 0.98, CELL * 0.98, 0.175)
bpy.ops.object.transform_apply(scale=True)
bev = wall_proto.modifiers.new("Bevel", "BEVEL"); bev.width = 0.012; bev.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
wall_proto.data.materials.append(m_gold)
sc.collection.objects.unlink(wall_proto)

wall_pts = [(float(x), float(y), 0.088) for x, y in wall_xy]
wall_me = bpy.data.meshes.new("WallPts")
wall_me.from_pydata(wall_pts, [], [])
wall_ob = bpy.data.objects.new("WallCloud", wall_me)
sc.collection.objects.link(wall_ob)
wm = wall_ob.modifiers.new("GN", "NODES")
wnt = bpy.data.node_groups.new("WallGN", "GeometryNodeTree")
wm.node_group = wnt
wnt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
wnt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
wi, wo = wnt.nodes.new("NodeGroupInput"), wnt.nodes.new("NodeGroupOutput")
woi = wnt.nodes.new("GeometryNodeObjectInfo"); woi.inputs["Object"].default_value = wall_proto
wiop = wnt.nodes.new("GeometryNodeInstanceOnPoints")
wnt.links.new(wi.outputs[0], wiop.inputs["Points"])
wnt.links.new(woi.outputs["Geometry"], wiop.inputs["Instance"])
wnt.links.new(wiop.outputs["Instances"], wo.inputs[0])

# Beveled Crystal Corridor Floor Tile Prototype (instanced across all N_CORR corridor cells with live RGB + Emission!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
tile_proto = bpy.context.active_object
tile_proto.scale = (CELL * 0.90, CELL * 0.90, 0.036)
bpy.ops.object.transform_apply(scale=True)
bevt = tile_proto.modifiers.new("Bevel", "BEVEL"); bevt.width = 0.008; bevt.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")

t_mat = bpy.data.materials.new("CrystalTile")
t_mat.use_nodes = True
tn, tl = t_mat.node_tree.nodes, t_mat.node_tree.links
tbs = tn["Principled BSDF"]
tbs.inputs["Metallic"].default_value = 0.14
tbs.inputs["Roughness"].default_value = 0.08
tbs.inputs["Coat Weight"].default_value = 1.0
tbs.inputs["Coat Roughness"].default_value = 0.02
t_col = tn.new("ShaderNodeAttribute"); t_col.attribute_type = "INSTANCER"; t_col.attribute_name = "tcol"
t_emi = tn.new("ShaderNodeAttribute"); t_emi.attribute_type = "INSTANCER"; t_emi.attribute_name = "temi"
tl.new(t_col.outputs["Color"], tbs.inputs["Base Color"])
tl.new(t_col.outputs["Color"], tbs.inputs["Emission Color"])
tl.new(t_emi.outputs["Fac"], tbs.inputs["Emission Strength"])
tile_proto.data.materials.append(t_mat)
sc.collection.objects.unlink(tile_proto)

tile_pts = [(float(x), float(y), 0.018) for x, y in corr_xy]
tile_me = bpy.data.meshes.new("TileCloud")
tile_ob = bpy.data.objects.new("TileCloud", tile_me)
sc.collection.objects.link(tile_ob)
tm = tile_ob.modifiers.new("GN", "NODES")
tnt = bpy.data.node_groups.new("TileGN", "GeometryNodeTree")
tm.node_group = tnt
tnt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
tnt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ti, to = tnt.nodes.new("NodeGroupInput"), tnt.nodes.new("NodeGroupOutput")
toi = tnt.nodes.new("GeometryNodeObjectInfo"); toi.inputs["Object"].default_value = tile_proto
tiop = tnt.nodes.new("GeometryNodeInstanceOnPoints")
tnt.links.new(ti.outputs[0], tiop.inputs["Points"])
tnt.links.new(toi.outputs["Geometry"], tiop.inputs["Instance"])
tnt.links.new(tiop.outputs["Instances"], to.inputs[0])

# Glowing Start Cyan Beacon & Golden Exit Diamond Beacon!
def make_emissive(name, col, emit_s=3.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    return m, b


m_start, _ = make_emissive("StartBeacon", (0.14, 0.94, 1.00), 3.6)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.072, location=(float(start_xy[0]), float(start_xy[1]), 0.16))
ob_start = bpy.context.active_object
ob_start.data.materials.append(m_start)

m_goal, b_goal = make_emissive("GoalDiamond", (1.00, 0.80, 0.24), 4.0)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.098, location=(float(goal_xy[0]), float(goal_xy[1]), 0.20))
ob_goal = bpy.context.active_object
ob_goal.scale = (1.0, 1.0, 1.45)
ob_goal.data.materials.append(m_goal)

# Blazing Molten-Gold Solution Ribbon hovering cleanly along the exact shortest path!
m_sol, b_sol = make_emissive("GoldSolutionRibbon", (1.00, 0.82, 0.26), 4.2)
sol_cd = bpy.data.curves.new("SolRibbon", "CURVE")
sol_cd.dimensions = "3D"
sol_cd.bevel_depth = 0.036
sol_cd.bevel_resolution = 6
sol_sp = sol_cd.splines.new("POLY")
sol_sp.points.add(len(path_xy) - 1)
for k, p in enumerate(path_xy):
    sol_sp.points[k].co = (float(p[0]), float(p[1]), 0.125, 1.0)
ob_sol = bpy.data.objects.new("SolRibbonObj", sol_cd)
sc.collection.objects.link(ob_sol)
ob_sol.data.materials.append(m_sol)

# Golden Runner Orb racing along the solution path!
m_orb, _ = make_emissive("GoldRunnerOrb", (1.00, 0.90, 0.45), 5.2)
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.088, location=(0, 0, -5))
ob_orb = bpy.context.active_object
bpy.ops.object.shade_smooth()
ob_orb.data.materials.append(m_orb)


for f in frame_list:
    # Update live glowing corridor crystal tiles
    tile_me.clear_geometry()
    tile_me.from_pydata(tile_pts, [], [])
    rgba = np.ones((N_CORR, 4), dtype=np.float32)
    rgba[:, :3] = tile_rgb[f]
    tile_me.attributes.new("tcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    tile_me.attributes.new("temi", "FLOAT", "POINT").data.foreach_set("value", tile_emit[f].astype(np.float32))
    tile_me.update()

    # Rotate Goal Diamond smoothly (exact 2*pi over full loop -> 0.0000 seam!)
    gb = float(goal_burst[f])
    ob_goal.rotation_euler = (0.0, 0.0, (f / TOTAL) * 2.0 * math.pi)
    ob_goal.scale = (1.0 + 0.35 * gb, 1.0 + 0.35 * gb, 1.45 * (1.0 + 0.35 * gb))
    b_goal.inputs["Emission Strength"].default_value = 3.6 + 4.5 * gb

    # Update Golden Solution Ribbon (sweeps Start->Exit, then tail sweeps cleanly out!)
    gp = float(gold_prog[f])
    gt = float(gold_tail[f])
    if gp <= 0.005 or gt >= 0.995:
        ob_sol.hide_render = True
    else:
        ob_sol.hide_render = False
        sol_cd.bevel_factor_start = gt
        sol_cd.bevel_factor_end = gp
        b_sol.inputs["Emission Strength"].default_value = 4.0 + 2.0 * gb

    # Golden runner orb
    os_v = float(orb_scale[f])
    ob_orb.location = tuple(orb_pos[f])
    ob_orb.scale = (max(os_v, 0.0001),) * 3

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
