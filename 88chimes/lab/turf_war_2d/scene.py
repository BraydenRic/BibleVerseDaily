"""Blazing-fast Elevated-2.5D Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `turf_war_2d`
(4-Color Pong Wars Territory Conquest — `obsidian_gold` theme, 36.00s @ 60fps = 2,160 frames).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|auto> [spp]

Architecture & Performance Design (~0.6-0.9 s/frame @ 1080x1920, 40 spp OIDN GPU):
  - Grounded `obsidian_gold` 2.5D backplate + recessed shadow groove + 95mm telephoto camera
    (`elevated_2d_kit.py`: `arena_shape="square"`, `arena_radius=0.94`, `cam_lens=95.0`,
    `cam_dist=12.0`, `shift_y=0.030`).
  - Machined 18k Champagne-Gold rectangular bezel frame (`width=1.84, height=1.84`, real 2-seg
    chamfers, Gabor-brushed F82 metallic) with recessed dark obsidian tray bed and 4 chamfered
    watchmaking corner pins.
  - 16x16 = 256 tactile beveled ceramic tiles instancing ONE shared chamfered mesh data-block
    driven per-frame via `ob.color` (`ShaderNodeObjectInfo -> Color` for faction ceramic albedo +
    `ShaderNodeObjectInfo -> Alpha` for flip-flash / victory-wave emission!) -> Cycles builds
    the tile BVH ONCE with `use_persistent_data=True` and only updates object transforms + RGBA!
  - 4 high-contrast luxury hero marbles (luminous white-tinted inner pearl core + clear jewel
    optical glass shell + rolling champagne-gold equatorial collar + dark honed-obsidian contrast
    bezel + hairline faction halo) so every marble pops instantaneously even over its own tiles.
  - Pre-allocated pools of expanding shockwave rings (`MAX_WAVES=8`) and shatter micro-sparks
    (`MAX_SPARKS=64`) sharing instanced meshes -> ZERO per-frame mesh creation or BVH rebuilds.
  - Strictly NO `ShaderNodeBevel`, NO `VolumeScatter`, NO `SSS`.
"""
from __future__ import annotations

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

LAB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if LAB_DIR not in sys.path:
    sys.path.insert(0, LAB_DIR)

import elevated_2d_kit as e2d  # noqa: E402
import studio_kit as sk  # noqa: E402

# ---------------------------------------------------------------------------
# 1. CLI Arguments & Simulation Data
# ---------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1 :]
SIM_PATH = argv[0]
OUT_DIR = argv[1]
RAW_MODE = argv[2].lower() if len(argv) > 2 else "still"
MODE = "still" if RAW_MODE in ("still", "stills") else RAW_MODE
FRAMES_ARG = argv[3] if len(argv) > 3 else "auto"
SPP_ARG = int(argv[4]) if len(argv) > 4 else None
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
N_FRAMES = int(d["n_frames"])
GRID_N = int(d["grid_n"])
ARENA_W = float(d["arena_w"])
ARENA_H = float(d["arena_h"])
CELL_SIZE = ARENA_W / GRID_N
BALL_R = float(d["ball_r"])

COLOR_HEX = [str(x) for x in d["color_hex"]]
COLOR_LIN = [sk.hex_lin(h) for h in COLOR_HEX]
HERO_STILLS = [int(x) for x in d["hero_stills"]]

TILE_OWNER = d["tile_owner"]            # (N, 16, 16) int8
TILE_PREV_OWNER = d["tile_prev_owner"]  # (N, 16, 16) int8
TILE_FLIP_U = d["tile_flip_u"]          # (N, 16, 16) float32
TILE_FLASH = d["tile_flash"]            # (N, 16, 16) float32

BALL_POS = d["ball_pos"]                # (N, 4, 2) float32 -> (X, Z)
BALL_ALIVE = d["ball_alive"]            # (N, 4) uint8
BALL_SCALE = d["ball_scale"]            # (N, 4) float32
BALL_SPIN = d["ball_spin"]              # (N, 4, 3) float32

WAVE_POS = d["wave_pos"]                # (N, MAX_WAVES, 2)
WAVE_RAD = d["wave_rad"]                # (N, MAX_WAVES)
WAVE_ALPHA = d["wave_alpha"]            # (N, MAX_WAVES)
WAVE_COL = d["wave_col"]                # (N, MAX_WAVES)

SPARK_POS = d["spark_pos"]              # (N, MAX_SPARKS, 3)
SPARK_RAD = d["spark_rad"]              # (N, MAX_SPARKS)
SPARK_COL = d["spark_col"]              # (N, MAX_SPARKS)

