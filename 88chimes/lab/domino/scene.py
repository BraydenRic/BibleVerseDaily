"""Blender 4.5 Cycles OptiX scene for domino/ ("500 crystal dominoes. wait for the center").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Elevated 3D perspective studio looking down at a satin obsidian floor holding 500 gleaming
beveled crystal domino slabs arranged in an Archimedean spiral (instanced via Geometry Nodes
with per-instance hinge tilt, glow crest & rainbow color!), sweeping into a floating gold core!
"""
import math
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
DUR = float(d["dur"])
T_CENTER = float(d["t_center"])
N_DOM = int(d["n_dom"])
DOM_X = d["dom_x"]       # (500,)
DOM_Y = d["dom_y"]       # (500,)
DOM_YAW = d["dom_yaw"]   # (500,) tangent direction in XY floor plane
DOM_COL = d["dom_col"]   # (500, 3)
T_HIT = d["t_hit"]       # (500,)
TOTAL = len(d["standing"])
SP_T, SP_VX, SP_VY, SP_VZ = d["sp_t"], d["sp_vx"], d["sp_vy"], d["sp_vz"]
SP_R, SP_LIFE, SP_RGB = d["sp_r"], d["sp_life"], d["sp_rgb"]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = SPP
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.025
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 4
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type != "CPU"

sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = SCALE
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.render.fps = FPS
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.14

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.42
hdri_path = r"C:\Users\brays\AppData\Local\Temp\domino\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.025, 0.025, 0.045, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Elevated 3D museum camera looking down at an elegant 54-deg tilt over the reflective spiral floor!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 52.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -4.15, 5.15)
# Point cleanly at (0, 0, 0)
from mathutils import Vector
cam.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

# Glossy dark satin-obsidian museum floor catching jewel reflections!
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
floor_ob = bpy.context.active_object
floor_mat = bpy.data.materials.new("ObsidianFloor")
floor_mat.use_nodes = True
fn, fl = floor_mat.node_tree.nodes, floor_mat.node_tree.links
fbs = fn["Principled BSDF"]
fbs.inputs["Base Color"].default_value = (0.012, 0.014, 0.026, 1.0)
fbs.inputs["Metallic"].default_value = 0.20
fbs.inputs["Roughness"].default_value = 0.24
fbs.inputs["Coat Weight"].default_value = 0.65
fbs.inputs["Coat Roughness"].default_value = 0.08
floor_ob.data.materials.append(floor_mat)


def add_area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_glossy = (name == "Key")


add_area("Key", (-2.6, -2.2, 3.8), (0, 0, 0), 460, 2.8, (1.0, 0.95, 0.88))
add_area("Rim", (2.8, 2.2, 2.8), (0, 0, 0), 320, 2.4, (0.72, 0.86, 1.0))
add_area("Top", (0.0, -0.5, 4.8), (0, 0, 0), 220, 2.2, (1.0, 0.97, 0.94))

# Sleek beveled crystal domino slab prototype: origin at BOTTOM HINGE (z=0..H_DOM)!
# Local X = thickness (direction of fall!), Local Y = width, Local Z = height!
H_DOM = 0.135
W_DOM = 0.068
T_DOM = 0.018
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
proto = bpy.context.active_object
proto.name = "DominoProto"
proto.scale = (T_DOM, W_DOM, H_DOM)
bpy.ops.object.transform_apply(scale=True)
# Shift geometry upward by +H_DOM/2 so origin is the exact floor hinge!
for v in proto.data.vertices:
    v.co.z += H_DOM * 0.5
bev = proto.modifiers.new("Bevel", "BEVEL")
bev.width = 0.003
bev.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
proto.data.polygons.foreach_set("use_smooth", [True] * len(proto.data.polygons))
sc.collection.objects.unlink(proto)

dom_mat = bpy.data.materials.new("CrystalDomino")
dom_mat.use_nodes = True
dn, dl = dom_mat.node_tree.nodes, dom_mat.node_tree.links
dbs = dn["Principled BSDF"]
dbs.inputs["Metallic"].default_value = 0.18
dbs.inputs["Roughness"].default_value = 0.09
dbs.inputs["Coat Weight"].default_value = 1.0
dbs.inputs["Coat Roughness"].default_value = 0.03
d_col = dn.new("ShaderNodeAttribute"); d_col.attribute_type = "INSTANCER"; d_col.attribute_name = "pcol"
d_glo = dn.new("ShaderNodeAttribute"); d_glo.attribute_type = "INSTANCER"; d_glo.attribute_name = "pglo"
dl.new(d_col.outputs["Color"], dbs.inputs["Base Color"])
dl.new(d_col.outputs["Color"], dbs.inputs["Emission Color"])
dl.new(d_glo.outputs["Fac"], dbs.inputs["Emission Strength"])
proto.data.materials.append(dom_mat)

