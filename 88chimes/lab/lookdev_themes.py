"""Render all 4 luxury studio look-dev themes side-by-side on an identical architectural
kinetic chime sculpture (7x7 beveled pillars in machined collars on a stepped plinth +
fluted gallery backdrop) so the owner can inspect full-res 1440x2560 stills and pick
@88chimes v2's signature visual identity!

Run (from /mnt/c):
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P \\\\wsl.localhost\\Ubuntu\\home\\lm1\\BibleVerseDaily\\88chimes\\lab\\lookdev_themes.py \
      -- <out_dir> [spp=128] [scale=100] [themes=all]

Themes:
    1. nocturne    — Nocturne Observatory (Honed Obsidian + Champagne Brass + Smoky Lunar Quartz + Moonlight Shaft)
    2. solstice    — Solstice Travertine & Celadon Jade (Sunlit Roman Travertine + SSS Jade/Alabaster + Bronze)
    3. horology    — Horology Atelier (Swiss Watchmaker Noir: Brushed Titanium + 18k Rose Gold + Optical Sapphire + Ruby)
    4. turrell     — Turrell Mist & Frosted Selenite (Cleft Dark Slate + Black-Water Ripples + Frosted Selenite + Indigo Cove)
"""
from __future__ import annotations

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import studio_kit as sk  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT_DIR = argv[0]
SPP = int(argv[1]) if len(argv) > 1 else 128
SCALE = int(argv[2]) if len(argv) > 2 else 100
REQ = argv[3].split(",") if len(argv) > 3 and argv[3] != "all" else ["nocturne", "solstice", "horology", "turrell"]
os.makedirs(OUT_DIR, exist_ok=True)


def _pillar_heights_and_strikes():
    """7x7 architectural wave sculpture with a graceful diagonal crest and 5 struck hero pillars."""
    grid = []
    n = 7
    pitch = 0.28
    half = 0.5 * (n - 1) * pitch
    struck_coords = {(3, 3): 1.0, (2, 3): 0.72, (4, 3): 0.68, (3, 2): 0.55, (3, 4): 0.52}
    for ix in range(n):
        for iy in range(n):
            x = -half + ix * pitch
            y = -half + iy * pitch
            r = math.hypot(x, y)
            # Elegant sinusoidal harmonic wave crest radiating from center
            h = 0.34 + 0.42 * math.cos(r * 2.15) * math.exp(-r * 0.45) + 0.14 * math.sin((ix - iy) * 0.55)
            h = max(0.18, h)
            strike = struck_coords.get((ix, iy), 0.0)
            if strike > 0:
                h += 0.12 * strike
            grid.append((ix, iy, x, y, h, strike))
    return grid


