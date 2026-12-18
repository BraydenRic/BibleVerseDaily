r"""Photoreal Cycles OptiX Scene for `magnet_escalation_3d`
("50 -> 250 -> 1000 Magnet Power", 21.0s @ 60fps = 1,260 frames, @kawaken_3dcg warm studio look!).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|final> <frames:all|auto|0-N> [spp]
"""
from __future__ import annotations

import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu  # noqa: E402


def parse_cli():
    argv = sys.argv[sys.argv.index("--") + 1:]
    sim_path = argv[0]
    out_dir = argv[1]
    mode = argv[2].lower() if len(argv) > 2 else "final"
    frames_spec = argv[3] if len(argv) > 3 else "auto"
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


def hex_lin(h: str):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def main():
    sim_path, out_dir, mode, frames_spec, spp_arg = parse_cli()
    os.makedirs(out_dir, exist_ok=True)
    sim = np.load(sim_path)
    fps = int(sim["fps"])
    total_fr = int(sim["total_frames"])
    r_ball = float(sim["r_ball"])
    mag_r = float(sim["mag_r"])
    mag_h = float(sim["mag_h"])
    mag_tilt = float(sim["mag_tilt"])
    ball_pos = sim["ball_pos"]
    mag_pos = sim["mag_pos"]
    hero_stills = sim["hero_stills"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cycles_gpu.enable(sc)
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.cycles.samples = spp_arg if spp_arg is not None else (64 if mode == "still" else 48)
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    # Warm studio cyclorama world (exact warm caramel-tan matching @kawaken_3dcg!)
    w = bpy.data.worlds.new("StudioWorld")
    sc.world = w
    w.use_nodes = True
    wn = w.node_tree.nodes
    wn["Background"].inputs["Color"].default_value = (*hex_lin("#D8A878"), 1.0)
    wn["Background"].inputs["Strength"].default_value = 0.85

    # Seamless curved studio cyclorama sweep (zero horizon seam!)
    import bmesh
    bm_c = bmesh.new()
    prof_pts = [(-9.0, 0.0), (2.2, 0.0)]
    for i in range(1, 21):
        ang = -0.5 * math.pi + (0.5 * math.pi) * (i / 20.0)
        prof_pts.append((2.2 + 3.2 * math.cos(ang), 3.2 + 3.2 * math.sin(ang)))
    prof_pts.append((5.4, 14.0))
    rows = []
    for yv, zv in prof_pts:
        rows.append((bm_c.verts.new((-12.0, yv, zv)), bm_c.verts.new((12.0, yv, zv))))
    for i in range(len(rows) - 1):
        bm_c.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    me_c = bpy.data.meshes.new("Cyclorama")
    bm_c.to_mesh(me_c); bm_c.free()
    for p in me_c.polygons:
        p.use_smooth = True
    floor = bpy.data.objects.new("Cyclorama", me_c)
    sc.collection.objects.link(floor)
    m_floor = bpy.data.materials.new("WarmStudioFloor")
    m_floor.use_nodes = True
    fb = m_floor.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value = (*hex_lin("#C89464"), 1.0)
    fb.inputs["Roughness"].default_value = 0.84
    if "Specular IOR Level" in fb.inputs:
        fb.inputs["Specular IOR Level"].default_value = 0.18
    floor.data.materials.append(m_floor)

    # Studio 3-point softbox lighting for ultra-crisp chrome reflections & soft tabletop shadows
    def add_area(name, loc, target, energy, sx, sy, col_hex="#FFF6EB"):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = hex_lin(col_hex)
        ob = bpy.data.objects.new(name, ld)
        ob.location = loc
        direction = Vector(target) - Vector(loc)
        ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(ob)

    add_area("KeySoftbox", (-4.2, -3.8, 5.2), (0.15, 0.0, 0.5), 1050.0, 3.8, 3.8, "#FFF8EE")
    add_area("FillWarm",   (4.8, -2.5, 3.0),  (0.15, 0.0, 0.4), 340.0,  4.8, 3.4, "#FFE4C6")
    add_area("RimCrisp",   (0.5, 3.8, 4.4),   (0.15, 0.0, 0.6), 680.0,  3.4, 2.2, "#F4F8FF")

    # Camera: crisp elevated 3/4 product-film perspective keeping ENTIRE grid & lifted swarm 100% in frame!
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 64.0
    cam_d.dof.use_dof = False
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.30, -6.10, 3.65)
    cam.rotation_euler = (Vector((0.20, 0.0, 0.72)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam

    # Brushed neodymium cylinder magnet + matte walnut-bronze wand rod (parented!)
    mag_root = bpy.data.objects.new("MagRoot", None)
    mag_root.rotation_euler = (0.0, mag_tilt, 0.0)
    sc.collection.objects.link(mag_root)

    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=mag_r, depth=mag_h, location=(0.0, 0.0, 0.0))
    cyl = bpy.context.object
    cyl.name = "NeodymiumMagnet"
    bpy.ops.object.modifier_add(type="BEVEL")
    cyl.modifiers["Bevel"].width = 0.012
    cyl.modifiers["Bevel"].segments = 3
    bpy.ops.object.shade_smooth()
    m_mag = bpy.data.materials.new("BrushedNeodymium")
    m_mag.use_nodes = True
    mb = m_mag.node_tree.nodes["Principled BSDF"]
    mb.inputs["Base Color"].default_value = (*hex_lin("#CFD6DE"), 1.0)
    mb.inputs["Metallic"].default_value = 1.0
    mb.inputs["Roughness"].default_value = 0.16
    if "Anisotropic" in mb.inputs:
        mb.inputs["Anisotropic"].default_value = 0.55
    cyl.data.materials.append(m_mag)
    cyl.parent = mag_root

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.042, depth=3.6, location=(0.0, 0.0, 0.5 * mag_h + 1.8))
    rod = bpy.context.object
    rod.name = "MagnetWand"
    bpy.ops.object.shade_smooth()
    m_rod = bpy.data.materials.new("WalnutWand")
    m_rod.use_nodes = True
    rb = m_rod.node_tree.nodes["Principled BSDF"]
    rb.inputs["Base Color"].default_value = (*hex_lin("#4B2A1A"), 1.0)
    rb.inputs["Metallic"].default_value = 0.35
    rb.inputs["Roughness"].default_value = 0.32
    rod.data.materials.append(m_rod)
    rod.parent = mag_root

    # 968 glossy dark-gunmetal chrome steel spheres via GeometryNodeInstanceOnPoints (TRUE smooth mesh spheres, ZERO point-cloud artifacts!)
    m_steel = bpy.data.materials.new("GunmetalSteelBalls")
    m_steel.use_nodes = True
    sb = m_steel.node_tree.nodes["Principled BSDF"]
    sb.inputs["Base Color"].default_value = (*hex_lin("#262A30"), 1.0)
    sb.inputs["Metallic"].default_value = 0.96
    sb.inputs["Roughness"].default_value = 0.16
    sb.inputs["Coat Weight"].default_value = 0.55
    sb.inputs["Coat Roughness"].default_value = 0.06

    mesh = bpy.data.meshes.new("SteelBallsMesh")
    obj = bpy.data.objects.new("SteelBalls", mesh)
    sc.collection.objects.link(obj)
    ng = bpy.data.node_groups.new("BallsInst", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    ico = ng.nodes.new("GeometryNodeMeshUVSphere")
    ico.inputs["Segments"].default_value = 18
    ico.inputs["Rings"].default_value = 12
    ico.inputs["Radius"].default_value = float(r_ball)
    ss = ng.nodes.new("GeometryNodeSetShadeSmooth")
    sm = ng.nodes.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = m_steel
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(ico.outputs["Mesh"], ss.inputs["Geometry"])
    ng.links.new(ss.outputs["Geometry"], sm.inputs["Geometry"])
    ng.links.new(gi.outputs[0], iop.inputs["Points"])
    ng.links.new(sm.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(iop.outputs["Instances"], go.inputs[0])
    obj.modifiers.new("Pts", "NODES").node_group = ng

    n_balls = ball_pos.shape[1]
    mesh.vertices.add(n_balls)

    # Frame selection
    s = frames_spec.strip().lower()
    if s in ("hero", "stills") or (s == "auto" and mode == "still"):
        frames = [int(f) for f in hero_stills if 0 <= int(f) < total_fr]
    elif s in ("all", "auto"):
        frames = list(range(total_fr))
    else:
        frames = []
        for part in s.split(","):
            if "-" in part:
                a, b = part.split("-", 1)
                frames.extend(range(int(a), int(b) + 1))
            else:
                frames.append(int(part))

    t_all = time.time()
    for idx_f, fr in enumerate(frames):
        fname = f"still_{idx_f+1:02d}_f{fr:04d}.png" if mode == "still" else f"f_{fr:04d}.png"
        out_p = os.path.join(out_dir, fname)
        if mode != "still" and os.path.exists(out_p) and os.path.getsize(out_p) > 20000:
            continue
        mag_root.location = tuple(float(v) for v in mag_pos[fr])
        mesh.vertices.foreach_set("co", ball_pos[fr].ravel())
        mesh.update()
        t0 = time.time()
        sc.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"rendered {fname} in {time.time()-t0:.2f}s", flush=True)

    print(f"DONE {len(frames)} frames in {time.time()-t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
