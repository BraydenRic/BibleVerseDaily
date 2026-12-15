"""Blender 4.5 Cycles OptiX scene for clair/ — Moonlit Mirror Pond & Glowing Crystal Ripples!

    blender -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <scale_pct> <spp> <frames>
"""
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sim_path, out_dir = argv[0], Path(argv[1])
scale_pct, spp = int(argv[2]), int(argv[3])
frames_arg = argv[4]
out_dir.mkdir(parents=True, exist_ok=True)

d = np.load(sim_path)
drop_pos = d["drop_pos"]
drop_scale = d["drop_scale"]
rip_xy = d["rip_xy"]
rip_rad = d["rip_rad"]
rip_emit = d["rip_emit"]
rip_vis = d["rip_vis"]
sp_pos = d["sp_pos"]
sp_rad = d["sp_rad"]
TOTAL = len(drop_pos)
N_EV = drop_pos.shape[1]
N_RIP = rip_rad.shape[1]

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

# Deep velvety midnight-indigo sky + soft studio reflections
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.004, 0.008, 0.020, 1.0)
w_bg.inputs["Strength"].default_value = 0.85
w_hdri = wn.new("ShaderNodeTexEnvironment")
hdri_path = str(Path(sim_path).parent / "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    w_hdri.image = bpy.data.images.load(hdri_path)
w_bg_refl = wn.new("ShaderNodeBackground")
w_bg_refl.inputs["Strength"].default_value = 0.42
wl.new(w_hdri.outputs["Color"], w_bg_refl.inputs["Color"])
w_lp = wn.new("ShaderNodeLightPath")
w_mix = wn.new("ShaderNodeMixShader")
wl.new(w_lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
wl.new(w_bg_refl.outputs["Background"], w_mix.inputs[1])
wl.new(w_bg.outputs["Background"], w_mix.inputs[2])
wl.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

# Elevated 36° Moonlit Mirror Pond angle showing raindrops falling + circular gold basin + reflected moon!
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -8.95, 5.55)
cam_ob.rotation_euler = (Vector((0.0, 0.0, 0.52)) - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam_ob

for name, loc, energy, size, col in [
    ("Key",  (3.5, -4.5, 6.2), 185.0, 3.0, (0.85, 0.92, 1.00)),
    ("RimL", (-4.8, 3.0, 4.5), 145.0, 3.0, (0.45, 0.72, 1.00)),
    ("RimR", (4.5,  3.2, 4.0), 135.0, 2.8, (1.00, 0.86, 0.56)),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo.visible_glossy = False

# Antique Brushed-Gold Circular Pond Basin Rim (radius = 2.15!) + Dark Liquid Mirror Water Surface!
m_gold = bpy.data.materials.new("MoonGold")
m_gold.use_nodes = True
bg = m_gold.node_tree.nodes["Principled BSDF"]
bg.inputs["Base Color"].default_value = (0.95, 0.79, 0.44, 1.0)
bg.inputs["Metallic"].default_value = 0.96
bg.inputs["Roughness"].default_value = 0.16

for r_maj, r_min, zp in [(2.16, 0.048, 0.02), (2.26, 0.020, -0.02)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r_maj, minor_radius=r_min, major_segments=128, minor_segments=24, location=(0, 0, zp))
    ob = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob.data.materials.append(m_gold)

# Finite Circular Dark-Sapphire Liquid Mirror Pond Disc (ZERO gray horizon band!)
bpy.ops.mesh.primitive_cylinder_add(vertices=120, radius=2.14, depth=0.10, location=(0.0, 0.0, -0.05))
pond = bpy.context.active_object; bpy.ops.object.shade_smooth()
m_water = bpy.data.materials.new("MoonWater")
m_water.use_nodes = True
bw = m_water.node_tree.nodes["Principled BSDF"]
bw.inputs["Base Color"].default_value = (0.004, 0.008, 0.024, 1.0)
bw.inputs["Metallic"].default_value = 0.18
bw.inputs["Roughness"].default_value = 0.06
bw.inputs["Coat Weight"].default_value = 0.55
bw.inputs["Specular IOR Level"].default_value = 0.28
pond.data.materials.append(m_water)

# Radiant Champagne-Silver Full Moon floating serenely behind the pond, cleanly below top HUD!
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=0.40, location=(0.0, 2.35, 1.05))
moon = bpy.context.active_object; bpy.ops.object.shade_smooth()
m_moon = bpy.data.materials.new("FullMoon")
m_moon.use_nodes = True
bm = m_moon.node_tree.nodes["Principled BSDF"]
bm.inputs["Base Color"].default_value = (1.00, 0.94, 0.80, 1.0)
bm.inputs["Roughness"].default_value = 0.25
bm.inputs["Emission Color"].default_value = (1.00, 0.92, 0.74, 1.0)
bm.inputs["Emission Strength"].default_value = 2.4
moon.data.materials.append(m_moon)

# 15 Falling Luminous Teardrop Crystal Raindrops (elongated silver-gold teardrops!)
m_drop = bpy.data.materials.new("MoonDrop")
m_drop.use_nodes = True
bd = m_drop.node_tree.nodes["Principled BSDF"]
bd.inputs["Base Color"].default_value = (0.82, 0.94, 1.00, 1.0)
bd.inputs["Roughness"].default_value = 0.04
bd.inputs["Coat Weight"].default_value = 1.0
bd.inputs["Emission Color"].default_value = (0.78, 0.92, 1.00, 1.0)
bd.inputs["Emission Strength"].default_value = 4.2

drop_objs = []
for k in range(N_EV):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.062, location=(0, 0, -9))
    ob = bpy.context.active_object; bpy.ops.object.shade_smooth(); ob.data.materials.append(m_drop)
    drop_objs.append(ob)

# 30 Concentric Expanding Glowing Water Ripple Torus Rings!
rip_objs = []
rip_bsdfs = []
for ri in range(N_RIP):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.014, major_segments=64, minor_segments=10, location=(0, 0, 0.012))
    ob = bpy.context.active_object; bpy.ops.object.shade_smooth()
    is_gold = (ri % 2 == 0)
    col = (1.00, 0.88, 0.56) if is_gold else (0.52, 0.84, 1.00)
    m = bpy.data.materials.new(f"RipMat_{ri}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Emission Color"].default_value = (*col, 1.0)
    b.inputs["Emission Strength"].default_value = 0.0
    ob.data.materials.append(m)
    rip_objs.append(ob)
    rip_bsdfs.append(b)

