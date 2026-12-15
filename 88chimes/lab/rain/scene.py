"""Blender 4.5 Cycles OptiX scene for rain/ — crystal raindrops falling onto a dark golden mirror pond.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Vectorized high-speed Cycles geometry:
- Mirror-polished pitch-black liquid obsidian pond surface with crisp reflections
- 64 falling faceted crystal raindrop teardrops (single vectorized mesh!)
- 64 x 2 = 128 expanding luminous golden & turquoise concentric water-ripple rings (single vectorized mesh!)
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
hit_x = d["hit_x"]          # (64,)
hit_y = d["hit_y"]          # (64,)
is_gold = d["is_gold"]      # (64,)
drop_pos = d["drop_pos"]    # (T, 64, 3)
drop_vis = d["drop_vis"]    # (T, 64)
rip_rad = d["rip_rad"]      # (T, 64)
rip_alpha = d["rip_alpha"]  # (T, 64)
TOTAL, N_DROPS = drop_vis.shape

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
scene.cycles.max_bounces = 6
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

world = bpy.data.worlds.new("PondWorld")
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
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.02
else:
    w_bg_env.inputs["Color"].default_value = (0.06, 0.08, 0.14, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.35
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Graceful 42° angled camera looking across the dark mirror pond so BOTH falling droplets & shimmering golden rings shine!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -7.8, 5.2)
cam_ob.rotation_euler = (math.radians(57.5), 0.0, 0.0)
scene.camera = cam_ob

# Soft warm gold moonlight + cool sapphire sky rim light
for name, loc, rot, energy, col, sz in [
    ("MoonGold", (4.5, 3.5, 6.2),  (math.radians(42), 0.0, math.radians(140)), 380.0, (1.0, 0.84, 0.48), 4.5),
    ("SkyBlue",  (-4.8, -3.0, 5.5),(math.radians(45), 0.0, math.radians(-45)), 260.0, (0.36, 0.72, 1.0), 4.8),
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

# 1. Pitch-black liquid mirror pond plane at Z = 0.0
bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
pond = bpy.context.active_object
pond.name = "MirrorPond"
mat_pond = bpy.data.materials.new("MatMirrorPond")
mat_pond.use_nodes = True
pb = mat_pond.node_tree.nodes["Principled BSDF"]
pb.inputs["Base Color"].default_value = (0.005, 0.008, 0.016, 1.0)
pb.inputs["Metallic"].default_value = 0.18
pb.inputs["Roughness"].default_value = 0.025
pb.inputs["Coat Weight"].default_value = 1.0
pb.inputs["Coat Roughness"].default_value = 0.01
pond.data.materials.append(mat_pond)

# 2. Vectorized 64 falling slender crystal raindrop teardrops (6-vertex elongated diamonds!)
DROP_V = np.array([
    [ 0.0,  0.0,  0.22],
    [ 0.0,  0.0, -0.08],
    [ 0.026, 0.0, 0.0],
    [-0.026, 0.0, 0.0],
    [ 0.0,  0.026, 0.0],
    [ 0.0, -0.026, 0.0],
], dtype=np.float32)
DROP_F = [
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
]
drops_mesh = bpy.data.meshes.new("DropsMesh")
drops_ob = bpy.data.objects.new("CrystalRaindrops", drops_mesh)
scene.collection.objects.link(drops_ob)

d_faces = []
for i in range(N_DROPS):
    o = i * 6
    for tri in DROP_F:
        d_faces.append((o + tri[0], o + tri[1], o + tri[2]))
drops_mesh.from_pydata(np.zeros((N_DROPS * 6, 3), dtype=np.float32).tolist(), [], d_faces)
drop_col_attr = drops_mesh.color_attributes.new(name="d_col", type="FLOAT_COLOR", domain="POINT")

mat_drop = bpy.data.materials.new("MatDrop")
mat_drop.use_nodes = True
nt_d = mat_drop.node_tree
nt_d.nodes.clear()
o_d = nt_d.nodes.new("ShaderNodeOutputMaterial")
bs_d = nt_d.nodes.new("ShaderNodeBsdfPrincipled")
bs_d.inputs["Roughness"].default_value = 0.05
bs_d.inputs["Transmission Weight"].default_value = 0.70
a_dc = nt_d.nodes.new("ShaderNodeAttribute")
a_dc.attribute_name = "d_col"
nt_d.links.new(a_dc.outputs["Color"], bs_d.inputs["Base Color"])
nt_d.links.new(a_dc.outputs["Color"], bs_d.inputs["Emission Color"])
bs_d.inputs["Emission Strength"].default_value = 5.5
nt_d.links.new(bs_d.outputs["BSDF"], o_d.inputs["Surface"])
drops_ob.data.materials.append(mat_drop)

# 3. Vectorized 128 expanding concentric flat luminous pond ripple rings (64 primary + 64 inner echo!)
N_SEG_RING = 32
N_RINGS = N_DROPS * 2
ring_mesh = bpy.data.meshes.new("RingsMesh")
ring_ob = bpy.data.objects.new("PondRipples", ring_mesh)
scene.collection.objects.link(ring_ob)

r_faces = []
for r_i in range(N_RINGS):
    o = r_i * (N_SEG_RING * 2)
    for s_i in range(N_SEG_RING):
        sn = (s_i + 1) % N_SEG_RING
        v00 = o + s_i * 2
        v01 = o + s_i * 2 + 1
        v10 = o + sn * 2
        v11 = o + sn * 2 + 1
        r_faces.append((v00, v01, v11, v10))
ring_mesh.from_pydata(np.zeros((N_RINGS * N_SEG_RING * 2, 3), dtype=np.float32).tolist(), [], r_faces)
ring_col_attr = ring_mesh.color_attributes.new(name="r_col", type="FLOAT_COLOR", domain="POINT")

# Additive-looking emissive + transparent blend shader driven by vertex color brightness!
mat_ring = bpy.data.materials.new("MatRippleRing")
mat_ring.use_nodes = True
nt_r = mat_ring.node_tree
nt_r.nodes.clear()
o_r = nt_r.nodes.new("ShaderNodeOutputMaterial")
mix_r = nt_r.nodes.new("ShaderNodeMixShader")
tr_r = nt_r.nodes.new("ShaderNodeBsdfTransparent")
em_r = nt_r.nodes.new("ShaderNodeEmission")
a_rc = nt_r.nodes.new("ShaderNodeAttribute")
a_rc.attribute_name = "r_col"
nt_r.links.new(a_rc.outputs["Color"], em_r.inputs["Color"])
nt_r.links.new(a_rc.outputs["Alpha"], mix_r.inputs["Fac"])
em_r.inputs["Strength"].default_value = 5.0
nt_r.links.new(tr_r.outputs["BSDF"], mix_r.inputs[1])
nt_r.links.new(em_r.outputs["Emission"], mix_r.inputs[2])
nt_r.links.new(mix_r.outputs["Shader"], o_r.inputs["Surface"])
ring_ob.data.materials.append(mat_ring)

ANG_R = np.linspace(0.0, 2.0 * np.pi, N_SEG_RING, endpoint=False, dtype=np.float32)
COS_R = np.cos(ANG_R)
SIN_R = np.sin(ANG_R)

# Base RGB for gold vs cyan drops/ripples
RGB_BASE = np.where(
    is_gold[:, None] > 0.5,
    np.array([[1.0, 0.76, 0.24]], dtype=np.float32),
    np.array([[0.28, 0.88, 1.0]], dtype=np.float32),
)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    dp = drop_pos[f]   # (64, 3)
    dv = drop_vis[f]   # (64,)
    rr = rip_rad[f]    # (64,)
    ra = rip_alpha[f]  # (64,)

    # Update falling droplets
    v_drops = dp[:, None, :] + DROP_V[None, :, :] * dv[:, None, None]
    drops_mesh.vertices.foreach_set("co", v_drops.astype(np.float32).ravel())
    drops_mesh.update()

    d_col = np.zeros((N_DROPS, 4), dtype=np.float32)
    d_col[:, :3] = RGB_BASE
    d_col[:, 3] = 1.0
    drop_col_attr.data.foreach_set("color", np.repeat(d_col, 6, axis=0).ravel())

    # Update 128 expanding pond ripple rings (first 64 = primary outer ring, next 64 = inner 0.62x echo ring!)
    rad_all = np.concatenate([rr, np.maximum(0.01, rr * 0.62 - 0.06)])  # (128,)
    alp_all = np.concatenate([ra, ra * 0.52 * (rr > 0.16).astype(np.float32)])
    hx_all = np.concatenate([hit_x, hit_x])
    hy_all = np.concatenate([hit_y, hit_y])
    rgb_all = np.concatenate([RGB_BASE, RGB_BASE], axis=0)

    # Ring radial width tapers gracefully as ripple expands
    dr_w = np.clip(0.022 * (1.0 - 0.35 * rad_all), 0.008, 0.024)
    r_in = np.maximum(0.002, rad_all - dr_w)
    r_out = rad_all + dr_w

    # Build (128, 32, 2, 3) ring quad strip at Z = +0.006 above pond!
    v_rings = np.zeros((N_RINGS, N_SEG_RING, 2, 3), dtype=np.float32)
    v_rings[:, :, 0, 0] = hx_all[:, None] + r_in[:, None] * COS_R[None, :]
    v_rings[:, :, 0, 1] = hy_all[:, None] + r_in[:, None] * SIN_R[None, :]
    v_rings[:, :, 0, 2] = np.where(alp_all[:, None] > 0.005, 0.006, -1.0)
    v_rings[:, :, 1, 0] = hx_all[:, None] + r_out[:, None] * COS_R[None, :]
    v_rings[:, :, 1, 1] = hy_all[:, None] + r_out[:, None] * SIN_R[None, :]
    v_rings[:, :, 1, 2] = np.where(alp_all[:, None] > 0.005, 0.006, -1.0)

    ring_mesh.vertices.foreach_set("co", v_rings.reshape(-1, 3).ravel())
    ring_mesh.update()

    r_col = np.zeros((N_RINGS, 4), dtype=np.float32)
    r_col[:, :3] = rgb_all
    r_col[:, 3] = np.clip(alp_all, 0.0, 1.0)
    ring_col_attr.data.foreach_set("color", np.repeat(r_col, N_SEG_RING * 2, axis=0).ravel())


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