MAX_WAVES = WAVE_RAD.shape[1]
MAX_SPARKS = SPARK_RAD.shape[1]

# Exact non-clipping shallow-relief Y-layering (camera at y = -12.0 looking toward +Y):
#   Sparks/Waves: y = -0.052 (shadow-free, crisp foreground)
#   Hero Marbles: y = -0.010 (R=0.039 -> spans [-0.049, +0.029], casts tight shadow on tiles!)
#   Gold Frame:   y = +0.040 (thick=0.118 -> spans [-0.019, +0.099])
#   256 Tiles:    y = +0.045 (thick=0.022 -> spans [+0.034, +0.056]; mid-flip rear <= +0.093)
#   Obsidian Bed: y = +0.104 (thick=0.010 -> spans [+0.099, +0.109])
#   Stage Plate:  y = +0.112
STAGE_Y = 0.112
TRAY_Y = 0.104
TILE_REST_Y = 0.045
FRAME_Y = 0.040
BALL_Y = -0.010
WAVE_Y = -0.052
DIAG_INV = 0.7071067811865476


# ---------------------------------------------------------------------------
# 2. Fast Materials (NO ShaderNodeBevel, NO VolumeScatter, NO SSS!)
# ---------------------------------------------------------------------------

def mat_instanced_ceramic_tile(name: str = "InstTileCeramic") -> bpy.types.Material:
    """Single ultra-fast glossy ceramic material shared by all 256 beveled tile instances.

    Driven per-object via `ob.color = (R_lin, G_lin, B_lin, flash_alpha)`:
      - `ObjectInfo.Color` -> Base Color + Emission Color
      - `ObjectInfo.Alpha` * 2.4 -> Emission Strength (0.11 resting luster -> 2.40 bright flip flash!)
      - `ObjectInfo.Random` -> per-tile glaze micro-roughness variation (hand-crafted ceramic feel!)
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.02
    bs.inputs["IOR"].default_value = 1.52
    bs.inputs["Coat Weight"].default_value = 0.92
    bs.inputs["Coat Roughness"].default_value = 0.022
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.22

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    mul_em.inputs[1].default_value = 2.40
    L.new(oi.outputs["Alpha"], mul_em.inputs[0])
    L.new(mul_em.outputs["Value"], bs.inputs["Emission Strength"])

    # Per-tile organic glaze micro-roughness (0.065 .. 0.115) so mosaic catches rich raking sheen
    tc = N.new("ShaderNodeTexCoord")
    mul_rand = N.new("ShaderNodeVectorMath")
    mul_rand.operation = "SCALE"
    mul_rand.inputs[0].default_value = (17.3, 23.7, 11.1)
    L.new(oi.outputs["Random"], mul_rand.inputs["Scale"])

    add_vec = N.new("ShaderNodeVectorMath")
    add_vec.operation = "ADD"
    L.new(tc.outputs["Object"], add_vec.inputs[0])
    L.new(mul_rand.outputs["Vector"], add_vec.inputs[1])

    ns = N.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 7.5
    ns.inputs["Detail"].default_value = 4.0
    L.new(add_vec.outputs["Vector"], ns.inputs["Vector"])

    mr = N.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.065
    mr.inputs["To Max"].default_value = 0.115
    L.new(ns.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])
    return mat


def mat_instanced_emissive(name: str = "InstEmissive", max_strength: float = 3.0) -> bpy.types.Material:
    """Shared emissive material for pre-allocated shockwave rings & shatter sparks (`ob.color`)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    oi = N.new("ShaderNodeObjectInfo")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = float(max_strength)

    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3. Geometry Helpers (Instanced Chamfered Tile, Hero Marble, Torus Pool)
# ---------------------------------------------------------------------------

