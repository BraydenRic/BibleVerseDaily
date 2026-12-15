"""Gravity doubles every second (1x -> 1,024x): jewel orb hammers a flexing gold disc until shatter (Blender 4.5).

    blender.exe -b --factory-startup --python scene.py -- <sim.npz> <out_dir> <percent> <samples> <frames>
"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu  # noqa: E402

simf, out, pct_arg, spp, frames = sys.argv[sys.argv.index("--") + 1:][:5]
d = np.load(simf)
FPS = int(d["fps"])
DUR = float(d["dur"])
T_BREAK = float(d["t_break"])
PLATE_Z = float(d["plate_z"])
PLATE_R = float(d["plate_r"])
ORB_R = float(d["orb_r"])
ORB_Z = d["orb_z"]
ORB_SQ = d["orb_squash"]
P_DIP = d["plate_dip"]
P_GLOW = d["plate_glow"]
P_VIS = d["plate_vis"]
SP_T, SP_X, SP_Y, SP_Z = d["sp_t"], d["sp_x"], d["sp_y"], d["sp_z"]
SP_VX, SP_VY, SP_VZ = d["sp_vx"], d["sp_vy"], d["sp_vz"]
SP_R, SP_LIFE, SP_C = d["sp_r"], d["sp_life"], d["sp_c"]
TOTAL = len(ORB_Z)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
cycles_gpu.enable(sc)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


GOLD = np.array([1.0, 0.65, 0.18], np.float32)
EMBER = np.array(lin("ff4824"), np.float32)
RUBY = np.array(lin("ff2b68"), np.float32)
CYAN = np.array(lin("1ad8ff"), np.float32)

# --- Deformable Brushed-Gold Circular Anvil Plate (sags & glows molten-hot under high G!) -------
plate_mat = bpy.data.materials.new("gold_plate"); plate_mat.use_nodes = True
pnt_p = plate_mat.node_tree; pb_p = pnt_p.nodes["Principled BSDF"]
pb_p.inputs["Base Color"].default_value = (1.0, 0.64, 0.18, 1.0)
pb_p.inputs["Metallic"].default_value = 1.0
pb_p.inputs["Roughness"].default_value = 0.14
pb_p.inputs["Emission Color"].default_value = (1.0, 0.42, 0.10, 1.0)
at_pg = pnt_p.nodes.new("ShaderNodeAttribute"); at_pg.attribute_type = "OBJECT"; at_pg.attribute_name = "glow"
pnt_p.links.new(at_pg.outputs["Fac"], pb_p.inputs["Emission Strength"])

# Lathe a dense 3D bevelled disc so center can smoothly sag downward!
NR_P, SEG_P = 28, 96
TH = np.linspace(0, 2 * math.pi, SEG_P, endpoint=False)
CT, ST = np.cos(TH), np.sin(TH)
# Cross section: top center -> top rim -> rounded edge -> bottom rim -> bottom center
r_top = np.linspace(0.002, PLATE_R, 14)
z_top = np.zeros(14)
a_edge = np.linspace(0, math.pi, 6)[1:-1]
r_edge = PLATE_R + 0.032 * np.sin(a_edge)
z_edge = -0.035 + 0.035 * np.cos(a_edge)
r_bot = np.linspace(PLATE_R, 0.002, 10)
z_bot = np.full(10, -0.070)
r_prof = np.r_[r_top, r_edge, r_bot]
z_prof = np.r_[z_top, z_edge, z_bot]
NR_P = len(r_prof)

base_x = (r_prof[:, None] * CT[None, :]).astype(np.float32)
base_y = (r_prof[:, None] * ST[None, :]).astype(np.float32)
base_z = (z_prof[:, None] * np.ones(SEG_P)[None, :]).astype(np.float32)
radial_flex = np.clip(1.0 - (r_prof / PLATE_R) ** 2, 0.0, 1.0)[:, None].astype(np.float32)

faces_p = []
for i in range(NR_P - 1):
    for j in range(SEG_P):
        jn = (j + 1) % SEG_P
        faces_p.append((i * SEG_P + j, (i + 1) * SEG_P + j, (i + 1) * SEG_P + jn, i * SEG_P + jn))
plate_mesh = bpy.data.meshes.new("plate")
init_co = np.stack([base_x, base_y, base_z + PLATE_Z], -1).reshape(-1, 3)
plate_mesh.from_pydata(init_co.tolist(), [], faces_p)
plate_mesh.update()
plate_obj = bpy.data.objects.new("plate", plate_mesh)
sc.collection.objects.link(plate_obj)
plate_mesh.materials.append(plate_mat)
for pl in plate_mesh.polygons:
    pl.use_smooth = True
plate_obj["glow"] = 0.08

# Two thin golden side clamp pillars anchoring the plate edge cleanly!
clamp_mat = bpy.data.materials.new("clamp"); clamp_mat.use_nodes = True
cb = clamp_mat.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (1.0, 0.62, 0.20, 1.0)
cb.inputs["Metallic"].default_value = 1.0; cb.inputs["Roughness"].default_value = 0.18
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.026, depth=0.36, location=(sx * (PLATE_R + 0.055), 0.0, PLATE_Z - 0.035), rotation=(0, math.pi / 2, 0))
    co_c = bpy.context.object; co_c.data.materials.append(clamp_mat); bpy.ops.object.shade_smooth()

# --- Hero Glossy Candy-Jewel Marble (real UV sphere so squash/stretch looks super tactile!) -----
orb_mat = bpy.data.materials.new("orb"); orb_mat.use_nodes = True
ont = orb_mat.node_tree; ob = ont.nodes["Principled BSDF"]
ob.inputs["Base Color"].default_value = (*RUBY, 1.0)
ob.inputs["Metallic"].default_value = 0.25
ob.inputs["Roughness"].default_value = 0.08
ob.inputs["Coat Weight"].default_value = 1.0
ob.inputs["Coat Roughness"].default_value = 0.02
ob.inputs["Emission Color"].default_value = (*RUBY, 1.0)
at_og = ont.nodes.new("ShaderNodeAttribute"); at_og.attribute_type = "OBJECT"; at_og.attribute_name = "glow"
ont.links.new(at_og.outputs["Fac"], ob.inputs["Emission Strength"])

bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=ORB_R)
orb_obj = bpy.context.object
orb_obj.data.materials.append(orb_mat)
bpy.ops.object.shade_smooth()
orb_obj["glow"] = 0.25

# --- Point Cloud (silky speed trail + impact sparks + 550 shattering gold plate shards!) --------
pt_mat = bpy.data.materials.new("pts"); pt_mat.use_nodes = True
pnt = pt_mat.node_tree; pb = pnt.nodes["Principled BSDF"]
pb.inputs["Roughness"].default_value = 0.14
pb.inputs["Coat Weight"].default_value = 1.0
pb.inputs["Coat Roughness"].default_value = 0.03
at_c = pnt.nodes.new("ShaderNodeAttribute"); at_c.attribute_name = "col"
at_m = pnt.nodes.new("ShaderNodeAttribute"); at_m.attribute_name = "metal"
at_g = pnt.nodes.new("ShaderNodeAttribute"); at_g.attribute_name = "glow"
pnt.links.new(at_c.outputs["Color"], pb.inputs["Base Color"])
pnt.links.new(at_c.outputs["Color"], pb.inputs["Emission Color"])
pnt.links.new(at_m.outputs["Fac"], pb.inputs["Metallic"])
pnt.links.new(at_g.outputs["Fac"], pb.inputs["Emission Strength"])

pmesh = bpy.data.meshes.new("pts")
pt_obj = bpy.data.objects.new("pts", pmesh)
sc.collection.objects.link(pt_obj)
ng = bpy.data.node_groups.new("pts_gn", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
m2p = ng.nodes.new("GeometryNodeMeshToPoints")
ra = ng.nodes.new("GeometryNodeInputNamedAttribute"); ra.data_type = "FLOAT"; ra.inputs["Name"].default_value = "rad"
sm = ng.nodes.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = pt_mat
ng.links.new(gi.outputs[0], m2p.inputs["Mesh"])
ng.links.new(ra.outputs["Attribute"], m2p.inputs["Radius"])
ng.links.new(m2p.outputs[0], sm.inputs[0])
ng.links.new(sm.outputs[0], go.inputs[0])
pt_obj.modifiers.new("pts", "NODES").node_group = ng


def update_scene(f):
    t = f / FPS
    u_g = min(1.0, t / T_BREAK) if t < T_BREAK else 0.0
    # 1. Update flexing gold plate
    pv = float(P_VIS[f])
    if pv <= 0.01:
        plate_obj.hide_render = True
    else:
        plate_obj.hide_render = False
        dip = float(P_DIP[f])
        co_p = np.stack([base_x * pv, base_y * pv, base_z + PLATE_Z - dip * radial_flex], -1).reshape(-1, 3)
        plate_mesh.vertices.foreach_set("co", np.ascontiguousarray(co_p, np.float32).ravel())
        plate_mesh.update()
        plate_obj["glow"] = float(P_GLOW[f]) * 0.32

    # 2. Update glossy orb (color heats smoothly from ruby-magenta -> incandescent fiery orange-gold at 512x-1024x!)
    sq = float(ORB_SQ[f])
    inv = 1.0 / math.sqrt(max(0.5, sq))
    orb_obj.location = (0.0, 0.0, float(ORB_Z[f]))
    orb_obj.scale = (inv, inv, sq)
    heat = (u_g ** 1.8) if t < T_BREAK + 0.8 else 0.0
    oc = RUBY * (1 - heat) + np.array([1.0, 0.72, 0.18], np.float32) * heat
    ob.inputs["Base Color"].default_value = (*oc, 1.0)
    ob.inputs["Emission Color"].default_value = (*oc, 1.0)
    orb_obj["glow"] = 0.25 + 0.65 * heat

    # 3. Point cloud: glowing vertical speed streak (during fast hammering & punch-through) + sparks + gold shards
    P_co, P_rad, P_col, P_glow, P_met = [], [], [], [], []
    if 2.0 < t < T_BREAK + 0.75:
        n_fb, sub = 6, 4
        nt_ = n_fb * sub
        fracs = np.linspace(0.25, n_fb, nt_)
        fa = np.clip(f - fracs, 0.0, TOTAL - 1.0001)
        i0 = fa.astype(int); i1 = np.minimum(i0 + 1, TOTAL - 1); w = fa - i0
        tz = ORB_Z[i0] * (1 - w) + ORB_Z[i1] * w
        ut = np.linspace(0, 1, nt_)
        co_t = np.zeros((nt_, 3), np.float32); co_t[:, 1] = 0.03; co_t[:, 2] = tz
        fade_t = min(1.0, (t - 2.0) / 3.0)
        P_co.append(co_t)
        P_rad.append((ORB_R * 0.80 * (1 - ut) ** 1.3 * fade_t).astype(np.float32))
        ct = np.ones((nt_, 4), np.float32); ct[:, :3] = oc
        P_col.append(ct)
        P_glow.append((1.6 * (1 - ut) ** 1.4 * fade_t).astype(np.float32))
        P_met.append(np.zeros(nt_, np.float32))

    q = t - SP_T
    alive = (q >= 0.0) & (q < SP_LIFE)
    if alive.any():
        qa = q[alive]
        drg = (1 - np.exp(-1.6 * qa)) / 1.6
        sx = SP_X[alive] + SP_VX[alive] * drg
        sy = SP_Y[alive] + SP_VY[alive] * drg
        sz = SP_Z[alive] + SP_VZ[alive] * drg - 1.9 * qa * qa
        fade = np.clip(1 - qa / SP_LIFE[alive], 0, 1)
        P_co.append(np.stack([sx, sy, sz], 1).astype(np.float32))
        P_rad.append((SP_R[alive] * fade ** 0.55).astype(np.float32))
        c_p = np.ones((len(sx), 4), np.float32)
        c_p[:, :3] = np.where((SP_C[alive] == 0)[:, None], GOLD, EMBER)
        P_col.append(c_p)
        P_glow.append((0.55 + 2.2 * fade).astype(np.float32))
        P_met.append(np.where(SP_C[alive] == 0, 0.95, 0.25).astype(np.float32))

    pmesh.clear_geometry()
    if P_co:
        co = np.concatenate(P_co)
        pmesh.vertices.add(len(co))
        pmesh.vertices.foreach_set("co", co.ravel())
        pmesh.attributes.new("rad", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_rad))
        pmesh.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(P_col).ravel())
        pmesh.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_glow))
        pmesh.attributes.new("metal", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(P_met))
    pmesh.update()


# --- Studio Wall, HDRI, Lights & 3D Slight-Elevation Camera (shows 3D disc surface!) ------------
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3.2, 0), rotation=(math.pi / 2, 0, 0))
wall = bpy.context.object
wm = bpy.data.materials.new("wall"); wm.use_nodes = True
wn = wm.node_tree; wn.nodes.clear()
oo = wn.nodes.new("ShaderNodeOutputMaterial"); em = wn.nodes.new("ShaderNodeEmission")
tc = wn.nodes.new("ShaderNodeTexCoord"); mp = wn.nodes.new("ShaderNodeMapping")
gr = wn.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
rp = wn.nodes.new("ShaderNodeValToRGB")
mp.inputs["Scale"].default_value = (0.30, 0.22, 1)
wn.links.new(tc.outputs["Object"], mp.inputs[0]); wn.links.new(mp.outputs[0], gr.inputs[0]); wn.links.new(gr.outputs["Fac"], rp.inputs[0])
WALL0 = np.array(lin("1b2256"), float)
rp.color_ramp.elements[0].color = (*lin("04050e"), 1)
rp.color_ramp.elements[1].color = (*WALL0, 1)
rp.color_ramp.interpolation = "EASE"
wn.links.new(rp.outputs[0], em.inputs[0]); wn.links.new(em.outputs[0], oo.inputs[0])
wall.data.materials.append(wm)

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(r"\\wsl.localhost\Ubuntu\home\lm1\hdri\ph\studio_small_09_2k.exr")
w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
w.node_tree.nodes["Background"].inputs[1].default_value = 0.60


def area(loc, target, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
    from mathutils import Vector
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area((-2.8, -3.4, 3.6), (0, 0, -0.2), 2.6, 280)
area((0.3, -6.5, 2.2), (0, 0, -0.3), 5.6, 420)
area((3.2, -2.2, 1.0), (0, 0, -0.3), 1.6, 110, (0.80, 0.88, 1.0))
area((0, 1.8, 3.8), (0, 0, -0.2), 4.5, 190, (1.0, 0.88, 0.94))

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 80; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
from mathutils import Vector  # noqa: E402
CAM0 = Vector((0.0, -5.8, 0.82))
AIM0 = Vector((0.0, 0.0, 0.10))


def set_cam(f):
    t = f / FPS
    u_g = min(1.0, (t / T_BREAK) ** 2.0) if t < T_BREAK else 0.0
    if t < T_BREAK:
        c_ = WALL0 * (1 - 0.35 * u_g) + EMBER * (0.35 * u_g * 0.45)
        sh = 0.014 * (u_g ** 2.2)
    else:
        tb = t - T_BREAK
        fl = math.exp(-tb / 0.30)
        c_ = WALL0 * (1 - 0.45 * fl) + GOLD * (0.45 * fl * 0.55)
        sh = 0.036 * math.exp(-6.5 * tb)
    rp.color_ramp.elements[1].color = (*[float(v) for v in c_], 1)
    dv = Vector((sh * math.sin(t * 77), 0.0, sh * math.cos(t * 91)))
    co.location = CAM0 + dv
    co.rotation_euler = (AIM0 - CAM0).to_track_quat("-Z", "Y").to_euler()


r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1440, 2560, int(pct_arg)
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
r.image_settings.compression = 15
r.use_persistent_data = True
sc.cycles.samples = int(spp)
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.denoising_use_gpu = True
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 4
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.exposure = 0.0

print("TOTAL", TOTAL, flush=True)
if "-" in frames:
    a, b = frames.split("-"); todo = range(int(a), min(int(b), TOTAL - 1) + 1)
else:
    todo = [min(int(v), TOTAL - 1) for v in frames.split(",")]
t0 = time.time()
for k, f in enumerate(todo):
    path = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        continue
    update_scene(f); set_cam(f)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    if k % 25 == 0 or "," in frames:
        print("frame", f, round(time.time() - t0, 1), "s", flush=True)
print("DONE", flush=True)
