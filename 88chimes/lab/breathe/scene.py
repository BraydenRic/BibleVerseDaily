"""Blender 4.5 Cycles OptiX scene for breathe/ — 24-Petal 3D Sacred Crystal Lotus Breathing Sculpture!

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
breath = d["breath"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(breath)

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
sc.view_settings.exposure = 0.06

world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.005, 0.011, 0.024, 1.0)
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

# Serene 26° elevated macro lotus framing — generous headroom for "INHALE / HOLD / EXHALE"!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.05, 4.15)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.55)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -4.8, 5.5), 210.0, 3.2, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, 2.5, 4.0), 170.0, 3.2, (0.32, 0.86, 1.00)),
    ("RimR", (4.8,  2.5, 4.0), 160.0, 3.2, (0.98, 0.62, 0.84)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Brushed-gold meditation halo ring floating calmly around the crystal lotus!
m_gold = bpy.data.materials.new("ZenGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16
bg.inputs["Emission Color"].default_value = (1.00, 0.82, 0.36, 1.0)
bg.inputs["Emission Strength"].default_value = 0.12

bpy.ops.mesh.primitive_torus_add(major_radius=1.88, minor_radius=0.022, major_segments=120, minor_segments=20, location=(0.0, 0.0, -0.15))
halo = bpy.context.active_object; bpy.ops.object.shade_smooth(); halo.data.materials.append(m_gold)

# Glowing Warm Champagne-Gold Lotus Heart Core Orb!
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=0.32, location=(0.0, 0.0, 0.25))
core = bpy.context.active_object; bpy.ops.object.shade_smooth()
m_core = bpy.data.materials.new("LotusHeart")
m_core.use_nodes = True
b_core = m_core.node_tree.nodes["Principled BSDF"]
b_core.inputs["Base Color"].default_value = (1.00, 0.84, 0.38, 1.0)
b_core.inputs["Metallic"].default_value = 0.20
b_core.inputs["Roughness"].default_value = 0.06
b_core.inputs["Coat Weight"].default_value = 1.0
b_core.inputs["Emission Color"].default_value = (1.00, 0.78, 0.28, 1.0)
b_core.inputs["Emission Strength"].default_value = 1.4
core.data.materials.append(m_core)


# Sculpted 3D Faceted Crystal Lotus Petal Geometry (base pivot at origin, arches gracefully upward in +Z/+Y!)
def build_petal_mesh(name, length, width, thick):
    bm = bmesh.new()
    # 5 cross-section stations from stem (0) -> wide belly (0.55) -> graceful pointed tip (1.0)!
    stations = [
        (0.00, 0.14 * width, 0.65 * thick, 0.00),
        (0.25, 0.72 * width, 1.00 * thick, 0.08 * length),
        (0.55, 1.00 * width, 0.90 * thick, 0.14 * length),
        (0.82, 0.62 * width, 0.62 * thick, 0.10 * length),
    ]
    rings = []
    for u, hw, ht, cup in stations:
        z = u * length
        # 6-vertex diamond-lens cross-section for museum-grade crystal facets!
        pts = [
            (-hw, cup, z),
            (0.0, cup - ht, z),
            (+hw, cup, z),
            (0.0, cup + ht * 0.7, z),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    tip = bm.verts.new((0.0, 0.02 * length, length))
    bm.faces.new(rings[0][::-1])
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    for k in range(4):
        k2 = (k + 1) % 4
        bm.faces.new((rings[-1][k], rings[-1][k2], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return me


me_inner = build_petal_mesh("PetalInnerM", 1.18, 0.28, 0.065)
me_outer = build_petal_mesh("PetalOuterM", 1.54, 0.34, 0.072)


def make_petal_mat(name, col):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.16
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Transmission Weight"].default_value = 0.28
    b.inputs["IOR"].default_value = 1.50
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.36
    return m, b


m_in, b_in = make_petal_mat("LotusInner", (0.98, 0.56, 0.78))     # luminous rose-pearl inner petals!
m_out, b_out = make_petal_mat("LotusOuter", (0.24, 0.78, 1.00))   # serene aquamarine-sapphire outer petals!

lotus_root = bpy.data.objects.new("LotusRoot", None)
sc.collection.objects.link(lotus_root)

# 12 Inner Petals + 12 Outer Petals (staggered by 15 deg -> 12-fold rotational symmetry -> 30 deg = exact 0.0000 seam!)
inner_pivs = []
outer_pivs = []
for k in range(12):
    ang_in = k * (2.0 * math.pi / 12.0)
    ang_out = ang_in + (math.pi / 12.0)

    # Parent holder for azimuth, child petal for opening pitch!
    hi = bpy.data.objects.new(f"HoldIn_{k}", None); sc.collection.objects.link(hi)
    hi.rotation_euler = (0.0, 0.0, ang_in); hi.parent = lotus_root
    pi = bpy.data.objects.new(f"PetalIn_{k}", me_inner); sc.collection.objects.link(pi)
    pi.location = (0.0, 0.24, 0.0); pi.data.materials.append(m_in); pi.parent = hi
    inner_pivs.append(pi)

    ho = bpy.data.objects.new(f"HoldOut_{k}", None); sc.collection.objects.link(ho)
    ho.rotation_euler = (0.0, 0.0, ang_out); ho.parent = lotus_root
    po = bpy.data.objects.new(f"PetalOut_{k}", me_outer); sc.collection.objects.link(po)
    po.location = (0.0, 0.34, -0.06); po.data.materials.append(m_out); po.parent = ho
    outer_pivs.append(po)

# Floating Serenity Stardust GN Cloud!
bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=1.0, location=(0, 0, 0))
sp_proto = bpy.context.active_object; bpy.ops.object.shade_smooth(); sc.collection.objects.unlink(sp_proto)
m_sp = bpy.data.materials.new("ZenSpark")
m_sp.use_nodes = True
bs = m_sp.node_tree.nodes["Principled BSDF"]
bs.inputs["Base Color"].default_value = (1.00, 0.90, 0.58, 1.0)
bs.inputs["Emission Color"].default_value = (1.00, 0.86, 0.46, 1.0)
bs.inputs["Emission Strength"].default_value = 3.8
sp_proto.data.materials.append(m_sp)

sp_me = bpy.data.meshes.new("SparkCloud")
sp_me.from_pydata([(0.0, 0.0, 0.0)] * sp_pos.shape[1], [], [])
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
    b = float(breath[f])
    u_loop = f / TOTAL

    # 12-fold rotational symmetry -> exact pi/6 (30 deg) smooth rotation over 12.00 s -> 0.0000 seam!
    lotus_root.rotation_euler = (0.0, 0.0, u_loop * (math.pi / 6.0))
    lotus_root.location = (0.0, 0.0, -0.10 + 0.16 * b)

    # Petals bloom smoothly outward (negative rot_x tilts +Z outward toward +Y!)
    pitch_in = -(0.14 + 0.72 * b)
    pitch_out = -(0.28 + 0.92 * b)
    for pi in inner_pivs:
        pi.rotation_euler = (pitch_in, 0.0, 0.0)
    for po in outer_pivs:
        po.rotation_euler = (pitch_out, 0.0, 0.0)

    # Golden Heart Core breathes warmly in & out with the viewer!
    s_c = 0.85 + 0.42 * b
    core.scale = (s_c, s_c, s_c)
    core.location = (0.0, 0.0, 0.22 + 0.22 * b)
    b_core.inputs["Emission Strength"].default_value = 0.90 + 2.80 * b
    b_in.inputs["Emission Strength"].default_value = 0.24 + 0.85 * b
    b_out.inputs["Emission Strength"].default_value = 0.22 + 0.75 * b
    bg.inputs["Emission Strength"].default_value = 0.10 + 0.55 * b
    halo.scale = (0.86 + 0.20 * b, 0.86 + 0.20 * b, 1.0)

    sp_me.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    sp_me.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    sp_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