def build_chamfered_tile_mesh(size_xz: float, thick_y: float, bevel_w: float = 0.0044) -> bpy.types.Mesh:
    """Create ONE shared geometrically-chamfered square ceramic tile mesh (2-seg 45-deg bevel)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size_xz
        v.co.y *= thick_y
        v.co.z *= size_xz
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=float(bevel_w),
        segments=2,
        profile=0.58,
        affect="EDGES",
        clamp_overlap=True,
    )
    me = bpy.data.meshes.new("TileMaster_M")
    bm.to_mesh(me)
    bm.free()
    return me


def build_torus_mesh(name: str, radius: float, tube_r: float, segs_maj: int = 48, segs_min: int = 10) -> bpy.types.Mesh:
    """Crisp torus mesh in XZ plane (center at origin, normal along Y)."""
    bm = bmesh.new()
    grid = []
    for i in range(segs_maj):
        a = 2.0 * math.pi * i / segs_maj
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(segs_min):
            b = 2.0 * math.pi * j / segs_min
            rr = radius + tube_r * math.cos(b)
            row.append(bm.verts.new((rr * ca, tube_r * math.sin(b), rr * sa)))
        grid.append(row)
    for i in range(segs_maj):
        r0 = grid[i]
        r1 = grid[(i + 1) % segs_maj]
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


def make_high_contrast_hero_marble(
    sc: bpy.types.Scene,
    idx: int,
    radius: float,
    hex_col: str,
    m_gold: bpy.types.Material,
    m_dark_rim: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Build a luxury 4-part high-contrast marble that stands out crisply even on its own tiles:
      1. Luminous white-core inner pearl (70% warm white + 30% faction color)
      2. Refractive jewel crystal outer shell (shadow-ray transparent bypass)
      3. Dark honed-obsidian silhouette contrast bezel ring (faces camera in XZ!)
      4. Rolling 18k champagne-gold equatorial collar + thin faction accent halo
    Returns `(root_empty, collar_ob)` so `collar_ob` spins realistically with ball roll.
    """
    name = f"HeroMarble_{idx}"
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)

    col_lin = sk.hex_lin(hex_col)
    white_core_lin = tuple(0.72 + 0.28 * c for c in col_lin)

    m_shell = e2d.mat_jewel_glass_shell(
        f"{name}_ShellMat", tint_hex=hex_col, roughness=0.022, ior=1.52, thin_film_nm=320.0,
    )
    m_core = sk.mat_emissive_filament(f"{name}_CoreMat", white_core_lin, strength=2.65)
    m_halo = sk.mat_emissive_filament(f"{name}_HaloMat", col_lin, strength=1.85)

    # 1) Crystal outer shell + 2) Luminous white-core pearl
    for tag, rad, mt, subdiv in (("Shell", radius * 0.94, m_shell, 4), ("Core", radius * 0.54, m_core, 3)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=float(rad))
        me = bpy.data.meshes.new(f"{name}_{tag}_M")
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new(f"{name}_{tag}", me)
        sc.collection.objects.link(ob)
        ob.data.materials.append(mt)
        ob.parent = root

    # 3) High-contrast dark obsidian silhouette bezel ring (ensures razor-sharp contrast on own tiles!)
    rim_ob = e2d.make_chamfered_c_ring(
        sc,
        f"{name}_DarkBezel",
        r_in=radius * 0.88,
        r_out=radius * 1.12,
        thick=radius * 0.36,
        gap_deg=0.0,
        mat=m_dark_rim,
        y_center=0.002,
        segs=48,
        bevel_w=radius * 0.045,
    )
    rim_ob.parent = root

    # 4A) Crisp hairline faction color ring framing the outer dark bezel
    halo_me = build_torus_mesh(f"{name}_Halo_M", radius=radius * 1.13, tube_r=radius * 0.045, segs_maj=48, segs_min=8)
    halo_ob = bpy.data.objects.new(f"{name}_Halo", halo_me)
    sc.collection.objects.link(halo_ob)
    halo_ob.location = Vector((0.0, 0.004, 0.0))
    halo_ob.data.materials.append(m_halo)
    halo_ob.visible_shadow = False
    halo_ob.parent = root

    # 4B) Rolling 18k champagne-gold equatorial collar (rotates with physical ball roll!)
    col_me = build_torus_mesh(f"{name}_GoldCollar_M", radius=radius * 0.96, tube_r=radius * 0.082, segs_maj=44, segs_min=10)
    col_ob = bpy.data.objects.new(f"{name}_GoldCollar", col_me)
    sc.collection.objects.link(col_ob)
    col_ob.data.materials.append(m_gold)
    col_ob.parent = root

    return root, col_ob


# ---------------------------------------------------------------------------
# 4. Build Scene Once (Cycles Persistent Data Keeps BVH Across All 2,160 Frames!)
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

spec = e2d.configure_fast_2d_render(
    sc,
    theme_name="obsidian_gold",
    mode=MODE,
    spp=SPP_ARG,
    res=(1080, 1920),
    fps=FPS,
)
stage_objs = e2d.setup_2d_stage(
    sc,
    theme_name="obsidian_gold",
    arena_shape="square",
    arena_radius=0.94,
    stage_y=STAGE_Y,
    groove_depth=0.018,
    cam_lens=95.0,
    cam_dist=12.0,
    shift_y=0.030,
)

