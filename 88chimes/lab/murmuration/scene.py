"""Blender 4.5 Cycles OptiX scene for murmuration/ — 500 golden origami crystal starlings flying as 1 mind.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Single vectorized Blender mesh holding 500 6-vertex swept-wing 3D origami crystal birds:
- Every bird orients smoothly along its exact 3D velocity vector with dynamic wing-flapping!
- Color transitions seamlessly from cool twilight sapphire/silver -> blazing molten gold as coherence -> 100%!
- Dramatic twilight sky HDRI + golden rim lights so every swept crystal wing glints in 1440x2560!
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
pos_arr = d["pos"]    # (T, 500, 3)
fwd_arr = d["fwd"]    # (T, 500, 3)
flap_arr = d["flap"]  # (T, 500)
gold_arr = d["gold"]  # (T, 500)
coh_arr = d["coherence"]
TOTAL, N_BIRDS, _ = pos_arr.shape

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
scene.view_settings.exposure = 0.28

# Deep velvet midnight-indigo twilight backdrop + crisp studio specular reflections
world = bpy.data.worlds.new("TwilightWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.004, 0.007, 0.022, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.55
else:
    w_bg_env.inputs["Color"].default_value = (0.12, 0.14, 0.24, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.6
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Camera framed cleanly so 500 starlings sit well below the top HUD!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -12.4, 0.48)
cam_ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
scene.camera = cam_ob

# Warm golden sunset key + twilight sapphire fill + top rim glint
for name, loc, rot, energy, col, sz in [
    ("SunGoldKey",  (4.5, -5.0, 3.8),  (math.radians(56), 0.0, math.radians(40)), 620.0, (1.0, 0.78, 0.36), 4.2),
    ("TwilightRim", (-4.8, 3.2, 2.5),  (math.radians(72), 0.0, math.radians(-125)), 480.0, (0.34, 0.62, 1.0), 4.8),
    ("BottomGlow",  (0.0, -2.5, -5.2), (math.radians(150), 0.0, 0.0), 220.0, (1.0, 0.65, 0.28), 4.5),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

# 500 6-vertex swept-wing 3D origami crystal birds!
# Verts per bird: 0=nose, 1=tail, 2=left_wingtip, 3=right_wingtip, 4=dorsal_ridge, 5=ventral_keel
BIRD_F = [
    (0, 4, 2), (4, 1, 2),  # left wing upper
    (0, 3, 4), (4, 3, 1),  # right wing upper
    (0, 2, 5), (5, 2, 1),  # left wing lower
    (0, 5, 3), (5, 1, 3),  # right wing lower
]

flock_mesh = bpy.data.meshes.new("FlockMesh")
flock_ob = bpy.data.objects.new("GoldenStarlings", flock_mesh)
scene.collection.objects.link(flock_ob)

init_v = np.zeros((N_BIRDS * 6, 3), dtype=np.float32)
faces = []
for b in range(N_BIRDS):
    off = b * 6
    for tri in BIRD_F:
        faces.append((off + tri[0], off + tri[1], off + tri[2]))
flock_mesh.from_pydata(init_v.tolist(), [], faces)

col_attr = flock_mesh.color_attributes.new(name="bird_col", type="FLOAT_COLOR", domain="POINT")
emit_attr = flock_mesh.color_attributes.new(name="bird_emit", type="FLOAT_COLOR", domain="POINT")

# Luxury metallic faceted origami gold/sapphire crystal shader!
mat_bird = bpy.data.materials.new("MatOrigamiBird")
mat_bird.use_nodes = True
nt = mat_bird.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
bsdf.inputs["Metallic"].default_value = 0.88
bsdf.inputs["Roughness"].default_value = 0.14
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.04
a_col = nt.nodes.new("ShaderNodeAttribute")
a_col.attribute_name = "bird_col"
a_em = nt.nodes.new("ShaderNodeAttribute")
a_em.attribute_name = "bird_emit"
nt.links.new(a_col.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(a_em.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.65
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
flock_ob.data.materials.append(mat_bird)

# Subtle starfield background dots (90 distant diamond stars)
rng_s = np.random.default_rng(8799)
star_mesh = bpy.data.meshes.new("StarsMesh")
star_ob = bpy.data.objects.new("Stars", star_mesh)
scene.collection.objects.link(star_ob)
sv, sf = [], []
for i in range(90):
    sx = rng_s.uniform(-4.5, 4.5)
    sy = rng_s.uniform(3.5, 8.0)
    sz = rng_s.uniform(-5.5, 5.5)
    r = rng_s.uniform(0.012, 0.026)
    o = len(sv)
    sv.extend([
        (sx, sy, sz + r), (sx, sy, sz - r),
        (sx + r, sy, sz), (sx - r, sy, sz),
        (sx, sy + r, sz), (sx, sy - r, sz),
    ])
    sf.extend([
        (o, o + 2, o + 4), (o, o + 4, o + 3), (o, o + 3, o + 5), (o, o + 5, o + 2),
        (o + 1, o + 4, o + 2), (o + 1, o + 3, o + 4), (o + 1, o + 5, o + 3), (o + 1, o + 2, o + 5),
    ])
star_mesh.from_pydata(sv, [], sf)
mat_star = bpy.data.materials.new("MatStar")
mat_star.use_nodes = True
mat_star.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.85, 0.92, 1.0, 1.0)
mat_star.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.5
star_ob.data.materials.append(mat_star)

# Bird scale variation so the flock feels richly organic!
rng_b = np.random.default_rng(8755)
BIRD_SCALE = rng_b.uniform(0.085, 0.132, N_BIRDS).astype(np.float32)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = pos_arr[f]   # (500, 3)
    F = fwd_arr[f]   # (500, 3)
    FL = flap_arr[f] # (500,)
    G = gold_arr[f]  # (500,)

    # Build orthonormal local frame (R, F, U) per bird
    up_ref = np.zeros_like(F)
    up_ref[:, 2] = 1.0
    # Fallback if F near vertical
    near_z = np.abs(F[:, 2]) > 0.96
    up_ref[near_z] = [0.0, 1.0, 0.0]

    R = np.cross(F, up_ref)
    R /= (np.linalg.norm(R, axis=1, keepdims=True) + 1e-6)
    U = np.cross(R, F)
    U /= (np.linalg.norm(U, axis=1, keepdims=True) + 1e-6)

    S = BIRD_SCALE[:, None]
    wing_z = (0.48 * FL)[:, None]

    # 6 vertices per origami crystal bird in world space!
    v_nose = P + F * (1.25 * S)
    v_tail = P - F * (0.85 * S)
    v_lwing = P - F * (0.28 * S) - R * (1.42 * S) + U * (wing_z * S)
    v_rwing = P - F * (0.28 * S) + R * (1.42 * S) + U * (wing_z * S)
    v_top = P + F * (0.12 * S) + U * (0.24 * S)
    v_bot = P + F * (0.05 * S) - U * (0.16 * S)

    verts = np.stack([v_nose, v_tail, v_lwing, v_rwing, v_top, v_bot], axis=1)  # (500, 6, 3)
    flock_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    flock_mesh.update()

    # Color transition: deep sapphire-cyan -> radiant liquid gold!
    c_base = np.zeros((N_BIRDS, 4), dtype=np.float32)
    c_base[:, 0] = 0.22 + 0.78 * G
    c_base[:, 1] = 0.56 + 0.26 * G
    c_base[:, 2] = 1.00 - 0.80 * G
    c_base[:, 3] = 1.0

    # Rich 24K liquid-gold emission without AgX white burnout!
    c_em = np.zeros((N_BIRDS, 4), dtype=np.float32)
    glow = 0.12 + 0.88 * (G ** 1.8)
    c_em[:, 0] = (0.14 + 0.86 * G) * glow
    c_em[:, 1] = (0.48 + 0.14 * G) * glow
    c_em[:, 2] = (1.00 - 0.94 * G) * glow
    c_em[:, 3] = 1.0

    col_attr.data.foreach_set("color", np.repeat(c_base, 6, axis=0).ravel())
    emit_attr.data.foreach_set("color", np.repeat(c_em, 6, axis=0).ravel())


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
