"""Blender 4.5 Cycles OptiX scene for ode/ — 360° Royal Sapphire-Gold Crystal Amphitheater!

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
step_xy = d["step_xy"]
step_ang = d["step_ang"]
step_h = d["step_h"]
step_glow = d["step_glow"]
step_dip = d["step_dip"]
hit_midi = d["hit_midi"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(orb)
N_STEPS = len(step_xy)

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
w_bg.inputs["Color"].default_value = (0.005, 0.009, 0.022, 1.0)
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

# Elevated 40° Royal Amphitheater framing — entire 360° golden crystal crown framed with plush margins!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -8.80, 6.95)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.65)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -4.8, 6.5), 240.0, 3.0, (1.00, 0.94, 0.82)),
    ("RimL", (-5.0, 3.0, 4.8), 165.0, 3.0, (0.45, 0.78, 1.00)),
    ("RimR", (5.0,  3.0, 4.5), 160.0, 2.8, (1.00, 0.76, 0.34)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = (name == "Key")

# Finite circular beveled sapphire-obsidian gallery podium underneath the crown (ZERO horizon gray band!)
m_gold = bpy.data.materials.new("RoyalGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15

bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=2.32, depth=0.14, location=(0.0, 0.0, -0.07))
podium = bpy.context.active_object
bpy.ops.object.shade_smooth()
mp = bpy.data.materials.new("RoyalObsidian")
mp.use_nodes = True
bp = mp.node_tree.nodes["Principled BSDF"]
bp.inputs["Base Color"].default_value = (0.005, 0.008, 0.020, 1.0)
bp.inputs["Metallic"].default_value = 0.16
bp.inputs["Roughness"].default_value = 0.20
bp.inputs["Coat Weight"].default_value = 0.25
bp.inputs["Specular IOR Level"].default_value = 0.18
podium.data.materials.append(mp)

# Brushed-gold double crown bezel rings + central royal golden spire beacon!
for r_maj, r_min, zp in [(2.32, 0.036, 0.0), (1.42, 0.024, 0.01), (0.62, 0.022, 0.01)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min, major_segments=120, minor_segments=20, location=(0, 0, zp))
    ob = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob.data.materials.append(m_gold)

# Central levitating golden crystal prism core
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.30, radius2=0.0, depth=0.72, location=(0, 0, 0.72))
c_top = bpy.context.active_object
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.30, radius2=0.0, depth=0.45, location=(0, 0, 0.14))
c_bot = bpy.context.active_object; c_bot.rotation_euler = (math.pi, 0, 0)
m_core = bpy.data.materials.new("RoyalCore")
m_core.use_nodes = True
b_core = m_core.node_tree.nodes["Principled BSDF"]
b_core.inputs["Base Color"].default_value = (1.00, 0.80, 0.26, 1.0)
b_core.inputs["Metallic"].default_value = 0.85
b_core.inputs["Roughness"].default_value = 0.08
b_core.inputs["Emission Color"].default_value = (1.00, 0.78, 0.24, 1.0)
b_core.inputs["Emission Strength"].default_value = 0.85
core_parent = bpy.data.objects.new("CoreP", None); sc.collection.objects.link(core_parent)
for co in (c_top, c_bot):
    co.data.materials.append(m_core); co.parent = core_parent

# 30 Pitch-Graded Royal Sapphire -> Turquoise -> Molten Gold Crystal Amphitheater Pillars (pure bmesh!)
PITCH_COL = {
    74: (0.14, 0.36, 0.98),  # D5: royal sapphire
    76: (0.10, 0.68, 0.98),  # E5: azure cyan
    78: (0.14, 0.88, 0.76),  # F#5: turquoise emerald
    79: (0.98, 0.62, 0.18),  # G5: warm amber
    81: (1.00, 0.82, 0.22),  # A5: radiant gold apex!
}

step_objs = []
step_bsdfs = []
for k in range(N_STEPS):
    x, y = float(step_xy[k, 0]), float(step_xy[k, 1])
    h = float(step_h[k])
    ang = float(step_ang[k])
    col = PITCH_COL[int(hit_midi[k])]

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.34, 0.26, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, h * 0.5), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.016, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"StepM_{k}")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"Step_{k}", me)
    sc.collection.objects.link(ob)
    ob.location = (x, y, 0.0)
    ob.rotation_euler = (0.0, 0.0, ang)
    m = bpy.data.materials.new(f"StepMat_{k}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.20
    b.inputs["Roughness"].default_value = 0.07
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.38
    ob.data.materials.append(m)
    step_objs.append(ob)
    step_bsdfs.append(b)

# Radiant Champagne-Gold Pearl Orb + Continuous Ribbon Trail + Sparkles!
m_orb = bpy.data.materials.new("JoyPearl")
m_orb.use_nodes = True
bo = m_orb.node_tree.nodes["Principled BSDF"]
bo.inputs["Base Color"].default_value = (1.00, 0.90, 0.52, 1.0)
bo.inputs["Metallic"].default_value = 0.28
bo.inputs["Roughness"].default_value = 0.04
bo.inputs["Coat Weight"].default_value = 1.0
bo.inputs["Emission Color"].default_value = (1.00, 0.84, 0.36, 1.0)
bo.inputs["Emission Strength"].default_value = 3.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.135, location=(0, 0, 1))
ob_orb = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_orb.data.materials.append(m_orb)

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0))
proto = bpy.context.active_object; bpy.ops.object.shade_smooth(); sc.collection.objects.unlink(proto)


def make_cloud(name, n_pts, col, emit_s):
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0.0, 0.0, 0.0)] * n_pts, [], [])
    me.attributes.new("rad", "FLOAT", "POINT")
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    nt = bpy.data.node_groups.new(f"NT_{name}", "GeometryNodeTree")
    mod.node_group = nt
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    nm2p = nt.nodes.new("GeometryNodeMeshToPoints")
    noi = nt.nodes.new("GeometryNodeObjectInfo"); noi.inputs["Object"].default_value = proto
    nra = nt.nodes.new("GeometryNodeInputNamedAttribute"); nra.data_type = "FLOAT"; nra.inputs["Name"].default_value = "rad"
    niop = nt.nodes.new("GeometryNodeInstanceOnPoints")
    nsm = nt.nodes.new("GeometryNodeSetMaterial"); nsm.inputs["Material"].default_value = m
    nt.links.new(ni.outputs[0], nm2p.inputs["Mesh"])
    nt.links.new(nm2p.outputs["Points"], niop.inputs["Points"])
    nt.links.new(noi.outputs["Geometry"], niop.inputs["Instance"])
    nt.links.new(nra.outputs["Attribute"], niop.inputs["Scale"])
    nt.links.new(niop.outputs["Instances"], nsm.inputs["Geometry"])
    nt.links.new(nsm.outputs["Geometry"], no.inputs[0])
    return me


N_TR = 48
me_tr = make_cloud("JoyTrail", N_TR, (1.00, 0.82, 0.34), 2.8)
me_sp = make_cloud("JoySparks", sp_pos.shape[1], (1.00, 0.88, 0.46), 4.6)


def sample_cyc(arr, f_fl):
    f0 = int(math.floor(f_fl)) % TOTAL
    f1 = (f0 + 1) % TOTAL
    a = f_fl - math.floor(f_fl)
    return (1.0 - a) * arr[f0] + a * arr[f1]


for f in frame_list:
    ob_orb.location = tuple(orb[f])
    core_parent.rotation_euler = (0.0, 0.0, (f / TOTAL) * (math.pi / 2.0))   # 8-fold symmetry -> 0.0000 seam!
    b_core.inputs["Emission Strength"].default_value = 0.75 + 1.45 * float(np.max(step_glow[f]))

    for k in range(N_STEPS):
        g = float(step_glow[f, k])
        dp = float(step_dip[f, k])
        step_objs[k].location = (float(step_xy[k, 0]), float(step_xy[k, 1]), dp)
        step_bsdfs[k].inputs["Emission Strength"].default_value = 0.34 + 3.20 * g

    tr_pts = np.zeros((N_TR, 3), dtype=np.float32)
    tr_rads = np.zeros(N_TR, dtype=np.float32)
    for k in range(N_TR):
        tr_pts[k] = sample_cyc(orb, f - (k + 1) * 0.32)
        tr_rads[k] = 0.105 * ((1.0 - k / N_TR) ** 1.45)
    me_tr.vertices.foreach_set("co", tr_pts.ravel())
    me_tr.attributes["rad"].data.foreach_set("value", tr_rads)
    me_tr.update()

    me_sp.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_sp.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_sp.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
