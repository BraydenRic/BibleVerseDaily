"""Build the marble-music instrument kit procedurally in Blender (no downloaded
models, no licences) and render a showcase sheet.

Why: the user wants the marble to hit the instrument that plays each note
(trumpet, drum, bells...) like @satisfy3dverse, not plain bars, and asked to
see the instruments before we use them (2026-12-12). Every piece is modelled
from primitives / lathe profiles / curves so it stays clean and glossy.

Each instrument is built at the origin with its STRIKE SURFACE facing +Z and
roughly 1.6 units wide, the size of a Marble Studio key, so it can later
replace a key's mesh.

    blender.exe -b --factory-startup --python marble/build_instruments.py -- <out_dir>
writes <out_dir>/instruments.blend and <out_dir>/instruments_showcase.png
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]


# ------------------------------------------------------------------ helpers --
def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def mat(name, color, metallic=0.0, rough=0.3, coat=0.0, transmission=0.0, emission=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = transmission
    if transmission:
        b.inputs["IOR"].default_value = 1.45
        m.surface_render_method = "DITHERED"
        if hasattr(m, "use_raytrace_refraction"):
            m.use_raytrace_refraction = True
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = 1.0
    return m


def smooth(ob, subsurf=0, bevel=0.0, segments=4):
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, segments, "ANGLE"
    if subsurf:
        mod = ob.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = mod.render_levels = subsurf
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def assign(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def lathe(name, profile, segments=96):
    """Spin a (radius, z) profile around Z into a closed-looking surface."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0.0, z)) for r, z in profile]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=math.tau, steps=segments, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def prim(kind, name, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**kw)
    ob = bpy.context.active_object
    ob.name = name
    return ob


