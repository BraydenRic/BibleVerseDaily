"""The giant music box, 88chimes template 2 (user concept 2026-12-12):
start OUTSIDE the box in a beautiful old-fashioned room (the melody muffled),
push in through the glass lid, end in macro on the mechanism, where every pin
plucks its comb tooth exactly on the note.

    blender.exe -b --factory-startup --python build_scene.py -- <out.blend> <notes.json>

notes.json comes from preview_songs.py (Sweden 1f, the user's pick): each note
has t (seconds from the audio's start, lead-in included) and midi. One comb
tooth per pitch; one pin per note, placed so it reaches its tooth tip at t.

Assets (all CC0, Poly Haven): combination_room HDRI (Victorian room, window
light), gothic_coffee_table, mantel_clock_01, brass_candleholders; scanned wood
textures. Everything is packed into the .blend so the render needs no paths.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))       # marble/ for cycles_gpu
import cycles_gpu  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT, NOTES = args[0], args[1]
WSL = r"\\wsl.localhost\Ubuntu\home\lm1"
MODELS, TEX, HDRI = WSL + r"\models\ph", WSL + r"\textures\ph", WSL + r"\hdri\ph\combination_room_4k.exr"
FPS = 60
TABLE_TOP = 0.5255                    # tabletop surface, ray-cast (0.559 is the carved rim height: the box floated 3.4 cm)

notes = json.load(open(NOTES))
PITCHES = notes["pitches"]
END_T = notes["notes"][-1]["t"] + 3.2  # last pluck + its ring
FRAMES = int(END_T * FPS)


# ---------------------------------------------------------------- helpers
def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def set_in(b, **kw):
    names = {"base": "Base Color", "metal": "Metallic", "rough": "Roughness", "coat": "Coat Weight",
             "coat_rough": "Coat Roughness", "trans": "Transmission Weight", "ior": "IOR",
             "spec": "Specular IOR Level", "sheen": "Sheen Weight"}
    for k, v in kw.items():
        b.inputs[names[k]].default_value = (*v, 1.0) if k == "base" else v


def flat(name, color, **kw):
    m, _, b = principled(name)
    set_in(b, base=color, **kw)
    return m


def scanned_wood(name, asset, scale=6.0, coat=1.0, tint=None):
    """Poly Haven scanned wood, box-projected in object space, lacquer coat."""
    m, nt, b = principled(name)
    N = nt.nodes
    tc, mp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(kind, cs):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, f"{asset}_{kind}_2k.jpg"), check_existing=True)
        t.image.colorspace_settings.name = cs
        t.projection, t.projection_blend = "BOX", 0.3
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    diff, rough, nor = tex("diff", "sRGB"), tex("rough", "Non-Color"), tex("nor_gl", "Non-Color")
    if tint:
        mix = N.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(diff.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    else:
        nt.links.new(diff.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], b.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.5
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    set_in(b, coat=coat, coat_rough=0.04)
    return m


def link(ob):
    bpy.context.collection.objects.link(ob)
    return ob


def from_bm(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if mat:
        me.materials.append(mat)
    return ob


def box(name, size, loc, mat=None, bevel=0.0015, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + loc[0], v.co.y * size[1] + loc[1], v.co.z * size[2] + loc[2]))
    ob = from_bm(name, bm, mat)
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, segs, "ANGLE"
    return ob


def cyl(name, r, depth, loc, axis="Z", verts=64, mat=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=depth)
    if axis != "Z":
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, "Y" if axis == "X" else "X"))
    ob = from_bm(name, bm, mat, smooth=True)
    ob.location = loc
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return ob


def gear(name, r, teeth, depth, loc, mat, axis="X", hub=0.35):
    """Spur gear: a ring of trapezoid teeth around a disc, spokes cut as a hub disc."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=teeth * 4, radius1=r * 0.92, radius2=r * 0.92, depth=depth)
    ob = from_bm(name, bm, mat, smooth=False)
    tbm = bmesh.new()
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        w = math.pi * r / teeth * 0.55
        verts = []
        for (rad, half) in ((r * 0.9, w), (r * 1.06, w * 0.55)):
            for s in (-1, 1):
                for z in (-depth / 2, depth / 2):
                    x, y = rad * math.cos(a) - s * half * math.sin(a), rad * math.sin(a) + s * half * math.cos(a)
                    verts.append(tbm.verts.new((x, y, z)))
        bmesh.ops.convex_hull(tbm, input=verts)
    teeth_ob = from_bm(name + " teeth", tbm, mat)
    hubob = cyl(name + " hub", r * hub, depth * 1.6, (0, 0, 0), "Z", 48, mat)
    for part in (teeth_ob, hubob):
        part.parent = ob
    if axis == "X":
        ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90), 0, 0)
    ob.location = loc
    return ob