def _build_sculpture_pillars(
    sc: bpy.types.Scene,
    hero_col: bpy.types.Collection,
    deck_z: float,
    pillar_mat_main: bpy.types.Material,
    pillar_mat_alt: bpy.types.Material,
    collar_mat: bpy.types.Material,
    filament_mat_idle: bpy.types.Material,
    filament_mat_hot: bpy.types.Material,
    accent_mat: bpy.types.Material | None = None,
    glow_color: tuple[float, float, float] = (1.0, 0.55, 0.18),
    glow_energy: float = 2.4,
    pillar_shape: str = "square",
    add_ruby_bearings: bool = False,
    add_screws: bool = False,
):
    """Build 49 beveled pillars seated inside machined collars with internal note filaments."""
    grid = _pillar_heights_and_strikes()
    for ix, iy, x, y, h, strike in grid:
        # 1) Machined circular mounting collar seated into plinth deck
        sk.make_beveled_cylinder(
            sc,
            f"Collar_{ix}_{iy}",
            radius=0.095,
            depth=0.024,
            loc=(x, y, deck_z + 0.012),
            mat=collar_mat,
            verts=36,
            bevel_w=0.004,
            segments=2,
            collection=hero_col,
        )
        # Optional horology ruby jewel ring + micro-screw
        if add_ruby_bearings and accent_mat is not None and (ix + iy) % 2 == 0:
            sk.make_beveled_cylinder(
                sc,
                f"Ruby_{ix}_{iy}",
                radius=0.082,
                depth=0.010,
                loc=(x, y, deck_z + 0.026),
                mat=accent_mat,
                verts=32,
                bevel_w=0.002,
                segments=2,
                collection=hero_col,
            )
        if add_screws and accent_mat is not None and (ix in (0, 6) or iy in (0, 6)):
            # tiny blued-steel micro-bolt outside corner collars
            sk.make_beveled_cylinder(
                sc,
                f"Bolt_{ix}_{iy}",
                radius=0.014,
                depth=0.012,
                loc=(x + 0.105, y + 0.105, deck_z + 0.006),
                mat=pillar_mat_alt,
                verts=16,
                bevel_w=0.002,
                segments=1,
                collection=hero_col,
            )

        # 2) Beveled hero chime pillar
        p_mat = pillar_mat_alt if (pillar_mat_alt is not pillar_mat_main and (ix + iy) % 3 == 0 and not add_screws) else pillar_mat_main
        if pillar_shape == "hex":
            sk.make_beveled_cylinder(
                sc,
                f"Pillar_{ix}_{iy}",
                radius=0.072,
                depth=h,
                loc=(x, y, deck_z + 0.022 + 0.5 * h),
                mat=p_mat,
                verts=6,
                bevel_w=0.007,
                segments=3,
                collection=hero_col,
            )
        elif pillar_shape == "cyl":
            sk.make_beveled_cylinder(
                sc,
                f"Pillar_{ix}_{iy}",
                radius=0.068,
                depth=h,
                loc=(x, y, deck_z + 0.022 + 0.5 * h),
                mat=p_mat,
                verts=40,
                bevel_w=0.009,
                segments=3,
                collection=hero_col,
            )
        else:
            sk.make_beveled_box(
                sc,
                f"Pillar_{ix}_{iy}",
                size=(0.128, 0.128, h),
                loc=(x, y, deck_z + 0.022 + 0.5 * h),
                mat=p_mat,
                bevel_w=0.011,
                segments=3,
                collection=hero_col,
            )

        # 3) Subtle internal optical filament rod recessed inside crystal base (ONLY visible when lit!)
        if strike > 0:
            fil_h = min(h * 0.56, 0.26)
            sk.make_beveled_cylinder(
                sc,
                f"Fil_{ix}_{iy}",
                radius=0.014,
                depth=fil_h,
                loc=(x, y, deck_z + 0.03 + 0.5 * fil_h),
                mat=filament_mat_hot,
                verts=16,
                bevel_w=0.002,
                segments=1,
                collection=hero_col,
            )

        # 4) Localized physical point light inside struck pillars (real caustic bounce onto brass collars!)
        if strike >= 0.55 and glow_energy > 0.0:
            pl_d = bpy.data.lights.new(f"NoteLight_{ix}_{iy}", "POINT")
            pl_d.energy = glow_energy * strike
            pl_d.color = glow_color
            pl_d.shadow_soft_size = 0.045
            if hasattr(pl_d, "volume_factor"):
                pl_d.volume_factor = 0.0
            pl_ob = bpy.data.objects.new(f"NoteLight_{ix}_{iy}", pl_d)
            hero_col.objects.link(pl_ob)
            pl_ob.location = (x, y, deck_z + 0.12 + 0.28 * h)


