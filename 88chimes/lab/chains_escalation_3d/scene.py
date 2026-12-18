r"""Photoreal Cycles OptiX Scene for `chains_escalation_3d` (reads PBD `sim.npz`)
("18 Chains -> 100 Chains -> 320 Chains", 21.0s @ 60fps = 1,260 frames, weathered rustic oak + 24k solid gold!).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|final> <frames:all|auto|0-N> [spp]
"""
from __future__ import annotations

import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu  # noqa: E402


def hex_lin(h: str):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def make_plank_wood_material(name: str, base_hex: str, dark_hex: str, seed_off: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]

    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed_off * 3.7, seed_off * 1.9, 0.0)
    mp.inputs["Scale"].default_value = (1.1, 16.5, 1.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    wv = N.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 1.7
    wv.inputs["Distortion"].default_value = 9.5
    wv.inputs["Detail"].default_value = 8.0
    wv.inputs["Detail Scale"].default_value = 2.4
    L.new(mp.outputs["Vector"], wv.inputs["Vector"])

    ns = N.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 24.0
    ns.inputs["Detail"].default_value = 10.0
    ns.inputs["Roughness"].default_value = 0.72
    L.new(mp.outputs["Vector"], ns.inputs["Vector"])

    mix_f = N.new("ShaderNodeMath"); mix_f.operation = "MULTIPLY_ADD"
    mix_f.inputs[1].default_value = 0.65
    L.new(wv.outputs["Fac"], mix_f.inputs[0])
    L.new(ns.outputs["Fac"], mix_f.inputs[2])

    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.25
    cr.color_ramp.elements[0].color = (*hex_lin(dark_hex), 1.0)
    cr.color_ramp.elements[1].position = 0.92
    cr.color_ramp.elements[1].color = (*hex_lin(base_hex), 1.0)
    L.new(mix_f.outputs["Value"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], bs.inputs["Base Color"])

    mr = N.new("ShaderNodeMapRange"); mr.clamp = True
    mr.inputs["From Min"].default_value = 0.2
    mr.inputs["From Max"].default_value = 0.9
    mr.inputs["To Min"].default_value = 0.44
    mr.inputs["To Max"].default_value = 0.85
    L.new(ns.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])

    bmp = N.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.42
    bmp.inputs["Distance"].default_value = 0.008
    L.new(mix_f.outputs["Value"], bmp.inputs["Height"])
    L.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    return mat


def make_gold_material(name: str = "Solid24kGold") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*hex_lin("#FFCA44"), 1.0)
    bs.inputs["Metallic"].default_value = 1.0
    bs.inputs["Roughness"].default_value = 0.09
    bs.inputs["Coat Weight"].default_value = 0.45
    bs.inputs["Coat Roughness"].default_value = 0.03
    return mat


