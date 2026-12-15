r"""5-second-per-theme Elevated 2.5D Look-Dev Benchmark across our 3 curated palettes:
  1. obsidian_gold      — Honed Obsidian + 18k Champagne Gold + Dual-Shell Amber/Glacier Crystal
  2. travertine_studio  — Sunlit Roman Travertine + Anodized Dark Titanium + Glossy Mineral Ceramics
  3. midnight_jewel     — Deep Midnight Slate + Brushed Platinum + Frosted Glacier/Orchid Jewel Acrylic

Renders a classic, instantly-readable 2D/2.5D hero setup (chamfered C-ring seated in a recessed
stage shadow groove, dual-shell hero crystal marble mid-bounce, 3 glossy ceramic marbles, thin
expanding impact shockwave, micro-sparks) at 1080x1920 @ 48 spp OIDN GPU so we measure BOTH the
massive visual leap over old v1 AND the blazing ~0.7-1.2 s/frame animation budget!

Run (from /mnt/c):
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P 'C:\Users\brays\AppData\Local\Temp\studio_v2\lookdev_2d_themes.py' \
      -- 'C:\Users\brays\AppData\Local\Temp\studio_v2\lookdev_2d_out' 48 < /dev/null
"""
from __future__ import annotations

import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import studio_kit as sk  # noqa: E402
import elevated_2d_kit as e2d  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT_DIR = argv[0]
SPP = int(argv[1]) if len(argv) > 1 else 48
os.makedirs(OUT_DIR, exist_ok=True)


def render_theme(theme_name: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spec = e2d.configure_fast_2d_render(sc, theme_name=theme_name, mode="final", spp=SPP, res=(1080, 1920))
    e2d.setup_2d_stage(
        sc,
        theme_name=theme_name,
        arena_shape="circle",
        arena_radius=1.02,
        stage_y=0.075,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
    )

    m_ring = e2d.mat_anodized_metal_fast(
        f"RingMetal_{theme_name}",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.65,
        radial=True,
    )

    # Outer & inner concentric chamfered 2.5D C-rings (clean hardware look!)
    r_outer = e2d.make_chamfered_c_ring(sc, "OuterRing", 0.96, 1.045, 0.082, gap_deg=34.0, mat=m_ring, y_center=0.015, segs=96, bevel_w=0.010)
    r_outer.rotation_euler = (0.0, math.radians(-22.0), 0.0)

    r_inner = e2d.make_chamfered_c_ring(sc, "InnerRing", 0.68, 0.745, 0.070, gap_deg=42.0, mat=m_ring, y_center=0.018, segs=84, bevel_w=0.008)
    r_inner.rotation_euler = (0.0, math.radians(135.0), 0.0)

    # Hero orbs tailored to theme!
    if theme_name == "travertine_studio":
        # Sunlit matte ceramic aesthetic (Wannerstedt tactile hardware!)
        e2d.make_ceramic_orb(sc, "HeroBall", 0.135, (0.36, -0.015, -0.42), spec.accents_hex[0], coat=0.92)
        e2d.make_ceramic_orb(sc, "Orb2", 0.095, (-0.34, -0.005, 0.24), spec.accents_hex[1], coat=0.92)
        e2d.make_ceramic_orb(sc, "Orb3", 0.088, (0.08, -0.005, 0.44), spec.accents_hex[2], coat=0.90)
        e2d.make_ceramic_orb(sc, "Orb4", 0.082, (-0.52, -0.005, -0.26), spec.accents_hex[3], coat=0.90)
    else:
        # Dual-shell optical glass/frosted acrylic hero marbles + tactile ceramic accents!
        rough_shell = 0.14 if theme_name == "midnight_jewel" else 0.025
        e2d.make_dual_shell_orb(sc, "HeroBall", 0.135, (0.36, -0.015, -0.42), spec.accents_hex[0], core_emission=2.2, shell_rough=rough_shell)
        e2d.make_dual_shell_orb(sc, "Orb2", 0.095, (-0.34, -0.005, 0.24), spec.accents_hex[1], core_emission=1.9, shell_rough=rough_shell)
        e2d.make_dual_shell_orb(sc, "Orb3", 0.088, (0.08, -0.005, 0.44), spec.accents_hex[2], core_emission=1.9, shell_rough=rough_shell)
        e2d.make_ceramic_orb(sc, "Orb4", 0.082, (-0.52, -0.005, -0.26), spec.accents_hex[3], coat=0.90)

    # Crisp localized impact shockwave ring + 14 delicate impact sparks near inner-ring kiss!
    e2d.make_shockwave_ring(sc, "ImpactWave", radius=0.22, tube_r=0.0055, loc=(0.45, -0.032, -0.49), hex_col=spec.accents_hex[0], strength=2.6 if not spec.is_light else 1.4)

    # Tactile micro-spark droplets radiating off impact
    m_sp = sk.mat_emissive_filament(f"Sparks_{theme_name}", sk.hex_lin(spec.accents_hex[0]), strength=2.8 if not spec.is_light else 1.2)
    bm = bmesh.new()
    for k in range(14):
        ang = math.radians(115.0 + k * 14.0)
        dist = 0.14 + 0.022 * ((k * 7) % 11)
        r = 0.010 + 0.003 * (k % 3)
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        c = Vector((0.46 + math.cos(ang) * dist, -0.028, -0.50 + math.sin(ang) * dist))
        for v in g["verts"]:
            v.co += c
    me = bpy.data.meshes.new("Sparks_M")
    bm.to_mesh(me)
    bm.free()
    sp_ob = bpy.data.objects.new("Sparks", me)
    sc.collection.objects.link(sp_ob)
    sp_ob.data.materials.append(m_sp)
    sp_ob.visible_shadow = False

    # Benchmark 2 consecutive frames to measure true persistent-data animation frame time!
    for pass_i in range(2):
        t0 = time.time()
        out_png = os.path.join(OUT_DIR, f"e2d_{theme_name}.png")
        if os.path.exists(out_png):
            os.remove(out_png)
        sc.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"[BENCH] {theme_name} pass {pass_i+1}: {dt:.2f} s/frame ({SPP} spp @ 1080x1920)", flush=True)


for th in ("obsidian_gold", "travertine_studio", "midnight_jewel"):
    render_theme(th)
