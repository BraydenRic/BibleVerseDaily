"""Blender 4.5 Cycles OptiX scene for origami/ — Articulated 3D Crystal & 24K Gold Origami Crane.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
faces = d["faces"]            # (20, 3)
verts_seq = d["verts_seq"]    # (T, 13, 3)
crane_rot = d["crane_rot"]    # (T, 3)
glow_lvl = d["glow_lvl"]      # (T,)
TOTAL = len(glow_lvl)

if "," in FRAMES_ARG:
    FRAME_LIST = [int(x) for x in FRAMES_ARG.split(",") if x.strip()]
elif "-" in FRAMES_ARG:
    a, b = FRAMES_ARG.split("-")
    FRAME_LIST = list(range(int(a), int(b) + 1))
else:
    FRAME_LIST = [int(FRAMES_ARG)]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type in ("OPTIX", "CUDA")
scene.cycles.device = "GPU"
scene.cycles.samples = SPP
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPTIX"
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 4

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.25

# Solid deep midnight-indigo studio (zero glare on obsidian pedestal!)
world = bpy.data.worlds.new("OrigamiWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.004, 0.012, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
w_bg_env.inputs["Color"].default_value = (0.03, 0.04, 0.09, 1.0)
w_bg_env.inputs["Strength"].default_value = 0.08
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -7.8, 1.15)
cam_ob.rotation_euler = (math.radians(82.0), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.2, -4.4, 4.6), (math.radians(48), 0.0, math.radians(40)), 620.0, (1.0, 0.86, 0.50), 3.8),
    ("SakuraRim",(-4.6, 2.4, 3.8), (math.radians(62), 0.0, math.radians(-128)), 480.0, (0.55, 0.84, 1.0), 4.2),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot
    lo.visible_glossy = False

# Obsidian Mirror Floor beneath the floating origami crane
bpy.ops.mesh.primitive_plane_add(size=22.0, location=(0.0, 0.0, -1.78))
fl = bpy.context.active_object
fl.name = "ObsidianMirror"
mat_fl = bpy.data.materials.new("MatMirror")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.004, 0.005, 0.011, 1.0)
fb.inputs["Metallic"].default_value = 0.24
fb.inputs["Roughness"].default_value = 0.04
fb.inputs["Coat Weight"].default_value = 1.0
fl.data.materials.append(mat_fl)

# 1. Articulated Crystal Origami Crane Mesh (Solidify + Wireframe Gold Crease Cage!)
crane_mesh = bpy.data.meshes.new("CraneMesh")
crane_mesh.from_pydata(verts_seq[0].tolist(), [], faces.tolist())
crane_ob = bpy.data.objects.new("CrystalCrane", crane_mesh)
scene.collection.objects.link(crane_ob)
crane_ob.location = (0.0, 0.0, -0.32)

# Add subtle Solidify so the crystal sheet has crisp optical thickness!
sol = crane_ob.modifiers.new("Thick", "SOLIDIFY")
sol.thickness = 0.028
sol.offset = 0.0

mat_crane = bpy.data.materials.new("MatCraneCrystal")
mat_crane.use_nodes = True
cb = mat_crane.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (1.00, 0.78, 0.34, 1.0)
cb.inputs["Metallic"].default_value = 0.58
cb.inputs["Roughness"].default_value = 0.08
cb.inputs["IOR"].default_value = 1.56
cb.inputs["Transmission Weight"].default_value = 0.52
cb.inputs["Coat Weight"].default_value = 1.0
cb.inputs["Emission Color"].default_value = (1.00, 0.72, 0.24, 1.0)
cb.inputs["Emission Strength"].default_value = 1.45
crane_ob.data.materials.append(mat_crane)

# Duplicate mesh with Wireframe modifier -> glowing 24K brushed-gold origami crease lines!
wire_ob = bpy.data.objects.new("GoldCreases", crane_mesh)
scene.collection.objects.link(wire_ob)
wire_ob.location = (0.0, 0.0, -0.32)
wf = wire_ob.modifiers.new("CreaseWire", "WIREFRAME")
wf.thickness = 0.036
wf.use_replace = True
mat_wire = bpy.data.materials.new("MatGoldCrease")
mat_wire.use_nodes = True
wb = mat_wire.node_tree.nodes["Principled BSDF"]
wb.inputs["Base Color"].default_value = (1.00, 0.82, 0.30, 1.0)
wb.inputs["Metallic"].default_value = 0.96
wb.inputs["Roughness"].default_value = 0.14
wb.inputs["Emission Color"].default_value = (1.00, 0.78, 0.26, 1.0)
wb.inputs["Emission Strength"].default_value = 2.6
wire_ob.data.materials.append(mat_wire)

# Delicate Brushed-Gold Zen Halo Ring behind the crane
bpy.ops.mesh.primitive_torus_add(major_radius=1.82, minor_radius=0.022, major_segments=96, minor_segments=12, location=(0.0, 0.0, 0.0))
halo = bpy.context.active_object
halo.rotation_euler = (math.radians(90), 0.0, 0.0)
halo.location = (0.0, 0.85, -0.32)
halo.data.materials.append(mat_wire)

# Floating Golden Wish Sparkle Ring (24 tiny crystal motes orbiting gently!)
motes = []
mat_mote = bpy.data.materials.new("MatMote")
mat_mote.use_nodes = True
mb = mat_mote.node_tree.nodes["Principled BSDF"]
mb.inputs["Base Color"].default_value = (0.62, 0.90, 1.0, 1.0)
mb.inputs["Emission Color"].default_value = (0.58, 0.88, 1.0, 1.0)
mb.inputs["Emission Strength"].default_value = 3.2
for k in range(24):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.035, location=(0.0, 0.0, 0.0))
    mo = bpy.context.active_object
    mo.data.materials.append(mat_mote)
    motes.append(mo)

pl_d = bpy.data.lights.new("CraneLight", "POINT")
pl_d.energy = 180.0
pl_d.color = (1.0, 0.84, 0.44)
pl_d.shadow_soft_size = 0.28
pl_ob = bpy.data.objects.new("CraneLight", pl_d)
scene.collection.objects.link(pl_ob)
pl_ob.location = (0.0, -1.2, -0.15)

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    crane_mesh.vertices.foreach_set("co", verts_seq[f].ravel())
    crane_mesh.update()

    rx, ry, rz = crane_rot[f]
    crane_ob.rotation_euler = (float(rx), float(ry), float(rz))
    wire_ob.rotation_euler = (float(rx), float(ry), float(rz))

    g = float(glow_lvl[f])
    # Shifts smoothly from cool pearl-gold flat sheet -> radiant 24K crystal crane!
    cb.inputs["Base Color"].default_value = (0.72 + 0.28 * g, 0.84 - 0.08 * g, 0.96 - 0.62 * g, 1.0)
    cb.inputs["Emission Color"].default_value = (0.65 + 0.35 * g, 0.78 - 0.06 * g, 0.95 - 0.68 * g, 1.0)
    cb.inputs["Emission Strength"].default_value = 0.65 + 1.45 * g
    wb.inputs["Emission Strength"].default_value = 1.4 + 1.8 * g

    u_all = f / TOTAL
    for k, mo in enumerate(motes):
        ang = 2.0 * math.pi * (k / 24.0 + u_all)
        rad = 1.95 + 0.25 * math.sin(ang * 3.0)
        z = -0.35 + 0.85 * math.sin(ang * 2.0 + k)
        mo.location = (rad * math.cos(ang), rad * math.sin(ang) * 0.45, z)

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
