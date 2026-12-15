"""Blender 4.5 Cycles OptiX scene for rose/ ("wait until it finishes drawing").

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

A luminous pearl-gold stylus orb sweeps along an intricate 3D iridescent 8-petal crystal
flower spirograph inside a brushed-gold ring over deep emerald-velvet, leaving a sleek
glowing CurveToMesh neon glass sculpture that blooms at 100% before cleanly unraveling!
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
R_RING = float(d["r_ring"])
T_DRAW = float(d["t_draw"])
T_HOLD = float(d["t_hold"])
PTS = d["pts"]           # (720, 3)
COLS = d["cols"]         # (720, 3)
DRAW_U = d["draw_u"]     # (F,)
ERASE_U = d["erase_u"]   # (F,)
TOTAL = len(DRAW_U)
N_PTS = len(PTS)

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
w_bg.inputs["Strength"].default_value = 0.36
hdri_path = r"C:\Users\brays\AppData\Local\Temp\rose\studio_small_09_2k.exr"
if not os.path.exists(hdri_path):
    hdri_path = "/home/lm1/hdri/ph/studio_small_09_2k.exr"
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.015, 0.03, 0.025, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 58.0
cam_d.shift_y = 0.088
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
cam.location = (0.0, -6.25, 0.0)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
sc.camera = cam

# Deep emerald-teal velvet studio backdrop
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 1.65, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
bg_obj = bpy.context.active_object
bg_mat = bpy.data.materials.new("Backdrop")
bg_mat.use_nodes = True
bn, bl = bg_mat.node_tree.nodes, bg_mat.node_tree.links
bsdf = bn["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.90
tc = bn.new("ShaderNodeTexCoord")
gm = bn.new("ShaderNodeTexGradient"); gm.gradient_type = "QUADRATIC_SPHERE"
mp = bn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.42, 0.42, 0.42)
ramp = bn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.003, 0.010, 0.012, 1.0)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.012, 0.042, 0.046, 1.0)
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


add_area("Key", (-2.6, -3.4, 2.8), (math.radians(52), 0, math.radians(-35)), 420, 2.6, (1.0, 0.95, 0.88))
add_area("Rim", (2.8, -2.2, -1.8), (math.radians(118), 0, math.radians(40)), 260, 2.2, (0.72, 0.90, 1.0))

# Gleaming brushed-gold reference frame ring
gold_mat = bpy.data.materials.new("BrushedGold")
gold_mat.use_nodes = True
gbs = gold_mat.node_tree.nodes["Principled BSDF"]
gbs.inputs["Base Color"].default_value = (0.98, 0.80, 0.36, 1.0)
gbs.inputs["Metallic"].default_value = 0.96
gbs.inputs["Roughness"].default_value = 0.16
gbs.inputs["Coat Weight"].default_value = 0.30
bpy.ops.mesh.primitive_torus_add(major_radius=R_RING + 0.015, minor_radius=0.018,
                                 major_segments=128, minor_segments=20,
                                 rotation=(math.pi / 2, 0.0, 0.0))
ring_ob = bpy.context.active_object
ring_ob.data.polygons.foreach_set("use_smooth", [True] * len(ring_ob.data.polygons))
ring_ob.data.materials.append(gold_mat)

# Iridescent crystal ribbon material
rib_mat = bpy.data.materials.new("RoseRibbon")
rib_mat.use_nodes = True
rn, rl = rib_mat.node_tree.nodes, rib_mat.node_tree.links
rbs = rn["Principled BSDF"]
rbs.inputs["Metallic"].default_value = 0.20
rbs.inputs["Roughness"].default_value = 0.07
rbs.inputs["Coat Weight"].default_value = 1.0
a_col = rn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = rn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
rl.new(a_col.outputs["Color"], rbs.inputs["Base Color"])
rl.new(a_col.outputs["Color"], rbs.inputs["Emission Color"])
rl.new(a_glo.outputs["Fac"], rbs.inputs["Emission Strength"])

# Continuous glowing 3D crystal ribbon via CurveToMesh!
rib_mesh = bpy.data.meshes.new("Rib_M")
rib_ob = bpy.data.objects.new("Rib", rib_mesh)
sc.collection.objects.link(rib_ob)
rm_mod = rib_ob.modifiers.new("RibGN", "NODES")
rm_ng = bpy.data.node_groups.new("Rib_GN", "GeometryNodeTree")
rm_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
rm_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = rm_ng.nodes, rm_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 10
c_prof.inputs["Radius"].default_value = 0.0155
c2m = gn.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = rib_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
rm_mod.node_group = rm_ng

# Glowing pearl-gold stylus orb gliding along the drawing tip!
orb_mat = bpy.data.materials.new("StylusOrb")
orb_mat.use_nodes = True
obs = orb_mat.node_tree.nodes["Principled BSDF"]
obs.inputs["Base Color"].default_value = (1.0, 0.94, 0.72, 1.0)
obs.inputs["Metallic"].default_value = 0.25
obs.inputs["Roughness"].default_value = 0.05
obs.inputs["Coat Weight"].default_value = 1.0
obs.inputs["Emission Color"].default_value = (1.0, 0.86, 0.45, 1.0)
obs.inputs["Emission Strength"].default_value = 3.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.040)
orb = bpy.context.active_object
orb.data.polygons.foreach_set("use_smooth", [True] * len(orb.data.polygons))
orb.data.materials.append(orb_mat)


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < TOTAL]


# Close loop by appending point 0 at index N_PTS!
PTS_C = np.vstack([PTS, PTS[0:1]])
COLS_C = np.vstack([COLS, COLS[0:1]])

for fr in parse_frames(FRAMES):
    t = fr / FPS
    du = float(DRAW_U[fr])
    eu = float(ERASE_U[fr])
    i_start = int(round(eu * N_PTS))
    i_end = int(round(du * N_PTS))

    # Position stylus orb at leading drawing edge (or back at start during dissolve!)
    tip_i = i_end if eu == 0.0 else i_start
    tip_p = PTS_C[min(N_PTS, tip_i)]
    orb.location = (float(tip_p[0]), float(tip_p[1]) - 0.02, float(tip_p[2]))

    # Climax bloom glow pulse at 100% completion!
    bloom = math.exp(-max(0.0, t - T_DRAW) / 0.45) if (T_DRAW <= t < T_DRAW + T_HOLD) else 0.0
    rib_mesh.clear_geometry()
    if i_end - i_start >= 2:
        sl_p = PTS_C[i_start:i_end + 1]
        sl_c = COLS_C[i_start:i_end + 1]
        n_v = len(sl_p)
        edges = [(k, k + 1) for k in range(n_v - 1)]
        # Bright hot leading tip tapering smoothly into lush luminescent crystal ribbon!
        u_along = np.linspace(0.0, 1.0, n_v, dtype=np.float32)
        tip_hot = np.exp(-((1.0 - u_along) / 0.04) ** 2) if eu == 0.0 else np.zeros(n_v, np.float32)
        glos = (1.15 + 2.4 * bloom + 2.2 * tip_hot).astype(np.float32)
        rib_mesh.from_pydata(sl_p.tolist(), edges, [])
        rib_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", glos)
        rgba = np.ones((n_v, 4), np.float32); rgba[:, :3] = sl_c
        rib_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
    rib_mesh.update()

    sc.render.filepath = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {fr}", flush=True)
