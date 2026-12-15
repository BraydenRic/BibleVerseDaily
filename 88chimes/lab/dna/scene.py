"""Blender 4.5 Cycles OptiX scene for dna/ — Vertical 3D Luminous Crystal Double Helix!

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
half_pos = d["half_pos"]        # (F, 48, 3)
half_yaw = d["half_yaw"]        # (F, 48)
half_scale = d["half_scale"]    # (F, 48)
half_emit = d["half_emit"]      # (F, 48)
half_rgb = d["half_rgb"]        # (48, 3)
bb_a = d["bb_a"]
bb_b = d["bb_b"]
spin_ang = d["spin_ang"]
helix_prog = d["helix_prog"]
helix_vis = d["helix_vis"]
R_HELIX = float(d["r_helix"])
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(half_pos)
N_HALVES = half_pos.shape[1]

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
w_bg.inputs["Color"].default_value = (0.004, 0.009, 0.018, 1.0)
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

# Vertical 9:16 portrait framing showcasing the entire tall crystal double helix below the header!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -8.85, 0.42)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.35)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.8, -5.0, 4.5), 220.0, 3.0, (1.00, 0.94, 0.86)),
    ("RimL", (-4.8, 2.0, 2.5), 170.0, 3.0, (0.28, 0.88, 1.00)),
    ("RimR", (4.8,  2.0, -2.0), 160.0, 2.8, (1.00, 0.72, 0.32)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False


def make_mat(name, col, emit_s=2.0, metal=0.28, rough=0.06):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    return m, b


# Twin Intertwined Growing Helical Backbone Ribbons (Molten Gold + Electric Glacier Cyan!)
def make_backbone(name, pts, col):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.052
    cd.bevel_resolution = 8
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        sp.points[k].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
    ob = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(ob)
    m, b = make_mat(f"M_{name}", col, 2.2, metal=0.55, rough=0.08)
    ob.data.materials.append(m)
    return ob, cd, b


ob_bba, cd_bba, b_bba = make_backbone("BackboneGold", bb_a, (1.00, 0.76, 0.22))
ob_bbb, cd_bbb, b_bbb = make_backbone("BackboneCyan", bb_b, (0.08, 0.84, 1.00))

# 48 Individual Beveled Crystal Base-Pair Half-Rods (pure bmesh — crisp specular & zero bugs!)
rod_objs = []
rod_bsdfs = []
ROD_LEN = R_HELIX * 0.90
for k in range(N_HALVES):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(ROD_LEN, 0.068, 0.068), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.016, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"RodM_{k}")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"Rod_{k}", me)
    sc.collection.objects.link(ob)
    col = tuple(float(v) for v in half_rgb[k])
    m, b = make_mat(f"RodMat_{k}", col, 0.55, metal=0.18, rough=0.06)
    ob.data.materials.append(m)
    rod_objs.append(ob)
    rod_bsdfs.append(b)

# Hydrogen-Bond Snap Sparkles GN Cloud!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, 0))
sp_proto = bpy.context.active_object
sc.collection.objects.unlink(sp_proto)
m_sp, _ = make_mat("SparkDNA", (1.00, 0.90, 0.52), 4.8)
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


for f in frame_list:
    sp = float(spin_ang[f])
    hp = float(helix_prog[f])
    hv = float(helix_vis[f])

    if hv < 0.02 or hp < 0.005:
        ob_bba.hide_render = True
        ob_bbb.hide_render = True
    else:
        ob_bba.hide_render = False
        ob_bbb.hide_render = False
        ob_bba.rotation_euler = (0.0, 0.0, sp)
        ob_bbb.rotation_euler = (0.0, 0.0, sp)
        cd_bba.bevel_factor_end = hp
        cd_bbb.bevel_factor_end = hp
        cd_bba.bevel_depth = 0.052 * hv
        cd_bbb.bevel_depth = 0.052 * hv
        b_bba.inputs["Emission Strength"].default_value = 2.0 * hv
        b_bbb.inputs["Emission Strength"].default_value = 2.0 * hv

    for k in range(N_HALVES):
        sv = float(half_scale[f, k])
        if sv < 0.01:
            rod_objs[k].hide_render = True
        else:
            rod_objs[k].hide_render = False
            rod_objs[k].location = tuple(float(v) for v in half_pos[f, k])
            rod_objs[k].rotation_euler = (0.0, 0.0, float(half_yaw[f, k]))
            rod_objs[k].scale = (sv, sv, sv)
            rod_bsdfs[k].inputs["Emission Strength"].default_value = float(half_emit[f, k])

    sp_me.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    sp_me.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    sp_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