def join(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
        bpy.context.view_layer.objects.active = p
        for mod in list(p.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


# -------------------------------------------------------------- materials --
BRASS = mat("Brass", (1.0, 0.70, 0.30), metallic=1.0, rough=0.16)
CHROME = mat("Chrome", (0.92, 0.92, 0.95), metallic=1.0, rough=0.06)
GOLD = mat("Gold", (1.0, 0.78, 0.38), metallic=1.0, rough=0.22)
GLASS = mat("Glass", (0.88, 0.96, 1.0), rough=0.02, transmission=1.0)
DRUMHEAD = mat("Drumhead", (0.97, 0.96, 0.93), rough=0.45)
CANDY = {
    "rose": mat("Candy Rose", (1.0, 0.25, 0.45), rough=0.22, coat=1.0),
    "sky": mat("Candy Sky", (0.20, 0.58, 1.0), rough=0.22, coat=1.0),
    "mint": mat("Candy Mint", (0.18, 0.85, 0.58), rough=0.22, coat=1.0),
    "lilac": mat("Candy Lilac", (0.62, 0.38, 1.0), rough=0.22, coat=1.0),
    "peach": mat("Candy Peach", (1.0, 0.62, 0.25), rough=0.22, coat=1.0),
}
WOOD = mat("Lacquer Wood", (0.55, 0.26, 0.10), rough=0.25, coat=1.0)


# ------------------------------------------------------------ instruments --
def xylophone_bar(colour="rose"):
    bar = prim("cube", "XyloBar_body", size=1.0)
    bar.scale = (1.6, 0.42, 0.12)
    bpy.ops.object.transform_apply(scale=True)
    smooth(bar, bevel=0.05, segments=5)
    assign(bar, CANDY[colour])
    pins = []
    for x in (-0.52, 0.52):
        p = prim("cylinder", "XyloBar_pin", radius=0.035, depth=0.2, location=(x, 0, 0.02), vertices=32)
        smooth(p, bevel=0.01, segments=3)
        assign(p, CHROME)
        pins.append(p)
    return join([bar] + pins, f"Inst_Xylophone_{colour}")


def handbell():
    profile = [(0.0, 0.62), (0.10, 0.62), (0.16, 0.58), (0.22, 0.48), (0.27, 0.32),
               (0.33, 0.16), (0.44, 0.04), (0.56, -0.02), (0.58, -0.05), (0.52, -0.04),
               (0.40, 0.03), (0.28, 0.16), (0.21, 0.32), (0.16, 0.46), (0.0, 0.50)]
    bell = lathe("Bell_body", profile)
    smooth(bell, subsurf=2)
    assign(bell, GOLD)
    handle = prim("cylinder", "Bell_handle", radius=0.06, depth=0.42, location=(0, 0, 0.82), vertices=48)
    smooth(handle, bevel=0.02)
    assign(handle, WOOD)
    knob = prim("uv_sphere", "Bell_knob", radius=0.1, location=(0, 0, 1.06), segments=48, ring_count=24)
    smooth(knob)
    assign(knob, WOOD)
    ob = join([bell, handle, knob], "Inst_Bell")
    ob.rotation_euler = (math.radians(90), 0, 0)   # lying on its side, mouth toward -Y: the side is the strike face
    bpy.ops.object.transform_apply(rotation=True)
    return ob


def drum(colour="sky"):
    shell = prim("cylinder", "Drum_shell", radius=0.6, depth=0.42, vertices=96)
    smooth(shell, bevel=0.015, segments=3)
    assign(shell, CANDY[colour])
    head = prim("cylinder", "Drum_head", radius=0.6, depth=0.03, location=(0, 0, 0.222), vertices=96)
    smooth(head)
    assign(head, DRUMHEAD)
    parts = [shell, head]
    for z in (0.232, -0.21):
        rim = prim("torus", "Drum_rim", major_radius=0.6, minor_radius=0.028, location=(0, 0, z),
                   major_segments=96, minor_segments=16)
        smooth(rim)
        assign(rim, CHROME)
        parts.append(rim)
    for i in range(8):                                   # tension lugs
        a = i / 8 * math.tau
        lug = prim("cube", "Drum_lug", size=1.0, location=(0.615 * math.cos(a), 0.615 * math.sin(a), 0))
        lug.scale = (0.035, 0.035, 0.16)
        lug.rotation_euler = (0, 0, a)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        smooth(lug, bevel=0.012)
        assign(lug, CHROME)
        parts.append(lug)
    return join(parts, f"Inst_Drum_{colour}")


def cymbal():
    profile = [(0.0, 0.10), (0.10, 0.10), (0.16, 0.06), (0.2, 0.035), (0.5, 0.0), (0.72, -0.035),
               (0.72, -0.045), (0.5, -0.012), (0.2, 0.02), (0.15, 0.045), (0.10, 0.075), (0.0, 0.08)]
    c = lathe("Cymbal_body", profile, segments=128)
    smooth(c, subsurf=1)
    assign(c, GOLD)
    nut = prim("cylinder", "Cymbal_nut", radius=0.05, depth=0.12, location=(0, 0, 0.12), vertices=32)
    smooth(nut, bevel=0.01)
    assign(nut, CHROME)
    return join([c, nut], "Inst_Cymbal")


def trumpet():
    parts = []
    # tubing: one bevelled curve from the mouthpiece, forward, a wrap loop, out to the bell
    cu = bpy.data.curves.new("Trumpet_tube", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.05
    cu.bevel_resolution = 6
    cu.resolution_u = 24
    sp = cu.splines.new("BEZIER")
    pts = [(-0.95, 0, 0.12), (-0.2, 0, 0.12), (0.45, 0, 0.12), (0.62, 0, -0.06),
           (0.45, 0, -0.2), (-0.35, 0, -0.2), (-0.52, 0, -0.04), (-0.35, 0, 0.0), (0.42, 0, 0.0)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    tube = bpy.data.objects.new("Trumpet_tube", cu)
    bpy.context.collection.objects.link(tube)
    bpy.context.view_layer.objects.active = tube
    tube.select_set(True)
    bpy.ops.object.convert(target="MESH")
    tube = bpy.context.active_object
    smooth(tube)
    assign(tube, BRASS)
    parts.append(tube)
    # bell: an exponential flare along +X at the end of the lead pipe
    flare = [(0.04, 0.0), (0.045, 0.2), (0.06, 0.34), (0.09, 0.43), (0.15, 0.5), (0.24, 0.54),
             (0.30, 0.555), (0.31, 0.545), (0.23, 0.53), (0.14, 0.49), (0.08, 0.42), (0.05, 0.3), (0.035, 0.0)]
    bell = lathe("Trumpet_bell", flare, segments=96)
    bell.rotation_euler = (0, math.radians(90), 0)
    bell.location = (0.42, 0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = bell
    bell.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True)
    smooth(bell, subsurf=1)
    assign(bell, BRASS)
    parts.append(bell)
    # three valves with pearl caps
    for x in (-0.12, 0.0, 0.12):
        v = prim("cylinder", "Trumpet_valve", radius=0.05, depth=0.42, location=(x, 0, -0.04), vertices=48)
        smooth(v, bevel=0.01)
        assign(v, BRASS)
        cap = prim("cylinder", "Trumpet_cap", radius=0.055, depth=0.05, location=(x, 0, 0.2), vertices=48)
        smooth(cap, bevel=0.012)
        assign(cap, CHROME)
        parts.append(v)
        parts.append(cap)
    mp = prim("cone", "Trumpet_mouthpiece", radius1=0.07, radius2=0.035, depth=0.14,
              location=(-1.0, 0, 0.12), rotation=(0, math.radians(90), 0), vertices=48)
    smooth(mp, bevel=0.01)
    assign(mp, CHROME)
    parts.append(mp)
    ob = join(parts, "Inst_Trumpet")
    ob.rotation_euler = (math.radians(90), 0, 0)   # lie flat: valves point at the camera (+Z)
    bpy.ops.object.transform_apply(rotation=True)
    return ob


def glass_bell():
    """The @satisfy3dverse-style glass mushroom bell on a chrome stem."""
    dome = lathe("GlassBell_dome", [(0.0, 0.42), (0.18, 0.40), (0.34, 0.33), (0.46, 0.20),
                                    (0.52, 0.06), (0.53, 0.0), (0.50, 0.0), (0.44, 0.17),
                                    (0.32, 0.30), (0.17, 0.37), (0.0, 0.39)], segments=96)
    smooth(dome, subsurf=2)
    assign(dome, GLASS)
    stem = prim("cylinder", "GlassBell_stem", radius=0.03, depth=0.55, location=(0, 0, 0.12), vertices=32)
    smooth(stem, bevel=0.008)
    assign(stem, CHROME)
    ball = prim("uv_sphere", "GlassBell_ball", radius=0.07, location=(0, 0, 0.42), segments=48, ring_count=24)
    smooth(ball)
    assign(ball, CANDY["lilac"])
    return join([dome, stem, ball], "Inst_GlassBell")


def piano_keys():
    """A tiny glossy keyboard: 5 white keys + 3 black keys on a black lacquer base."""
    parts = []
    base = prim("cube", "Piano_base", size=1.0, location=(0, 0, -0.08))
    base.scale = (1.7, 0.75, 0.16)
    bpy.ops.object.transform_apply(scale=True)
    smooth(base, bevel=0.05, segments=5)
    assign(base, mat("Piano Black", (0.02, 0.02, 0.025), rough=0.12, coat=1.0))
    parts.append(base)
    ivory = mat("Ivory", (0.97, 0.96, 0.93), rough=0.2, coat=0.6)
    ebony = mat("Ebony", (0.03, 0.03, 0.035), rough=0.15, coat=1.0)
    w = 0.32
    for i in range(5):
        k = prim("cube", "Piano_white", size=1.0, location=((i - 2) * w, -0.05, 0.03))
        k.scale = (w - 0.025, 0.62, 0.08)
        bpy.ops.object.transform_apply(scale=True)
        smooth(k, bevel=0.015, segments=3)
        assign(k, ivory)
        parts.append(k)
    for i in (0, 1, 3):
        k = prim("cube", "Piano_black", size=1.0, location=((i - 1.5) * w, 0.1, 0.1))
        k.scale = (0.17, 0.36, 0.09)
        bpy.ops.object.transform_apply(scale=True)
        smooth(k, bevel=0.015, segments=3)
        assign(k, ebony)
        parts.append(k)
    return join(parts, "Inst_PianoKeys")


def sleigh_bells():
    """Three gold sleigh bells on a red leather strap: the Christmas sound."""
    parts = []
    strap = prim("cube", "Sleigh_strap", size=1.0)
    strap.scale = (1.6, 0.28, 0.06)
    bpy.ops.object.transform_apply(scale=True)
    smooth(strap, bevel=0.025, segments=4)
    assign(strap, mat("Red Leather", (0.70, 0.06, 0.08), rough=0.35, coat=0.4))
    parts.append(strap)
    for x in (-0.5, 0.0, 0.5):
        b = prim("uv_sphere", "Sleigh_bell", radius=0.2, location=(x, 0, 0.17), segments=64, ring_count=32)
        smooth(b)
        assign(b, GOLD)
        slot = prim("cube", "Sleigh_slot", size=1.0, location=(x, -0.18, 0.12))
        slot.scale = (0.24, 0.05, 0.03)
        bpy.ops.object.transform_apply(scale=True)
        smooth(slot, bevel=0.01)
        assign(slot, mat("Slot Dark", (0.05, 0.03, 0.01), rough=0.5))
        parts.append(b)
        parts.append(slot)
    return join(parts, "Inst_SleighBells")


# --------------------------------------------------------------- showcase --
def showcase(objs):
    """Render each instrument alone in a framed tile (kit_<name>.png)."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.use_raytracing = True
    scene.eevee.taa_render_samples = 128
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.view_settings.view_transform = "Standard"     # AgX washed the candy colours out
    scene.view_settings.exposure = -0.4
    floor = prim("plane", "Backdrop", size=40, location=(0, 0, -0.62))
    assign(floor, mat("Backdrop", (0.55, 0.50, 0.70), rough=0.5))   # mid-tone lavender so glass and gold read
    for name, loc, energy, size in (("Key", (-4, -5, 7), 380, 6), ("Fill", (6, -2, 4), 140, 6),
                                    ("Rim", (0, 6, 5), 300, 4)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size = energy, size
        lo = bpy.data.objects.new(name, light)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.82, 0.82, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    scene.camera = cam
    for ob in objs:
        ob.location = (0, 0, 0)
    for ob in objs:
        for other in objs:
            other.hide_render = other is not ob
        ob.rotation_euler.z = math.radians(-25)
        bpy.context.view_layer.update()
        # frame the instrument: distance from its bounding radius
        pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        centre = sum(pts, Vector()) / 8
        radius = max((p - centre).length for p in pts)
        d = radius * 3.0
        cam.location = centre + Vector((0, -d * 0.766, d * 0.643))   # along the 50-degree view axis
        cam.rotation_euler = (math.radians(50), 0, 0)
        scene.render.filepath = os.path.join(OUT, f"kit_{ob.name}.png")
        bpy.ops.render.render(write_still=True)


clear_scene()
kit = [trumpet(), drum("sky"), xylophone_bar("rose"), piano_keys(), handbell(), cymbal(),
       glass_bell(), sleigh_bells()]
for ob in kit:
    ob["MMS_Instrument"] = ob.name
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "instruments.blend"))
showcase(kit)
print("kit:", [o.name for o in kit])