# Geometry Nodes instancer for all 500 crystal dominoes with per-instance Euler rotation (prot)!
dom_mesh = bpy.data.meshes.new("DomCloud_M")
dom_ob = bpy.data.objects.new("DomCloud", dom_mesh)
sc.collection.objects.link(dom_ob)
d_mod = dom_ob.modifiers.new("InstDom", "NODES")
d_ng = bpy.data.node_groups.new("Dom_GN", "GeometryNodeTree")
d_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
d_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = d_ng.nodes, d_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
oi = gn.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = proto
rot_a = gn.new("GeometryNodeInputNamedAttribute"); rot_a.data_type = "FLOAT_VECTOR"; rot_a.inputs["Name"].default_value = "prot"
iop = gn.new("GeometryNodeInstanceOnPoints")
gl.new(gi.outputs["Geometry"], iop.inputs["Points"])
gl.new(oi.outputs["Geometry"], iop.inputs["Instance"])
gl.new(rot_a.outputs["Attribute"], iop.inputs["Rotation"])
gl.new(iop.outputs["Instances"], go.inputs["Geometry"])
d_mod.node_group = d_ng

# Center radiant brushed-gold core sphere + gold floor ring!
gold_mat = bpy.data.materials.new("CoreGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (1.0, 0.80, 0.32, 1.0)
gbs.inputs["Metallic"].default_value = 0.94
gbs.inputs["Roughness"].default_value = 0.14
gbs.inputs["Coat Weight"].default_value = 0.6
gbs.inputs["Emission Color"].default_value = (1.0, 0.78, 0.28, 1.0)
gbs.inputs["Emission Strength"].default_value = 0.8

bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, radius=0.105, location=(0.0, 0.0, 0.11))
core_ob = bpy.context.active_object
core_ob.data.polygons.foreach_set("use_smooth", [True] * len(core_ob.data.polygons))
core_ob.data.materials.append(gold_mat)

bpy.ops.mesh.primitive_torus_add(major_radius=1.36, minor_radius=0.016, major_segments=128, minor_segments=18,
                                 location=(0.0, 0.0, 0.016))
rim_ob = bpy.context.active_object
rim_ob.data.polygons.foreach_set("use_smooth", [True] * len(rim_ob.data.polygons))
rim_ob.data.materials.append(gold_mat)

# Starburst spark point cloud
sp_mesh = bpy.data.meshes.new("Sparks_M")
sp_ob = bpy.data.objects.new("Sparks", sp_mesh)
sc.collection.objects.link(sp_ob)
sp_mat = bpy.data.materials.new("Sparks_Mat")
sp_mat.use_nodes = True
sn, sl = sp_mat.node_tree.nodes, sp_mat.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Roughness"].default_value = 0.12
sbs.inputs["Emission Strength"].default_value = 3.8
s_attr = sn.new("ShaderNodeAttribute"); s_attr.attribute_name = "pcol"
sl.new(s_attr.outputs["Color"], sbs.inputs["Base Color"])
sl.new(s_attr.outputs["Color"], sbs.inputs["Emission Color"])
sp_mod = sp_ob.modifiers.new("Pts", "NODES")
sp_ng = bpy.data.node_groups.new("Sparks_GN", "GeometryNodeTree")
sp_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
sp_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
sgn, sgl = sp_ng.nodes, sp_ng.links
sgi, sgo = sgn.new("NodeGroupInput"), sgn.new("NodeGroupOutput")
m2p = sgn.new("GeometryNodeMeshToPoints")
pr = sgn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
sm = sgn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = sp_mat
sgl.new(sgi.outputs["Geometry"], m2p.inputs["Mesh"])
sgl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
sgl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
sgl.new(sm.outputs["Geometry"], sgo.inputs["Geometry"])
sp_mod.node_group = sp_ng


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


idx_norm = np.linspace(0.0, 1.0, N_DOM, dtype=np.float32)
pts_dom = np.stack([DOM_X, DOM_Y, np.zeros(N_DOM, np.float32)], 1)

