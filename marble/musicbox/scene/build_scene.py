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
# "xmas" (2026-12-13, Carol of the Bells demo): Christmas Eve room (dusk HDRI, lit candles, an
# out-of-focus tree of fairy lights + a garland), and every playing pin is a tiny warm light that
# flashes the moment it plucks its tooth, so the song lights up along the cylinder.
XMAS = "xmas" in args[2:]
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


def sphere(name, r, loc, mat=None, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=r)
    ob = from_bm(name, bm, mat, smooth=True)
    ob.location = loc
    return ob


def flat_shape(name, outline, depth, mat=None):
    """A flat polygon (outline in its local XY plane) given a thickness along Z."""
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y, -depth / 2)) for x, y in outline]
    top = [bm.verts.new((x, y, depth / 2)) for x, y in outline]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bottom)))
    n = len(outline)
    for i in range(n):
        bm.faces.new((bottom[i], bottom[(i + 1) % n], top[(i + 1) % n], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(name, bm, mat)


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
TOOTH_FLASH = 14.0                    # xmas: emission of a comb tooth as it is plucked
PIN = flat("MB Pin Steel", (0.86, 0.86, 0.88), metal=1.0, rough=0.10)
PIN_IDLE = 0.002                      # xmas: resting glow of a playing pin (fraction of the flash)
PIN_FLASH = 300.0                     # xmas: emission strength at the pluck (pins are 0.9 mm wide)
if XMAS:
    PIN_LIGHT = bpy.data.materials.new("MB Pin Light")
    PIN_LIGHT.use_nodes = True
    pnt = PIN_LIGHT.node_tree
    pbsdf = pnt.nodes["Principled BSDF"]
    # polished gold pin when unlit (a pale non-metal base read as glowing in the box light)
    pbsdf.inputs["Base Color"].default_value = (0.85, 0.66, 0.38, 1)
    pbsdf.inputs["Metallic"].default_value = 1.0
    pbsdf.inputs["Roughness"].default_value = 0.15
    pbsdf.inputs["Emission Color"].default_value = (1.0, 0.60, 0.25, 1)
    pattr = pnt.nodes.new("ShaderNodeAttribute")
    pattr.attribute_type, pattr.attribute_name = "OBJECT", "glow"
    pmul = pnt.nodes.new("ShaderNodeMath")
    pmul.operation = "MULTIPLY"
    pmul.inputs[1].default_value = PIN_FLASH
    pnt.links.new(pattr.outputs["Fac"], pmul.inputs[0])
    pnt.links.new(pmul.outputs[0], pbsdf.inputs["Emission Strength"])
BLUED = flat("MB Blued Steel", (0.10, 0.14, 0.32), metal=1.0, rough=0.25)   # governor fly, screws
LEAD = flat("MB Lead Weight", (0.20, 0.20, 0.21), metal=0.8, rough=0.55)
VELVET, vt, vb = principled("MB Velvet")
set_in(vb, base=(0.18, 0.012, 0.02), rough=1.0, spec=0.2, sheen=1.0)
if XMAS:
    # Christmas colours (user, 2026-12-13: "the music box could maybe be Christmas theme colors"):
    # red lacquer over a light wood (grain still shows), gold inlays, emerald velvet
    WALNUT = scanned_wood("MB Christmas Red Lacquer", "dark_wood", scale=5.0, tint=(1.0, 0.10, 0.15))   # light oak x red read orange/toy-like under the warm light (2 tries)
    ROSE = flat("MB Gold Leaf Inlay", (0.88, 0.64, 0.30), metal=1.0, rough=0.30)
    set_in(vb, base=(0.006, 0.075, 0.030))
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

if XMAS:
    # dusk: the room HDRI dimmed and cooled (the windows read as blue evening), daylight lamps down
    tint = wn.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs["B"].default_value = (0.45, 0.55, 0.85, 1)
    world.node_tree.links.new(env.outputs["Color"], tint.inputs["A"])
    world.node_tree.links.new(tint.outputs["Result"], wn["Background"].inputs["Color"])
    wn["Background"].inputs["Strength"].default_value = 0.22
    window.energy, window.color = 70.0, (0.62, 0.72, 1.0)         # cold evening light from the window
    fill.energy = 6.0

    def glow_mat(name, color, strength):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        em.inputs["Color"].default_value = (*color, 1)
        em.inputs["Strength"].default_value = strength
        nt.links.new(em.outputs[0], out.inputs[0])
        return m

    # candle flames: the asset has flame meshes with their own material; light them
    for o in candles.children_recursive if hasattr(candles, "children_recursive") else []:
        for slot in getattr(o, "material_slots", []):
            if slot.material and "flame" in slot.material.name:
                slot.material = glow_mat("MB Candle Flame", (1.0, 0.55, 0.18), 160.0)
    flame_light = bpy.data.lights.new("Candle Glow", "POINT")
    flame_light.energy, flame_light.color, flame_light.shadow_soft_size = 6.0, (1.0, 0.55, 0.22), 0.04
    link(bpy.data.objects.new("Candle Glow", flame_light)).location = (0.27, 0.36, TABLE_TOP + 0.40)

    # a tree of fairy lights behind the box (left) and a garland across the back; at f/2.8 they
    # are soft bokeh discs. Warm white with a few gold/amber ones, like classic tree lights.
    import random as _r
    fr = _r.Random(25)
    bulb_mats = [glow_mat(f"MB Fairy Light {i}", c, 30.0) for i, c in
                 enumerate([(1.0, 0.72, 0.38), (1.0, 0.62, 0.28), (1.0, 0.80, 0.52), (1.0, 0.50, 0.20)])]
    bulb_mesh = None
    def bulb(loc):
        b = cyl("Fairy Light", 0.006, 0.010, loc, "Z", 10, fr.choice(bulb_mats))
        return b
    # the tree (user, 2026-12-13: "the tree … needs to be extremely high definition"): a real
    # scanned fir (two Poly Haven fir_sapling_medium variants joined for a fuller tree), decorated
    # on its real needles further down (fir.decorate). Was a green cone with lights on it.
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "xmastree"))
    import fir  # noqa: E402
    TREE_X, TREE_Y, TREE_H = -0.55, 1.25, 1.80
    real_tree = fir.load_fir(sc, ("a", "b"), TREE_H, (TREE_X, TREE_Y, 0.0), rotation_deg=30)
    tree_glow = bpy.data.lights.new("Tree Glow", "POINT")
    tree_glow.energy, tree_glow.color, tree_glow.shadow_soft_size = 40.0, (1.0, 0.62, 0.30), 0.4
    link(bpy.data.objects.new("Tree Glow", tree_glow)).location = (TREE_X, TREE_Y - 0.3, 0.9)
    # warm key from the front left (a fire out of shot): the first still showed the box as a dark
    # silhouette against the window
    fire = bpy.data.lights.new("Fireside", "AREA")
    fire.size, fire.energy, fire.color = 0.7, 28.0, (1.0, 0.58, 0.30)
    fo = link(bpy.data.objects.new("Fireside", fire))
    fo.location = (-0.85, -0.85, TABLE_TOP + 0.30)
    fo.rotation_euler = (math.radians(75), 0, math.radians(-45))
    fo.visible_camera = False

    # soft glow around every light (compositor fog glow), so pins/bulbs/flames read as lights
    sc.use_nodes = True
    ct = sc.node_tree
    rl, comp = ct.nodes.get("Render Layers"), ct.nodes.get("Composite")
    glare = ct.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    for attr, val in (("quality", "HIGH"), ("threshold", 1.5), ("size", 7), ("mix", -0.6)):
        if hasattr(glare, attr):
            setattr(glare, attr, val)
    for name, val in (("Threshold", 2.5), ("Strength", 0.25), ("Size", 0.4)):
        if name in glare.inputs:
            glare.inputs[name].default_value = val
    ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ct.links.new(glare.outputs["Image"], comp.inputs["Image"])
    for k in range(70):                        # garland: three drooping swags across the back wall
        u = k / 69
        x = -0.95 + 1.9 * u
        sag = 0.12 * math.sin(math.pi * ((u * 3) % 1.0))
        bulb((x, 1.75, 1.30 - sag))

    # user on the demo (2026-12-13): "not horrible … even more Christmas themed" ->
    # ornaments + a glowing star on the tree, snow falling outside, holly on the table,
    # fairy lights behind the box for the macro shots, a gold snowflake inside the lid (below)
    RED_GLASS, _, rb = principled("MB Ornament Red")
    set_in(rb, base=(0.55, 0.015, 0.02), metal=0.7, rough=0.12)
    GOLD_GLASS, _, gb = principled("MB Ornament Gold")
    set_in(gb, base=(0.85, 0.60, 0.22), metal=1.0, rough=0.18)
    SILVER_GLASS, _, sb = principled("MB Ornament Silver")
    set_in(sb, base=(0.90, 0.90, 0.92), metal=1.0, rough=0.10)
    fol, tree_top = fir.decorate(real_tree, link, sphere, fr, bulb_mats, [RED_GLASS, RED_GLASS, GOLD_GLASS, SILVER_GLASS],
                                 n_bulbs=420, n_orns=64)
    star_pts = [((0.075 if i % 2 == 0 else 0.032) * math.sin(i * math.pi / 5),
                 (0.075 if i % 2 == 0 else 0.032) * math.cos(i * math.pi / 5)) for i in range(10)]
    star = flat_shape("Tree Star", star_pts, 0.018, glow_mat("MB Star", (1.0, 0.70, 0.30), 25.0))
    star.rotation_euler = (math.radians(90), 0, 0)          # face the room
    star.location = (TREE_X, TREE_Y, tree_top + 0.05)

    # snow outside: slow flakes in a slab beyond the garland, each falling on a loop (it jumps back
    # to the top below the table line, out of sight); a little noise sway
    SNOW = glow_mat("MB Snow", (0.85, 0.90, 1.0), 1.2)
    for k in range(520):
        x, y = fr.uniform(-1.7, 1.7), fr.uniform(2.1, 3.0)
        flake = sphere("Snowflake", fr.uniform(0.004, 0.008), (x, y, 2.8), SNOW, 8)
        period = 2.8 / fr.uniform(0.12, 0.24) * FPS
        a = fr.uniform(-period, 0)
        for f, z in ((a, 2.8), (a + period, 0.0)):
            flake.location.z = z
            flake.keyframe_insert("location", index=2, frame=f)
        fc = flake.animation_data.action.fcurves.find("location", index=2)
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")
        flake.keyframe_insert("location", index=0, frame=1)
        sway = flake.animation_data.action.fcurves.find("location", index=0).modifiers.new("NOISE")
        sway.scale, sway.strength, sway.phase = 90.0, 0.05, fr.uniform(0, 100)

    # holly sprig on the table, front right of the box (glossy dark leaves, red berries)
    HOLLY, _, hb = principled("MB Holly Leaf")
    set_in(hb, base=(0.01, 0.07, 0.025), rough=0.25)
    BERRY, _, bb = principled("MB Holly Berry")
    set_in(bb, base=(0.55, 0.01, 0.015), rough=0.15)
    leaf_pts = []
    for i in range(25):                        # a spiky holly leaf, 5 cm long, tip at +x
        u = i / 24
        w = 0.011 * math.sin(math.pi * u) * (1.3 if i % 4 == 2 else 0.85)
        leaf_pts.append((0.05 * u, w))
    leaf_pts += [(x, -y) for x, y in reversed(leaf_pts[1:-1])]
    HX, HY = 0.205, -0.17
    for k, (yaw, tilt) in enumerate(((-20, 8), (35, 12), (95, 6), (150, 10), (210, 9))):
        leaf = flat_shape("Holly Leaf", leaf_pts, 0.0012, HOLLY)
        leaf.location = (HX, HY, TABLE_TOP + 0.004 + 0.002 * k)
        leaf.rotation_euler = (math.radians(tilt), math.radians(-6), math.radians(yaw))
    for k in range(6):
        ang = k * 1.1
        sphere("Holly Berry", 0.0055, (HX + 0.007 * math.cos(ang), HY + 0.007 * math.sin(ang),
                                       TABLE_TOP + 0.013 + 0.003 * (k % 2)), BERRY, 12)

    # fairy lights the macro camera sees past the box (it looks along -x): a garland out at x=-1.3
    for k in range(48):
        u = k / 47
        sag = 0.10 * math.sin(math.pi * ((u * 2) % 1.0))
        bulb((-1.3, -0.8 + 1.6 * u, 0.98 - sag))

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
def snowflake(parent, cx, cy, z, size, mat):
    """A gold six-armed snowflake in the parent's local XY plane, centred at (cx, cy, z); size 1 =
    6.4 cm arms. box() bakes its loc into the mesh, so pieces are built at the origin and moved
    (rotating baked pieces swung them around the lid corner: the first try came out scattered)."""
    parts = [cyl("Snowflake Hub", 0.0065 * size, 0.0012, (0, 0, 0), "Z", 24, mat)]
    parts[0].location = (cx, cy, z)
    for k in range(6):
        a = k * math.pi / 3
        arm = box("Snowflake Arm", (0.0040 * size, 0.064 * size, 0.0012), (0, 0, 0), mat, 0.0003, 1)
        arm.location = (cx + 0.032 * size * math.sin(a), cy + 0.032 * size * math.cos(a), z)
        arm.rotation_euler = (0, 0, -a)
        parts.append(arm)
        for side in (-1, 1):
            for rr, ln in ((0.038, 0.017), (0.054, 0.011)):
                b = box("Snowflake Branch", (0.0030 * size, ln * size, 0.0012), (0, 0, 0), mat, 0.0002, 1)
                ba = a + side * math.radians(45)
                b.location = (cx + size * (rr * math.sin(a) + ln / 2 * math.sin(ba)),
                              cy + size * (rr * math.cos(a) + ln / 2 * math.cos(ba)), z)
                b.rotation_euler = (0, 0, -ba)
                parts.append(b)
    for part in parts:
        part.parent = parent
    return parts


