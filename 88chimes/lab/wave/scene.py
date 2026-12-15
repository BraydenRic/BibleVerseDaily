"""Blender 4.5 Cycles OptiX scene for wave/ ("256 crystal pillars · wait for harmony").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Elevated 3D architectural isometric view of a 16x16 grid of 256 beveled rainbow crystal
pillars instanced via Geometry Nodes on a reflective dark satin-obsidian stage framed in
brushed gold, morphing from static chaos into a mesmerizing synchronized 3D spiral ocean wave!
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
N_PIL = int(d["n_pil"])
PX, PY = d["px"], d["py"]
BASE_RGB = d["base_rgb"]
HEIGHTS = d["heights"]   # (F, 256)
GLOWS = d["glows"]       # (F, 256)
TOTAL = len(HEIGHTS)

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
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.02

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.40
hdri_path = r"C:\Users\brays\AppData\Local\Temp\wave\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.02, 0.025, 0.045, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Elevated 3D isometric-diamond perspective view showing dramatic 3D crystal pillar height!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 52.0
cam_d.shift_y = 0.086
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (4.45, -4.45, 5.15)
cam.rotation_euler = (Vector((0.0, 0.0, 0.18)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

# Reflective dark obsidian architectural floor
bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, 0.0))
floor_ob = bpy.context.active_object
floor_mat = bpy.data.materials.new("ObsidianFloor")
floor_mat.use_nodes = True
fbs = floor_mat.node_tree.nodes["Principled BSDF"]
fbs.inputs["Base Color"].default_value = (0.006, 0.008, 0.018, 1.0)
fbs.inputs["Metallic"].default_value = 0.18
fbs.inputs["Roughness"].default_value = 0.18
fbs.inputs["Coat Weight"].default_value = 0.55
floor_ob.data.materials.append(floor_mat)


def add_area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_glossy = False


add_area("Key", (-2.6, -2.2, 4.2), (0, 0, 0.2), 210, 2.8, (1.0, 0.95, 0.88))
add_area("Rim", (3.2, 2.4, 3.0), (0, 0, 0.2), 160, 2.4, (0.68, 0.86, 1.0))
add_area("Top", (0.0, 0.0, 5.2), (0, 0, 0.2), 85, 2.2, (1.0, 0.98, 0.94))

# Sleek brushed-gold square plinth framing the 16x16 sculpture
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.18
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.015))
plinth = bpy.context.active_object
plinth.scale = (2.34, 2.34, 0.03)
bpy.ops.object.transform_apply(scale=True)
bev_p = plinth.modifiers.new("Bevel", "BEVEL"); bev_p.width = 0.01; bev_p.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
plinth.data.materials.append(gold_mat)

# Beveled crystal pillar prototype: base at z=0, unit height z=1.0!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
proto = bpy.context.active_object
proto.name = "PillarProto"
proto.scale = (0.106, 0.106, 1.0)
bpy.ops.object.transform_apply(scale=True)
for v in proto.data.vertices:
    v.co.z += 0.5
bev = proto.modifiers.new("Bevel", "BEVEL"); bev.width = 0.012; bev.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
proto.data.polygons.foreach_set("use_smooth", [True] * len(proto.data.polygons))
sc.collection.objects.unlink(proto)

pil_mat = bpy.data.materials.new("CrystalPillar")
pil_mat.use_nodes = True
pn, pl = pil_mat.node_tree.nodes, pil_mat.node_tree.links
pbs = pn["Principled BSDF"]
pbs.inputs["Metallic"].default_value = 0.16
pbs.inputs["Roughness"].default_value = 0.08
pbs.inputs["Coat Weight"].default_value = 1.0
pbs.inputs["Coat Roughness"].default_value = 0.03
p_col = pn.new("ShaderNodeAttribute"); p_col.attribute_type = "INSTANCER"; p_col.attribute_name = "pcol"
p_glo = pn.new("ShaderNodeAttribute"); p_glo.attribute_type = "INSTANCER"; p_glo.attribute_name = "pglo"
pl.new(p_col.outputs["Color"], pbs.inputs["Base Color"])
pl.new(p_col.outputs["Color"], pbs.inputs["Emission Color"])
pl.new(p_glo.outputs["Fac"], pbs.inputs["Emission Strength"])
proto.data.materials.append(pil_mat)

# Geometry Nodes instancer for all 256 crystal pillars with per-instance Z scale (pscale)!
pil_mesh = bpy.data.meshes.new("PilCloud_M")
pil_ob = bpy.data.objects.new("PilCloud", pil_mesh)
sc.collection.objects.link(pil_ob)
p_mod = pil_ob.modifiers.new("InstPil", "NODES")
p_ng = bpy.data.node_groups.new("Pil_GN", "GeometryNodeTree")
p_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
p_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = p_ng.nodes, p_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
oi = gn.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = proto
sc_a = gn.new("GeometryNodeInputNamedAttribute"); sc_a.data_type = "FLOAT_VECTOR"; sc_a.inputs["Name"].default_value = "pscale"
iop = gn.new("GeometryNodeInstanceOnPoints")
gl.new(gi.outputs["Geometry"], iop.inputs["Points"])
gl.new(oi.outputs["Geometry"], iop.inputs["Instance"])
gl.new(sc_a.outputs["Attribute"], iop.inputs["Scale"])
gl.new(iop.outputs["Instances"], go.inputs["Geometry"])
p_mod.node_group = p_ng


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


pts_base = np.stack([PX, PY, np.full(N_PIL, 0.03, np.float32)], 1)

for fr in parse_frames(FRAMES):
    hs = HEIGHTS[fr]
    gs = GLOWS[fr]
    scales = np.stack([np.ones(N_PIL, np.float32), np.ones(N_PIL, np.float32), hs], 1)
    # Keep rich saturated jewel crystal hues (zero pastel white washout!), brighter crests!
    crest_u = np.clip((hs - 0.18) / 0.44, 0.0, 1.0)[:, None]
    cols = np.clip(BASE_RGB * (0.48 + 0.56 * crest_u), 0.0, 1.0)
    gs_clean = 0.06 + 0.68 * (crest_u[:, 0] ** 1.35) * np.clip(gs / 1.4, 0.35, 1.0)

    pil_mesh.clear_geometry()
    pil_mesh.from_pydata(pts_base.tolist(), [], [])
    pil_mesh.attributes.new("pscale", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", scales.ravel())
    pil_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", gs_clean.astype(np.float32))
    rgba = np.ones((N_PIL, 4), np.float32); rgba[:, :3] = cols
    pil_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    pil_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
