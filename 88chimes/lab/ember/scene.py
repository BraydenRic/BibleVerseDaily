"""Blender 4.5 Cycles OptiX scene for ember/ — "send this to who kept your light alive".

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Vectorized 240 faceted crystal shards transforming from cold midnight indigo into a warm golden lantern halo
around two dancing luminous flame orbs!
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
shard_pos = d["shard_pos"]      # (T, 240, 3)
shard_warm = d["shard_warm"]    # (T, 240)
ember_pos = d["ember_pos"]      # (T, 3)
ember_scale = d["ember_scale"]  # (T,)
guard_pos = d["guard_pos"]      # (T, 3)
guard_glow = d["guard_glow"]    # (T,)
TOTAL, N_SHARDS, _ = shard_pos.shape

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
scene.cycles.transmission_bounces = 5

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.25

world = bpy.data.worlds.new("EmberWorld")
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
    w_bg_env.inputs["Strength"].default_value = 0.35
else:
    w_bg_env.inputs["Color"].default_value = (0.06, 0.08, 0.16, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.4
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
cam_ob.location = (0.0, -10.8, 0.25)
cam_ob.rotation_euler = (math.radians(87.5), 0.0, 0.0)
scene.camera = cam_ob

# Subtle cold-blue moonlight rim so dark ice shards catch crisp crystal silhouettes!
ld = bpy.data.lights.new("ColdMoon", "AREA")
ld.energy = 320.0
ld.color = (0.28, 0.56, 1.0)
ld.size = 4.6
lo = bpy.data.objects.new("ColdMoon", ld)
scene.collection.objects.link(lo)
lo.location = (-4.5, -3.5, 4.2)
lo.rotation_euler = (math.radians(55), 0.0, math.radians(-42))

# 1. Vectorized 240 faceted diamond crystal lantern shards (octahedrons, 6 verts each!)
OCT_V = np.array([
    [ 0.0,  0.0,  1.45],
    [ 0.0,  0.0, -1.45],
    [ 0.90, 0.0,  0.0],
    [-0.90, 0.0,  0.0],
    [ 0.0,  0.90, 0.0],
    [ 0.0, -0.90, 0.0],
], dtype=np.float32)
OCT_F = [
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
]

shards_mesh = bpy.data.meshes.new("ShardsMesh")
shards_ob = bpy.data.objects.new("HearthShards", shards_mesh)
scene.collection.objects.link(shards_ob)

s_faces = []
for i in range(N_SHARDS):
    o = i * 6
    for tri in OCT_F:
        s_faces.append((o + tri[0], o + tri[1], o + tri[2]))
shards_mesh.from_pydata(np.zeros((N_SHARDS * 6, 3), dtype=np.float32).tolist(), [], s_faces)
col_attr = shards_mesh.color_attributes.new(name="s_col", type="FLOAT_COLOR", domain="POINT")
em_attr = shards_mesh.color_attributes.new(name="s_emit", type="FLOAT_COLOR", domain="POINT")

mat_sh = bpy.data.materials.new("MatHearthShard")
mat_sh.use_nodes = True
nt = mat_sh.node_tree
nt.nodes.clear()
o_m = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Roughness"].default_value = 0.08
bs.inputs["IOR"].default_value = 1.56
bs.inputs["Transmission Weight"].default_value = 0.65
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "s_col"
a_e = nt.nodes.new("ShaderNodeAttribute")
a_e.attribute_name = "s_emit"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_e.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 3.6
nt.links.new(bs.outputs["BSDF"], o_m.inputs["Surface"])
shards_ob.data.materials.append(mat_sh)

rng_r = np.random.default_rng(9455)
SHARD_RAD = rng_r.uniform(0.052, 0.095, N_SHARDS).astype(np.float32)

# 2. Ember A (fragile warm amber crystal flame -> blooms golden!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.22, location=(0.0, 0.0, 0.0))
emb_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
mat_emb = bpy.data.materials.new("MatEmber")
mat_emb.use_nodes = True
emb_b = mat_emb.node_tree.nodes["Principled BSDF"]
emb_b.inputs["Emission Color"].default_value = (1.0, 0.44, 0.10, 1.0)
emb_b.inputs["Emission Strength"].default_value = 6.0
emb_ob.data.materials.append(mat_emb)

emb_ld = bpy.data.lights.new("EmberLight", "POINT")
emb_ld.color = (1.0, 0.62, 0.22)
emb_ld.energy = 120.0
emb_ld.shadow_soft_size = 0.22
emb_lo = bpy.data.objects.new("EmberLight", emb_ld)
scene.collection.objects.link(emb_lo)
emb_lo.parent = emb_ob

# 3. Guardian B (radiant champagne-rose-gold flame orb!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.21, location=(0.0, 0.0, 0.0))
grd_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
mat_grd = bpy.data.materials.new("MatGuard")
mat_grd.use_nodes = True
grd_b = mat_grd.node_tree.nodes["Principled BSDF"]
grd_b.inputs["Emission Color"].default_value = (1.0, 0.84, 0.42, 1.0)
grd_b.inputs["Emission Strength"].default_value = 9.0
grd_ob.data.materials.append(mat_grd)

grd_ld = bpy.data.lights.new("GuardLight", "POINT")
grd_ld.color = (1.0, 0.82, 0.42)
grd_ld.energy = 180.0
grd_ld.shadow_soft_size = 0.25
grd_lo = bpy.data.objects.new("GuardLight", grd_ld)
scene.collection.objects.link(grd_lo)
grd_lo.parent = grd_ob

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = shard_pos[f]
    W = shard_warm[f]

    r_now = SHARD_RAD * (0.85 + 0.35 * W)
    verts = P[:, None, :] + OCT_V[None, :, :] * r_now[:, None, None]
    shards_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    shards_mesh.update()

    # Cold deep sapphire-ice (W=0) -> rich candlelight amber-gold & rose-gold (W=1)!
    c_base = np.zeros((N_SHARDS, 4), dtype=np.float32)
    c_base[:, 0] = 0.14 + 0.86 * W
    c_base[:, 1] = 0.26 + 0.44 * W
    c_base[:, 2] = 0.68 - 0.50 * W
    c_base[:, 3] = 1.0

    c_em = np.zeros((N_SHARDS, 4), dtype=np.float32)
    # Subtle icy blue rim glow when cold; radiant warm gold lantern glow when warmed!
    c_em[:, 0] = 0.04 + 0.96 * (W ** 1.3)
    c_em[:, 1] = 0.12 + 0.56 * (W ** 1.3)
    c_em[:, 2] = 0.32 * (1.0 - W) + 0.14 * (W ** 1.3)
    c_em[:, 3] = 1.0

    col_attr.data.foreach_set("color", np.repeat(c_base, 6, axis=0).ravel())
    em_attr.data.foreach_set("color", np.repeat(c_em, 6, axis=0).ravel())

    # Update Ember A
    ep = ember_pos[f]
    es = float(ember_scale[f])
    emb_ob.location = (float(ep[0]), float(ep[1]), float(ep[2]))
    emb_ob.scale = (es, es, es)
    warm_lvl = max(0.0, min(1.0, (es - 0.48) / 0.65))
    emb_b.inputs["Emission Color"].default_value = (1.0, 0.36 + 0.44 * warm_lvl, 0.08 + 0.28 * warm_lvl, 1.0)
    emb_b.inputs["Emission Strength"].default_value = 3.2 + 7.5 * warm_lvl
    emb_ld.energy = 60.0 + 220.0 * warm_lvl

    # Update Guardian B
    gp = guard_pos[f]
    gg = float(guard_glow[f])
    if gg > 0.01:
        grd_ob.hide_render = False
        grd_ob.location = (float(gp[0]), float(gp[1]), float(gp[2]))
        gs = 0.25 + 0.85 * gg
        grd_ob.scale = (gs, gs, gs)
        grd_b.inputs["Emission Strength"].default_value = 9.5 * gg
        grd_ld.energy = 240.0 * gg
    else:
        grd_ob.hide_render = True
        grd_ld.energy = 0.0


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
