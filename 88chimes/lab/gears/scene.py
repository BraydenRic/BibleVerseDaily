"""Blender 4.5 Cycles OptiX scene for gears/ — 10 Precision-Meshing 3D Clockwork Gears & Golden Iris Vault!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import colorsys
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
mod_val = float(d["mod"])
n_teeth = d["n_teeth"]
rp = d["rp"]
gx = d["gx"]
gz = d["gz"]
gear_ang = d["gear_ang"]
gear_glow = d["gear_glow"]
iris_open = d["iris_open"]
core_glow = d["core_glow"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(gear_ang)
N_GEARS = len(n_teeth)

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

# Velvety gunmetal-obsidian vault background + crisp studio HDRI
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.005, 0.006, 0.014, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.62
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Luxury front-facing Swiss vault macro framing — entire 10-gear constellation cleanly framed below HUD!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.85, 0.72)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.56)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",   (3.8, -5.5, 4.6), 240.0, 3.2, (1.00, 0.94, 0.82)),
    ("Front", (0.0, -7.2, 0.6), 185.0, 4.5, (1.00, 0.92, 0.78)),
    ("RimL",  (-5.0, -2.5, 2.2), 165.0, 3.0, (0.44, 0.84, 1.00)),
    ("RimR",  (5.0, -2.5, -2.6), 165.0, 2.8, (1.00, 0.72, 0.34)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

m_gold = bpy.data.materials.new("VaultGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.96, 0.78, 0.38, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

m_dark = bpy.data.materials.new("VaultGunmetal")
m_dark.use_nodes = True
bd = m_dark.node_tree.nodes["Principled BSDF"]
bd.inputs["Base Color"].default_value = (0.045, 0.052, 0.072, 1.0)
bd.inputs["Metallic"].default_value = 0.88
bd.inputs["Roughness"].default_value = 0.24

# Outer sculpted brushed-gold gallery bezel & recessed gunmetal vault backplate!
bpy.ops.mesh.primitive_torus_add(major_radius=2.08, minor_radius=0.055, major_segments=120, minor_segments=22, location=(0, 0.08, 0))
ob_r1 = bpy.context.active_object; ob_r1.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_r1.data.materials.append(m_gold)
bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.05, depth=0.12, location=(0, 0.28, 0))
ob_bp = bpy.context.active_object; ob_bp.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_bp.data.materials.append(m_dark)

# Central Vault Collar Ring surrounding the 6 Iris Blades (radius = 0.62!)
bpy.ops.mesh.primitive_torus_add(major_radius=0.64, minor_radius=0.046, major_segments=96, minor_segments=20, location=(0, -0.08, 0))
ob_vr = bpy.context.active_object; ob_vr.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth(); ob_vr.data.materials.append(m_gold)


def build_gear_mesh(name, z_teeth, r_pitch, thick=0.14):
    """Pure bmesh 3D beveled precision toothed gear lying in the XZ plane (rotating around Y!)."""
    bm = bmesh.new()
    r_add = r_pitch + 0.78 * mod_val
    r_ded = r_pitch - 0.92 * mod_val
    r_hub = r_ded * 0.42
    # 4 angular vertices per tooth: root_L, tip_L, tip_R, root_R
    pts_outer = []
    pts_inner = []
    step = 2.0 * math.pi / z_teeth
    for k in range(z_teeth):
        a0 = k * step
        for da, rr in [
            (-0.34 * step, r_ded),
            (-0.16 * step, r_add),
            (+0.16 * step, r_add),
            (+0.34 * step, r_ded),
        ]:
            ang = a0 + da
            pts_outer.append((rr * math.cos(ang), rr * math.sin(ang)))
            pts_inner.append((r_hub * math.cos(ang), r_hub * math.sin(ang)))

    n_v = len(pts_outer)
    vf_o = [bm.verts.new((x, -thick * 0.5, z)) for x, z in pts_outer]
    vb_o = [bm.verts.new((x, +thick * 0.5, z)) for x, z in pts_outer]
    vf_i = [bm.verts.new((x, -thick * 0.5, z)) for x, z in pts_inner]
    vb_i = [bm.verts.new((x, +thick * 0.5, z)) for x, z in pts_inner]

    for j in range(n_v):
        j2 = (j + 1) % n_v
        bm.faces.new((vf_i[j], vf_o[j], vf_o[j2], vf_i[j2]))   # Front ring face
        bm.faces.new((vb_o[j], vb_i[j], vb_i[j2], vb_o[j2]))   # Back ring face
        bm.faces.new((vf_o[j], vb_o[j], vb_o[j2], vf_o[j2]))   # Outer tooth wall
        bm.faces.new((vb_i[j], vf_i[j], vf_i[j2], vb_i[j2]))   # Inner hub wall

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return me


# 10 Jewel-Accented Brushed-Gold Clockwork Gears!
gear_roots = []
gear_bsdfs = []
for i in range(N_GEARS):
    root = bpy.data.objects.new(f"GearRoot_{i}", None)
    sc.collection.objects.link(root)
    root.location = (float(gx[i]), 0.02, float(gz[i]))

    me_g = build_gear_mesh(f"GearMesh_{i}", int(n_teeth[i]), float(rp[i]), thick=0.14)
    ob_g = bpy.data.objects.new(f"Gear_{i}", me_g)
    sc.collection.objects.link(ob_g)
    ob_g.parent = root
    ob_g.data.materials.append(m_gold)

    # Glowing jewel core center cap inside each gear hub (lights up vividly when that gear engages!)
    hue = (0.04 + 0.88 * (i / max(1, N_GEARS - 1))) % 1.0
    rc, gc, bc = colorsys.hsv_to_rgb(hue, 0.82, 0.98)
    mj = bpy.data.materials.new(f"GearGem_{i}")
    mj.use_nodes = True
    bj = mj.node_tree.nodes["Principled BSDF"]
    bj.inputs["Base Color"].default_value = (rc, gc, bc, 1.0)
    bj.inputs["Metallic"].default_value = 0.16
    bj.inputs["Roughness"].default_value = 0.06
    bj.inputs["Coat Weight"].default_value = 1.0
    bj.inputs["Emission Color"].default_value = (rc, gc, bc, 1.0)
    bj.inputs["Emission Strength"].default_value = 0.12

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=float(rp[i]) * 0.34, depth=0.18, location=(0, 0, 0))
    hub = bpy.context.active_object; hub.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.shade_smooth()
    hub.data.materials.append(mj); hub.parent = root

    gear_roots.append(root)
    gear_bsdfs.append(bj)

# 6 Central Vault Iris Shutter Blades (slide cleanly radially outward at T_UNLOCK!)
iris_blades = []
for k in range(6):
    ang = k * (math.pi / 3.0)
    bm_b = bmesh.new()
    # Pie-wedge blade covering 60 degrees with crisp gold bevel!
    r_bl = 0.61
    v0 = bm_b.verts.new((0.0, -0.05, 0.0))
    v1 = bm_b.verts.new((r_bl * math.cos(ang - 0.51), -0.05, r_bl * math.sin(ang - 0.51)))
    v2 = bm_b.verts.new((r_bl * math.cos(ang + 0.51), -0.05, r_bl * math.sin(ang + 0.51)))
    v0b = bm_b.verts.new((0.0, 0.05, 0.0))
    v1b = bm_b.verts.new((r_bl * math.cos(ang - 0.51), 0.05, r_bl * math.sin(ang - 0.51)))
    v2b = bm_b.verts.new((r_bl * math.cos(ang + 0.51), 0.05, r_bl * math.sin(ang + 0.51)))
    bm_b.faces.new((v0, v1, v2))
    bm_b.faces.new((v0b, v2b, v1b))
    bm_b.faces.new((v0, v0b, v1b, v1))
    bm_b.faces.new((v1, v1b, v2b, v2))
    bm_b.faces.new((v2, v2b, v0b, v0))
    me_bl = bpy.data.meshes.new(f"Iris_{k}"); bm_b.to_mesh(me_bl); bm_b.free()
    ob_bl = bpy.data.objects.new(f"Iris_{k}", me_bl); sc.collection.objects.link(ob_bl)
    ob_bl.location = (0.0, -0.05, 0.0)
    ob_bl.data.materials.append(m_dark if k % 2 == 0 else m_gold)
    iris_blades.append((ob_bl, ang))

# Hidden Blazing Diamond Star Core behind the Iris Vault!
m_core = bpy.data.materials.new("DiamondCore")
m_core.use_nodes = True
b_core = m_core.node_tree.nodes["Principled BSDF"]
b_core.inputs["Base Color"].default_value = (0.72, 0.94, 1.00, 1.0)
b_core.inputs["Roughness"].default_value = 0.02
b_core.inputs["Coat Weight"].default_value = 1.0
b_core.inputs["Emission Color"].default_value = (0.68, 0.92, 1.00, 1.0)
b_core.inputs["Emission Strength"].default_value = 0.0

bm_d = bmesh.new()
bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=0.40)
me_d = bpy.data.meshes.new("CoreDiamond"); bm_d.to_mesh(me_d); bm_d.free()
ob_core = bpy.data.objects.new("CoreDiamond", me_d); sc.collection.objects.link(ob_core)
ob_core.location = (0.0, 0.14, 0.0)
ob_core.data.materials.append(m_core)

# Treasure Sparks Cloud (240 golden spheres!)
m_sp = bpy.data.materials.new("VaultSparks")
m_sp.use_nodes = True
bsp = m_sp.node_tree.nodes["Principled BSDF"]
bsp.inputs["Base Color"].default_value = (1.00, 0.88, 0.44, 1.0)
bsp.inputs["Emission Color"].default_value = (1.00, 0.86, 0.38, 1.0)
bsp.inputs["Emission Strength"].default_value = 5.5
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
    for i in range(N_GEARS):
        # Rotate cleanly around Y axis (XZ plane gear face!)
        gear_roots[i].rotation_euler = (0.0, -float(gear_ang[f, i]), 0.0)
        gear_bsdfs[i].inputs["Emission Strength"].default_value = 0.10 + 1.85 * float(gear_glow[f, i])

    op = float(iris_open[f])
    for ob_bl, ang in iris_blades:
        slide = 0.56 * op
        ob_bl.location = (slide * math.cos(ang), -0.05 + 0.04 * op, slide * math.sin(ang))
        sc_bl = max(0.01, 1.0 - 0.82 * op)
        ob_bl.scale = (sc_bl, 1.0, sc_bl)

    cg = float(core_glow[f])
    b_core.inputs["Emission Strength"].default_value = 5.2 * cg
    ob_core.scale = (0.45 + 0.65 * op, 0.45 + 0.65 * op, 0.45 + 0.65 * op)
    ob_core.rotation_euler = (f * 0.03, f * 0.04, f * 0.02)

    me_s.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    me_s.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    me_s.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
