"""Blender 4.5 Cycles OptiX scene for vivaldi/ — 3D Spring Sakura-Emerald Crystal Blossom Harp (Vivaldi Spring)!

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
bell_x = d["bell_x"]
bell_y = d["bell_y"]
bell_z = d["bell_z"]
bell_glow = d["bell_glow"]
bell_dip = d["bell_dip"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(orb)
N_BELLS = len(bell_x)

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

# Deep spring twilight-emerald velvet sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.010, 0.014, 1.0)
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

# Elevated 22° Spring Conservatory Framing — golden floral branch + 5 blooming crystal flower bells cleanly below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.85, 2.35)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.25)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.0, -5.0, 5.4), 230.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 2.5, 4.0), 170.0, 3.0, (0.34, 0.96, 0.62)),
    ("RimR", (5.0,  2.5, 4.0), 170.0, 2.8, (1.00, 0.66, 0.82)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("SpringGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.80, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Finite dark emerald-obsidian oval gallery mirror pond with brushed-gold rim (ZERO gray glare!)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.96, depth=0.10, location=(0.0, 0.0, -1.52))
pond = bpy.context.active_object; pond.scale = (1.0, 0.55, 1.0); bpy.ops.object.shade_smooth()
m_pond = bpy.data.materials.new("SpringMirror")
m_pond.use_nodes = True
bp = m_pond.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.004, 0.010, 0.012, 1.0)
bp.inputs["Metallic"].default_value = 0.08
bp.inputs["Roughness"].default_value = 0.24
bp.inputs["Specular IOR Level"].default_value = 0.08
bp.inputs["Coat Weight"].default_value = 0.14
pond.data.materials.append(m_pond)
bpy.ops.mesh.primitive_torus_add(major_radius=1.98, minor_radius=0.032, major_segments=96, minor_segments=18, location=(0.0, 0.0, -1.48))
prim = bpy.context.active_object; prim.scale = (1.0, 0.55, 1.0); bpy.ops.object.shade_smooth(); prim.data.materials.append(m_gold)

# Sculpted Curved Brushed-Gold Botanical Branch sweeping underneath all 5 blossom bells!
bm_br = bmesh.new()
N_S = 48
for k in range(N_S):
    u = k / (N_S - 1)
    bx = -1.78 + 3.56 * u
    by = -0.34 * math.sin(math.pi * u)
    bz = -0.92 + 1.16 * u + 0.16 * math.sin(math.pi * u)
    rad = 0.042 * (1.0 - 0.35 * u)
    ring = [bm_br.verts.new((bx, by + rad * math.cos(j * math.pi / 6), bz + rad * math.sin(j * math.pi / 6))) for j in range(12)]
    if k > 0:
        for j in range(12):
            j2 = (j + 1) % 12
            bm_br.faces.new((prev[j], prev[j2], ring[j2], ring[j]))
    prev = ring
me_br = bpy.data.meshes.new("GoldenBranch"); bm_br.to_mesh(me_br); bm_br.free()
ob_br = bpy.data.objects.new("GoldenBranch", me_br); sc.collection.objects.link(ob_br)
for p in me_br.polygons:
    p.use_smooth = True
ob_br.data.materials.append(m_gold)

# 5 Sculpted 6-Petal Faceted Crystal Blossom Bells (Emerald, Mint, Sakura-Blush, Rose-Quartz, Sunlit Gold!)
BLOSSOM_COLS = [
    (0.14, 0.88, 0.54),  # E5: spring emerald
    (0.32, 0.94, 0.72),  # F#5: jade bud
    (1.00, 0.62, 0.76),  # G#5: sakura cherry blossom
    (1.00, 0.74, 0.84),  # A5: soft rose pearl
    (1.00, 0.84, 0.38),  # B5: sunlit daffodil gold!
]

bell_roots = []
bell_bsdfs = []
for i in range(N_BELLS):
    root = bpy.data.objects.new(f"Blossom_{i}", None); sc.collection.objects.link(root)
    bx, by, bz = float(bell_x[i]), float(bell_y[i]), float(bell_z[i])
    root.location = (bx, by, bz)

    col = BLOSSOM_COLS[i]
    mb = bpy.data.materials.new(f"BlossomMat_{i}")
    mb.use_nodes = True
    bb = mb.node_tree.nodes["Principled BSDF"]
    bb.inputs["Base Color"].default_value = (*col, 1.0)
    bb.inputs["Metallic"].default_value = 0.14
    bb.inputs["Roughness"].default_value = 0.06
    bb.inputs["Transmission Weight"].default_value = 0.22
    bb.inputs["Coat Weight"].default_value = 1.0
    bb.inputs["Emission Color"].default_value = (*col, 1.0)
    bb.inputs["Emission Strength"].default_value = 0.45

    # 6 sculpted diamond crystal petals arranged in a blooming chalice around a golden stamen pearl!
    for p_k in range(6):
        ang = p_k * math.pi / 3.0
        bm_p = bmesh.new()
        v0 = bm_p.verts.new((0.0, 0.0, 0.0))
        v1 = bm_p.verts.new((0.12, -0.09, 0.12))
        v2 = bm_p.verts.new((0.28, 0.0, 0.22))
        v3 = bm_p.verts.new((0.12, +0.09, 0.12))
        vt = bm_p.verts.new((0.13, 0.0, 0.06))
        bm_p.faces.new((v0, v1, v2, v3))
        bm_p.faces.new((v0, v3, vt)); bm_p.faces.new((v3, v2, vt))
        bm_p.faces.new((v2, v1, vt)); bm_p.faces.new((v1, v0, vt))
        me_p = bpy.data.meshes.new(f"Petal_{i}_{p_k}"); bm_p.to_mesh(me_p); bm_p.free()
        ob_p = bpy.data.objects.new(f"Petal_{i}_{p_k}", me_p); sc.collection.objects.link(ob_p)
        ob_p.rotation_euler = (0.0, 0.0, ang)
        ob_p.data.materials.append(mb)
        ob_p.parent = root

    # Golden stem connecting blossom down to golden branch & glowing gold pollen pearl center
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.018, depth=0.34, location=(0, 0, -0.17))
    stem = bpy.context.active_object; stem.data.materials.append(m_gold); stem.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.075, location=(0, 0, 0.09))
    cen = bpy.context.active_object; bpy.ops.object.shade_smooth(); cen.data.materials.append(m_gold); cen.parent = root

    bell_roots.append(root)
    bell_bsdfs.append(bb)

# Sunbeam-Gold Striker Pearl + Silky Ribbon Trail + Drifting Sakura Petals Cloud!
m_orb = bpy.data.materials.new("SunbeamOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.68, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bo.inputs["Emission Strength"].default_value = 4.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.098, location=(0, 0, 0))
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


TRAIL_N = 34
me_tr = make_pts("OrbTrail", TRAIL_N, (1.00, 0.88, 0.48), 3.4)
me_sp = make_pts("SakuraSparks", sp_pos.shape[1], (1.00, 0.78, 0.86), 4.6)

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

    for i in range(N_BELLS):
        g = float(bell_glow[f, i])
        dp = float(bell_dip[f, i])
        bell_roots[i].location = (float(bell_x[i]), float(bell_y[i]), float(bell_z[i]) - dp)
        bell_bsdfs[i].inputs["Emission Strength"].default_value = 0.45 + 3.4 * g

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
