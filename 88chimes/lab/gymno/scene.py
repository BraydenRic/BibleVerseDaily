"""Blender 4.5 Cycles OptiX scene for gymno/ — Floating Opal Crystal Wind-Chime Prisms (Satie Gymnopédie No. 1)!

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
prism_x = d["prism_x"]
prism_z = d["prism_z"]
prism_h = d["prism_h"]
prism_glow = d["prism_glow"]
prism_sway = d["prism_sway"]
bowl_glow = d["bowl_glow"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(orb)
N_PRISMS = len(prism_x)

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

# Velvety midnight rose-indigo salon sky + soft studio reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.006, 0.005, 0.015, 1.0)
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

# Clean Parisian Salon Portrait Framing — brushed-gold chime arch + 7 opal prisms + twin waltz bowls below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.85, 0.52)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.25)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.2, 4.8), 205.0, 3.2, (1.00, 0.90, 0.82)),
    ("RimL", (-4.8, 2.5, 3.6), 165.0, 3.0, (0.58, 0.82, 1.00)),
    ("RimR", (4.8,  2.5, 3.2), 160.0, 2.8, (1.00, 0.68, 0.78)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Brushed Champagne-Gold Art-Nouveau Chime Stand Arch (stays cleanly at Z <= 1.25, ZERO HUD overlap!)
m_gold = bpy.data.materials.new("SatieGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.44, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

# Curved golden hanging rail above the 7 ascending prisms
bm_rail = bmesh.new()
N_R = 48
rail_pts = []
for k in range(N_R):
    u = k / (N_R - 1)
    x = -1.92 + 3.84 * u
    z = 0.92 + 0.36 * u + 0.18 * math.sin(math.pi * u)
    rail_pts.append((x, 0.0, z))
for k in range(N_R):
    x, y, z = rail_pts[k]
    ring = []
    for j in range(12):
        a = 2 * math.pi * j / 12
        ring.append(bm_rail.verts.new((x, 0.024 * math.cos(a), z + 0.024 * math.sin(a))))
    if k > 0:
        for j in range(12):
            j2 = (j + 1) % 12
            bm_rail.faces.new((prev_ring[j], prev_ring[j2], ring[j2], ring[j]))
    prev_ring = ring
me_rail = bpy.data.meshes.new("ChimeRail"); bm_rail.to_mesh(me_rail); bm_rail.free()
ob_rail = bpy.data.objects.new("ChimeRail", me_rail); sc.collection.objects.link(ob_rail)
for p in me_rail.polygons:
    p.use_smooth = True
ob_rail.data.materials.append(m_gold)
for sx, sz in [(-1.92, 0.92), (1.92, 1.28)]:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=10, radius=0.052, location=(sx, 0.0, sz))
    fin = bpy.context.active_object; bpy.ops.object.shade_smooth(); fin.data.materials.append(m_gold)

# Finite dark beveled obsidian salon plinth beneath the twin waltz bowls (ZERO horizon gray band!)
bm_p = bmesh.new()
bmesh.ops.create_cube(bm_p, size=1.0)
bmesh.ops.scale(bm_p, vec=(3.85, 1.35, 0.14), verts=bm_p.verts)
bmesh.ops.bevel(bm_p, geom=bm_p.edges[:], offset=0.04, segments=3, affect="EDGES")
me_p = bpy.data.meshes.new("Plinth"); bm_p.to_mesh(me_p); bm_p.free()
ob_p = bpy.data.objects.new("Plinth", me_p); sc.collection.objects.link(ob_p)
ob_p.location = (0.0, 0.0, -1.52)
m_pl = bpy.data.materials.new("SalonObsidian")
m_pl.use_nodes = True
bp = m_pl.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.008, 0.009, 0.020, 1.0)
bp.inputs["Metallic"].default_value = 0.12
bp.inputs["Roughness"].default_value = 0.16
bp.inputs["Coat Weight"].default_value = 0.40
ob_p.data.materials.append(m_pl)

# Twin Resonant Waltz Crystal Bowls (Left = Gmaj7 moonlight-sapphire, Right = Dmaj7 warm-rose gold)
bowl_bsdfs = []
for bi, (bx, col) in enumerate([(-0.92, (0.44, 0.78, 1.00)), (0.92, (1.00, 0.64, 0.72))]):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.045, major_segments=64, minor_segments=18, location=(bx, 0.0, -1.36))
    ring = bpy.context.active_object; bpy.ops.object.shade_smooth(); ring.data.materials.append(m_gold)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.26, location=(bx, 0.0, -1.24))
    gem = bpy.context.active_object; gem.scale = (1.15, 1.15, 0.58); bpy.ops.object.shade_smooth()
    mb = bpy.data.materials.new(f"Bowl_{bi}")
    mb.use_nodes = True
    bb = mb.node_tree.nodes["Principled BSDF"]
    bb.inputs["Base Color"].default_value = (*col, 1.0)
    bb.inputs["Metallic"].default_value = 0.12
    bb.inputs["Roughness"].default_value = 0.08
    bb.inputs["Transmission Weight"].default_value = 0.22
    bb.inputs["Coat Weight"].default_value = 1.0
    bb.inputs["Emission Color"].default_value = (*col, 1.0)
    bb.inputs["Emission Strength"].default_value = 0.38
    gem.data.materials.append(mb)
    bowl_bsdfs.append(bb)

# 7 Suspended Opal-Rose-Champagne Faceted Crystal Chime Prisms (pure bmesh, pivoting cleanly from the rail!)
PRISM_COLS = [
    (0.42, 0.72, 1.00),  # A4: twilight sapphire
    (0.62, 0.72, 1.00),  # B4: periwinkle mist
    (0.84, 0.64, 0.96),  # C#5: soft lavender opal
    (0.98, 0.62, 0.78),  # D5: Parisian rose quartz
    (1.00, 0.72, 0.58),  # F#5: warm peach champagne
    (1.00, 0.82, 0.44),  # G5: sunlit amber gold
    (1.00, 0.90, 0.62),  # A5: pale pearl starlight
]

prism_pivots = []
prism_bsdfs = []
for i in range(N_PRISMS):
    px = float(prism_x[i])
    pz = float(prism_z[i])
    ph = float(prism_h[i])
    u_r = (px + 1.92) / 3.84
    z_rail = 0.92 + 0.36 * u_r + 0.18 * math.sin(math.pi * u_r)

    piv = bpy.data.objects.new(f"PrismPivot_{i}", None)
    sc.collection.objects.link(piv)
    piv.location = (px, 0.0, z_rail)

    # Fine golden hanging thread from rail down to prism top cap
    z_local_mid = pz - z_rail
    wire_len = max(0.10, (z_rail - (pz + ph * 0.5)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.008, depth=wire_len, location=(0.0, 0.0, -wire_len * 0.5))
    wire = bpy.context.active_object; wire.data.materials.append(m_gold); wire.parent = piv

    # Sleek hexagonal beveled crystal pendant prism (pure bmesh!)
    bm_c = bmesh.new()
    r_c = 0.125
    b_r = [bm_c.verts.new((r_c * math.cos(k * math.pi / 3), r_c * math.sin(k * math.pi / 3), -ph * 0.5)) for k in range(6)]
    t_r = [bm_c.verts.new((r_c * math.cos(k * math.pi / 3), r_c * math.sin(k * math.pi / 3), +ph * 0.5)) for k in range(6)]
    v_bot = bm_c.verts.new((0.0, 0.0, -ph * 0.5 - 0.12))
    v_top = bm_c.verts.new((0.0, 0.0, +ph * 0.5 + 0.10))
    for k in range(6):
        k2 = (k + 1) % 6
        bm_c.faces.new((b_r[k], b_r[k2], t_r[k2], t_r[k]))
        bm_c.faces.new((b_r[k2], b_r[k], v_bot))
        bm_c.faces.new((t_r[k], t_r[k2], v_top))
    me_c = bpy.data.meshes.new(f"Prism_{i}"); bm_c.to_mesh(me_c); bm_c.free()
    ob_c = bpy.data.objects.new(f"Prism_{i}", me_c); sc.collection.objects.link(ob_c)
    ob_c.location = (0.0, 0.0, z_local_mid)
    ob_c.parent = piv

    col = PRISM_COLS[i]
    mp = bpy.data.materials.new(f"OpalMat_{i}")
    mp.use_nodes = True
    bp_m = mp.node_tree.nodes["Principled BSDF"]
    bp_m.inputs["Base Color"].default_value = (*col, 1.0)
    bp_m.inputs["Metallic"].default_value = 0.12
    bp_m.inputs["Roughness"].default_value = 0.06
    bp_m.inputs["Transmission Weight"].default_value = 0.22
    bp_m.inputs["Coat Weight"].default_value = 1.0
    bp_m.inputs["Emission Color"].default_value = (*col, 1.0)
    bp_m.inputs["Emission Strength"].default_value = 0.42
    ob_c.data.materials.append(mp)

    prism_pivots.append(piv)
    prism_bsdfs.append(bp_m)

# Glowing Pearl Waltz Orb + Tapered Silk Trail + Rising Golden Motes (GN MeshToPoints!)
m_orb = bpy.data.materials.new("WaltzPearl")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.80, 1.0)
bo.inputs["Roughness"].default_value = 0.04
bo.inputs["Coat Weight"].default_value = 1.0
bo.inputs["Emission Color"].default_value = (1.00, 0.90, 0.68, 1.0)
bo.inputs["Emission Strength"].default_value = 3.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.105, location=(0, 0, 0))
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


TRAIL_N = 48
me_tr = make_pts("OrbTrail", TRAIL_N, (1.00, 0.88, 0.62), 3.0)
me_sp = make_pts("DreamDust", sp_pos.shape[1], (1.00, 0.90, 0.64), 4.6)

for f in frame_list:
    sc.frame_set(f)
    ob_orb.location = tuple(float(v) for v in orb[f])

    tr_p = np.zeros((TRAIL_N, 3), dtype=np.float32)
    tr_r = np.zeros(TRAIL_N, dtype=np.float32)
    for k in range(TRAIL_N):
        fi = (f - k) % TOTAL
        tr_p[k] = orb[fi]
        u = 1.0 - k / TRAIL_N
        tr_r[k] = 0.088 * (u ** 1.45)
    me_tr.vertices.foreach_set("co", tr_p.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_r)
    me_tr.update()

    me_sp.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_sp.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_sp.update()

    for i in range(N_PRISMS):
        g = float(prism_glow[f, i])
        prism_bsdfs[i].inputs["Emission Strength"].default_value = 0.42 + 3.4 * g
        prism_pivots[i].rotation_euler = (0.0, float(prism_sway[f, i]), 0.0)

    for bi in range(2):
        bowl_bsdfs[bi].inputs["Emission Strength"].default_value = 0.35 + 2.4 * float(bowl_glow[f, bi])

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
