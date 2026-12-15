"""Blender 4.5 Cycles OptiX scene for plinko/ — Luxury 3D Galton Bell-Curve Chime Board!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import colorsys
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
pos = d["pos"]                  # (TOTAL, 128, 3)
ball_bin = d["ball_bin"]        # (128,)
pegs = d["pegs"]                # (55, 3)
peg_glow = d["peg_glow"]        # (TOTAL, 55)
bin_x = d["bin_x"]              # (11,)
target_counts = d["target_counts"]
trap_open = d["trap_open"]
t_complete = float(d["t_complete"])
t_open = float(d["t_open"])
FPS = int(d["fps"])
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
sc.view_settings.exposure = 0.12

# Deep museum obsidian world + crisp studio HDRI reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.008, 0.009, 0.016, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.58
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Camera — clean frontal luxury museum framing with slight subtle hero perspective!
# Board spans X in [-1.90, +1.90], Z in [-2.60, +1.96]; shifted slightly down so top header breathes cleanly!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 48.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam_obj)
cam_obj.location = (0.0, -9.15, 0.28)
cam_obj.rotation_euler = (Vector((0.0, 0.0, 0.28)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_obj

# Sculpted three-point studio lights
for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.2, 4.5), 240.0, 3.0, (1.00, 0.95, 0.88)),
    ("RimL", (-5.0, -2.5, 2.2), 180.0, 3.2, (0.62, 0.86, 1.00)),
    ("RimR", (5.0, -2.0, -2.2), 150.0, 3.0, (1.00, 0.72, 0.88)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.3)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = (name == "Key")


def make_metal(name, col, rough=0.16, emit_col=None, emit_s=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.96
    b.inputs["Roughness"].default_value = rough
    if emit_col is not None:
        b.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        b.inputs["Emission Strength"].default_value = emit_s
    return m, b


mat_gold, _ = make_metal("BrushedGold", (0.96, 0.79, 0.42), 0.16)
mat_bronze, _ = make_metal("DarkBronze", (0.58, 0.46, 0.26), 0.26)
mat_curve, bsdf_curve = make_metal("GoldCurve", (1.00, 0.88, 0.48), 0.08, (1.00, 0.82, 0.34), 0.0)

# Matte-velvet dark obsidian backing board sitting behind pegs & bins (adds crisp depth & specular contrast!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.20, -0.34))
back = bpy.context.active_object
back.scale = (4.06, 0.14, 4.78)
mb = bpy.data.materials.new("BoardBack")
mb.use_nodes = True
bb = mb.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.015, 0.017, 0.026, 1.0)
bb.inputs["Metallic"].default_value = 0.18
bb.inputs["Roughness"].default_value = 0.34
back.data.materials.append(mb)

# Sleek brushed-gold outer museum frame around board
frame_w, frame_h, z_mid = 2.02, 2.38, -0.34
for loc, sc_v in [
    ((-frame_w, 0.04, z_mid), (0.055, 0.24, frame_h * 2 + 0.05)),
    ((+frame_w, 0.04, z_mid), (0.055, 0.24, frame_h * 2 + 0.05)),
    ((0.0, 0.04, z_mid + frame_h), (frame_w * 2 + 0.11, 0.24, 0.055)),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.active_object
    ob.scale = sc_v
    ob.data.materials.append(mat_gold)

# Golden Top Funnel Nozzle
bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.14, radius2=0.28, depth=0.22, location=(0.0, 0.0, 2.02))
funnel = bpy.context.active_object
bpy.ops.object.shade_smooth()
funnel.data.materials.append(mat_gold)

# 12 Thin Brushed-Gold Bin Divider Fins (creating 11 collector slots!)
DX = 0.34
Z_FLOOR = -2.50
Z_BIN_TOP = -0.92
bin_h = Z_BIN_TOP - Z_FLOOR
for k in range(12):
    x_div = (k - 5.5) * DX
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_div, 0.02, 0.5 * (Z_FLOOR + Z_BIN_TOP)))
    dv = bpy.context.active_object
    dv.scale = (0.022, 0.22, bin_h)
    dv.data.materials.append(mat_bronze if (0 < k < 11) else mat_gold)

# Two-leaf hinged Golden Trapdoor at Z_FLOOR (splits downward cleanly from center on reset!)
trap_l_pivot = bpy.data.objects.new("TrapL", None)
trap_r_pivot = bpy.data.objects.new("TrapR", None)
sc.collection.objects.link(trap_l_pivot)
sc.collection.objects.link(trap_r_pivot)
trap_l_pivot.location = (-frame_w, 0.02, Z_FLOOR - 0.025)
trap_r_pivot.location = (+frame_w, 0.02, Z_FLOOR - 0.025)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(+frame_w * 0.5, 0.0, 0.0))
tl_mesh = bpy.context.active_object
tl_mesh.scale = (frame_w, 0.22, 0.048)
tl_mesh.data.materials.append(mat_gold)
tl_mesh.parent = trap_l_pivot

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-frame_w * 0.5, 0.0, 0.0))
tr_mesh = bpy.context.active_object
tr_mesh.scale = (frame_w, 0.22, 0.048)
tr_mesh.data.materials.append(mat_gold)
tr_mesh.parent = trap_r_pivot

# 55 Brushed-Gold Cylindrical Chime Pegs (each with glowing tip ring on impact!)
peg_bsdfs = []
for i in range(len(pegs)):
    px, pz = float(pegs[i, 0]), float(pegs[i, 1])
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.038, depth=0.22, location=(px, 0.02, pz))
    pob = bpy.context.active_object
    pob.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.shade_smooth()
    mp, bp = make_metal(f"Peg_{i}", (0.96, 0.80, 0.44), 0.14, (1.00, 0.88, 0.48), 0.08)
    pob.data.materials.append(mp)
    peg_bsdfs.append(bp)

# Glowing Golden Gaussian Bell-Curve Arch Filament (traces the exact peak heights at finale!)
curve_data = bpy.data.curves.new("BellArch", "CURVE")
curve_data.dimensions = "3D"
curve_data.bevel_depth = 0.028
curve_data.bevel_resolution = 6
spline = curve_data.splines.new("POLY")
N_ARCH = 64
spline.points.add(N_ARCH - 1)
xs_arch = np.linspace(-5.2 * DX, 5.2 * DX, N_ARCH)
for k, xa in enumerate(xs_arch):
    # Exact Gaussian curve matching peak ball heights across the 11 bins!
    sigma = 1.62 * DX
    peak_h = 32 * 0.0475
    za = Z_FLOOR + 0.13 + peak_h * math.exp(-0.5 * (xa / sigma) ** 2)
    spline.points[k].co = (float(xa), -0.11, float(za), 1.0)
arch_obj = bpy.data.objects.new("BellArchObj", curve_data)
sc.collection.objects.link(arch_obj)
arch_obj.data.materials.append(mat_curve)

# 128 Jewel Crystal Balls — grouped cleanly via Geometry Nodes by bin color (11 lush rainbow jewel shades!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.056, location=(0, 0, 0))
ball_proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
sc.collection.objects.unlink(ball_proto)

# 11 Jewel Spectrum Colors (Ruby -> Coral -> Amber -> Gold -> Champagne -> Emerald -> Cyan -> Sky -> Sapphire -> Violet -> Rose!)
BIN_HUES = np.linspace(0.96, 0.56, 11)   # Rich warm ruby-gold left -> electric cyan-sapphire right? Even better: symmetric golden cathedral!
# Symmetric Jewel Prism Palette: deep sapphire edges -> cyan -> emerald -> radiant warm gold center!
SYM_PALETTE = [
    (0.45, 0.14, 0.96),  # 0: deep royal violet
    (0.16, 0.34, 0.98),  # 1: vivid cobalt sapphire
    (0.06, 0.62, 0.98),  # 2: electric glacier sky
    (0.05, 0.84, 0.76),  # 3: emerald turquoise crystal
    (0.98, 0.42, 0.16),  # 4: rich tangerine amber-gold
    (1.00, 0.76, 0.16),  # 5: pure molten gold (CENTER PEAK!)
    (0.98, 0.42, 0.16),  # 6: rich tangerine amber-gold
    (0.05, 0.84, 0.76),  # 7: emerald turquoise crystal
    (0.06, 0.62, 0.98),  # 8: electric glacier sky
    (0.16, 0.34, 0.98),  # 9: vivid cobalt sapphire
    (0.45, 0.14, 0.96),  # 10: deep royal violet
]

bin_clouds = []
bin_indices = []
for b in range(11):
    idxs = np.where(ball_bin == b)[0]
    bin_indices.append(idxs)
    col = SYM_PALETTE[b]
    m = bpy.data.materials.new(f"JewelBin_{b}")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*col, 1.0)
    bs.inputs["Metallic"].default_value = 0.22
    bs.inputs["Roughness"].default_value = 0.06
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Coat Roughness"].default_value = 0.02
    bs.inputs["Emission Color"].default_value = (*col, 1.0)
    bs.inputs["Emission Strength"].default_value = 0.58 if b == 5 else 0.44

    me = bpy.data.meshes.new(f"CloudBin_{b}")
    me.from_pydata([(0.0, 0.0, -9.0)] * len(idxs), [], [])
    me.attributes.new("vis", "FLOAT", "POINT")
    ob = bpy.data.objects.new(f"CloudBin_{b}", me)
    sc.collection.objects.link(ob)
    mod = ob.modifiers.new("GN", "NODES")
    nt = bpy.data.node_groups.new(f"NT_Bin_{b}", "GeometryNodeTree")
    mod.node_group = nt
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n_in = nt.nodes.new("NodeGroupInput")
    n_out = nt.nodes.new("NodeGroupOutput")
    n_m2p = nt.nodes.new("GeometryNodeMeshToPoints")
    n_oi = nt.nodes.new("GeometryNodeObjectInfo")
    n_oi.inputs["Object"].default_value = ball_proto
    n_attr = nt.nodes.new("GeometryNodeInputNamedAttribute")
    n_attr.data_type = "FLOAT"
    n_attr.inputs["Name"].default_value = "vis"
    n_iop = nt.nodes.new("GeometryNodeInstanceOnPoints")
    n_sm = nt.nodes.new("GeometryNodeSetMaterial")
    n_sm.inputs["Material"].default_value = m
    nt.links.new(n_in.outputs[0], n_m2p.inputs["Mesh"])
    nt.links.new(n_m2p.outputs["Points"], n_iop.inputs["Points"])
    nt.links.new(n_oi.outputs["Geometry"], n_iop.inputs["Instance"])
    nt.links.new(n_attr.outputs["Attribute"], n_iop.inputs["Scale"])
    nt.links.new(n_iop.outputs["Instances"], n_sm.inputs["Geometry"])
    nt.links.new(n_sm.outputs["Geometry"], n_out.inputs[0])
    bin_clouds.append((me, bs))


for f in frame_list:
    t = f / FPS

    # Update all 11 jewel ball clouds
    for b in range(11):
        me, bs = bin_clouds[b]
        idxs = bin_indices[b]
        pts = pos[f, idxs].copy()
        vis = np.where(pts[:, 2] > -4.2, 1.0, 0.0).astype(np.float32)
        me.vertices.foreach_set("co", pts.astype(np.float32).ravel())
        me.attributes["vis"].data.foreach_set("value", vis)
        me.update()
        # Extra festive glow when the Bell Curve locks in!
        if t >= t_complete and t < t_open:
            u_glow = min(1.0, (t - t_complete) / 0.45)
            bs.inputs["Emission Strength"].default_value = (0.58 if b == 5 else 0.44) + 0.55 * u_glow
        else:
            bs.inputs["Emission Strength"].default_value = 0.58 if b == 5 else 0.44

    # Update 55 peg impact glows
    for i in range(len(peg_bsdfs)):
        g = float(peg_glow[f, i])
        peg_bsdfs[i].inputs["Emission Strength"].default_value = 0.08 + 3.60 * g

    # Update glowing Gaussian Bell-Curve Arch reveal!
    if t < t_complete:
        curve_data.bevel_factor_end = 0.0
        bsdf_curve.inputs["Emission Strength"].default_value = 0.0
        arch_obj.hide_render = True
    elif t < t_open:
        u_sweep = min(1.0, (t - t_complete) / 0.80)
        curve_data.bevel_factor_end = u_sweep
        bsdf_curve.inputs["Emission Strength"].default_value = 4.2 * min(1.0, u_sweep * 2.0)
        arch_obj.hide_render = False
    else:
        u_fade = max(0.0, 1.0 - (t - t_open) / 0.25)
        curve_data.bevel_factor_end = 1.0
        bsdf_curve.inputs["Emission Strength"].default_value = 4.2 * u_fade
        arch_obj.hide_render = (u_fade < 0.02)

    # Update hinged Golden Trapdoor
    ang_open = float(trap_open[f]) * (math.pi * 0.46)
    trap_l_pivot.rotation_euler = (0.0, +ang_open, 0.0)
    trap_r_pivot.rotation_euler = (0.0, -ang_open, 0.0)

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