# Machined 18k Champagne-Gold rectangular bezel frame
m_gold = e2d.mat_anodized_metal_fast(
    "ArenaGoldFrame",
    spec.metal_base_hex,
    spec.metal_edge_hex,
    r_range=spec.metal_rough,
    anisotropy=0.68,
    gabor_scale=95.0,
    bump_s=0.014,
    radial=False,
)
frame_ob = e2d.make_chamfered_frame(
    sc,
    "GoldArenaFrame",
    width=ARENA_W,
    height=ARENA_H,
    border=0.056,
    thick=0.118,
    mat=m_gold,
    y_center=FRAME_Y,
    bevel_w=0.009,
)

# Recessed matte obsidian interior mechanical tray bed behind the 256 flipping ceramic tiles
m_tray = e2d.mat_matte_stage("ArenaObsidianTray", "#05070B", (0.42, 0.54), diff_rough=0.68, bump_s=0.010)
bm_tray = bmesh.new()
bmesh.ops.create_cube(bm_tray, size=1.0)
for v in bm_tray.verts:
    v.co.x *= ARENA_W + 0.02
    v.co.y *= 0.010
    v.co.z *= ARENA_H + 0.02
me_tray = bpy.data.meshes.new("ArenaTray_M")
bm_tray.to_mesh(me_tray)
bm_tray.free()
tray_ob = bpy.data.objects.new("ArenaTray", me_tray)
sc.collection.objects.link(tray_ob)
tray_ob.location = Vector((0.0, TRAY_Y, 0.0))
tray_ob.data.materials.append(m_tray)

# 4 subtle machined corner watchmaking pins on the champagne-gold bezel face
bm_pin = bmesh.new()
bmesh.ops.create_cone(bm_pin, cap_ends=True, cap_tris=False, segments=24, radius1=0.013, radius2=0.010, depth=0.008)
for v in bm_pin.verts:
    # +90 deg X rotation (det=+1): narrower beveled top (radius2) faces camera (-Y)!
    v.co = Vector((v.co.x, -v.co.z, v.co.y))
bmesh.ops.recalc_face_normals(bm_pin, faces=bm_pin.faces)
me_pin = bpy.data.meshes.new("FrameCornerPin_M")
bm_pin.to_mesh(me_pin)
bm_pin.free()
me_pin.materials.append(m_gold)
pin_off = ARENA_W * 0.5 + 0.028
for sx in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        p_ob = bpy.data.objects.new(f"CornerPin_{int(sx)}_{int(sz)}", me_pin)
        sc.collection.objects.link(p_ob)
        p_ob.location = Vector((sx * pin_off, FRAME_Y - 0.060, sz * pin_off))

# 256 Instanced Tactile Beveled Ceramic Tiles (1 shared mesh + 1 shared ObjectInfo ceramic material!)
m_tile = mat_instanced_ceramic_tile("TileCeramicInst")
tile_mesh = build_chamfered_tile_mesh(size_xz=CELL_SIZE - 0.0055, thick_y=0.022, bevel_w=0.0044)
tile_mesh.materials.append(m_tile)

tiles: list[list[bpy.types.Object]] = []
tile_base_xz: list[list[tuple[float, float]]] = []
for r in range(GRID_N):
    row_obs: list[bpy.types.Object] = []
    row_xz: list[tuple[float, float]] = []
    tz = +0.5 * ARENA_H - (r + 0.5) * CELL_SIZE
    for c in range(GRID_N):
        tx = -0.5 * ARENA_W + (c + 0.5) * CELL_SIZE
        ob = bpy.data.objects.new(f"Tile_{r:02d}_{c:02d}", tile_mesh)
        sc.collection.objects.link(ob)
        ob.location = Vector((tx, TILE_REST_Y, tz))
        ob.rotation_mode = "AXIS_ANGLE"
        ob.rotation_axis_angle = (0.0, DIAG_INV, 0.0, DIAG_INV)
        ob.color = (*COLOR_LIN[0], 0.045)
        row_obs.append(ob)
        row_xz.append((tx, tz))
    tiles.append(row_obs)
    tile_base_xz.append(row_xz)