for fr in parse_frames(FRAMES):
    t = fr / FPS
    # Compute smooth physical fall angle (0 -> 72 deg along local +X = pitch around local Y!)
    # Note: Euler XYZ in Blender applies X, then Y (pitch toward +X!), then Z (yaw in floor plane!).
    # So Euler (0, tilt_rad, yaw) tilts the domino cleanly forward along its exact spiral tangent!
    dt_h = t - T_HIT
    fall_u = np.clip(dt_h / 0.16, 0.0, 1.0)
    fall_ease = fall_u * fall_u * (3.0 - 2.0 * fall_u)

    # Outward golden wave stands all 500 dominoes cleanly back up during t in [T_CENTER+0.55 .. DUR-0.12]!
    if t > T_CENTER + 0.55:
        u_reset = (t - (T_CENTER + 0.55)) / max(0.1, (DUR - 0.12 - (T_CENTER + 0.55)))
        # Center (idx_norm=1) stands up first, rippling outward to rim (idx_norm=0)!
        dist_from_center = 1.0 - idx_norm
        stand_u = np.clip((u_reset * 1.25 - dist_from_center * 0.85) / 0.28, 0.0, 1.0)
        stand_ease = stand_u * stand_u * (3.0 - 2.0 * stand_u)
        tilt_u = fall_ease * (1.0 - stand_ease)
        wave_flash = np.exp(-((stand_u - 0.5) / 0.25) ** 2) * np.where((stand_u > 0.01) & (stand_u < 0.99), 1.5, 0.0)
    else:
        tilt_u = fall_ease
        wave_flash = np.zeros(N_DOM, np.float32)

    tilt_rad = (tilt_u * math.radians(72.0)).astype(np.float32)
    rots = np.stack([np.zeros(N_DOM, np.float32), tilt_rad, DOM_YAW], 1)

    # Luminous traveling wave crest!
    crest = np.where(dt_h >= 0.0, np.exp(-dt_h / 0.24), 0.0).astype(np.float32)
    glow = (0.36 + 2.4 * crest + wave_flash).astype(np.float32)
    cols = DOM_COL * (1.0 - 0.30 * crest[:, None]) + np.array([1.0, 0.94, 0.72], np.float32) * (0.30 * crest[:, None])

    dom_mesh.clear_geometry()
    dom_mesh.from_pydata(pts_dom.tolist(), [], [])
    dom_mesh.attributes.new("prot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", rots.ravel())
    dom_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", glow)
    rgba = np.ones((N_DOM, 4), np.float32); rgba[:, :3] = cols
    dom_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    dom_mesh.update()

    # Golden center core pulse & glow at T_CENTER!
    if t >= T_CENTER:
        dc = t - T_CENTER
        fl = math.exp(-dc / 0.35)
        cs = 1.0 + 0.35 * fl * math.sin(min(1.0, dc / 0.12) * math.pi * 0.5)
        core_ob.scale = (cs, cs, cs)
        gbs.inputs["Emission Strength"].default_value = 0.8 + 5.5 * fl
    else:
        core_ob.scale = (1.0, 1.0, 1.0)
        gbs.inputs["Emission Strength"].default_value = 0.8

    # Starburst sparks at center!
    dt_s = t - SP_T
    m = (dt_s >= 0.0) & (dt_s < SP_LIFE)
    sp_mesh.clear_geometry()
    if np.any(m):
        dm = dt_s[m]
        u = dm / SP_LIFE[m]
        drag = (1.0 - np.exp(-1.9 * dm)) / 1.9
        sx = SP_VX[m] * drag
        sy = SP_VY[m] * drag
        sz = np.maximum(0.02, 0.12 + SP_VZ[m] * drag - 0.5 * 2.4 * dm * dm)
        s_pts = np.stack([sx, sy, sz], 1).astype(np.float32)
        s_rads = (SP_R[m] * (1.0 - u * u)).astype(np.float32)
        s_cols = SP_RGB[m] * (1.0 - 0.35 * u)[:, None]
        sp_mesh.from_pydata(s_pts.tolist(), [], [])
        sp_mesh.attributes.new("prad", "FLOAT", "POINT").data.foreach_set("value", s_rads)
        s_rgba = np.ones((len(s_cols), 4), np.float32); s_rgba[:, :3] = s_cols
        sp_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", s_rgba.ravel())
    sp_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