def append_asset(asset, skip=("wdg",)):
    path = os.path.join(MODELS, asset, f"{asset}_2k.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    obs = []
    for o in dst.objects:
        if o is None or any(o.name.startswith(s) for s in skip):
            continue
        link(o)
        obs.append(o)
    return obs


def group(name, obs, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    root = link(bpy.data.objects.new(name, None))
    for o in obs:
        if o.parent is None or o.parent not in obs:       # parent was a skipped widget: keep the pose
            world = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = world
    root.location, root.rotation_euler, root.scale = loc, (0, 0, rot_z), (scale,) * 3
    return root


def key(ob, path, frame, value, index=-1, interp="BEZIER"):
    if index >= 0:
        getattr(ob, path)[index] = value
    else:
        setattr(ob, path, value)
    ob.keyframe_insert(path, index=index, frame=frame)
    fc = ob.animation_data.action.fcurves.find(path, index=max(index, 0))
    fc.keyframe_points[-1].interpolation = interp


# ---------------------------------------------------------------- scene setup
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cycles_gpu.enable(sc)
sc.render.resolution_x, sc.render.resolution_y = 1440, 2560
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, FRAMES
sc.cycles.samples = 128
sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, 0.01
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"                 # approved fix for "static" (Snowman v9)
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
sc.cycles.denoising_prefilter, sc.cycles.denoising_quality = "ACCURATE", "HIGH"
if hasattr(sc.cycles, "denoising_use_gpu"):
    sc.cycles.denoising_use_gpu = True
sc.cycles.max_bounces, sc.cycles.glossy_bounces, sc.cycles.transmission_bounces = 8, 4, 8
sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 0.5
sc.cycles.sample_clamp_indirect = 6.0
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, 0.25

world = bpy.data.worlds.new("Room")
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(HDRI)
mapping, coord = wn.new("ShaderNodeMapping"), wn.new("ShaderNodeTexCoord")
mapping.inputs["Rotation"].default_value = (0, 0, math.radians(200))   # window to the camera's left-back
world.node_tree.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
world.node_tree.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
world.node_tree.links.new(env.outputs["Color"], wn["Background"].inputs["Color"])
wn["Background"].inputs["Strength"].default_value = 1.0

# ---------------------------------------------------------------- materials
WALNUT = scanned_wood("MB Walnut", "dark_wood", scale=5.0)
ROSE = scanned_wood("MB Rosewood Inlay", "rosewood_veneer1", scale=9.0)
OAK_FLOOR = scanned_wood("MB Floor", "oak_veneer_01", scale=0.9, coat=0.3, tint=(0.55, 0.42, 0.32))
BRASS = flat("MB Brass", (0.80, 0.55, 0.24), metal=1.0, rough=0.28)   # antique brass (0.92 read pale in macro)
GILT = flat("MB Gilded Bedplate", (0.72, 0.52, 0.25), metal=1.0, rough=0.38)
STEEL = flat("MB Comb Steel", (0.80, 0.80, 0.82), metal=1.0, rough=0.16)
PIN = flat("MB Pin Steel", (0.86, 0.86, 0.88), metal=1.0, rough=0.10)
BLUED = flat("MB Blued Steel", (0.10, 0.14, 0.32), metal=1.0, rough=0.25)   # governor fly, screws
LEAD = flat("MB Lead Weight", (0.20, 0.20, 0.21), metal=0.8, rough=0.55)
VELVET, vt, vb = principled("MB Velvet")
set_in(vb, base=(0.18, 0.012, 0.02), rough=1.0, spec=0.2, sheen=1.0)
GLASS = flat("MB Museum Glass", (1, 1, 1), rough=0.0, trans=1.0, ior=1.12)    # low IOR: mechanism shows through
PAPER = flat("MB Tune Card", (0.86, 0.78, 0.62), rough=0.8)

# ---------------------------------------------------------------- the room
floor = box("Floor", (8, 8, 0.02), (0, 0, -0.01), OAK_FLOOR, bevel=0)
table = group("Table", append_asset("gothic_coffee_table"))
clock = group("Mantel Clock", append_asset("mantel_clock_01"), (-0.24, 0.34, TABLE_TOP), math.radians(14), 0.42)
candles = group("Candleholders", append_asset("brass_candleholders"), (0.27, 0.36, TABLE_TOP), math.radians(-20), 0.5)
window = bpy.data.lights.new("Window", "AREA")
window.shape, window.size, window.size_y = "RECTANGLE", 1.6, 2.2
window.energy, window.color = 420.0, (1.0, 0.86, 0.70)          # warm afternoon light through the curtains
wl = link(bpy.data.objects.new("Window", window))
wl.location = (-1.9, 1.2, 1.9)
wl.rotation_euler = (math.radians(55), 0, math.radians(-125))
fill = bpy.data.lights.new("Fill", "AREA")
fill.size, fill.energy, fill.color = 2.0, 60.0, (0.85, 0.9, 1.0)
fl = link(bpy.data.objects.new("Fill", fill))
fl.location, fl.rotation_euler = (1.6, -1.4, 1.6), (math.radians(55), 0, math.radians(48))

# ---------------------------------------------------------------- the music box
W, D, H = 0.30, 0.20, 0.13             # case outside; tall enough that the macro camera can look DOWN at the comb under the glass
WALL = 0.012
z0 = TABLE_TOP
case = []
case.append(box("Case Floor", (W, D, WALL), (0, 0, z0 + WALL / 2), WALNUT))
for name, size, loc in (("Case Front", (W, WALL, H), (0, -D / 2 + WALL / 2, z0 + H / 2)),
                        ("Case Back", (W, WALL, H), (0, D / 2 - WALL / 2, z0 + H / 2)),
                        ("Case Left", (WALL, D - 2 * WALL, H), (-W / 2 + WALL / 2, 0, z0 + H / 2)),
                        ("Case Right", (WALL, D - 2 * WALL, H), (W / 2 - WALL / 2, 0, z0 + H / 2))):
    case.append(box(name, size, loc, WALNUT, bevel=0.002))
plinth = box("Case Plinth", (W + 0.014, D + 0.014, 0.012), (0, 0, z0 + 0.006), WALNUT, bevel=0.003)
inlay = box("Front Inlay", (W * 0.82, 0.0015, H * 0.42), (0, -D / 2 - 0.0002, z0 + H * 0.52), ROSE, bevel=0.0005)
for sx in (-1, 1):                         # brass corner caps
    for sy in (-1, 1):
        box(f"Corner {sx}{sy}", (0.016, 0.016, 0.014), (sx * (W / 2 - 0.004), sy * (D / 2 - 0.004), z0 + H - 0.006), BRASS, 0.002)
escutcheon = cyl("Keyhole", 0.006, 0.002, (0, -D / 2 - 0.001, z0 + H * 0.62), "Y", 32, BRASS)
inside_lining = box("Velvet Floor", (W - 2 * WALL - 0.002, D - 2 * WALL - 0.002, 0.002), (0, 0, z0 + WALL + 0.001), VELVET, 0)

# outer lid, hinged at the back edge, open 105 degrees: shows the tune card inside it
lid_pivot = link(bpy.data.objects.new("Lid Hinge", None))
lid_pivot.location = (0, D / 2, z0 + H)
lid = box("Outer Lid", (W + 0.008, D + 0.008, 0.016), (0, -D / 2, 0.008), WALNUT, bevel=0.003)
lid_inlay = box("Lid Inlay", (W * 0.74, D * 0.6, 0.0012), (0, -D / 2, 0.0166), ROSE, 0.0004)
card = box("Lid Velvet", (W * 0.86, D * 0.80, 0.0015), (0, -D / 2, -0.0008), VELVET, 0.0004)
card_rim = box("Lid Brass Rim", (W * 0.88, D * 0.82, 0.0008), (0, -D / 2, -0.0002), BRASS, 0.0003)
for part in (lid, lid_inlay, card, card_rim):
    part.parent = lid_pivot
# user 2026-12-13: "the music box would open up and then we go inside": closed while the camera
# sits in the room (melody muffled), swings open 1.8-3.8 s, then the push-in begins
LID_OPEN_T0, LID_OPEN_T1 = 1.8, 3.8
lid_pivot.rotation_mode = "XYZ"
key(lid_pivot, "rotation_euler", 1, 0.0, 0)
key(lid_pivot, "rotation_euler", 1 + LID_OPEN_T0 * FPS, 0.0, 0)
key(lid_pivot, "rotation_euler", 1 + LID_OPEN_T1 * FPS, math.radians(-105), 0)

# inner glass lid (closed): frame + museum glass pane + brass knob
GZ = z0 + H - 0.004
glass_frame = []
for name, size, loc in (("Glass Frame F", (W - 2 * WALL, 0.008, 0.005), (0, -D / 2 + WALL + 0.004, GZ)),
                        ("Glass Frame B", (W - 2 * WALL, 0.008, 0.005), (0, D / 2 - WALL - 0.004, GZ)),
                        ("Glass Frame L", (0.008, D - 2 * WALL, 0.005), (-W / 2 + WALL + 0.004, 0, GZ)),
                        ("Glass Frame R", (0.008, D - 2 * WALL, 0.005), (W / 2 - WALL - 0.004, 0, GZ))):
    glass_frame.append(box(name, size, loc, WALNUT, 0.001))
pane = box("Glass Pane", (W - 2 * WALL - 0.012, D - 2 * WALL - 0.012, 0.002), (0, 0, GZ), GLASS, 0)

# bedplate
BZ = z0 + WALL + 0.004
bed = box("Bedplate", (W - 2 * WALL - 0.01, D - 2 * WALL - 0.01, 0.006), (0, 0, BZ), GILT, 0.0015)

# cylinder (axis X), behind the comb
CYL_R, CYL_L = 0.021, 0.152
CX, CY, CZ = -0.025, 0.030, BZ + 0.044
cylinder_root = link(bpy.data.objects.new("Cylinder Rotor", None))
cylinder_root.location = (CX, CY, CZ)
drum = cyl("Cylinder", CYL_R, CYL_L, (0, 0, 0), "X", 128, BRASS, bevel=0.0008)
drum.parent = cylinder_root
for sx in (-1, 1):
    end_cap = cyl(f"Cylinder Cap {sx}", CYL_R * 0.96, 0.003, (sx * (CYL_L / 2 + 0.0015), 0, 0), "X", 96, BRASS)
    end_cap.parent = cylinder_root
arbor = cyl("Arbor", 0.0025, CYL_L + 0.05, (0, 0, 0), "X", 32, STEEL)
arbor.parent = cylinder_root
great_wheel = gear("Great Wheel", 0.03, 72, 0.003, (-CYL_L / 2 - 0.006, 0, 0), BRASS, "X")
great_wheel.parent = cylinder_root
for sx in (-1, 1):                         # bearing blocks
    box(f"Bearing {sx}", (0.012, 0.022, CZ - BZ + 0.006), (CX + sx * (CYL_L / 2 + 0.012), CY, (CZ + BZ) / 2), BRASS, 0.001)

# comb: one tooth per pitch, bass (long) on the left; tips touch the cylinder front-top
TEETH_PER_PITCH = 2                        # duplicated teeth, like quality boxes: slimmer, denser comb
N_TEETH = len(PITCHES) * TEETH_PER_PITCH
PITCH_X = CYL_L / N_TEETH
TOOTH_W = PITCH_X * 0.70                    # leaves a lane between teeth for the other tunes' pins
CONTACT_A = math.radians(160)              # angle on the cylinder (from +Y) where pins meet the tips
tip_y = CY + CYL_R * math.cos(CONTACT_A) - 0.0006
tip_z = CZ + CYL_R * math.sin(CONTACT_A) + 0.0008
COMB_BASE_Y = tip_y - 0.050
comb_base = box("Comb Base", (CYL_L + 0.012, 0.016, 0.007), (CX, COMB_BASE_Y - 0.008, tip_z - 0.001), STEEL, 0.0012)
box("Comb Block", (CYL_L + 0.02, 0.022, tip_z - BZ - 0.004), (CX, COMB_BASE_Y - 0.01, (tip_z + BZ) / 2 - 0.004), GILT, 0.0015)
for k in range(4):                         # comb screws
    cyl(f"Comb Screw {k}", 0.0022, 0.0015, (CX - CYL_L / 2 + 0.02 + k * (CYL_L - 0.04) / 3, COMB_BASE_Y - 0.008, tip_z + 0.0028), "Z", 24, BLUED)
teeth = {}                                 # (midi, copy) -> pivot
tooth_x = {}
for i in range(N_TEETH):
    midi, copy = PITCHES[i // TEETH_PER_PITCH], i % TEETH_PER_PITCH
    x = CX - CYL_L / 2 + PITCH_X * (i + 0.5)
    frac = i / max(1, N_TEETH - 1)
    pivot = link(bpy.data.objects.new(f"Tooth Pivot {midi}.{copy}", None))
    pivot.location = (x, COMB_BASE_Y, tip_z)
    length = (tip_y - COMB_BASE_Y)
    thick = 0.0015 - 0.0006 * frac           # bass teeth thicker
    tooth = box(f"Tooth {midi}.{copy}", (TOOTH_W, length, thick), (0, length / 2, 0), STEEL, 0.0002, 1)
    tooth.parent = pivot
    if frac < 0.3:                           # lead weights under the bass teeth (real boxes do this)
        lw = box(f"Lead {midi}.{copy}", (TOOTH_W * 0.9, 0.006, 0.004), (0, length * 0.72, -thick / 2 - 0.002), LEAD, 0.0008)
        lw.parent = pivot
    teeth[(midi, copy)] = pivot
    tooth_x[(midi, copy)] = x - CX

# each note alternates between its pitch's two teeth
use_count = {}
for n in notes["notes"]:
    k = use_count.get(n["midi"], 0)
    n["tooth"] = (n["midi"], k % TEETH_PER_PITCH)
    use_count[n["midi"]] = k + 1

# pins: the cylinder turns so its front surface moves UP past the tips (theta = -omega*t)
OMEGA = 0.82 * 2 * math.pi / notes["notes"][-1]["t"]          # whole tune on 82% of one turn
pin_mesh = None
for n in notes["notes"]:
    x = tooth_x[n["tooth"]]
    a0 = CONTACT_A + OMEGA * n["t"]
    pin = cyl(f"Pin {n['t']:.3f}", 0.00045, 0.0018, (0, 0, 0), "Z", 12, PIN)
    pin.rotation_euler = (a0 - math.pi / 2, 0, 0)   # stand radially out of the surface
    pin.location = (x, (CYL_R + 0.0007) * math.cos(a0), (CYL_R + 0.0007) * math.sin(a0))
    pin.parent = cylinder_root
# the other tunes on the cylinder: real multi-tune cylinders shift sideways to change tune, so
# their pins sit between the teeth and pass without plucking. 9 more tunes' worth of pins in
# those lanes (9 tunes) gives the dense "hedgehog" look of a real cylinder (the playing tune is unchanged).
import random
rng = random.Random(88)
lanes = [-CYL_L / 2 + PITCH_X * k for k in range(1, N_TEETH)]
for k in range(9 * len(notes["notes"])):
    x = rng.choice(lanes)
    a0 = rng.uniform(0, 2 * math.pi)
    pin = cyl(f"Other Tune Pin {k}", 0.00045, 0.0018, (0, 0, 0), "Z", 12, PIN)
    pin.rotation_euler = (a0 - math.pi / 2, 0, 0)
    pin.location = (x, (CYL_R + 0.0007) * math.cos(a0), (CYL_R + 0.0007) * math.sin(a0))
    pin.parent = cylinder_root
cylinder_root.rotation_mode = "XYZ"
key(cylinder_root, "rotation_euler", 1, 0.0, 0, "LINEAR")
key(cylinder_root, "rotation_euler", FRAMES, -OMEGA * (FRAMES - 1) / FPS, 0, "LINEAR")

# tooth pluck: lifted by the pin just before t, released at t, rings out fast
LIFT = math.radians(2.2)
for n in notes["notes"]:
    pv = teeth[n["tooth"]]
    f = 1 + n["t"] * FPS
    for df, amount in ((-6, 0.0), (-0.4, LIFT), (1, -0.55 * LIFT), (2, 0.30 * LIFT), (3, -0.15 * LIFT), (5, 0.0)):
        key(pv, "rotation_euler", f + df, amount, 0, "BEZIER")

# spring barrel + governor (fly) at the right: they turn while the tune plays
barrel = cyl("Spring Barrel", 0.026, 0.03, (CX + CYL_L / 2 + 0.045, CY + 0.02, BZ + 0.03), "X", 96, BRASS, 0.001)
gear("Barrel Ratchet", 0.018, 24, 0.003, (CX + CYL_L / 2 + 0.028, CY + 0.02, BZ + 0.03), STEEL, "X")
GOV = (W / 2 - WALL - 0.03, -0.035, BZ + 0.004)
gov_post = cyl("Governor Post", 0.0025, 0.07, (GOV[0], GOV[1], GOV[2] + 0.035), "Z", 24, BRASS)
fly = link(bpy.data.objects.new("Governor Fly", None))
fly.location = (GOV[0], GOV[1], GOV[2] + 0.062)
worm = cyl("Endless Screw", 0.0035, 0.024, (0, 0, -0.016), "Z", 32, STEEL)
worm.parent = fly
for s in (-1, 1):
    vane = box(f"Fly Vane {s}", (0.022, 0.0008, 0.012), (s * 0.012, 0, 0), BLUED, 0.0004)
    vane.parent = fly
key(fly, "rotation_euler", 1, 0.0, 2, "LINEAR")
key(fly, "rotation_euler", FRAMES, 2 * math.pi * 5.0 * (FRAMES - 1) / FPS, 2, "LINEAR")    # 5 turns/s

# hidden warm light inside the box so the mechanism reads in macro
inner = bpy.data.lights.new("Box Glow", "AREA")
inner.size, inner.size_y, inner.shape = 0.22, 0.10, "RECTANGLE"
inner.energy, inner.color = 0.9, (1.0, 0.82, 0.62)
il = link(bpy.data.objects.new("Box Glow", inner))
il.location = (0, -0.01, GZ - 0.003)
il.visible_camera = False
il.visible_glossy = False

# ---------------------------------------------------------------- camera: room -> through the lid -> macro
cam_data = bpy.data.cameras.new("Camera")
cam = link(bpy.data.objects.new("Camera", cam_data))
sc.camera = cam
target = link(bpy.data.objects.new("Look At", None))
track = cam.constraints.new("TRACK_TO")
track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
cam_data.dof.use_dof = True
cam_data.dof.focus_object = target
cam_data.clip_start = 0.002
# user on the rough preview (2026-12-13): "the camera might move a bit too fast and too much" ->
# fewer, slower moves: a near-still room shot while the lid opens, ONE eased push into the box
# (the lens widens gradually over the whole push instead of in steps), then a slow drift along
# the comb to the end (the rise to the overhead view is gone)
# user 2026-12-13 ("the camera angle is a little bit mid") -> angle tests, picked path:
# R1 low hero at tabletop height while the lid opens, crane up and over the front edge,
# down through the glass, then I2: low along the comb from its treble end, drifting slowly.
PASS_T, MACRO_T = 9.6, 10.8
shots = [   # (seconds, camera location, look-at, lens, f-stop)
    # R1 low hero; 0.95 m back so the box AND the whole opening lid fit the 9:16 frame (at 0.62 m
    # the box filled the width and the lid left the top of the frame, rough preview 4)
    (0.0, (0.09, -0.95, z0 + 0.060), (0.0, 0.0, z0 + 0.130), 35, 2.8),
    (LID_OPEN_T1, (0.08, -0.85, z0 + 0.065), (0.0, 0.0, z0 + 0.130), 35, 2.8),
    (6.6, (0.04, -0.30, z0 + 0.200), (0.0, 0.0, z0 + 0.070), 30, 4.0),          # crane up
    (8.5, (0.06, -0.10, z0 + 0.170), (CX, tip_y, tip_z), 24, 8.0),              # over the front edge
    (PASS_T, (0.07, -0.04, GZ + 0.001), (-0.04, 0.0, tip_z), 22, 14.0),         # at the glass plane
    (MACRO_T, (0.075, -0.022, z0 + 0.092), (-0.080, 0.002, z0 + 0.066), 22, 22.0),   # I2
    (END_T, (0.045, -0.020, z0 + 0.090), (-0.110, 0.004, z0 + 0.066), 22, 22.0),     # slow drift
]
DRONE_END_T = END_T
for t, loc, look, lens, fstop in shots:
    f = 1 + t * FPS
    key(cam, "location", f, Vector(loc))
    key(target, "location", f, Vector(look))
    cam_data.lens = lens
    cam_data.keyframe_insert("lens", frame=f)
    cam_data.dof.aperture_fstop = fstop
    cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
DRONE_F0, DRONE_F1 = 1 + MACRO_T * FPS, 1 + DRONE_END_T * FPS
for ob in (cam, target):                   # the drone glide along the comb is slow and even
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if abs(kp.co.x - DRONE_F0) < 0.5:
                kp.interpolation = "LINEAR"

# the glass pane disappears once the camera is through it (and casts no shadow then)
for f, hidden in ((1 + PASS_T * FPS, False), (2 + PASS_T * FPS, True)):  # camera is at the pane's plane here
    pane.hide_render = hidden
    pane.keyframe_insert("hide_render", frame=f)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"music box scene -> {OUT}: {N_TEETH} teeth ({TEETH_PER_PITCH} per pitch), {len(notes['notes'])} pins, {FRAMES} frames, omega {math.degrees(OMEGA):.1f} deg/s")