# Apply angle-weighted smooth normals ONCE to shared `tile_mesh` (flat faces stay flat, chamfers smooth!)
bpy.context.view_layer.objects.active = tiles[0][0]
tiles[0][0].select_set(True)
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
except Exception:
    pass
tiles[0][0].select_set(False)

# 4 High-Contrast Hero Marbles
m_dark_rim = e2d.mat_ceramic("MarbleDarkObsidianRim", "#0A0D13", r_range=(0.07, 0.12), coat=0.95)
marble_roots: list[bpy.types.Object] = []
marble_collars: list[bpy.types.Object] = []
for i in range(4):
    root_ob, collar_ob = make_high_contrast_hero_marble(
        sc, i, BALL_R, COLOR_HEX[i], m_gold=m_gold, m_dark_rim=m_dark_rim,
    )
    marble_roots.append(root_ob)
    marble_collars.append(collar_ob)

# Pre-allocated Pool of Expanding Shockwave Rings (zero per-frame mesh rebuilds!)
WAVE_BASE_R = 0.30
m_wave = mat_instanced_emissive("ShockwaveInstMat", max_strength=3.1)
wave_mesh = build_torus_mesh("WaveMaster_M", radius=WAVE_BASE_R, tube_r=0.0048, segs_maj=56, segs_min=8)
wave_mesh.materials.append(m_wave)
wave_obs: list[bpy.types.Object] = []
for k in range(MAX_WAVES):
    wob = bpy.data.objects.new(f"Shockwave_{k}", wave_mesh)
    sc.collection.objects.link(wob)
    wob.location = Vector((0.0, 5.0, 0.0))
    wob.scale = Vector((1e-4, 1e-4, 1e-4))
    wob.color = (1.0, 1.0, 1.0, 0.0)
    wob.visible_shadow = False
    wave_obs.append(wob)

# Pre-allocated Pool of Shatter & Splash Micro-Sparks
m_spark = mat_instanced_emissive("SparkInstMat", max_strength=3.4)
bm_sp = bmesh.new()
bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=1.0)
spark_mesh = bpy.data.meshes.new("SparkMaster_M")
bm_sp.to_mesh(spark_mesh)
bm_sp.free()
spark_mesh.polygons.foreach_set("use_smooth", [True] * len(spark_mesh.polygons))
spark_mesh.materials.append(m_spark)
spark_obs: list[bpy.types.Object] = []
for k in range(MAX_SPARKS):
    sob = bpy.data.objects.new(f"Spark_{k:02d}", spark_mesh)
    sc.collection.objects.link(sob)
    sob.location = Vector((0.0, 5.0, 0.0))
    sob.scale = Vector((1e-4, 1e-4, 1e-4))
    sob.color = (1.0, 1.0, 1.0, 0.0)
    sob.visible_shadow = False
    spark_obs.append(sob)


# ---------------------------------------------------------------------------
# 5. Per-Frame Transform & RGBA Update (Blazing Fast, Zero Topology Churn!)
# ---------------------------------------------------------------------------

