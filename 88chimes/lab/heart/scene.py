"""Blender 4.5 Cycles OptiX scene for heart/ — Twin Ruby-Rose & Champagne-Gold Crystal Heart!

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
orb_r = d["orb_r"]
orb_g = d["orb_g"]
draw_prog = d["draw_prog"]
ribbon_vis = d["ribbon_vis"]
kiss_glow = d["kiss_glow"]
heart_l = d["heart_l"]
heart_r = d["heart_r"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
sp_gold = d["sp_gold"]
TOTAL = len(orb_r)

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
sc.view_settings.exposure = 0.06

# Deep warm midnight-plum obsidian backdrop + studio HDRI specular reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.014, 0.008, 0.020, 1.0)
w_bg.inputs["Strength"].default_value = 0.90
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

# Camera — balanced hero framing leaving crisp headroom for header & quote!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 48.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam_obj)
cam_obj.location = (0.0, -9.55, 0.78)
cam_obj.rotation_euler = (Vector((0.0, 0.0, 0.68)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_obj

# Soft studio lighting
for name, loc, energy, size, col in [
    ("Key",  (3.8, -4.5, 4.5), 180.0, 3.0, (1.00, 0.92, 0.86)),
    ("RimL", (-4.8, 2.0, 2.5), 150.0, 3.2, (1.00, 0.48, 0.72)),
    ("RimR", (4.8,  2.0, 2.5), 150.0, 3.2, (1.00, 0.82, 0.42)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False


def make_mat_glow(name, base_col, emit_col, emit_s=2.4, metal=0.22, rough=0.06):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base_col, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Emission Color"].default_value = (*emit_col, 1.0)
    b.inputs["Emission Strength"].default_value = emit_s
    return m, b


# Subtle brushed-gold celestial halo ring framing the heart from behind
mat_ring, bsdf_ring = make_mat_glow("CelestialRing", (0.94, 0.76, 0.44), (0.96, 0.72, 0.36), 0.14, metal=0.96, rough=0.18)
bpy.ops.mesh.primitive_torus_add(major_radius=2.12, minor_radius=0.024, major_segments=120, minor_segments=20, location=(0.0, 0.42, -0.02))
ring_ob = bpy.context.active_object
ring_ob.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
bpy.ops.object.shade_smooth()
ring_ob.data.materials.append(mat_ring)

# Two Hero Crystal Orbs: Deep Ruby-Rose & Molten Champagne Gold
m_rose, b_rose = make_mat_glow("OrbRose", (0.98, 0.08, 0.42), (1.00, 0.12, 0.48), 2.4)
m_gold, b_gold = make_mat_glow("OrbGold", (1.00, 0.66, 0.10), (1.00, 0.70, 0.14), 2.4)

bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.145, location=(0, 0, 0))
ob_r = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_r.data.materials.append(m_rose)
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.145, location=(0, 0, 0))
ob_g = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob_g.data.materials.append(m_gold)

# Twin 3D Crystal Heart Ribbons (Left = Ruby-Rose, Right = Champagne Gold!)
def build_ribbon(name, pts, mat):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.048
    cd.bevel_resolution = 8
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        sp.points[k].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
    ob = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob, cd


m_rib_r, b_rib_r = make_mat_glow("RibRose", (0.98, 0.07, 0.40), (1.00, 0.10, 0.46), 1.9, metal=0.18, rough=0.05)
m_rib_g, b_rib_g = make_mat_glow("RibGold", (1.00, 0.66, 0.10), (1.00, 0.70, 0.14), 1.9, metal=0.30, rough=0.06)
ob_rib_r, cd_rib_r = build_ribbon("HeartLeft", heart_l, m_rib_r)
ob_rib_g, cd_rib_g = build_ribbon("HeartRight", heart_r, m_rib_g)

# Point-cloud GN instancer for silky orb trails & floating aurora ember sparkles!
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0))
proto = bpy.context.active_object
bpy.ops.object.shade_smooth()
sc.collection.objects.unlink(proto)


def make_cloud(name, n_pts, mat):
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
    n_in, n_out = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    n_m2p = nt.nodes.new("GeometryNodeMeshToPoints")
    n_oi = nt.nodes.new("GeometryNodeObjectInfo"); n_oi.inputs["Object"].default_value = proto
    n_attr = nt.nodes.new("GeometryNodeInputNamedAttribute"); n_attr.data_type = "FLOAT"; n_attr.inputs["Name"].default_value = "rad"
    n_iop = nt.nodes.new("GeometryNodeInstanceOnPoints")
    n_sm = nt.nodes.new("GeometryNodeSetMaterial"); n_sm.inputs["Material"].default_value = mat
    nt.links.new(n_in.outputs[0], n_m2p.inputs["Mesh"])
    nt.links.new(n_m2p.outputs["Points"], n_iop.inputs["Points"])
    nt.links.new(n_oi.outputs["Geometry"], n_iop.inputs["Instance"])
    nt.links.new(n_attr.outputs["Attribute"], n_iop.inputs["Scale"])
    nt.links.new(n_iop.outputs["Instances"], n_sm.inputs["Geometry"])
    nt.links.new(n_sm.outputs["Geometry"], n_out.inputs[0])
    return me


N_TR = 36
m_tr_r, _ = make_mat_glow("TrailRose", (1.00, 0.25, 0.58), (1.00, 0.30, 0.65), 2.5)
m_tr_g, _ = make_mat_glow("TrailGold", (1.00, 0.80, 0.28), (1.00, 0.82, 0.32), 2.5)
m_sp_r, _ = make_mat_glow("SparkRose", (1.00, 0.42, 0.72), (1.00, 0.38, 0.72), 4.8)
m_sp_g, _ = make_mat_glow("SparkGold", (1.00, 0.88, 0.42), (1.00, 0.84, 0.38), 4.8)

me_tr_r = make_cloud("TrailRose", N_TR, m_tr_r)
me_tr_g = make_cloud("TrailGold", N_TR, m_tr_g)
gold_mask = sp_gold == 1
rose_mask = ~gold_mask
me_sp_r = make_cloud("SparksRose", int(rose_mask.sum()), m_sp_r)
me_sp_g = make_cloud("SparksGold", int(gold_mask.sum()), m_sp_g)


def upd(me, pts, rads):
    me.vertices.foreach_set("co", pts.astype(np.float32).ravel())
    me.attributes["rad"].data.foreach_set("value", rads.astype(np.float32))
    me.update()


def sample_cyc(arr, f_fl):
    f0 = int(math.floor(f_fl)) % TOTAL
    f1 = (f0 + 1) % TOTAL
    a = f_fl - math.floor(f_fl)
    return (1.0 - a) * arr[f0] + a * arr[f1]


for f in frame_list:
    ob_r.location = tuple(orb_r[f])
    ob_g.location = tuple(orb_g[f])
    kg = float(kiss_glow[f])
    rv = float(ribbon_vis[f])
    dp = float(draw_prog[f])

    # Subtle heartbeat scale & emission bloom on climax!
    s_orb = 1.0 + 0.14 * kg
    ob_r.scale = (s_orb,) * 3
    ob_g.scale = (s_orb,) * 3
    b_rose.inputs["Emission Strength"].default_value = 2.2 + 1.8 * kg
    b_gold.inputs["Emission Strength"].default_value = 2.2 + 1.8 * kg
    bsdf_ring.inputs["Emission Strength"].default_value = 0.12 + 0.65 * kg

    # Update twin 3D heart ribbons
    if rv < 0.02 or dp < 0.005:
        ob_rib_r.hide_render = True
        ob_rib_g.hide_render = True
    else:
        ob_rib_r.hide_render = False
        ob_rib_g.hide_render = False
        cd_rib_r.bevel_factor_end = dp
        cd_rib_g.bevel_factor_end = dp
        cd_rib_r.bevel_depth = (0.054 + 0.012 * kg) * rv
        cd_rib_g.bevel_depth = (0.054 + 0.012 * kg) * rv
        b_rib_r.inputs["Emission Strength"].default_value = (1.5 + 1.6 * kg) * rv
        b_rib_g.inputs["Emission Strength"].default_value = (1.5 + 1.6 * kg) * rv

    # Smooth silky comet trails
    tr_r_p, tr_r_rad = np.zeros((N_TR, 3), np.float32), np.zeros(N_TR, np.float32)
    tr_g_p, tr_g_rad = np.zeros((N_TR, 3), np.float32), np.zeros(N_TR, np.float32)
    for k in range(N_TR):
        fb = f - (k + 1) * 0.45
        tr_r_p[k] = sample_cyc(orb_r, fb)
        tr_g_p[k] = sample_cyc(orb_g, fb)
        rad_k = 0.115 * ((1.0 - k / N_TR) ** 1.45)
        tr_r_rad[k] = rad_k
        tr_g_rad[k] = rad_k
    upd(me_tr_r, tr_r_p, tr_r_rad)
    upd(me_tr_g, tr_g_p, tr_g_rad)

    upd(me_sp_r, sp_pos[f, rose_mask], sp_rad[f, rose_mask])
    upd(me_sp_g, sp_pos[f, gold_mask], sp_rad[f, gold_mask])

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