if XMAS:
    FLAKE_GOLD = flat("MB Snowflake Gold", (0.95, 0.72, 0.36), metal=1.0, rough=0.32)   # rougher: catches the warm light instead of mirroring the dark room
    snowflake(lid_pivot, 0, -D / 2, -0.0016 - 0.0005, 1.0, FLAKE_GOLD)        # under the lid velvet

    # detail on the plain gold front plate (user: "a shit ton of detail for all of the things"):
    # a raised gold border and a small snowflake, as if engraved/applied on the plate
    plate = link(bpy.data.objects.new("Front Plate Ornament", None))
    plate.location = (0, -D / 2 - 0.0010, z0 + H * 0.52)
    plate.rotation_euler = (math.radians(90), 0, 0)          # local XY = the plate's face; local Z points out of it
    bpx, bpz = W * 0.82 / 2 - 0.005, H * 0.42 / 2 - 0.004
    for name, size, loc in (("Plate Border Top", (2 * bpx, 0.0018, 0.0008), (0, bpz, 0)),
                            ("Plate Border Bottom", (2 * bpx, 0.0018, 0.0008), (0, -bpz, 0)),
                            ("Plate Border Left", (0.0018, 2 * bpz, 0.0008), (-bpx, 0, 0)),
                            ("Plate Border Right", (0.0018, 2 * bpz, 0.0008), (bpx, 0, 0))):
        bar = box(name, size, (0, 0, 0), FLAKE_GOLD, 0.0003, 1)
        bar.location = loc
        bar.parent = plate
    for sx in (-0.085, 0.085):                                # the pull knob sits at the centre
        snowflake(plate, sx, 0, 0, 0.30, FLAKE_GOLD)

    # a wrapped present on the table, left of the box: green paper, gold ribbon and bow
    PAPER_GREEN, _, pgb = principled("MB Gift Paper")
    set_in(pgb, base=(0.012, 0.10, 0.040), rough=0.35, sheen=0.3)
    RIBBON = flat("MB Gift Ribbon", (0.90, 0.66, 0.28), metal=0.6, rough=0.25)
    GX, GY, GS, GH = -0.252, 0.035, 0.085, 0.072
    box("Gift", (GS, GS, GH), (GX, GY, z0 + GH / 2), PAPER_GREEN, 0.0015)
    box("Gift Ribbon X", (GS + 0.0015, 0.012, GH + 0.0015), (GX, GY, z0 + GH / 2), RIBBON, 0.0004)
    box("Gift Ribbon Y", (0.012, GS + 0.0015, GH + 0.0015), (GX, GY, z0 + GH / 2), RIBBON, 0.0004)
    for k, yaw in enumerate((35, 215)):                       # bow: two flattened loops
        loop = sphere("Gift Bow", 0.017, (0, 0, 0), RIBBON, 20)
        loop.scale = (1.0, 0.45, 0.55)
        loop.rotation_euler = (0, math.radians(-25 if k else 25), math.radians(yaw))
        loop.location = (GX + 0.013 * math.cos(math.radians(yaw)), GY + 0.013 * math.sin(math.radians(yaw)),
                         z0 + GH + 0.008)