def make_oval_link_mesh(name: str, half_straight: float = 0.025, bend_r: float = 0.022, wire_r: float = 0.0082, n_path: int = 24, n_prof: int = 10) -> bpy.types.Mesh:
    """Watertight solid 24k gold stadium-oval chain link in XZ plane (long axis Z; outer len = 0.110m matching pitch 0.068m!)."""
    pts = []
    n_arc = n_path // 2
    for i in range(n_arc):
        a = math.pi * (i / n_arc)
        pts.append(Vector((bend_r * math.cos(a), 0.0, half_straight + bend_r * math.sin(a))))
    for i in range(n_arc):
        a = math.pi + math.pi * (i / n_arc)
        pts.append(Vector((bend_r * math.cos(a), 0.0, -half_straight + bend_r * math.sin(a))))

    bm = bmesh.new()
    rings = []
    n_tot = len(pts)
    for i in range(n_tot):
        p = pts[i]
        tan = (pts[(i + 1) % n_tot] - pts[(i - 1) % n_tot]).normalized()
        bnorm = Vector((0.0, 1.0, 0.0))
        norm = bnorm.cross(tan).normalized()
        ring = []
        for j in range(n_prof):
            th = 2.0 * math.pi * j / n_prof
            ring.append(bm.verts.new(p + wire_r * (math.cos(th) * norm + math.sin(th) * bnorm)))
        rings.append(ring)

    for i in range(n_tot):
        ni = (i + 1) % n_tot
        for j in range(n_prof):
            nj = (j + 1) % n_prof
            bm.faces.new((rings[i][j], rings[i][nj], rings[ni][nj], rings[ni][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def align_link_matrix(mid: np.ndarray, axis_z: np.ndarray, twist_90: bool) -> Matrix:
    """Build exact 4x4 transform placing link at `mid` with local Z along `axis_z` & clean 90-deg alternation!"""
    z = Vector((float(axis_z[0]), float(axis_z[1]), float(axis_z[2]))).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(z.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    x = ref.cross(z).normalized()
    y = z.cross(x).normalized()
    if twist_90:
        x, y = y, -x
    m = Matrix((
        (x.x, y.x, z.x, float(mid[0])),
        (x.y, y.y, z.y, float(mid[1])),
        (x.z, y.z, z.z, float(mid[2])),
        (0.0, 0.0, 0.0, 1.0),
    ))
    return m


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    sim_path, out_dir = argv[0], argv[1]
    mode = argv[2].lower() if len(argv) > 2 else "final"
    frames_spec = argv[3] if len(argv) > 3 else "auto"
    spp = int(argv[4]) if len(argv) > 4 else (64 if mode == "still" else 48)
    os.makedirs(out_dir, exist_ok=True)

    sim = np.load(sim_path)
    fps = int(sim["fps"])
    total_fr = int(sim["total_frames"])
    link_mid = sim["link_mid"]
    link_dir = sim["link_dir"]
    link_count = sim["link_count"]
    hero_stills = sim["hero_stills"]
    max_links = link_mid.shape[1]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cycles_gpu.enable(sc)
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.glossy_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    # High-contrast studio HDRI sky so 24k gold links glint with crisp bright & dark reflections!
    w = bpy.data.worlds.new("GoldStudioWorld")
    sc.world = w; w.use_nodes = True
    wn, wl = w.node_tree.nodes, w.node_tree.links
    bg = wn["Background"]
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    cr = wn.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.25
    cr.color_ramp.elements[0].color = (*hex_lin("#241C16"), 1.0)
    e1 = cr.color_ramp.elements.new(0.55)
    e1.color = (*hex_lin("#E4D8C0"), 1.0)
    cr.color_ramp.elements[2].position = 0.85
    cr.color_ramp.elements[2].color = (*hex_lin("#FFF9ED"), 1.0)
    wl.new(sep.outputs["Z"], cr.inputs["Fac"])
    wl.new(cr.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.2

    def add_area(name, loc, target, energy, sx, sy, col="#FFFBF4"):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy; ld.shape = "RECTANGLE"; ld.size = sx; ld.size_y = sy
        ld.color = hex_lin(col)
        ob = bpy.data.objects.new(name, ld)
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(ob)

    add_area("KeySoft",  (-2.2, -2.1, 2.8), (0.0, 0.0, 0.14), 560.0, 2.0, 1.8, "#FFF8EA")
    add_area("WarmFill", (2.6, -1.4, 1.6),  (0.0, 0.0, 0.10), 200.0, 2.4, 1.8, "#FFDAA8")
    add_area("BackSpec", (0.2, 2.2, 3.0),   (0.0, 0.0, 0.16), 520.0, 2.6, 1.2, "#F2F7FF")

    # Crisp macro-tabletop 3/4 view matching @kawaken_3dcg!
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 74.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 1.65
    cam_d.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.0, -1.48, 0.82)
    cam.rotation_euler = (Vector((0.0, 0.02, 0.14)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam

    # Visual weathered rustic oak planks (top strictly at z = 0.0!)
    pal = [
        ("#634634", "#281B14"),
        ("#533C2E", "#211712"),
        ("#70523D", "#302118"),
        ("#4B362A", "#1C130E"),
        ("#614738", "#261A13"),
    ]
    plank_w = 0.24
    for pi in range(-7, 15):
        yc = pi * (plank_w + 0.004)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, yc, -0.025))
        pl = bpy.context.object
        pl.scale = (8.0, plank_w, 0.050)
        bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.modifier_add(type="BEVEL")
        pl.modifiers["Bevel"].width = 0.0035
        pl.modifiers["Bevel"].segments = 2
        b_h, d_h = pal[pi % len(pal)]
        pl.data.materials.append(make_plank_wood_material(f"OakM_{pi}", b_h, d_h, pi * 1.13))

    # Pooled 320 instanced 24k solid gold oval links sharing ONE mesh!
    mat_gold = make_gold_material()
    me_link = make_oval_link_mesh("GoldLinkMesh")
    me_link.materials.append(mat_gold)
    link_objs = []
    for k in range(max_links):
        ob = bpy.data.objects.new(f"Link_{k:03d}", me_link)
        ob.hide_render = True
        sc.collection.objects.link(ob)
        link_objs.append(ob)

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
        nl = int(link_count[fr])
        for k in range(max_links):
            ob = link_objs[k]
            if k < nl:
                ob.hide_render = False
                ob.matrix_world = align_link_matrix(link_mid[fr, k], link_dir[fr, k], (k % 2 == 1))
            else:
                ob.hide_render = True
        t0 = time.time()
        sc.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        if mode == "still" or (idx_f % 30 == 0) or idx_f == len(frames) - 1:
            print(f"rendered {fname} (links={nl}) in {time.time()-t0:.2f}s", flush=True)

    print(f"DONE {len(frames)} frames in {time.time()-t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
