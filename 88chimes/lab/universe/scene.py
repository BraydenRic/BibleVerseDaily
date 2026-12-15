"""Blender 4.5 Cycles OptiX scene for universe/ — MILESTONE #100: Big Bang -> Galaxies -> Earth -> Celestial Heart.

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
center = d["center"]            # (3,)
pos_arr = d["pos"]              # (T, 600, 3)
col_arr = d["star_col"]         # (T, 600, 3)
star_size = d["star_size"]      # (600,)
earth_scale = d["earth_scale"]  # (T,)
earth_rot = d["earth_rot"]      # (T,)
flash_core = d["flash_core"]    # (T,)
TOTAL, N_STARS, _ = pos_arr.shape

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

world = bpy.data.worlds.new("CosmosWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.003, 0.010, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.40
else:
    w_bg_env.inputs["Color"].default_value = (0.08, 0.10, 0.20, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.45
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Hero portrait cosmos framing cleanly BELOW top HUD!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.28)
cam_ob.rotation_euler = (math.radians(87.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("StarSun",  (5.2, -5.0, 4.2),  (math.radians(52), 0.0, math.radians(40)), 620.0, (1.0, 0.90, 0.68), 3.8),
    ("NebulaRim",(-5.0, 2.5, 3.6),  (math.radians(66), 0.0, math.radians(-125)), 420.0, (0.36, 0.68, 1.0), 4.6),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

# 1. Vectorized 600 Faceted Octahedral Cosmic Crystal Stars!
OCT_V = np.array([
    [ 0.0,  0.0,  1.25],
    [ 0.0,  0.0, -1.25],
    [ 1.0,  0.0,  0.0],
    [-1.0,  0.0,  0.0],
    [ 0.0,  1.0,  0.0],
    [ 0.0, -1.0,  0.0],
], dtype=np.float32)
OCT_F = [
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
]
stars_mesh = bpy.data.meshes.new("StarsMesh")
stars_ob = bpy.data.objects.new("CosmicStars", stars_mesh)
scene.collection.objects.link(stars_ob)

s_faces = []
for i in range(N_STARS):
    o = i * 6
    for tri in OCT_F:
        s_faces.append((o + tri[0], o + tri[1], o + tri[2]))
stars_mesh.from_pydata(np.zeros((N_STARS * 6, 3), dtype=np.float32).tolist(), [], s_faces)
col_attr = stars_mesh.color_attributes.new(name="st_col", type="FLOAT_COLOR", domain="POINT")

mat_st = bpy.data.materials.new("MatCosmicStar")
mat_st.use_nodes = True
nt = mat_st.node_tree
nt.nodes.clear()
o_s = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Roughness"].default_value = 0.08
bs.inputs["Metallic"].default_value = 0.55
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "st_col"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_c.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 4.2
nt.links.new(bs.outputs["BSDF"], o_s.inputs["Surface"])
stars_ob.data.materials.append(mat_st)

# 2. Sculpted Sapphire-Ocean & Emerald-Continent Earth Jewel Sphere (procedural Noise continents + glossy atmospheric halo!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.46, location=(0.0, 0.0, 0.0))
earth_ob = bpy.context.active_object
earth_ob.name = "JewelEarth"
earth_ob.location = (float(center[0]), float(center[1]), float(center[2]))
bpy.ops.object.shade_smooth()

mat_earth = bpy.data.materials.new("MatJewelEarth")
mat_earth.use_nodes = True
nt_e = mat_earth.node_tree
nt_e.nodes.clear()
o_e = nt_e.nodes.new("ShaderNodeOutputMaterial")
bs_e = nt_e.nodes.new("ShaderNodeBsdfPrincipled")
bs_e.inputs["Roughness"].default_value = 0.14
bs_e.inputs["Coat Weight"].default_value = 1.0
bs_e.inputs["Coat Roughness"].default_value = 0.04
tc_e = nt_e.nodes.new("ShaderNodeTexCoord")
ns_e = nt_e.nodes.new("ShaderNodeTexNoise")
ns_e.inputs["Scale"].default_value = 3.2
ns_e.inputs["Detail"].default_value = 6.0
ns_e.inputs["Roughness"].default_value = 0.58
cr_e = nt_e.nodes.new("ShaderNodeValToRGB")
cr_e.color_ramp.elements[0].position = 0.44
cr_e.color_ramp.elements[0].color = (0.04, 0.24, 0.88, 1.0)  # Deep Sapphire Ocean!
cr_e.color_ramp.elements[1].position = 0.54
cr_e.color_ramp.elements[1].color = (0.14, 0.72, 0.42, 1.0)  # Emerald Continents!
nt_e.links.new(tc_e.outputs["Object"], ns_e.inputs["Vector"])
nt_e.links.new(ns_e.outputs["Fac"], cr_e.inputs["Fac"])
nt_e.links.new(cr_e.outputs["Color"], bs_e.inputs["Base Color"])
# Soft turquoise atmospheric Fresnel rim glow!
lw_e = nt_e.nodes.new("ShaderNodeLayerWeight")
lw_e.inputs["Blend"].default_value = 0.35
mul_e = nt_e.nodes.new("ShaderNodeVectorMath")
mul_e.operation = "SCALE"
mul_e.inputs[0].default_value = (0.28, 0.76, 1.0)
nt_e.links.new(lw_e.outputs["Facing"], mul_e.inputs["Scale"])
nt_e.links.new(mul_e.outputs["Vector"], bs_e.inputs["Emission Color"])
bs_e.inputs["Emission Strength"].default_value = 1.65
nt_e.links.new(bs_e.outputs["BSDF"], o_e.inputs["Surface"])
earth_ob.data.materials.append(mat_earth)

# 3. Primordial Singularity / Big Bang Radiant Star Core!
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.16, location=(0.0, 0.0, 0.0))
core_ob = bpy.context.active_object
core_ob.name = "SingularityCore"
core_ob.location = (float(center[0]), float(center[1]), float(center[2]))
bpy.ops.object.shade_smooth()
mat_core = bpy.data.materials.new("MatSingCore")
mat_core.use_nodes = True
cb = mat_core.node_tree.nodes["Principled BSDF"]
cb.inputs["Emission Color"].default_value = (1.0, 0.90, 0.56, 1.0)
cb.inputs["Emission Strength"].default_value = 12.0
core_ob.data.materials.append(mat_core)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = pos_arr[f]
    C = col_arr[f]

    verts = P[:, None, :] + OCT_V[None, :, :] * star_size[:, None, None]
    stars_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    stars_mesh.update()

    cols4 = np.ones((N_STARS, 4), dtype=np.float32)
    cols4[:, :3] = C
    col_attr.data.foreach_set("color", np.repeat(cols4, 6, axis=0).ravel())

    es = float(earth_scale[f])
    if es > 0.01:
        earth_ob.hide_render = False
        earth_ob.scale = (es, es, es)
        earth_ob.rotation_euler = (math.radians(23.4), 0.0, float(earth_rot[f]))
    else:
        earth_ob.hide_render = True

    fc = float(flash_core[f])
    if fc > 0.02:
        core_ob.hide_render = False
        sc = 0.55 + 1.35 * fc
        core_ob.scale = (sc, sc, sc)
        cb.inputs["Emission Strength"].default_value = 9.0 * fc
    else:
        core_ob.hide_render = True


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