LID_OPEN_T0, LID_OPEN_T1 = 1.8, 3.8
lid_pivot.rotation_mode = "XYZ"
key(lid_pivot, "rotation_euler", 1, 0.0, 0)
key(lid_pivot, "rotation_euler", 1 + LID_OPEN_T0 * FPS, 0.0, 0)
key(lid_pivot, "rotation_euler", 1 + LID_OPEN_T1 * FPS, math.radians(-105), 0)

# no inner glass lid (user, 2026-12-13: "a glass reflective film … going through it looks a
# little bit weird … make it cleaner or remove it"): removed. GZ stays as the old glass height,
# a reference plane for the camera path and the inner light.
GZ = z0 + H - 0.004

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
tooth_obj = {}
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
    tooth_obj[(midi, copy)] = tooth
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
    pin = cyl(f"Pin {n['t']:.3f}", 0.00045, 0.0018, (0, 0, 0), "Z", 12, PIN_LIGHT if XMAS else PIN)
    # xmas: dim fairy light, flashes as it plucks, fades while it turns over the top (keys below).
    # Demo stills: at strength 2500 the fading pins blew out to white streaks; 300 keeps the colour.
    n["pin_ob"] = pin
    pin.rotation_euler = (a0 - math.pi / 2, 0, 0)   # stand radially out of the surface
    pin.location = (x, (CYL_R + 0.0007) * math.cos(a0), (CYL_R + 0.0007) * math.sin(a0))
    pin.parent = cylinder_root