def update_frame(fr: int) -> None:
    sc.frame_set(fr)

    # 1) Update 256 Ceramic Tiles (180-deg diagonal mechanical flip-pop + emissive flash)
    owners_f = TILE_OWNER[fr]
    prev_f = TILE_PREV_OWNER[fr]
    flip_u_f = TILE_FLIP_U[fr]
    flash_f = TILE_FLASH[fr]

    for r in range(GRID_N):
        row_obs = tiles[r]
        row_xz = tile_base_xz[r]
        for c in range(GRID_N):
            ob = row_obs[c]
            tx, tz = row_xz[c]
            u = float(flip_u_f[r, c])
            fl = float(flash_f[r, c])

            # Swap visible faction color right at the 90-deg edge-on midpoint of the 180-deg flip!
            cid = int(prev_f[r, c]) if u < 0.5 else int(owners_f[r, c])
            cr, cg, cb = COLOR_LIN[cid]

            if fl > 0.005:
                # Subtle bright ceramic glint toward warm white during flip flash & victory ripple
                mix_w = 0.24 * fl
                cr = cr * (1.0 - mix_w) + mix_w
                cg = cg * (1.0 - mix_w) + mix_w
                cb = cb * (1.0 - mix_w) + mix_w
                alpha = 0.045 + 0.955 * fl
            else:
                alpha = 0.045
            ob.color = (cr, cg, cb, alpha)

            if u >= 0.999 or u <= 0.0005:
                ob.location = (tx, TILE_REST_Y, tz)
                ob.rotation_axis_angle = (0.0, DIAG_INV, 0.0, DIAG_INV)
                ob.scale = (1.0, 1.0, 1.0)
            else:
                ease = u * u * (3.0 - 2.0 * u)
                s_arc = math.sin(math.pi * u)
                ob.location = (tx, TILE_REST_Y - 0.020 * s_arc, tz)
                ob.rotation_axis_angle = (math.pi * ease, DIAG_INV, 0.0, DIAG_INV)
                sc_t = 1.0 - 0.11 * s_arc
                ob.scale = (sc_t, 1.0, sc_t)

    # 2) Update 4 High-Contrast Hero Marbles
    for i in range(4):
        root_ob = marble_roots[i]
        col_ob = marble_collars[i]
        if int(BALL_ALIVE[fr, i]) == 1:
            bx = float(BALL_POS[fr, i, 0])
            bz = float(BALL_POS[fr, i, 1])
            bs = max(0.05, float(BALL_SCALE[fr, i]))
            root_ob.location = (bx, BALL_Y, bz)
            root_ob.scale = (bs, bs, bs)
            col_ob.rotation_euler = (
                float(BALL_SPIN[fr, i, 0]),
                float(BALL_SPIN[fr, i, 1]),
                float(BALL_SPIN[fr, i, 2]),
            )
        else:
            root_ob.location = (0.0, 5.0, 0.0)
            root_ob.scale = (1e-4, 1e-4, 1e-4)

    # 3) Update Pre-Allocated Shockwave Rings
    for k in range(MAX_WAVES):
        wob = wave_obs[k]
        rad = float(WAVE_RAD[fr, k])
        alp = float(WAVE_ALPHA[fr, k])
        if rad > 0.005 and alp > 0.01:
            wx = float(WAVE_POS[fr, k, 0])
            wz = float(WAVE_POS[fr, k, 1])
            cid = int(WAVE_COL[fr, k])
            cr, cg, cb = COLOR_LIN[cid]
            s_xy = rad / WAVE_BASE_R
            wob.location = (wx, WAVE_Y, wz)
            wob.scale = (s_xy, 1.0, s_xy)
            wob.color = (cr * 0.72 + 0.28, cg * 0.72 + 0.28, cb * 0.72 + 0.28, alp)
        else:
            wob.location = (0.0, 5.0, 0.0)
            wob.scale = (1e-4, 1e-4, 1e-4)
            wob.color = (0.0, 0.0, 0.0, 0.0)

    # 4) Update Pre-Allocated Shatter & Splash Micro-Sparks
    for k in range(MAX_SPARKS):
        sob = spark_obs[k]
        rad = float(SPARK_RAD[fr, k])
        if rad > 0.0008:
            sx = float(SPARK_POS[fr, k, 0])
            sy = float(SPARK_POS[fr, k, 1])
            sz = float(SPARK_POS[fr, k, 2])
            cid = int(SPARK_COL[fr, k])
            cr, cg, cb = COLOR_LIN[cid]
            sob.location = (sx, sy, sz)
            sob.scale = (rad, rad, rad)
            sob.color = (cr * 0.65 + 0.35, cg * 0.65 + 0.35, cb * 0.65 + 0.35, 1.0)
        else:
            sob.location = (0.0, 5.0, 0.0)
            sob.scale = (1e-4, 1e-4, 1e-4)
            sob.color = (0.0, 0.0, 0.0, 0.0)

    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# 6. Frame Range Parser & Render Loop
# ---------------------------------------------------------------------------

def parse_frames(spec_str: str) -> list[int]:
    if spec_str.lower() == "auto":
        if MODE == "still":
            return HERO_STILLS
        if MODE == "rough":
            return list(range(0, N_FRAMES, 2))
        return list(range(0, N_FRAMES))
    out: list[int] = []
    for part in spec_str.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < N_FRAMES]


frames_to_render = parse_frames(FRAMES_ARG)
print(
    f"[turf_war_2d/scene] mode={MODE} spp={sc.cycles.samples} res={sc.render.resolution_x}x{sc.render.resolution_y} "
    f"({sc.render.resolution_percentage}%) rendering {len(frames_to_render)} frames -> {OUT_DIR}",
    flush=True,
)

for idx, fr in enumerate(frames_to_render):
    fname = f"still_{idx + 1:02d}_f{fr:04d}.png" if MODE == "still" else f"f_{fr:04d}.png"
    out_png = os.path.join(OUT_DIR, fname)
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {fname}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {fname} (t={fr / FPS:.2f}s)", flush=True)
