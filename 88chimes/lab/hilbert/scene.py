"""Blender 4.5 Cycles OptiX scene for hilbert/ — Order-4 Space-Filling Hilbert Curve on luxury obsidian crystal tablet.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Vectorized high-speed Cycles geometry:
- Chamfered obsidian & brushed-gold luxury crystal tablet suspended in portrait space
- 256 faceted square gemstone crystal tiles (single vectorized mesh with per-tile spectrum & pop-up elevation!)
- 255 unbroken luminous molten-gold Hilbert laser ribbon segments (single vectorized mesh!)
- Blazing gold comet orb racing cleanly along all 256 nodes without ever crossing its own path!
"""
import colorsys
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
coords = d["coords"]          # (256, 2)
orb_xy = d["orb_xy"]          # (T, 2)
node_glow = d["node_glow"]    # (T, 256)
seg_alpha = d["seg_alpha"]    # (T, 255)
cam_tilt = d["cam_tilt"]      # (T,)
N_PTS = len(coords)
N_SEGS = N_PTS - 1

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

# Deep velvet dark backdrop + Studio HDRI reflections
world = bpy.data.worlds.new("HilbertWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.003, 0.005, 0.013, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.50
else:
    w_bg_env.inputs["Color"].default_value = (0.12, 0.14, 0.22, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.55
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Hero portrait camera looking cleanly at the slightly tilted 3D vertical-mounted Hilbert crystal tablet!
# Tablet sits in X-Z plane centered at (0, 0, -0.55) so it stays WELL below the top HUD!
BOARD_Z = -0.58
board_piv = bpy.data.objects.new("BoardPivot", None)
scene.collection.objects.link(board_piv)
board_piv.location = (0.0, 0.0, BOARD_Z)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.8, 0.15)
cam_ob.rotation_euler = (math.radians(86.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("KeyGold",  (4.4, -5.8, 4.2),  (math.radians(52), 0.0, math.radians(36)), 580.0, (1.0, 0.88, 0.65), 4.0),
    ("RimBlue",  (-4.6, -4.5, -2.8),(math.radians(108), 0.0, math.radians(-38)), 400.0, (0.36, 0.72, 1.0), 4.2),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

# 1. Luxury Obsidian & Brushed-Gold Tablet backing board (in X-Z plane, thickness along Y!)
mat_obs = bpy.data.materials.new("MatObs")
mat_obs.use_nodes = True
ob = mat_obs.node_tree.nodes["Principled BSDF"]
ob.inputs["Base Color"].default_value = (0.010, 0.014, 0.026, 1.0)
ob.inputs["Metallic"].default_value = 0.30
ob.inputs["Roughness"].default_value = 0.08
ob.inputs["Coat Weight"].default_value = 1.0

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.74, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Coat Weight"].default_value = 0.8

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
back_ob = bpy.context.active_object
back_ob.scale = (3.88, 0.12, 3.88)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
back_ob.parent = board_piv
back_ob.location = (0.0, 0.08, 0.0)
back_ob.data.materials.append(mat_obs)

# Gold bezel frame edges
for fx, fz, sx, sz in [
    (0.0,  1.96, 4.00, 0.06), (0.0, -1.96, 4.00, 0.06),
    (-1.96, 0.0, 0.06, 4.00), (1.96,  0.0, 0.06, 4.00),
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    fr = bpy.context.active_object
    fr.scale = (sx, 0.15, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    fr.parent = board_piv
    fr.location = (fx, 0.07, fz)
    fr.data.materials.append(mat_gold)

# 2. Vectorized 256 Crystal Square Tiles (8 verts per tile box -> 2,048 verts total!)
CUBE_V = np.array([
    [-1, -1, -1], [ 1, -1, -1], [ 1,  1, -1], [-1,  1, -1],
    [-1, -1,  1], [ 1, -1,  1], [ 1,  1,  1], [-1,  1,  1],
], dtype=np.float32) * 0.5
CUBE_F = [
    (0, 1, 2, 3), (4, 7, 6, 5),
    (0, 4, 5, 1), (2, 6, 7, 3),
    (0, 3, 7, 4), (1, 5, 6, 2),
]

tiles_mesh = bpy.data.meshes.new("TilesMesh")
tiles_ob = bpy.data.objects.new("CrystalTiles", tiles_mesh)
scene.collection.objects.link(tiles_ob)
tiles_ob.parent = board_piv

t_faces = []
for i in range(N_PTS):
    o = i * 8
    for q in CUBE_F:
        t_faces.append((o + q[0], o + q[1], o + q[2], o + q[3]))
tiles_mesh.from_pydata(np.zeros((N_PTS * 8, 3), dtype=np.float32).tolist(), [], t_faces)
tile_col_attr = tiles_mesh.color_attributes.new(name="tile_emit", type="FLOAT_COLOR", domain="POINT")

mat_tile = bpy.data.materials.new("MatCrystalTile")
mat_tile.use_nodes = True
nt_t = mat_tile.node_tree
nt_t.nodes.clear()
o_t = nt_t.nodes.new("ShaderNodeOutputMaterial")
bs_t = nt_t.nodes.new("ShaderNodeBsdfPrincipled")
bs_t.inputs["Base Color"].default_value = (0.04, 0.07, 0.14, 1.0)
bs_t.inputs["Metallic"].default_value = 0.45
bs_t.inputs["Roughness"].default_value = 0.10
bs_t.inputs["Coat Weight"].default_value = 1.0
a_tc = nt_t.nodes.new("ShaderNodeAttribute")
a_tc.attribute_name = "tile_emit"
nt_t.links.new(a_tc.outputs["Color"], bs_t.inputs["Emission Color"])
bs_t.inputs["Emission Strength"].default_value = 3.2
nt_t.links.new(bs_t.outputs["BSDF"], o_t.inputs["Surface"])
tiles_ob.data.materials.append(mat_tile)

# Rainbow jewel spectrum along Hilbert curve distance d = 0..255!
TILE_RGB = np.zeros((N_PTS, 3), dtype=np.float32)
for i in range(N_PTS):
    u = i / float(N_PTS - 1)
    # Rich jewel spectrum: Cobalt (0.62) -> Cyan (0.50) -> Emerald (0.38) -> Gold (0.12) -> Rose-Magenta (0.90)
    h = (0.62 - 0.68 * u) % 1.0
    TILE_RGB[i] = colorsys.hsv_to_rgb(h, 0.88, 1.0)

# 3. Vectorized 255 Unbroken Glowing Golden Hilbert Path Bar Segments!
segs_mesh = bpy.data.meshes.new("SegsMesh")
segs_ob = bpy.data.objects.new("HilbertPath", segs_mesh)
scene.collection.objects.link(segs_ob)
segs_ob.parent = board_piv

s_faces = []
for i in range(N_SEGS):
    o = i * 8
    for q in CUBE_F:
        s_faces.append((o + q[0], o + q[1], o + q[2], o + q[3]))
segs_mesh.from_pydata(np.zeros((N_SEGS * 8, 3), dtype=np.float32).tolist(), [], s_faces)

mat_path = bpy.data.materials.new("MatHilbertGold")
mat_path.use_nodes = True
pb = mat_path.node_tree.nodes["Principled BSDF"]
pb.inputs["Base Color"].default_value = (1.0, 0.84, 0.36, 1.0)
pb.inputs["Metallic"].default_value = 0.85
pb.inputs["Roughness"].default_value = 0.10
pb.inputs["Emission Color"].default_value = (1.0, 0.78, 0.24, 1.0)
pb.inputs["Emission Strength"].default_value = 4.6
segs_ob.data.materials.append(mat_path)

# 4. Luminous Golden Comet Orb tracing the Hilbert Curve!
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.095, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
orb_ob.parent = board_piv
bpy.ops.object.shade_smooth()
mat_orb = bpy.data.materials.new("MatOrb")
mat_orb.use_nodes = True
orb_b = mat_orb.node_tree.nodes["Principled BSDF"]
orb_b.inputs["Emission Color"].default_value = (1.0, 0.90, 0.55, 1.0)
orb_b.inputs["Emission Strength"].default_value = 14.0
orb_ob.data.materials.append(mat_orb)

# Precompute segment centers & directions in X-Z plane (coords[:,0] -> X, coords[:,1] -> Z)
P0 = coords[:-1]  # (255, 2)
P1 = coords[1:]   # (255, 2)
D_SEG = P1 - P0   # (255, 2)
L_SEG = np.linalg.norm(D_SEG, axis=1, keepdims=True)
U_SEG = D_SEG / L_SEG  # unit tangent along segment in (X, Z)
N_SEG = np.stack([-U_SEG[:, 1], U_SEG[:, 0]], axis=-1)  # perpendicular in (X, Z)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    board_piv.rotation_euler = (0.0, 0.0, float(cam_tilt[f]))

    ng = node_glow[f]  # (256,)
    sa = seg_alpha[f]  # (255,)

    # Update 256 square tiles (pop gently forward toward camera -Y as visited!)
    tx = coords[:, 0]
    tz = coords[:, 1]
    ty = -0.02 - 0.055 * np.minimum(1.0, ng)  # pops out subtly toward camera!
    tile_w = 0.178
    tile_d = 0.045
    centers_t = np.stack([tx, ty, tz], axis=-1)  # (256, 3)
    scales_t = np.array([tile_w, tile_d, tile_w], dtype=np.float32)
    v_tiles = centers_t[:, None, :] + CUBE_V[None, :, :] * scales_t[None, None, :]
    tiles_mesh.vertices.foreach_set("co", v_tiles.astype(np.float32).ravel())
    tiles_mesh.update()

    # Per-tile luminous spectrum glow
    t_col = np.zeros((N_PTS, 4), dtype=np.float32)
    t_col[:, :3] = TILE_RGB * (0.03 + 0.97 * ng[:, None])
    t_col[:, 3] = 1.0
    tile_col_attr.data.foreach_set("color", np.repeat(t_col, 8, axis=0).ravel())

    # Update 255 golden Hilbert path segments (scale cleanly from 0 -> full length as comet passes!)
    # Each segment box lies in X-Z plane at Y = -0.105 (cleanly in front of popped tiles!)
    seg_w = 0.056
    seg_d = 0.044
    # Segment spans from P0 to P0 + sa * D_SEG (padded slightly by seg_w/2 at visible joints for seamless corners!)
    vis_mask = (sa > 0.005).astype(np.float32)
    l_eff = (sa * L_SEG[:, 0] + 0.052 * vis_mask)  # overlap joints seamlessly!
    mid_xz = P0 + U_SEG * (0.5 * sa[:, None] * L_SEG)
    # Build 8 vertices per bar along U_SEG, Y, N_SEG
    u3 = np.stack([U_SEG[:, 0], np.zeros(N_SEGS), U_SEG[:, 1]], axis=-1)
    n3 = np.stack([N_SEG[:, 0], np.zeros(N_SEGS), N_SEG[:, 1]], axis=-1)
    y3 = np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (N_SEGS, 1))
    c3 = np.stack([mid_xz[:, 0], np.full(N_SEGS, -0.115), mid_xz[:, 1]], axis=-1)

    # Collapse invisible segments cleanly to zero size behind board
    c3[vis_mask < 0.5, 1] = 0.05
    w_eff = seg_w * vis_mask
    d_eff = seg_d * vis_mask

    v_segs = (
        c3[:, None, :]
        + u3[:, None, :] * (CUBE_V[None, :, 0:1] * l_eff[:, None, None])
        + y3[:, None, :] * (CUBE_V[None, :, 1:2] * d_eff[:, None, None])
        + n3[:, None, :] * (CUBE_V[None, :, 2:3] * w_eff[:, None, None])
    )
    segs_mesh.vertices.foreach_set("co", v_segs.astype(np.float32).ravel())
    segs_mesh.update()

    # Comet orb sits cleanly at head of Hilbert curve!
    ox, oz = float(orb_xy[f, 0]), float(orb_xy[f, 1])
    orb_ob.location = (ox, -0.145, oz)


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
