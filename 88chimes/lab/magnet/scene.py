"""Blender 4.5 Cycles OptiX scene for magnet/ ("every second, the magnet gets 2x stronger").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

480 shimmering rainbow crystal spheres rendered via Geometry Nodes Mesh to Points swirling
into a golden-core crystalline planet as magnetic pull doubles every second (1x -> 512x),
followed by a radial starburst supernova loop!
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
CORE_R = float(d["core_r"])
POS = d["pos"]              # (F, N, 3)
RAD = d["rad"]              # (N,)
COLS = d["cols"]            # (N, 3)
CORE_S = d["core_scale"]    # (F,)
CORE_G = d["core_glow"]     # (F,)
TOTAL = len(POS)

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
sc.view_settings.exposure = 0.10

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.34
hdri_path = r"C:\Users\brays\AppData\Local\Temp\magnet\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.02, 0.025, 0.055, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 56.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.55, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep cosmic midnight backdrop
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.75, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.85
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.40, 0.40, 0.40)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.004, 0.004, 0.015, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.024, 0.018, 0.058, 1.0)
bl.new(tc.outputs["Object"], mp.inputs["Vector"])
bl.new(mp.outputs["Vector"], gm.inputs["Vector"])
bl.new(gm.outputs["Fac"], ramp.inputs["Fac"])
bl.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bg_obj.data.materials.append(bg_mat)


def add_area(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 400, 2.6, (1.0, 0.94, 0.86))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 260, 2.2, (0.72, 0.86, 1.0))

# Outer delicate brushed-gold reference ring (R=1.10) framing the nebula
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.96, 0.78, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.22
bpy.ops.mesh.primitive_torus_add(major_radius=1.10, minor_radius=0.013, major_segments=128, minor_segments=18,
                                 rotation=(math.pi / 2, 0.0, 0.0))
outer_ring = bpy.context.active_object
outer_ring.data.polygons.foreach_set("use_smooth", [True] * len(outer_ring.data.polygons))
outer_ring.data.materials.append(gold_mat)

# Glowing brushed-gold magnetic core sphere + subtle golden equatorial halo ring
core_mat = bpy.data.materials.new("MagCore")
core_mat.use_nodes = True
cbs = core_mat.node_tree.nodes["Principled BSDF"]
cbs.inputs["Base Color"].default_value = (1.0, 0.82, 0.38, 1.0)
cbs.inputs["Metallic"].default_value = 0.82
cbs.inputs["Roughness"].default_value = 0.12
cbs.inputs["Coat Weight"].default_value = 1.0
cbs.inputs["Emission Color"].default_value = (1.0, 0.78, 0.32, 1.0)
cbs.inputs["Emission Strength"].default_value = 1.0

bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=CORE_R)
core_ob = bpy.context.active_object
core_ob.data.polygons.foreach_set("use_smooth", [True] * len(core_ob.data.polygons))
core_ob.data.materials.append(core_mat)

# Crystal sphere swarm cloud (480 spheres + subtle velocity-streak echoes)
cloud_mesh = bpy.data.meshes.new("Swarm_M")
cloud_ob = bpy.data.objects.new("Swarm", cloud_mesh)
sc.collection.objects.link(cloud_ob)

p_mat = bpy.data.materials.new("CrystalPts")
p_mat.use_nodes = True
pn, pl = p_mat.node_tree.nodes, p_mat.node_tree.links
pbs = pn["Principled BSDF"]
pbs.inputs["Metallic"].default_value = 0.12
pbs.inputs["Roughness"].default_value = 0.08
pbs.inputs["Coat Weight"].default_value = 1.0
pbs.inputs["Coat Roughness"].default_value = 0.03
pbs.inputs["Emission Strength"].default_value = 0.85
attr = pn.new("ShaderNodeAttribute"); attr.attribute_name = "pcol"
pl.new(attr.outputs["Color"], pbs.inputs["Base Color"])
pl.new(attr.outputs["Color"], pbs.inputs["Emission Color"])

mod = cloud_ob.modifiers.new("Pts", "NODES")
ng = bpy.data.node_groups.new("Swarm_GN", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = ng.nodes, ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2p = gn.new("GeometryNodeMeshToPoints")
pr = gn.new("GeometryNodeInputNamedAttribute"); pr.data_type = "FLOAT"; pr.inputs["Name"].default_value = "prad"
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = p_mat
gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
mod.node_group = ng


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


for fr in parse_frames(FRAMES):
    cs = float(CORE_S[fr])
    core_ob.scale = (cs, cs, cs)
    cbs.inputs["Emission Strength"].default_value = float(CORE_G[fr])

    # Render 480 main crystal spheres + 2 sleek trailing light echoes per sphere when moving fast!
    p0 = POS[fr]
    p_prev = POS[(fr - 1) % TOTAL]
    p_prev2 = POS[(fr - 2) % TOTAL]
    pts = np.vstack([p0, 0.5 * (p0 + p_prev), p_prev, p_prev2])
    rads = np.concatenate([RAD, RAD * 0.62, RAD * 0.42, RAD * 0.25])
    cols = np.vstack([COLS, COLS * 0.82, COLS * 0.62, COLS * 0.42])

    cloud_mesh.clear_geometry()
    cloud_mesh.from_pydata(pts.tolist(), [], [])
    a_r = cloud_mesh.attributes.new("prad", "FLOAT", "POINT")
    a_r.data.foreach_set("value", rads.astype(np.float32))
    a_c = cloud_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT")
    rgba = np.ones((len(cols), 4), np.float32)
    rgba[:, :3] = cols
    a_c.data.foreach_set("color", rgba.ravel())
    cloud_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