# Moonlit Water Splash Droplets GN Cloud!
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(0, 0, 0))
sp_proto = bpy.context.active_object; bpy.ops.object.shade_smooth(); sc.collection.objects.unlink(sp_proto)
sp_proto.data.materials.append(m_drop)

sp_me = bpy.data.meshes.new("SplashCloud")
sp_me.from_pydata([(0.0, 0.0, -9.0)] * sp_pos.shape[1], [], [])
sp_me.attributes.new("rad", "FLOAT", "POINT")
sp_ob = bpy.data.objects.new("SplashCloud", sp_me)
sc.collection.objects.link(sp_ob)
sm = sp_ob.modifiers.new("GN", "NODES")
snt = bpy.data.node_groups.new("SplashGN", "GeometryNodeTree")
sm.node_group = snt
snt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
snt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
si, so = snt.nodes.new("NodeGroupInput"), snt.nodes.new("NodeGroupOutput")
sm2p = snt.nodes.new("GeometryNodeMeshToPoints")
soi = snt.nodes.new("GeometryNodeObjectInfo"); soi.inputs["Object"].default_value = sp_proto
sra = snt.nodes.new("GeometryNodeInputNamedAttribute"); sra.data_type = "FLOAT"; sra.inputs["Name"].default_value = "rad"
siop = snt.nodes.new("GeometryNodeInstanceOnPoints")
snt.links.new(si.outputs[0], sm2p.inputs["Mesh"])
snt.links.new(sm2p.outputs["Points"], siop.inputs["Points"])
snt.links.new(soi.outputs["Geometry"], siop.inputs["Instance"])
snt.links.new(sra.outputs["Attribute"], siop.inputs["Scale"])
snt.links.new(siop.outputs["Instances"], so.inputs[0])


for f in frame_list:
    # Subtle serene moon breathing glow
    bm.inputs["Emission Strength"].default_value = 2.1 + 0.45 * math.sin(2.0 * math.pi * (f / TOTAL))

    for k in range(N_EV):
        sc_d = float(drop_scale[f, k])
        if sc_d < 0.01:
            drop_objs[k].hide_render = True
        else:
            drop_objs[k].hide_render = False
            drop_objs[k].location = tuple(float(v) for v in drop_pos[f, k])
            drop_objs[k].scale = (sc_d * 0.85, sc_d * 0.85, sc_d * 2.25)   # sleek elongated falling raindrop!

    for ri in range(N_RIP):
        if float(rip_vis[f, ri]) < 0.5:
            rip_objs[ri].hide_render = True
        else:
            rad = float(rip_rad[f, ri])
            px, py = float(rip_xy[ri, 0]), float(rip_xy[ri, 1])
            # Clamp ripple neatly inside the circular gold pond basin!
            max_r_in = max(0.12, 2.08 - math.hypot(px, py))
            r_use = min(rad, max_r_in)
            edge_fade = max(0.0, min(1.0, (max_r_in - rad + 0.25) / 0.25))
            if edge_fade < 0.04:
                rip_objs[ri].hide_render = True
            else:
                rip_objs[ri].hide_render = False
                rip_objs[ri].location = (px, py, 0.012)
                rip_objs[ri].scale = (r_use, r_use, 1.0)
                rip_bsdfs[ri].inputs["Emission Strength"].default_value = float(rip_emit[f, ri]) * edge_fade

    sp_me.vertices.foreach_set("co", sp_pos[f].astype(np.float32).ravel())
    sp_me.attributes["rad"].data.foreach_set("value", sp_rad[f].astype(np.float32))
    sp_me.update()

    sc.render.filepath = str(out_dir / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