# the other tunes on the cylinder: real multi-tune cylinders shift sideways to change tune, so
# their pins sit between the teeth and pass without plucking. 9 more tunes' worth of pins in
# those lanes (9 tunes) gives the dense "hedgehog" look of a real cylinder (the playing tune is unchanged).
import random
rng = random.Random(88)
lanes = [-CYL_L / 2 + PITCH_X * k for k in range(1, N_TEETH)]
for k in range(540):                     # 9 x Sweden's 60: the same "hedgehog" density for any song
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
def flash_keys(ob, hit_frames, idle, rise=2, peak_hold=0.10, fade=0.6):
    """Keyframe ob["glow"]: idle -> 1.0 at each hit -> 0.35 just after -> idle once faded. A hit
    that lands before the previous flash has faded restarts it without a dip in between."""
    keys = {1: idle}
    hits = sorted(hit_frames)
    for i, h in enumerate(hits):
        prev_done = i == 0 or h - rise > hits[i - 1] + fade * FPS
        nxt = hits[i + 1] if i + 1 < len(hits) else math.inf
        if prev_done:
            keys[max(1, h - rise)] = idle
        keys[h] = 1.0
        if nxt - rise > h + peak_hold * FPS:
            keys[h + peak_hold * FPS] = 0.35
        if nxt - rise > h + fade * FPS:
            keys[h + fade * FPS] = idle
    for f in sorted(keys):
        ob["glow"] = keys[f]
        ob.keyframe_insert('["glow"]', frame=f)


