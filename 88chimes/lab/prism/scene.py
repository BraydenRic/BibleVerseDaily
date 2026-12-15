"""Blender 4.5 Cycles OptiX scene for prism/ — 3D Triangular Crystal Glass Prism & 7 Rainbow Gemstone Bells!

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
p_src = d["p_src"]
p_in = d["p_in"]
p_out = d["p_out"]
p_gem = d["p_gem"]
ray_rgb = d["ray_rgb"]
ray_prog = d["ray_prog"]
ray_emit = d["ray_emit"]
gem_glow = d["gem_glow"]
gem_spin = d["gem_spin"]
prism_glow = d["prism_glow"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
sp_rgb = d["sp_rgb"]
TOTAL = len(ray_prog)
N_RAYS = len(p_out)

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
sc.cycles.transmission_bounces = 5
sc.cycles.transparent_max_bounces = 5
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

# Pitch-velvet optical chamber background + crisp studio HDRI reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.003, 0.004, 0.010, 1.0)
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

# Clean iconic optical gallery portrait framing — white beam + triangular prism + 7 rainbow gems below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.35, 0.45)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.28)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (-3.5, -5.0, 4.5), 210.0, 3.0, (0.96, 0.98, 1.00)),
    ("RimL", (-4.8, 2.5, 3.5), 160.0, 3.0, (0.60, 0.82, 1.00)),
    ("RimR", (5.0,  2.5, -2.5), 150.0, 2.8, (1.00, 0.78, 0.44)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, -0.15)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("PrismGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.80, 0.42, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.14

# Monumental 3D Equilateral Optical Glass Prism centered at (-0.42, 0, -0.18), depth 0.82 (pure bmesh!)
PRISM_C = (-0.42, 0.0, -0.18)
PRISM_R = 0.78
tri_pts = [
    (PRISM_C[0] + PRISM_R * math.cos(math.pi / 2 + k * 2 * math.pi / 3),
     PRISM_C[2] + PRISM_R * math.sin(math.pi / 2 + k * 2 * math.pi / 3))
    for k in range(3)
]

bm_pr = bmesh.new()
vf = [bm_pr.verts.new((x, -0.38, z)) for x, z in tri_pts]
vb = [bm_pr.verts.new((x, +0.38, z)) for x, z in tri_pts]
bm_pr.faces.new(vf)
bm_pr.faces.new(vb[::-1])
for k in range(3):
    k2 = (k + 1) % 3
    bm_pr.faces.new((vf[k], vb[k], vb[k2], vf[k2]))
bmesh.ops.bevel(bm_pr, geom=bm_pr.edges[:], offset=0.032, segments=3, affect="EDGES")
me_pr = bpy.data.meshes.new("CrystalPrism"); bm_pr.to_mesh(me_pr); bm_pr.free()
ob_pr = bpy.data.objects.new("CrystalPrism", me_pr); sc.collection.objects.link(ob_pr)

m_pr = bpy.data.materials.new("OpticalCrystal")
m_pr.use_nodes = True
bpr = m_pr.node_tree.nodes["Principled BSDF"]
bpr.inputs["Base Color"].default_value = (0.86, 0.94, 1.00, 1.0)
bpr.inputs["Metallic"].default_value = 0.08
bpr.inputs["Roughness"].default_value = 0.04
bpr.inputs["Transmission Weight"].default_value = 0.45
bpr.inputs["IOR"].default_value = 1.54
bpr.inputs["Coat Weight"].default_value = 1.0
bpr.inputs["Emission Color"].default_value = (0.88, 0.94, 1.00, 1.0)
bpr.inputs["Emission Strength"].default_value = 0.30
ob_pr.data.materials.append(m_pr)

# Sleek brushed-gold edge wire frame outlining the triangular prism silhouette so every edge gleams!
def make_beam_cyl(name, p0, p1, radius, mat):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    L = max(1e-4, dv.length)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=L, location=(v0 + v1) * 0.5)
    ob = bpy.context.active_object
    ob.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    return ob

for y_edge in (-0.38, 0.38):
    for k in range(3):
        k2 = (k + 1) % 3
        make_beam_cyl(f"Edge_{y_edge}_{k}", (tri_pts[k][0], y_edge, tri_pts[k][1]), (tri_pts[k2][0], y_edge, tri_pts[k2][1]), 0.022, m_gold)
for k in range(3):
    make_beam_cyl(f"Apex_{k}", (tri_pts[k][0], -0.38, tri_pts[k][1]), (tri_pts[k][0], 0.38, tri_pts[k][1]), 0.022, m_gold)

# Incoming Blazing Pure-White Light Beam!
m_white = bpy.data.materials.new("WhiteBeam")
m_white.use_nodes = True
bw = m_white.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (1.00, 0.99, 0.96, 1.0)
bw.inputs["Emission Color"].default_value = (1.00, 0.99, 0.96, 1.0)
bw.inputs["Emission Strength"].default_value = 5.2
make_beam_cyl("WhiteLaser", p_src, p_in, 0.044, m_white)

# 7 Internal Refracted Beams + 7 Outer Rainbow Beams + 7 Floating Faceted Gemstone Octahedron Bells!
ray_in_obs = []
ray_out_obs = []
ray_bsdfs = []
gem_obs = []
gem_bsdfs = []

for k in range(N_RAYS):
    col = tuple(float(c) for c in ray_rgb[k])
    mr = bpy.data.materials.new(f"RayMat_{k}")
    mr.use_nodes = True
    br = mr.node_tree.nodes["Principled BSDF"]
    br.inputs["Base Color"].default_value = (*col, 1.0)
    br.inputs["Emission Color"].default_value = (*col, 1.0)
    br.inputs["Emission Strength"].default_value = 0.0

    # Unit-length Z cylinder anchored at bottom Z=0 (from 0 -> +1) so scaling Z extends beam smoothly!
    bm_r = bmesh.new()
    bmesh.ops.create_cone(bm_r, cap_ends=True, segments=16, radius1=0.032, radius2=0.032, depth=1.0)
    for v in bm_r.verts:
        v.co.z += 0.5
    me_ri = bpy.data.meshes.new(f"InRay_{k}"); bm_r.to_mesh(me_ri)
    ob_ri = bpy.data.objects.new(f"InRay_{k}", me_ri); sc.collection.objects.link(ob_ri)
    for p in me_ri.polygons:
        p.use_smooth = True
    ob_ri.data.materials.append(mr)
    v_in = Vector(p_out[k]) - Vector(p_in)
    ob_ri.location = Vector(p_in)
    ob_ri.rotation_euler = v_in.to_track_quat("Z", "Y").to_euler()
    ob_ri.scale = (0.72, 0.72, v_in.length)

    me_ro = bpy.data.meshes.new(f"OutRay_{k}"); bm_r.to_mesh(me_ro); bm_r.free()
    ob_ro = bpy.data.objects.new(f"OutRay_{k}", me_ro); sc.collection.objects.link(ob_ro)
    for p in me_ro.polygons:
        p.use_smooth = True
    ob_ro.data.materials.append(mr)
    v_out = Vector(p_gem[k]) - Vector(p_out[k])
    ob_ro.location = Vector(p_out[k])
    ob_ro.rotation_euler = v_out.to_track_quat("Z", "Y").to_euler()
    ob_ro.scale = (1.0, 1.0, 0.001)

    ray_in_obs.append((ob_ri, v_in.length))
    ray_out_obs.append((ob_ro, v_out.length))
    ray_bsdfs.append(br)

    # Faceted 3D Gemstone Octahedron Diamond Bell at p_gem[k] (pure bmesh!)
    bm_g = bmesh.new()
    r_g = 0.165
    v_t = bm_g.verts.new((0, 0, r_g * 1.15))
    v_b = bm_g.verts.new((0, 0, -r_g * 1.15))
    eq = [bm_g.verts.new((r_g * math.cos(j * math.pi / 3), r_g * math.sin(j * math.pi / 3), 0.0)) for j in range(6)]
    for j in range(6):
        j2 = (j + 1) % 6
        bm_g.faces.new((eq[j], eq[j2], v_t))
        bm_g.faces.new((eq[j2], eq[j], v_b))
    me_g = bpy.data.meshes.new(f"Gem_{k}"); bm_g.to_mesh(me_g); bm_g.free()
    ob_g = bpy.data.objects.new(f"Gem_{k}", me_g); sc.collection.objects.link(ob_g)
    ob_g.location = tuple(float(c) for c in p_gem[k])

    mg = bpy.data.materials.new(f"GemMat_{k}")
    mg.use_nodes = True
    bg_m = mg.node_tree.nodes["Principled BSDF"]
    bg_m.inputs["Base Color"].default_value = (*col, 1.0)
    bg_m.inputs["Metallic"].default_value = 0.16
    bg_m.inputs["Roughness"].default_value = 0.05
    bg_m.inputs["Transmission Weight"].default_value = 0.24
    bg_m.inputs["Coat Weight"].default_value = 1.0
    bg_m.inputs["Emission Color"].default_value = (*col, 1.0)
    bg_m.inputs["Emission Strength"].default_value = 0.25
    ob_g.data.materials.append(mg)

    # Brushed-gold halo ring circling each floating gemstone bell
    bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.012, major_segments=48, minor_segments=14, location=tuple(float(c) for c in p_gem[k]))
    hr = bpy.context.active_object; hr.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); hr.data.materials.append(m_gold)

    gem_obs.append(ob_g)
    gem_bsdfs.append(bg_m)

# Multi-Colored Rainbow Optical Sparks Cloud (280 spheres with per-point RGB!)
m_sp = bpy.data.materials.new("RainbowSparks")
m_sp.use_nodes = True
sn, sl = m_sp.node_tree.nodes, m_sp.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Emission Strength"].default_value = 5.2
na_sc = sn.new("ShaderNodeAttribute"); na_sc.attribute_name = "col"
sl.new(na_sc.outputs["Color"], sbs.inputs["Base Color"])
sl.new(na_sc.outputs["Color"], sbs.inputs["Emission Color"])

me_s = bpy.data.meshes.new("SparksCloud")
me_s.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
me_s.attributes.new("rad", "FLOAT", "POINT")
me_s.attributes.new("col", "FLOAT_COLOR", "POINT")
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

sp_rgba = np.ones((sp_pos.shape[1], 4), dtype=np.float32)
sp_rgba[:, :3] = sp_rgb
me_s.attributes["col"].data.foreach_set("color", sp_rgba.ravel())

for f in frame_list:
    sc.frame_set(f)
    bpr.inputs["Emission Strength"].default_value = float(prism_glow[f]) * 0.42
    for k in range(N_RAYS):
        pr = float(ray_prog[f, k])
        em = float(ray_emit[f, k])
        ob_ri, len_in = ray_in_obs[k]
        ob_ro, len_out = ray_out_obs[k]
        if pr > 0.005:
            ob_ri.hide_render = False
            ob_ro.hide_render = False
            ob_ri.scale = (0.72, 0.72, len_in * min(1.0, pr * 2.2))
            ob_ro.scale = (1.0, 1.0, max(0.002, len_out * pr))
            ray_bsdfs[k].inputs["Emission Strength"].default_value = em
        else:
            ob_ri.hide_render = True
            ob_ro.hide_render = True
            ray_bsdfs[k].inputs["Emission Strength"].default_value = 0.0

        gem_obs[k].rotation_euler = (0.25, 0.0, float(gem_spin[f, k]))
        gem_bsdfs[k].inputs["Emission Strength"].default_value = float(gem_glow[f, k])

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
