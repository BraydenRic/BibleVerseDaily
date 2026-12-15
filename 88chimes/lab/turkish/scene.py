"""Blender 4.5 Cycles OptiX scene for turkish/ — Viennese Ruby-Gold Crystal Staircase Carillon (Mozart Turkish March)!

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
orb = d["orb"]
bar_x = d["bar_x"]
bar_y = d["bar_y"]
bar_z = d["bar_z"]
bar_len = d["bar_len"]
bar_glow = d["bar_glow"]
bar_dip = d["bar_dip"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(orb)
N_BARS = len(bar_x)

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

# Rich royal Viennese velvet-crimson midnight hall + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.010, 0.004, 0.008, 1.0)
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

# Imperial Opera Concert Framing — entire 14-bar ascending crystal staircase cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.85, 2.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.12)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -5.2, 5.2), 230.0, 3.2, (1.00, 0.92, 0.80)),
    ("RimL", (-5.0, 2.5, 4.0), 170.0, 3.0, (1.00, 0.36, 0.42)),
    ("RimR", (5.0,  2.5, 4.2), 170.0, 2.8, (1.00, 0.78, 0.34)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("ViennaGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Finite dark beveled obsidian stage plinth beneath the 14 crystal staircase bars (ZERO horizon gray band!)
bm_pl = bmesh.new()
bmesh.ops.create_cube(bm_pl, size=1.0)
bmesh.ops.scale(bm_pl, vec=(4.15, 1.65, 0.14), verts=bm_pl.verts)
bmesh.ops.bevel(bm_pl, geom=bm_pl.edges[:], offset=0.04, segments=3, affect="EDGES")
me_pl = bpy.data.meshes.new("OperaPlinth"); bm_pl.to_mesh(me_pl); bm_pl.free()
ob_pl = bpy.data.objects.new("OperaPlinth", me_pl); sc.collection.objects.link(ob_pl)
ob_pl.location = (0.0, -0.15, -1.65)
m_pl = bpy.data.materials.new("ObsidianStage")
m_pl.use_nodes = True
bpl = m_pl.node_tree.nodes["Principled BSDF"]
bpl.inputs["Base Color"].default_value = (0.010, 0.006, 0.012, 1.0)
bpl.inputs["Metallic"].default_value = 0.14
bpl.inputs["Roughness"].default_value = 0.16
bpl.inputs["Coat Weight"].default_value = 0.42
ob_pl.data.materials.append(m_pl)

# 14 Beveled Imperial Ruby -> Molten Amber -> Champagne Gold Crystal Xylophone Steps (pure bmesh!)
bar_obs = []
bar_bsdfs = []
for i in range(N_BARS):
    u = i / max(1, N_BARS - 1)
    # Rich Viennese velvet crimson -> warm vermilion -> molten gold -> champagne diamond!
    if u < 0.45:
        uu = u / 0.45
        col = (0.96, 0.10 + 0.34 * uu, 0.24 - 0.12 * uu)
    elif u < 0.80:
        uu = (u - 0.45) / 0.35
        col = (1.00, 0.44 + 0.38 * uu, 0.12 + 0.18 * uu)
    else:
        uu = (u - 0.80) / 0.20
        col = (1.00, 0.82 + 0.12 * uu, 0.30 + 0.38 * uu)

    bx, by, bz, bl = float(bar_x[i]), float(bar_y[i]), float(bar_z[i]), float(bar_len[i])

    # Pure bmesh beveled crystal key bar!
    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0)
    bmesh.ops.scale(bm_b, vec=(0.205, bl, 0.115), verts=bm_b.verts)
    bmesh.ops.bevel(bm_b, geom=bm_b.edges[:], offset=0.022, segments=3, affect="EDGES")
    me_b = bpy.data.meshes.new(f"Bar_{i}"); bm_b.to_mesh(me_b); bm_b.free()
    ob_b = bpy.data.objects.new(f"Bar_{i}", me_b); sc.collection.objects.link(ob_b)
    ob_b.location = (bx, by, bz)

    mb = bpy.data.materials.new(f"BarMat_{i}")
    mb.use_nodes = True
    bb = mb.node_tree.nodes["Principled BSDF"]
    bb.inputs["Base Color"].default_value = (*col, 1.0)
    bb.inputs["Metallic"].default_value = 0.16
    bb.inputs["Roughness"].default_value = 0.06
    bb.inputs["Transmission Weight"].default_value = 0.18
    bb.inputs["Coat Weight"].default_value = 1.0
    bb.inputs["Emission Color"].default_value = (*col, 1.0)
    bb.inputs["Emission Strength"].default_value = 0.42
    ob_b.data.materials.append(mb)

    # Golden vertical acoustic resonator pillar standing cleanly from plinth (-1.58) up to each bar!
    col_h = max(0.20, (bz - 0.08) - (-1.58))
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.032, depth=col_h, location=(bx, by, -1.58 + 0.5 * col_h))
    pil = bpy.context.active_object; bpy.ops.object.shade_smooth(); pil.data.materials.append(m_gold)

    bar_obs.append(ob_b)
    bar_bsdfs.append(bb)

# Blazing Fiery-Gold Striker Pearl + Tapered Comet Tail + Impact Sparks (GN MeshToPoints!)
m_orb = bpy.data.materials.new("MozartOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.72, 1.0)
bo.inputs["Roughness"].default_value = 0.04
bo.inputs["Coat Weight"].default_value = 1.0
bo.inputs["Emission Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bo.inputs["Emission Strength"].default_value = 4.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.098, location=(0, 0, 0))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)


def make_pts(name, n_pts, col, emit_s):
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0.0, 0.0, -9.0)] * n_pts, [], [])
    me.attributes.new("rad", "FLOAT", "POINT")
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    nt = bpy.data.node_groups.new(f"NT_{name}", "GeometryNodeTree")
    mod.node_group = nt
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
    nrad = nt.nodes.new("GeometryNodeInputNamedAttribute"); nrad.data_type = "FLOAT"; nrad.inputs["Name"].default_value = "rad"
    nsm = nt.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m
    nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
    nt.links.new(nrad.outputs["Attribute"], nm2p.inputs["Radius"])
    nt.links.new(nm2p.outputs["Points"], nsm.inputs["Geometry"])
    nt.links.new(nsm.outputs["Geometry"], no.inputs[0])
    return me


TRAIL_N = 32
me_tr = make_pts("OrbTrail", TRAIL_N, (1.00, 0.84, 0.42), 3.4)
me_sp = make_pts("MozartSparks", sp_pos.shape[1], (1.00, 0.88, 0.46), 5.2)

for f in frame_list:
    sc.frame_set(f)
    ob_orb.location = tuple(float(v) for v in orb[f])

    tr_p = np.zeros((TRAIL_N, 3), dtype=np.float32)
    tr_r = np.zeros(TRAIL_N, dtype=np.float32)
    for k in range(TRAIL_N):
        fi = (f - k) % TOTAL
        tr_p[k] = orb[fi]
        u = 1.0 - k / TRAIL_N
        tr_r[k] = 0.082 * (u ** 1.55)
    me_tr.vertices.foreach_set("co", tr_p.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_r)
    me_tr.update()

    me_sp.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_sp.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_sp.update()

    for i in range(N_BARS):
        g = float(bar_glow[f, i])
        dp = float(bar_dip[f, i])
        bar_obs[i].location = (float(bar_x[i]), float(bar_y[i]), float(bar_z[i]) - dp)
        bar_bsdfs[i].inputs["Emission Strength"].default_value = 0.42 + 3.6 * g

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
