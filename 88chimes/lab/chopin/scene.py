"""Blender 4.5 Cycles OptiX scene for chopin/ — Midnight Classical Brushed-Gold Crystal Lyre (Chopin Nocturne)!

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
reed_x = d["reed_x"]
reed_h = d["reed_h"]
reed_glow = d["reed_glow"]
reed_vib = d["reed_vib"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(orb)
N_REEDS = len(reed_x)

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

# Velvety candlelit midnight-amethyst sky + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.006, 0.004, 0.016, 1.0)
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

# Classical Golden Lyre Portrait Framing — entire lyre cleanly below HUD with plush black margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.35, 0.55)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.35)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.4, 4.6), 225.0, 3.2, (1.00, 0.90, 0.78)),
    ("RimL", (-5.0, 2.5, 3.5), 165.0, 3.0, (0.64, 0.52, 1.00)),
    ("RimR", (5.0,  2.5, 3.0), 165.0, 2.8, (1.00, 0.72, 0.44)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("LyreGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

# Sculpted Classical Brushed-Gold Lyre Frame (curved U-arms + ornate top yoke crossbar + soundbox base!)
def add_tube_curve(name, pts, rad, mat):
    bm = bmesh.new()
    for k, p in enumerate(pts):
        p_v = Vector(p)
        tang = (Vector(pts[min(len(pts)-1, k+1)]) - Vector(pts[max(0, k-1)])).normalized()
        up = Vector((0, 1, 0))
        norm = tang.cross(up).normalized()
        ring = [bm.verts.new(p_v + rad * (math.cos(j * math.pi / 6) * norm + math.sin(j * math.pi / 6) * up)) for j in range(12)]
        if k > 0:
            for j in range(12):
                j2 = (j + 1) % 12
                bm.faces.new((prev[j], prev[j2], ring[j2], ring[j]))
        prev = ring
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    ob.data.materials.append(mat)
    return ob

# Classical S-curved left & right golden lyre horns!
for side in (-1.0, 1.0):
    pts_arm = []
    for k in range(36):
        u = k / 35.0
        z = -1.25 + 2.48 * u
        x = side * (1.20 + 0.42 * math.sin(math.pi * u) + 0.18 * math.sin(2 * math.pi * u))
        pts_arm.append((x, 0.0, z))
    add_tube_curve(f"LyreArm_{side}", pts_arm, 0.056, m_gold)
    # Finial gold sphere at top curl of each horn
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.095, location=(side * 1.28, 0.0, 1.24))
    fin = bpy.context.active_object; bpy.ops.object.shade_smooth(); fin.data.materials.append(m_gold)

# Top golden crossbar yoke & curved lower acoustic soundbox base!
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.044, depth=2.95, location=(0.0, 0.0, 1.15))
yoke = bpy.context.active_object; yoke.rotation_euler = (0, math.pi / 2, 0); bpy.ops.object.shade_smooth(); yoke.data.materials.append(m_gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.22, depth=2.68, location=(0.0, 0.0, -1.25))
box = bpy.context.active_object; box.rotation_euler = (0, math.pi / 2, 0); box.scale = (1.15, 0.65, 1.0); bpy.ops.object.shade_smooth()
m_box = bpy.data.materials.new("LyreObsidian")
m_box.use_nodes = True
bb = m_box.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.015, 0.010, 0.028, 1.0)
bb.inputs["Metallic"].default_value = 0.25
bb.inputs["Roughness"].default_value = 0.18
box.data.materials.append(m_box)

# 8 Translucent Amethyst -> Rose-Quartz -> Champagne-Gold Crystal Lyre Reeds (pure bmesh!)
REED_COLS = [
    (0.56, 0.36, 1.00),  # Bb4: midnight amethyst
    (0.72, 0.40, 1.00),  # D5: royal violet
    (0.90, 0.44, 0.92),  # Eb5: orchid quartz
    (1.00, 0.50, 0.76),  # F5: Parisian rose
    (1.00, 0.64, 0.62),  # G5: warm coral pearl
    (1.00, 0.76, 0.48),  # A5: champagne peach
    (1.00, 0.84, 0.40),  # Bb5: candlelit gold
    (1.00, 0.92, 0.64),  # C6: starlight ivory!
]

reed_obs = []
reed_bsdfs = []
for i in range(N_REEDS):
    rx = float(reed_x[i])
    bm_r = bmesh.new()
    bmesh.ops.create_cube(bm_r, size=1.0)
    bmesh.ops.scale(bm_r, vec=(0.095, 0.095, 2.28), verts=bm_r.verts)
    bmesh.ops.bevel(bm_r, geom=bm_r.edges[:], offset=0.020, segments=2, affect="EDGES")
    me_r = bpy.data.meshes.new(f"Reed_{i}"); bm_r.to_mesh(me_r); bm_r.free()
    ob_r = bpy.data.objects.new(f"Reed_{i}", me_r); sc.collection.objects.link(ob_r)
    ob_r.location = (rx, 0.0, -0.04)

    col = REED_COLS[i]
    mr = bpy.data.materials.new(f"ReedMat_{i}")
    mr.use_nodes = True
    br = mr.node_tree.nodes["Principled BSDF"]
    br.inputs["Base Color"].default_value = (*col, 1.0)
    br.inputs["Metallic"].default_value = 0.14
    br.inputs["Roughness"].default_value = 0.05
    br.inputs["Transmission Weight"].default_value = 0.22
    br.inputs["Coat Weight"].default_value = 1.0
    br.inputs["Emission Color"].default_value = (*col, 1.0)
    br.inputs["Emission Strength"].default_value = 0.40
    ob_r.data.materials.append(mr)

    reed_obs.append(ob_r)
    reed_bsdfs.append(br)

# Luminous Nocturne Pearl Orb + Silky Comet Ribbon + Drifting Starlight Dust!
m_orb = bpy.data.materials.new("ChopinOrb")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.94, 0.80, 1.0)
bo.inputs["Emission Color"].default_value = (1.00, 0.90, 0.64, 1.0)
bo.inputs["Emission Strength"].default_value = 4.0
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.096, location=(0, 0, 0))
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


TRAIL_N = 40
me_tr = make_pts("OrbTrail", TRAIL_N, (1.00, 0.88, 0.62), 3.2)
me_sp = make_pts("NocturneDust", sp_pos.shape[1], (1.00, 0.90, 0.68), 4.6)

for f in frame_list:
    sc.frame_set(f)
    ob_orb.location = tuple(float(v) for v in orb[f])

    tr_p = np.zeros((TRAIL_N, 3), dtype=np.float32)
    tr_r = np.zeros(TRAIL_N, dtype=np.float32)
    for k in range(TRAIL_N):
        fi = (f - k) % TOTAL
        tr_p[k] = orb[fi]
        u = 1.0 - k / TRAIL_N
        tr_r[k] = 0.080 * (u ** 1.50)
    me_tr.vertices.foreach_set("co", tr_p.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_r)
    me_tr.update()

    me_sp.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_sp.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_sp.update()

    for i in range(N_REEDS):
        g = float(reed_glow[f, i])
        vb = float(reed_vib[f, i])
        reed_obs[i].location = (float(reed_x[i]) + vb, 0.0, -0.04)
        reed_bsdfs[i].inputs["Emission Strength"].default_value = 0.40 + 3.4 * g

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
