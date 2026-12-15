"""Blender 4.5 Cycles OptiX scene for rubik/ — Luxury 3D 3x3x3 Brushed-Gold & Gemstone Crystal Rubik's Cube!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
home_ijk = d["home_ijk"]        # (27, 3)
cubie_pos = d["cubie_pos"]      # (F, 27, 3)
cubie_eul = d["cubie_eul"]      # (F, 27, 3)
cube_yaw = d["cube_yaw"]        # (F,)
solved_glow = d["solved_glow"]  # (F,)
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(cubie_pos)
N_CUBIES = len(home_ijk)

if "-" in frames_arg:
    a, b = map(int, frames_arg.split("-"))
    frame_list = list(range(a, b + 1))
else:
    frame_list = [int(x) for x in frames_arg.split(",")]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = True
sc.cycles.device = "GPU"
sc.cycles.samples = spp
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 5
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x = 1440
sc.render.resolution_y = 2560
sc.render.resolution_percentage = scale_pct
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.08

# Velvety obsidian showcase chamber + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.005, 0.012, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.58
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Iconic 32° Isometric Luxury Product Angle — clearly shows 3 full glowing faces simultaneously!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.25, 5.25)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.55)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (4.2, -5.2, 6.2), 235.0, 3.2, (1.00, 0.94, 0.84)),
    ("RimL", (-5.0, 2.8, 4.5), 170.0, 3.0, (0.44, 0.86, 1.00)),
    ("RimR", (5.0,  2.8, 3.8), 165.0, 2.8, (1.00, 0.72, 0.36)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Master Cube Rotation Root (rotates gracefully 360° around Z so all 6 solved faces dazzle!)
cube_root = bpy.data.objects.new("CubeRoot", None)
sc.collection.objects.link(cube_root)

# Dark satin obsidian-gold cubie body material
m_body = bpy.data.materials.new("CubieObsidian")
m_body.use_nodes = True
bb = m_body.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.032, 0.030, 0.042, 1.0)
bb.inputs["Metallic"].default_value = 0.82
bb.inputs["Roughness"].default_value = 0.22

# 6 Rich Vivid Gemstone Sticker Materials (+Z Gold, -Z Pearl, +X Ruby, -X Tangerine, -Y Cyan, +Y Emerald!)
FACE_SPECS = [
    ("Z+", (0, 0, +1), (1.00, 0.78, 0.16)),   # Top: Molten Gold
    ("Z-", (0, 0, -1), (0.86, 0.92, 1.00)),   # Bottom: Diamond Pearl
    ("X+", (+1, 0, 0), (0.98, 0.14, 0.34)),   # Right: Imperial Ruby
    ("X-", (-1, 0, 0), (1.00, 0.44, 0.10)),   # Left: Sunset Amber
    ("Y-", (0, -1, 0), (0.08, 0.82, 1.00)),   # Front: Electric Cyan
    ("Y+", (0, +1, 0), (0.10, 0.90, 0.48)),   # Back: Royal Emerald
]
face_mats = {}
face_bsdfs = []
for key, _, col in FACE_SPECS:
    m = bpy.data.materials.new(f"GemFace_{key}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Metallic"].default_value = 0.14
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.42
    face_mats[key] = m
    face_bsdfs.append(b)

# Reusable pure-bmesh beveled cubie core (0.58^3) & raised beveled crystal gemstone face tile (0.48 x 0.48 x 0.045)!
bm_c = bmesh.new()
bmesh.ops.create_cube(bm_c, size=0.58)
bmesh.ops.bevel(bm_c, geom=bm_c.edges[:], offset=0.045, segments=3, affect="EDGES")
me_core = bpy.data.meshes.new("CubieCore"); bm_c.to_mesh(me_core); bm_c.free()
me_core.materials.append(m_body)

bm_t = bmesh.new()
bmesh.ops.create_cube(bm_t, size=1.0)
bmesh.ops.scale(bm_t, vec=(0.48, 0.48, 0.055), verts=bm_t.verts)
bmesh.ops.bevel(bm_t, geom=bm_t.edges[:], offset=0.018, segments=2, affect="EDGES")
me_tile_proto = bpy.data.meshes.new("TileProto"); bm_t.to_mesh(me_tile_proto); bm_t.free()

# Build all 27 cubies with ONLY their authentic exterior gemstone face tiles attached!
cubie_obs = []
for ci in range(N_CUBIES):
    ix, iy, iz = [int(v) for v in home_ijk[ci]]
    ob = bpy.data.objects.new(f"Cubie_{ci}", me_core)
    sc.collection.objects.link(ob)
    ob.parent = cube_root

    # Attach raised glowing gemstone tiles ONLY on outer faces belonging to home_ijk!
    for key, (nx, ny, nz), _ in FACE_SPECS:
        if (nx != 0 and ix == nx) or (ny != 0 and iy == ny) or (nz != 0 and iz == nz):
            me_ti = me_tile_proto.copy()
            me_ti.materials.append(face_mats[key])
            ob_ti = bpy.data.objects.new(f"Tile_{ci}_{key}", me_ti)
            sc.collection.objects.link(ob_ti)
            ob_ti.location = (nx * 0.295, ny * 0.295, nz * 0.295)
            ob_ti.rotation_euler = Vector((nx, ny, nz)).to_track_quat("Z", "Y").to_euler()
            ob_ti.parent = ob

    cubie_obs.append(ob)

# Brushed-gold floating gallery halo ring calmly framing beneath the floating Rubik's cube!
m_gold = bpy.data.materials.new("CubeHaloGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.79, 0.40, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.15
bpy.ops.mesh.primitive_torus_add(major_radius=1.88, minor_radius=0.024, major_segments=120, minor_segments=18, location=(0, 0, -1.62))
halo = bpy.context.active_object; bpy.ops.object.shade_smooth(); halo.data.materials.append(m_gold)

# Celebration Golden Sparks Cloud (220 spheres!)
m_sp = bpy.data.materials.new("CubeSparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.38, 1.0)
bsp.inputs["Emission Strength"].default_value = 5.4
me_s = bpy.data.meshes.new("SparksCloud")
me_s.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
me_s.attributes.new("rad", "FLOAT", "POINT")
ob_s = bpy.data.objects.new("SparksCloud", me_s); sc.collection.objects.link(ob_s)
mod_s = ob_s.modifiers.new("GN", "NODES")
nt_s = bpy.data.node_groups.new("NT_Sparks", "GeometryNodeTree")
mod_s.node_group = nt_s
nt_s.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
nt_s.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni2, no2 = nt_s.nodes.new("NodeGroupInput"), nt_s.nodes.new("NodeGroupOutput")
nm2p2 = nt_s.nodes.new("GeometryNodeMeshToPoints")
nrad2 = nt_s.nodes.new("GeometryNodeInputNamedAttribute"); nrad2.data_type = "FLOAT"; nrad2.inputs["Name"].default_value = "rad"
nsm2 = nt_s.nodes.new("GeometryNodeSetMaterial"); nsm2.inputs["Material"].default_value = m_sp
nt_s.links.new(ni2.outputs[0], nm2p2.inputs["Mesh"])
nt_s.links.new(nrad2.outputs["Attribute"], nm2p2.inputs["Radius"])
nt_s.links.new(nm2p2.outputs["Points"], nsm2.inputs["Geometry"])
nt_s.links.new(nsm2.outputs["Geometry"], no2.inputs[0])

for f in frame_list:
    sc.frame_set(f)
    cube_root.rotation_euler = (0.0, 0.0, float(cube_yaw[f]))
    sg = float(solved_glow[f])
    for b in face_bsdfs:
        b.inputs["Emission Strength"].default_value = 0.42 + 0.65 * sg

    for ci in range(N_CUBIES):
        cubie_obs[ci].location = tuple(float(v) for v in cubie_pos[f, ci])
        cubie_obs[ci].rotation_euler = tuple(float(v) for v in cubie_eul[f, ci])

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