if XMAS:
    for n in notes["notes"]:
        flash_keys(n["pin_ob"], [1 + n["t"] * FPS], PIN_IDLE)

if XMAS:   # the plucked tooth glows: the melody runs along the comb like a string of lights
    TOOTH_LIGHT = STEEL.copy()
    TOOTH_LIGHT.name = "MB Comb Steel Light"
    tnt = TOOTH_LIGHT.node_tree
    tbsdf = tnt.nodes["Principled BSDF"]
    tbsdf.inputs["Emission Color"].default_value = (1.0, 0.58, 0.24, 1)
    tattr = tnt.nodes.new("ShaderNodeAttribute")
    tattr.attribute_type, tattr.attribute_name = "OBJECT", "glow"
    tmul = tnt.nodes.new("ShaderNodeMath")
    tmul.operation = "MULTIPLY"
    tmul.inputs[1].default_value = TOOTH_FLASH
    tnt.links.new(tattr.outputs["Fac"], tmul.inputs[0])
    tnt.links.new(tmul.outputs[0], tbsdf.inputs["Emission Strength"])
    hits_per_tooth = {}
    for n in notes["notes"]:
        hits_per_tooth.setdefault(n["tooth"], []).append(1 + n["t"] * FPS)
    for k, tob in tooth_obj.items():
        tob.data.materials[0] = TOOTH_LIGHT
        flash_keys(tob, hits_per_tooth.get(k, []), 0.0)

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
inner.energy, inner.color = (0.5 if XMAS else 0.9), (1.0, 0.82, 0.62)   # xmas: the pins add their own light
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

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print(f"music box scene -> {OUT}: {N_TEETH} teeth ({TEETH_PER_PITCH} per pitch), {len(notes['notes'])} pins, {FRAMES} frames, omega {math.degrees(OMEGA):.1f} deg/s")