def _add_floating_orb_striker(
    sc: bpy.types.Scene,
    hero_col: bpy.types.Collection,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    radius: float = 0.11,
):
    """Sculpted luxury hero orb hovering gracefully above the active central chime crest."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=radius)
    me = bpy.data.meshes.new("HeroOrb_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("HeroOrb", me)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    return ob


def _add_dust_motes(sc: bpy.types.Scene, center=(0.0, 0.0, 1.15), count: int = 90):
    """Dielectric airborne micro-dust specks catching real moonlight rim (zero neon glow!)."""
    import random

    rng = random.Random(88)
    bm = bmesh.new()
    for _ in range(count):
        r = rng.uniform(0.0022, 0.0042)
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        c = Vector((
            center[0] + rng.uniform(-1.3, 1.3),
            center[1] + rng.uniform(-1.3, 1.3),
            center[2] + rng.uniform(-0.5, 1.5),
        ))
        for v in g["verts"]:
            v.co += c
    me = bpy.data.meshes.new("DustMotes_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("DustMotes", me)
    sc.collection.objects.link(ob)
    ob.visible_shadow = False

    mat = bpy.data.materials.new("DustDielectric")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.92, 0.95, 1.0, 1.0)
    bs.inputs["Roughness"].default_value = 0.65
    bs.inputs["Subsurface Weight"].default_value = 0.5
    ob.data.materials.append(mat)
    return ob


# ---------------------------------------------------------------------------
# THEME 1: Nocturne Observatory
# ---------------------------------------------------------------------------

def render_nocturne():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sk.configure_render(sc, mode="still", spp=SPP, scale=SCALE, transmission_bounces=8, max_bounces=8)
    sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.12)
    sk.setup_compositor(sc, glare_type="BLOOM", threshold=1.7, smoothness=0.25, maximum=6.0, strength=0.14, size=0.45, tint=(1.0, 0.94, 0.86))

    hero_col = bpy.data.collections.new("HeroCol")
    wall_col = bpy.data.collections.new("WallCol")
    sc.collection.children.link(hero_col)
    sc.collection.children.link(wall_col)

    sk.setup_world_hdri_split(
        sc,
        hdri_strength=0.18,
        hdri_rot_deg=35.0,
        cam_bg_bottom=(0.0015, 0.0022, 0.0045),
        cam_bg_top=(0.006, 0.010, 0.022),
        vignette_min=0.35,
    )

    m_obsidian = sk.mat_obsidian("NocturneObsidian", "#0F1218", r_min=0.07, r_max=0.15, coat=0.25)
    m_brass = sk.mat_brushed_metal(
        "ChampagneBrass",
        fresnel_type="F82",
        base_rgb=sk.hex_lin("#DFBC72"),
        edge_rgb=sk.hex_lin("#F5E2B8"),
        r_min=0.16,
        r_max=0.25,
        edge_polish_r=0.06,
        anisotropy=0.76,
        radial_tangent=True,
    )
    m_crystal = sk.mat_optical_crystal(
        "LunarQuartz",
        vol_rgb=sk.hex_lin("#B8D4F0"),
        vol_density=2.2,
        ior=1.544,
        r_top=0.028,
        r_bot=0.21,
        thin_film_nm=340.0,
        thin_film_ior=1.38,
        frost_z_grad=True,
    )
    m_wall = sk.mat_cleft_slate("NocturneWall")
    m_fil_idle = sk.mat_emissive_filament("FilIdle", sk.hex_lin("#7CA8E0"), strength=0.14)
    m_fil_hot = sk.mat_emissive_filament("FilHot", sk.hex_lin("#FFBE6B"), strength=2.2)

    sk.make_fading_floor(sc, m_obsidian, size=42.0, z=0.0, fade_in=3.8, fade_out=11.0)
    sk.make_stepped_plinth(sc, m_obsidian, m_brass, width=2.25, depth=2.25, collection=hero_col)
    sk.make_fluted_backdrop(sc, m_wall, center=(-3.2, 3.2, 2.4), rot_z_deg=45.0, n_ribs=28, rib_w=0.24, collection=wall_col)

    _build_sculpture_pillars(
        sc, hero_col, deck_z=0.24,
        pillar_mat_main=m_crystal,
        pillar_mat_alt=m_crystal,
        collar_mat=m_brass,
        filament_mat_idle=m_fil_idle,
        filament_mat_hot=m_fil_hot,
        glow_color=sk.hex_lin("#FFBE6B"),
        glow_energy=3.2,
        pillar_shape="square",
    )
    _add_floating_orb_striker(sc, hero_col, (0.0, 0.0, 1.38), m_brass, radius=0.105)
    _add_dust_motes(sc, center=(0.0, 0.0, 1.15), count=80)

    # Lighting: Moonlight Volumetric Key + Champagne Rim Strip + Wall Graze + Negative Fill
    sk.add_volume_domain(sc, center=(0.0, 0.0, 1.5), scale=(4.5, 4.5, 4.2), density=0.0095, anisotropy=0.74, color=(0.82, 0.90, 1.0))
    sk.add_softbox_light(
        sc, "MoonlightKey", (-3.2, -2.4, 4.8), (0, 0, 0.55),
        energy=360, size_x=1.2, size_y=2.8, color=sk.hex_lin("#CBE0FF"),
        spread_deg=42, gradient="QUADRATIC_SPHERE", visible_glossy=True, volume_factor=1.0,
    )
    sk.add_softbox_light(
        sc, "ChampagneRim", (3.2, 2.5, 2.6), (0, 0, 0.55),
        energy=250, size_x=0.45, size_y=3.4, color=sk.hex_lin("#FFD7A0"),
        spread_deg=52, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
        receiver_collection=hero_col,
    )
    sk.add_softbox_light(
        sc, "WallGraze", (-1.8, 1.8, 5.2), (-3.0, 3.0, 1.5),
        energy=120, size_x=3.5, size_y=0.5, color=sk.hex_lin("#7FA6D9"),
        spread_deg=38, gradient="NONE", visible_glossy=False, volume_factor=0.0,
        receiver_collection=wall_col,
    )
    sk.add_negative_fill(sc, "NegFillRight", (2.8, -2.5, 1.4), (0, 0, 0.6), size_x=3.0, size_y=3.0)

    sk.CameraRig(sc, loc=(3.85, -3.85, 3.35), target=(0.0, 0.0, 0.58), lens=72.0, shift_y=0.055, fstop=3.2, blades=9)
    sc.render.filepath = os.path.join(OUT_DIR, "theme_1_nocturne.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered theme_1_nocturne.png", flush=True)


# ---------------------------------------------------------------------------
# THEME 2: Solstice Travertine & Celadon Jade
# ---------------------------------------------------------------------------

def render_solstice():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sk.configure_render(sc, mode="still", spp=SPP, scale=SCALE, transmission_bounces=8, max_bounces=8)
    sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.35)
    sk.setup_compositor(sc, glare_type="BLOOM", threshold=2.3, smoothness=0.25, maximum=5.0, strength=0.08, size=0.35, tint=(1.0, 0.96, 0.90))

    hero_col = bpy.data.collections.new("HeroCol")
    wall_col = bpy.data.collections.new("WallCol")
    sc.collection.children.link(hero_col)
    sc.collection.children.link(wall_col)

    sk.setup_world_hdri_split(
        sc,
        hdri_strength=0.18,
        hdri_rot_deg=110.0,
        cam_bg_bottom=sk.hex_lin("#B7A793"),
        cam_bg_top=sk.hex_lin("#DFD5C5"),
        vignette_min=0.72,
    )

    m_trav = sk.mat_travertine("RomanTravertine")
    m_jade = sk.mat_sss_stone(
        "CeladonJade",
        base_rgb=sk.hex_lin("#7FA892"),
        sss_weight=0.55,
        sss_scale=0.025,
        sss_radius=(0.65, 1.0, 0.45),
        r_min=0.09,
        r_max=0.16,
        transmission=0.18,
        ior=1.66,
        coat=0.45,
    )
    m_alab = sk.mat_sss_stone(
        "CarvedAlabaster",
        base_rgb=sk.hex_lin("#EDE4D4"),
        sss_weight=0.85,
        sss_scale=0.035,
        sss_radius=(1.0, 0.72, 0.38),
        r_min=0.34,
        r_max=0.46,
        transmission=0.0,
        ior=1.53,
        coat=0.12,
        diffuse_roughness=0.45,
    )
    m_bronze = sk.mat_brushed_metal(
        "SatinBronze",
        fresnel_type="F82",
        base_rgb=sk.hex_lin("#AD7F52"),
        edge_rgb=(0.74, 0.56, 0.38),
        r_min=0.20,
        r_max=0.30,
        edge_polish_r=0.09,
        anisotropy=0.70,
        radial_tangent=True,
    )
    m_fil_idle = sk.mat_emissive_filament("SolIdle", sk.hex_lin("#E8D6B5"), strength=0.0)
    m_fil_hot = sk.mat_emissive_filament("SolHot", sk.hex_lin("#FFD08A"), strength=0.75)

    # Full sunlit travertine terrace & fluted courtyard backdrop
    sk.make_beveled_box(sc, "Terrace", (24.0, 24.0, 0.2), (0, 0, -0.1), m_trav, bevel_w=0.01, segments=1, collection=wall_col)
    sk.make_stepped_plinth(sc, m_trav, m_bronze, width=2.25, depth=2.25, collection=hero_col)
    sk.make_fluted_backdrop(sc, m_trav, center=(-3.2, 3.2, 2.4), rot_z_deg=45.0, n_ribs=28, rib_w=0.26, collection=wall_col)

    # Off-camera architectural sun louvers casting crisp golden-hour stripes across the courtyard!
    for i in range(6):
        louv = sk.make_beveled_box(
            sc, f"SunLouver_{i}", (0.14, 6.0, 0.32),
            (-3.4, -1.6, 1.3 + i * 0.62), m_trav, bevel_w=0.005, segments=1, collection=wall_col,
        )
        louv.rotation_euler = (0.0, 0.0, math.radians(-35.0))
        louv.visible_camera = False

    _build_sculpture_pillars(
        sc, hero_col, deck_z=0.24,
        pillar_mat_main=m_jade,
        pillar_mat_alt=m_alab,
        collar_mat=m_bronze,
        filament_mat_idle=m_fil_idle,
        filament_mat_hot=m_fil_hot,
        glow_color=sk.hex_lin("#FFD08A"),
        glow_energy=0.8,
        pillar_shape="cyl",
    )
    _add_floating_orb_striker(sc, hero_col, (0.0, 0.0, 1.38), m_bronze, radius=0.105)

    # Lighting: Low Golden Solstice Sun + Cool Sky Fill + Glossy Overhead Specular Strip
    sk.add_sun_light(sc, "SolsticeSun", elevation_deg=24.0, azimuth_deg=-138.0, energy=5.0, color=sk.hex_lin("#FFE0B2"), angle_deg=1.8)
    sk.add_softbox_light(
        sc, "CoolSkyFill", (4.2, -2.2, 4.4), (0, 0, 0.5),
        energy=135, size_x=5.0, size_y=4.0, color=sk.hex_lin("#C7DCFF"),
        spread_deg=120, gradient="NONE", visible_glossy=True, specular_factor=0.18,
    )
    sk.add_softbox_light(
        sc, "JadeSpecStrip", (2.4, 2.8, 3.6), (0, 0, 0.6),
        energy=85, size_x=0.55, size_y=3.2, color=(1.0, 0.98, 0.94),
        spread_deg=55, gradient="LINEAR", visible_glossy=True, visible_diffuse=False,
    )

    sk.CameraRig(sc, loc=(3.95, -3.95, 3.25), target=(0.0, 0.0, 0.58), lens=78.0, shift_y=0.055, fstop=3.5, blades=7)
    sc.render.filepath = os.path.join(OUT_DIR, "theme_2_solstice.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered theme_2_solstice.png", flush=True)


# ---------------------------------------------------------------------------
# THEME 3: Horology Atelier (Swiss Watchmaker Noir)
# ---------------------------------------------------------------------------

def render_horology():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sk.configure_render(sc, mode="still", spp=SPP, scale=SCALE, transmission_bounces=10, max_bounces=9)
    sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.08)
    sk.setup_compositor(sc, glare_type="BLOOM", threshold=1.6, smoothness=0.22, maximum=6.0, strength=0.15, size=0.38, tint=(1.0, 0.95, 0.88))

    hero_col = bpy.data.collections.new("HeroCol")
    wall_col = bpy.data.collections.new("WallCol")
    sc.collection.children.link(hero_col)
    sc.collection.children.link(wall_col)

    sk.setup_world_hdri_split(
        sc,
        hdri_strength=0.16,
        hdri_rot_deg=15.0,
        cam_bg_bottom=(0.002, 0.0018, 0.002),
        cam_bg_top=(0.010, 0.009, 0.011),
        vignette_min=0.30,
    )

    m_walnut = sk.mat_oiled_walnut("HorologyWalnut", scale=0.75)
    m_titanium = sk.mat_brushed_metal(
        "Grade5Titanium",
        fresnel_type="PHYSICAL_CONDUCTOR",
        ior_rgb=(1.80, 1.75, 1.65),
        ext_rgb=(2.85, 2.70, 2.50),
        r_min=0.20,
        r_max=0.31,
        edge_polish_r=0.07,
        anisotropy=0.82,
        cotes_de_geneve=True,
    )
    m_rosegold = sk.mat_brushed_metal(
        "RoseGold18k",
        fresnel_type="F82",
        base_rgb=sk.hex_lin("#E09C7A"),
        edge_rgb=(0.95, 0.72, 0.58),
        r_min=0.17,
        r_max=0.24,
        edge_polish_r=0.045,
        anisotropy=0.72,
        radial_tangent=True,
    )
    m_sapphire = sk.mat_optical_crystal(
        "OpticalSapphire",
        vol_rgb=sk.hex_lin("#E4EFFC"),
        vol_density=0.9,
        ior=1.77,
        r_top=0.015,
        r_bot=0.055,
        thin_film_nm=265.0,
        thin_film_ior=1.38,
        frost_z_grad=True,
    )
    m_ruby = sk.mat_optical_crystal(
        "SyntheticRuby",
        vol_rgb=sk.hex_lin("#A61632"),
        vol_density=24.0,
        ior=1.77,
        r_top=0.02,
        r_bot=0.03,
        thin_film_nm=0.0,
        frost_z_grad=False,
        base_rgb=(0.98, 0.85, 0.88),
    )
    m_blued = sk.mat_brushed_metal(
        "BluedSteel",
        fresnel_type="F82",
        base_rgb=sk.hex_lin("#264A87"),
        edge_rgb=(0.45, 0.65, 0.95),
        r_min=0.08,
        r_max=0.12,
        edge_polish_r=0.04,
        anisotropy=0.3,
    )
    m_slate = sk.mat_cleft_slate("HorologyBackdrop")
    m_fil_idle = sk.mat_emissive_filament("HorIdle", sk.hex_lin("#D8B89A"), strength=0.06)
    m_fil_hot = sk.mat_emissive_filament("HorHot", sk.hex_lin("#FFD199"), strength=2.4)

    # Dark walnut presentation desk + recessed Côtes de Genève titanium movement plate + rose gold bezel!
    sk.make_fading_floor(sc, m_walnut, size=36.0, z=0.0, fade_in=3.4, fade_out=10.5)
    sk.make_beveled_box(sc, "WalnutTray", (2.68, 2.68, 0.14), (0, 0, 0.07), m_walnut, bevel_w=0.016, collection=hero_col)
    sk.make_beveled_box(sc, "RoseBezel", (2.34, 2.34, 0.035), (0, 0, 0.155), m_rosegold, bevel_w=0.008, collection=hero_col)
    sk.make_beveled_box(sc, "TitaniumPlate", (2.22, 2.22, 0.08), (0, 0, 0.20), m_titanium, bevel_w=0.007, collection=hero_col)
    sk.make_fluted_backdrop(sc, m_slate, center=(-3.2, 3.2, 2.4), rot_z_deg=45.0, n_ribs=28, rib_w=0.25, collection=wall_col)

    _build_sculpture_pillars(
        sc, hero_col, deck_z=0.24,
        pillar_mat_main=m_sapphire,
        pillar_mat_alt=m_blued,
        collar_mat=m_rosegold,
        filament_mat_idle=m_fil_idle,
        filament_mat_hot=m_fil_hot,
        accent_mat=m_ruby,
        glow_color=sk.hex_lin("#FFD199"),
        glow_energy=2.8,
        pillar_shape="hex",
        add_ruby_bearings=True,
        add_screws=True,
    )
    _add_floating_orb_striker(sc, hero_col, (0.0, 0.0, 1.38), m_rosegold, radius=0.105)

    # Classic Watch Studio Strip Tent + Pin-Spot + Dual Negative Fill Black Cards
    sk.add_softbox_light(
        sc, "OverheadTent", (0.2, -0.8, 4.6), (0, 0, 0.5),
        energy=220, size_x=1.8, size_y=2.6, color=(0.98, 0.98, 1.0),
        spread_deg=58, gradient="LINEAR", visible_glossy=True,
    )
    sk.add_softbox_light(
        sc, "LeftCoolStrip", (-3.2, -1.6, 2.4), (0, 0, 0.55),
        energy=190, size_x=0.30, size_y=3.2, color=sk.hex_lin("#D0E4FF"),
        spread_deg=44, gradient="LINEAR", visible_glossy=True, receiver_collection=hero_col,
    )
    sk.add_softbox_light(
        sc, "RightWarmStrip", (3.2, 1.8, 2.4), (0, 0, 0.55),
        energy=175, size_x=0.30, size_y=3.2, color=sk.hex_lin("#FFD8A8"),
        spread_deg=44, gradient="LINEAR", visible_glossy=True, receiver_collection=hero_col,
    )
    sk.add_spot_light(
        sc, "WarmPinSpot", (-1.4, -2.4, 3.8), (0, 0, 0.6),
        energy=320, color=sk.hex_lin("#FFD199"), spot_deg=30, spot_blend=0.5, radius=0.08, volume_factor=0.0,
    )
    sk.add_negative_fill(sc, "NegLeft", (-2.6, -2.8, 1.3), (0, 0, 0.5), 2.8, 2.8)
    sk.add_negative_fill(sc, "NegRight", (2.8, -2.4, 1.3), (0, 0, 0.5), 2.8, 2.8)

    sk.CameraRig(sc, loc=(3.85, -3.85, 3.10), target=(0.0, 0.0, 0.58), lens=82.0, shift_y=0.055, fstop=3.8, blades=9)
    sc.render.filepath = os.path.join(OUT_DIR, "theme_3_horology.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered theme_3_horology.png", flush=True)


# ---------------------------------------------------------------------------
# THEME 4: Turrell Mist & Frosted Selenite (Black-Water Ripples + Twilight Cove)
# ---------------------------------------------------------------------------

def _mat_rippling_black_water() -> bpy.types.Material:
    """Shallow dark reflection pool with concentric physical normal ripples radiating from center."""
    mat = bpy.data.materials.new("BlackMirrorWater")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    bs = N.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Transmission Weight"].default_value = 1.0
    bs.inputs["IOR"].default_value = 1.333
    bs.inputs["Roughness"].default_value = 0.012

    tc = N.new("ShaderNodeTexCoord")
    # Radial distance from central struck pillar -> damped concentric sinusoidal water wave!
    vlen = N.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    L.new(tc.outputs["Object"], vlen.inputs[0])

    # Wave frequency * r
    mul_f = N.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    mul_f.inputs[1].default_value = 34.0
    L.new(vlen.outputs["Value"], mul_f.inputs[0])
    sin_w = N.new("ShaderNodeMath")
    sin_w.operation = "SINE"
    L.new(mul_f.outputs["Value"], sin_w.inputs[0])

    # Decay amplitude smoothly with distance
    decay = N.new("ShaderNodeMapRange")
    decay.inputs["From Min"].default_value = 0.08
    decay.inputs["From Max"].default_value = 1.15
    decay.inputs["To Min"].default_value = 1.0
    decay.inputs["To Max"].default_value = 0.0
    L.new(vlen.outputs["Value"], decay.inputs["Value"])

    amp = N.new("ShaderNodeMath")
    amp.operation = "MULTIPLY"
    L.new(sin_w.outputs["Value"], amp.inputs[0])
    L.new(decay.outputs["Result"], amp.inputs[1])

    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.085
    bump.inputs["Distance"].default_value = 0.012
    L.new(amp.outputs["Value"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bs.inputs["Normal"])

    L.new(bs.outputs["BSDF"], out.inputs["Surface"])

    va = N.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.003, 0.007, 0.014, 1.0)
    va.inputs["Density"].default_value = 18.0
    L.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat


def _make_turrell_cove(sc: bpy.types.Scene, wall_col: bpy.types.Collection, slate_mat: bpy.types.Material):
    """Recessed James Turrell twilight-indigo luminous gallery aperture behind the water basin."""
    # Rear dark slate gallery wall (perpendicular to camera at +45 deg!)
    wall = sk.make_beveled_box(sc, "TurrellWall", (9.5, 0.3, 8.0), (-3.8, 3.8, 3.0), slate_mat, bevel_w=0.02, segments=2, collection=wall_col)
    wall.rotation_euler = (0.0, 0.0, math.radians(45.0))

    # Soft luminous twilight-indigo recessed cove panel centered behind the pillars
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co.x *= 4.6
        v.co.y *= 5.4
    me = bpy.data.meshes.new("TurrellCove_M")
    bm.to_mesh(me)
    bm.free()
    cove = bpy.data.objects.new("TurrellCove", me)
    wall_col.objects.link(cove)
    cove.location = (-3.62, 3.62, 2.35)
    cove.rotation_euler = (math.radians(90.0), 0.0, math.radians(45.0))

    mat = bpy.data.materials.new("TurrellTwilightGlow")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.65

    tc = N.new("ShaderNodeTexCoord")
    # Soft vignette gradient inside the architectural aperture (brightest twilight-indigo glow low-center)
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -0.75, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    gr = N.new("ShaderNodeTexGradient")
    gr.gradient_type = "QUADRATIC_SPHERE"
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = sk.rgba((0.004, 0.006, 0.014))
    cr.color_ramp.elements[1].position = 0.92
    cr.color_ramp.elements[1].color = sk.rgba(sk.hex_lin("#3A588A"))
    L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], gr.inputs["Vector"])
    L.new(gr.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], em.inputs["Color"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    cove.data.materials.append(mat)
    cove.visible_shadow = False


def render_turrell():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sk.configure_render(sc, mode="still", spp=SPP, scale=SCALE, transmission_bounces=10, max_bounces=9)
    sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.16)
    sk.setup_compositor(sc, glare_type="BLOOM", threshold=1.55, smoothness=0.28, maximum=5.5, strength=0.17, size=0.50, tint=(0.95, 0.96, 1.0))

    hero_col = bpy.data.collections.new("HeroCol")
    wall_col = bpy.data.collections.new("WallCol")
    sc.collection.children.link(hero_col)
    sc.collection.children.link(wall_col)

    sk.setup_world_hdri_split(
        sc,
        hdri_strength=0.08,
        cam_bg_bottom=(0.002, 0.003, 0.007),
        cam_bg_top=(0.008, 0.014, 0.030),
        vignette_min=0.35,
    )

    m_slate = sk.mat_cleft_slate("TurrellSlate")
    m_platinum = sk.mat_brushed_metal(
        "BrushedPlatinum",
        fresnel_type="F82",
        base_rgb=sk.hex_lin("#C4C8CE"),
        edge_rgb=(0.86, 0.88, 0.92),
        r_min=0.16,
        r_max=0.25,
        edge_polish_r=0.06,
        anisotropy=0.72,
        radial_tangent=True,
    )
    m_selenite = sk.mat_optical_crystal(
        "FrostedSelenite",
        vol_rgb=sk.hex_lin("#DAE6F5"),
        vol_density=1.4,
        ior=1.54,
        r_top=0.18,
        r_bot=0.28,
        thin_film_nm=0.0,
        frosted_bump=0.035,
        frost_z_grad=True,
        sss_weight=0.35,
        sss_scale=0.022,
        sss_radius=(0.85, 0.92, 1.0),
        base_rgb=sk.hex_lin("#E8EEF5"),
    )
    m_water = _mat_rippling_black_water()
    m_fil_idle = sk.mat_emissive_filament("TurIdle", sk.hex_lin("#7CA2DC"), strength=0.12)
    m_fil_hot = sk.mat_emissive_filament("TurHot", sk.hex_lin("#FFBB73"), strength=2.6)

    # Gallery slate floor + sunken slate reflection pool with 3.5cm deep rippling black water!
    sk.make_fading_floor(sc, m_slate, size=42.0, z=0.0, fade_in=4.2, fade_out=12.0)
    # 4 coping walls forming the sunken pool rim (outer 2.65m, inner 2.25m, height 0.25m)
    sk.make_beveled_box(sc, "PoolBase", (2.68, 2.68, 0.16), (0, 0, 0.08), m_slate, bevel_w=0.012, collection=hero_col)
    for nm, sz, lc in (
        ("RimN", (2.68, 0.20, 0.095), (0.0, 1.24, 0.205)),
        ("RimS", (2.68, 0.20, 0.095), (0.0, -1.24, 0.205)),
        ("RimE", (0.20, 2.28, 0.095), (1.24, 0.0, 0.205)),
        ("RimW", (0.20, 2.28, 0.095), (-1.24, 0.0, 0.205)),
    ):
        sk.make_beveled_box(sc, nm, sz, lc, m_slate, bevel_w=0.008, collection=hero_col)

    # Black mirror water surface at z = 0.232
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=1, y_segments=1, size=1.14)
    me_w = bpy.data.meshes.new("WaterSurface_M")
    bm_w.to_mesh(me_w)
    bm_w.free()
    water_ob = bpy.data.objects.new("WaterSurface", me_w)
    hero_col.objects.link(water_ob)
    water_ob.location = (0.0, 0.0, 0.232)
    water_ob.data.materials.append(m_water)

    _make_turrell_cove(sc, wall_col, m_slate)

    _build_sculpture_pillars(
        sc, hero_col, deck_z=0.195,
        pillar_mat_main=m_selenite,
        pillar_mat_alt=m_selenite,
        collar_mat=m_platinum,
        filament_mat_idle=m_fil_idle,
        filament_mat_hot=m_fil_hot,
        glow_color=sk.hex_lin("#FFBB73"),
        glow_energy=3.8,
        pillar_shape="square",
    )
    _add_floating_orb_striker(sc, hero_col, (0.0, 0.0, 1.38), m_platinum, radius=0.105)
    _add_dust_motes(sc, center=(0.0, 0.0, 1.15), count=85)

    # Lighting: Overhead Volumetric Gallery Framing Spot + Cool Side Grazing Rim Strip
    sk.add_volume_domain(sc, center=(0.0, 0.0, 1.6), scale=(4.5, 4.5, 4.4), density=0.012, anisotropy=0.75, color=(0.86, 0.92, 1.0))
    sk.add_spot_light(
        sc, "GallerySpot", (-0.6, -0.5, 4.8), (0, 0, 0.4),
        energy=460, color=(0.94, 0.97, 1.0), spot_deg=36, spot_blend=0.55, radius=0.22, volume_factor=1.0,
    )
    sk.add_softbox_light(
        sc, "SideGrazingRim", (3.2, -1.5, 2.2), (0, 0, 0.55),
        energy=165, size_x=0.40, size_y=3.2, color=sk.hex_lin("#CBE0FF"),
        spread_deg=48, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
        receiver_collection=hero_col,
    )

    # Slightly lower serene architectural angle skimming across the rippling black-water pool!
    sk.CameraRig(sc, loc=(4.10, -4.10, 2.65), target=(0.0, 0.0, 0.60), lens=74.0, shift_y=0.065, fstop=2.8, blades=9, aperture_ratio=1.18)
    sc.render.filepath = os.path.join(OUT_DIR, "theme_4_turrell.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered theme_4_turrell.png", flush=True)


DISPATCH = {
    "nocturne": render_nocturne,
    "solstice": render_solstice,
    "horology": render_horology,
    "turrell": render_turrell,
}

for th in REQ:
    if th in DISPATCH:
        print(f"=== Rendering look-dev theme: {th} ({SPP} spp @ {SCALE}%) ===", flush=True)
        DISPATCH[th]()
