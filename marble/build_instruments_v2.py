"""Instrument kit v2: detailed instruments that fit a marble key's envelope.

Why v2 (user, 2026-12-12, on "MARBLE - snowman instruments"): "the instruments
are kind of low quality, it does not look like that much effort is put into
them … some of them overlap with each other and are placed kind of weirdly."
What was wrong with v1 and what v2 does about it:
- v1 pieces were stretched to 1.3 wide on keys Marble Studio spaces for 0.4,
  so neighbours collided. v2 pieces fit ONE slab (ENVELOPE below) and
  make_course.py widens the solver's key to that slab, so the solver itself
  keeps them apart.
- Bells, trumpets and domes looked wrong once a key tilted (the course turns
  keys to any angle) and made odd landing spots. Every v2 piece is bar-shaped
  with a flat strike face on top, and reads from the FRONT (the camera sees
  the course face-on, looking down ~28 degrees).
- v1 had flat plastic materials. v2: procedural rosewood/walnut grain with
  lacquer, anodized brushed metal, hammered chrome, ivory + lacquer, glass
  with a glowing core, bevels on every edge so highlights run along them.

Frame (same as v1): +Z = strike normal (the marble lands on the top face at
z = 0), +X = across the key (along the marble's path), -Y = toward the camera.

    blender.exe -b --factory-startup --python marble/build_instruments_v2.py -- <kit_dir>
writes <kit_dir>/instruments_v2.blend, kit2_<name>.png tiles and kit2_course.png
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]

# The slab every instrument must fit in. make_course.py patches Marble Studio's
# solver to the same numbers (HALF_W = 0.5, CAP_R = 0.1 -> 0.2 thick).
HALF_W = 0.5
THICK = 0.2
DEPTH = 0.36            # +-, front to back (not seen by the 2D solver; kept modest for the 28-degree view)


# ------------------------------------------------------------------ helpers --
def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def set_in(b, **kw):
    names = {"base": "Base Color", "metal": "Metallic", "rough": "Roughness", "coat": "Coat Weight",
             "coat_rough": "Coat Roughness", "aniso": "Anisotropic", "trans": "Transmission Weight",
             "ior": "IOR", "sss": "Subsurface Weight", "spec": "Specular IOR Level"}
    for k, v in kw.items():
        sock = b.inputs[names[k]]
        sock.default_value = (*v, 1.0) if k == "base" else v


def flat_mat(name, color, **kw):
    m, _, b = principled(name)
    set_in(b, base=color, **kw)
    return m


def wood_mat(name, dark, light, grain_scale=9.0):
    """Lacquered wood: long noise streaks along X (the grain) + fine wave lines."""
    m, nt, b = principled(name)
    N = nt.nodes
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.35, grain_scale, grain_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Distortion"].default_value = 1.6
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    wave = N.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 7.0
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    mix = N.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.35
    nt.links.new(wave.outputs["Fac"], mix.inputs[0])
    nt.links.new(noise.outputs["Fac"], mix.inputs[2])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    set_in(b, rough=0.38, coat=1.0, coat_rough=0.04)
    return m


def object_colour_metal(name):
    """Anodized brushed metal; the colour comes from each object's Color (set per note)."""
    m, nt, b = principled(name)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(oi.outputs["Color"], b.inputs["Base Color"])
    # half metal + full clear coat: the colour stays candy-bright (fully metallic
    # went navy-dark reflecting the night world in the first v2 test)
    set_in(b, metal=0.45, rough=0.24, aniso=0.6, coat=1.0, coat_rough=0.03)
    return m


def hammered_chrome(name):
    m, nt, b = principled(name)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 26.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    set_in(b, base=(0.93, 0.93, 0.96), metal=1.0, rough=0.09)
    return m


def glow_mat(name, color, strength):
    m, _, b = principled(name)
    set_in(b, base=color, rough=0.3)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def glass_mat(name):
    m, _, b = principled(name)
    # tinted ice-blue, part transmission: fully clear glass vanished against the
    # night wall in the course test (2026-12-12)
    set_in(b, base=(0.55, 0.78, 1.0), rough=0.08, trans=0.75, ior=1.5, coat=1.0, coat_rough=0.02)
    m.surface_render_method = "DITHERED"
    if hasattr(m, "use_raytrace_refraction"):
        m.use_raytrace_refraction = True
    return m


def link(ob):
    bpy.context.collection.objects.link(ob)
    return ob


def mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def box(name, sx, sy, sz, loc=(0, 0, 0), bevel=0.01, segs=3, mat=None):
    """An axis-aligned box sx x sy x sz centred at loc, edges bevelled."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx + loc[0], v.co.y * sy + loc[1], v.co.z * sz + loc[2]))
    ob = mesh_from_bm(name, bm)
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments = bevel, segs
        mod.limit_method = "ANGLE"
    if mat:
        ob.data.materials.append(mat)
    return ob


def cyl(name, r, depth, loc=(0, 0, 0), axis="Z", verts=48, bevel=0.0, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=depth)
    rot = {"Z": None, "X": ("Y", 90), "Y": ("X", 90)}[axis]
    if rot:
        from mathutils import Matrix
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(rot[1]), 3, rot[0]))
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(loc))
    ob = mesh_from_bm(name, bm)
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
    if mat:
        ob.data.materials.append(mat)
    return ob


def sphere(name, r, loc, scale=(1, 1, 1), mat=None, segs=48):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0] + loc[0], v.co.y * scale[1] + loc[1], v.co.z * scale[2] + loc[2]))
    ob = mesh_from_bm(name, bm)
    for p in ob.data.polygons:
        p.use_smooth = True
    if mat:
        ob.data.materials.append(mat)
    return ob


def profile_bar(name, length, depth, top, bottom_of_x, n=96, mat=None, bevel=0.012):
    """A bar along X whose underside follows bottom_of_x(x) (marimba arch, crowned
    glass, ...). Top is flat at z = top."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        x = -length / 2 + length * i / n
        zb = bottom_of_x(x)
        rings.append([bm.verts.new((x, -depth / 2, top)), bm.verts.new((x, depth / 2, top)),
                      bm.verts.new((x, depth / 2, zb)), bm.verts.new((x, -depth / 2, zb))])
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_from_bm(name, bm)
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
        mod.angle_limit = math.radians(40)
    if mat:
        ob.data.materials.append(mat)
    return ob


def lathe(name, profile, segments=128, mat=None):
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0.0, z)) for r, z in profile]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau,
                   steps=segments, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    ob = mesh_from_bm(name, bm)
    for p in ob.data.polygons:
        p.use_smooth = True
    if mat:
        ob.data.materials.append(mat)
    return ob


def join(parts, name):
    """Apply modifiers, join, shade smooth by angle (flat faces stay flat, bevels smooth)."""
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        bpy.context.view_layer.objects.active = p
        p.select_set(True)
        for mod in list(p.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35), keep_sharp_edges=True)
    except (AttributeError, RuntimeError, TypeError):
        bpy.ops.object.shade_smooth()
    return ob


# -------------------------------------------------------------- materials --
CHROME = flat_mat("K2 Chrome", (0.93, 0.93, 0.96), metal=1.0, rough=0.05)
BRASS = flat_mat("K2 Brass", (1.0, 0.74, 0.36), metal=1.0, rough=0.14)
FELT_RED = flat_mat("K2 Red Felt", (0.62, 0.05, 0.07), rough=0.9, spec=0.2)
CORD = flat_mat("K2 Cord", (0.85, 0.12, 0.10), rough=0.6)
ROSEWOOD = wood_mat("K2 Rosewood", (0.20, 0.055, 0.025), (0.50, 0.19, 0.08))
WALNUT = wood_mat("K2 Walnut", (0.16, 0.08, 0.035), (0.46, 0.27, 0.13), grain_scale=6.0)
ANODIZED = object_colour_metal("K2 Anodized")
LACQUER = flat_mat("K2 Black Lacquer", (0.012, 0.012, 0.016), rough=0.08, coat=1.0, coat_rough=0.02)
IVORY = flat_mat("K2 Ivory", (0.99, 0.97, 0.92), rough=0.22, coat=0.6, coat_rough=0.05, sss=0.08)
HAMMERED = hammered_chrome("K2 Hammered Chrome")
CANDY_RED = flat_mat("K2 Candy Red", (0.85, 0.06, 0.12), rough=0.2, coat=1.0, coat_rough=0.03)
GLASS = glass_mat("K2 Glass")
CORE = glow_mat("K2 Crystal Core", (0.55, 0.78, 1.0), 5.0)
DARK = flat_mat("K2 Dark Gap", (0.02, 0.015, 0.01), rough=0.6)


# ------------------------------------------------------------ instruments --
def glockenspiel():
    """A rainbow glockenspiel bar (the colour is set per note by add_instruments.py)."""
    bar = box("Glock_bar", 0.96, 0.34, 0.065, loc=(0, 0, -0.0325), bevel=0.014, mat=ANODIZED)
    parts = [bar]
    for x in (-0.3, 0.3):                                  # rivets at the nodes
        parts.append(sphere("Glock_rivet", 0.028, (x, 0, -0.004), scale=(1, 1, 0.45), mat=CHROME))
        parts.append(box("Glock_felt", 0.09, 0.40, 0.05, loc=(x, 0, -0.09), bevel=0.008, mat=FELT_RED))
        parts.append(box("Glock_rail", 0.11, 0.46, 0.06, loc=(x, 0, -0.145), bevel=0.01, mat=WALNUT))
    return join(parts, "Inst2_Glock")


def marimba():
    """Rosewood marimba bar with the arched underside and the red cord through the nodes."""
    def bottom(x):
        a = max(0.0, 1.0 - (x / 0.34) ** 2)            # arch in the middle third
        return -0.11 + 0.045 * a
    parts = [profile_bar("Marimba_bar", 0.98, 0.32, 0.0, bottom, mat=ROSEWOOD)]
    for x in (-0.36, 0.36):
        parts.append(cyl("Marimba_cord", 0.018, 0.5, loc=(x, 0, -0.055), axis="Y", verts=24, mat=CORD))
        parts.append(box("Marimba_post", 0.05, 0.05, 0.08, loc=(x, -0.22, -0.13), bevel=0.01, mat=CHROME))
        parts.append(box("Marimba_post", 0.05, 0.05, 0.08, loc=(x, 0.22, -0.13), bevel=0.01, mat=CHROME))
        parts.append(box("Marimba_rail", 0.09, 0.5, 0.03, loc=(x, 0, -0.18), bevel=0.008, mat=WALNUT))
    return join(parts, "Inst2_Marimba")


def piano():
    """Five ivory keys (C-G) with C#, D#, F# behind the strike line, black lacquer
    cheek blocks, red felt strip and a brass pin-stripe along the back rail."""
    parts = []
    w, gap = 0.18, 0.012
    x0 = -2 * w
    for i in (0, 1, 3, 4):        # the middle key (i = 2, x = 0) is its own object: piano_mid_key()
        parts.append(box("Piano_white", w - gap, 0.62, 0.09, loc=(x0 + i * w, -0.05, -0.045),
                         bevel=0.012, mat=IVORY))
    for i in (0, 1, 3):                                   # black keys sit behind the marble's contact line
        x = x0 + (i + 0.5) * w
        parts.append(box("Piano_black", 0.1, 0.2, 0.06, loc=(x, 0.17, 0.02), bevel=0.012, mat=LACQUER))
    parts.append(box("Piano_bed", 0.94, 0.68, 0.1, loc=(0, -0.02, -0.14), bevel=0.02, mat=LACQUER))
    for s in (-1, 1):
        parts.append(box("Piano_cheek", 0.05, 0.68, 0.17, loc=(s * 0.475, -0.02, -0.08), bevel=0.018, mat=LACQUER))
    parts.append(box("Piano_rail", 0.9, 0.06, 0.08, loc=(0, 0.3, 0.0), bevel=0.015, mat=LACQUER))
    parts.append(box("Piano_felt", 0.9, 0.02, 0.025, loc=(0, 0.262, -0.025), bevel=0.004, mat=FELT_RED))
    parts.append(box("Piano_stripe", 0.88, 0.004, 0.008, loc=(0, 0.268, 0.02), bevel=0.0, mat=BRASS))
    return join(parts, "Inst2_Piano")


def piano_mid_key():
    """The white key under the strike point (the marble always lands at x = 0).
    Separate so add_strike_fx.py can press it down on the hit (v2 only glowed)."""
    k = box("Piano_white_mid", 0.18 - 0.012, 0.62, 0.09, loc=(0, -0.05, -0.045), bevel=0.012, mat=IVORY)
    return join([k], "Inst2_PianoKeyMid")


def steel_pan():
    """A Caribbean steel pan: hammered chrome bowl with raised note domes, candy-red skirt."""
    R = 0.43
    bowl = lathe("Pan_bowl", [(0.0, -0.035), (0.12, -0.034), (0.26, -0.03), (0.36, -0.02), (R - 0.02, -0.006),
                              (R, 0.0), (R + 0.012, -0.008), (R + 0.012, -0.03), (R - 0.004, -0.032),
                              (R - 0.02, -0.03), (0.3, -0.048), (0.0, -0.05)], mat=HAMMERED)
    parts = [bowl]
    parts.append(sphere("Pan_note", 0.11, (0, 0, -0.035), scale=(1, 1, 0.3), mat=HAMMERED))   # centre note, top at z~0
    for i in range(7):                                    # ring of note domes
        a = i / 7 * math.tau
        parts.append(sphere("Pan_note", 0.085, (0.26 * math.cos(a), 0.26 * math.sin(a), -0.03),
                            scale=(1.25, 0.8, 0.22), mat=HAMMERED))
        parts[-1].rotation_euler.z = a
    skirt = lathe("Pan_skirt", [(R + 0.012, -0.028), (R + 0.012, -0.17), (R + 0.004, -0.178), (R - 0.01, -0.178),
                                (R - 0.01, -0.03)], mat=CANDY_RED)
    parts.append(skirt)
    ring = lathe("Pan_ring", [(R + 0.022, -0.16), (R + 0.022, -0.19), (R - 0.004, -0.19), (R - 0.004, -0.16)],
                 mat=CHROME)
    parts.append(ring)
    for p in parts:
        if p.rotation_euler.z:
            bpy.context.view_layer.objects.active = p
            bpy.ops.object.select_all(action="DESELECT")
            p.select_set(True)
            bpy.ops.object.transform_apply(rotation=True)
    return join(parts, "Inst2_SteelPan")


def music_box():
    """A walnut music box: lid with a gold inlay ring, brass corners, keyhole, crank."""
    parts = [box("MB_body", 0.94, 0.6, 0.14, loc=(0, 0, -0.115), bevel=0.012, mat=WALNUT),
             box("MB_lid", 0.96, 0.62, 0.045, loc=(0, 0, -0.0225), bevel=0.014, mat=WALNUT),
             box("MB_seam", 0.945, 0.605, 0.006, loc=(0, 0, -0.047), bevel=0.0, mat=DARK)]
    ring = lathe("MB_inlay", [(0.16, 0.0005), (0.175, 0.0005), (0.175, -0.002), (0.16, -0.002)], mat=BRASS)
    parts.append(ring)
    parts.append(sphere("MB_inlay_dot", 0.02, (0, 0, -0.002), scale=(1, 1, 0.2), mat=BRASS))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (-0.02, -0.165):
                parts.append(box("MB_corner", 0.05, 0.05, 0.05, loc=(sx * 0.462, sy * 0.292, z),
                                 bevel=0.012, mat=BRASS))
    parts.append(box("MB_plate", 0.07, 0.008, 0.08, loc=(0, -0.302, -0.1), bevel=0.004, mat=BRASS))
    parts.append(box("MB_keyhole", 0.012, 0.01, 0.03, loc=(0, -0.306, -0.1), bevel=0.0, mat=DARK))
    parts.append(cyl("MB_crank", 0.012, 0.02, loc=(0.476, 0.1, -0.11), axis="X", verts=16, mat=BRASS))
    parts.append(box("MB_crank_wing", 0.01, 0.07, 0.025, loc=(0.49, 0.1, -0.11), bevel=0.004, mat=BRASS))
    return join(parts, "Inst2_MusicBox")


def crystal_bar():
    """A faceted glass bar with a glowing core, held by chrome clamps."""
    def bottom(x):
        return -0.085
    parts = [profile_bar("Crystal_bar", 0.96, 0.3, 0.0, bottom, n=8, mat=GLASS, bevel=0.025)]
    parts.append(cyl("Crystal_core", 0.035, 0.8, loc=(0, 0, -0.0425), axis="X", verts=32, mat=CORE))
    for x in (-0.33, 0.33):
        parts.append(box("Crystal_clamp", 0.05, 0.34, 0.025, loc=(x, 0, -0.098), bevel=0.008, mat=CHROME))
        parts.append(box("Crystal_post", 0.04, 0.04, 0.08, loc=(x, 0, -0.15), bevel=0.008, mat=CHROME))
    return join(parts, "Inst2_Crystal")


# --------------------------------------------------------------- showcase --
def lights_and_world(scene, cam):
    """Same light as the course: backgrounds.py's winter_night sky + sun + camera softboxes."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import backgrounds
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.0, 0.35
    sun.rotation_euler = (0.6, 0.35, 0.3)
    scene.collection.objects.link(sun)
    backgrounds.reflection_lights(scene, cam, target_dist=2.3)
    for name, loc, energy, size in ():
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size = energy, size
        lo = bpy.data.objects.new(name, light)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    world = bpy.data.worlds.new("Night")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.65, 0.95, 1)
    bg.inputs[1].default_value = 0.25
    scene.world = world


def showcase(kit):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.use_raytracing = True
    scene.eevee.taa_render_samples = 96
    scene.view_settings.view_transform = "Standard"      # what the course uses (backgrounds.py)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    scene.camera = cam
    lights_and_world(scene, cam)
    wall = box("Wall", 30, 0.1, 30, loc=(0, 1.2, 0), bevel=0, mat=flat_mat("Wall", (0.16, 0.2, 0.42), rough=0.35))
    # tiles: each instrument from the course camera's angle (front, looking down 28 degrees)
    scene.render.resolution_x, scene.render.resolution_y = 900, 600
    for ob in kit:
        for other in kit:
            other.hide_render = other is not ob
        ob.location = (0, 0, 0)
        ob.rotation_euler = (0, 0, 0)
        cam.rotation_euler = (math.radians(90 - 28), 0, 0)
        d = 2.3
        cam.location = Vector((0, -d * math.cos(math.radians(28)), d * math.sin(math.radians(28)) - 0.08))
        scene.render.filepath = os.path.join(OUT, f"kit2_{ob.name}.png")
        bpy.ops.render.render(write_still=True)
    # course-like shot: all six at course angles, front view, with a marble
    for ob in kit:
        ob.hide_render = False
    spots = [(-1.6, 1.3, -18), (0.2, 1.7, 12), (1.7, 0.8, 30), (-1.2, -0.3, 8), (0.6, -0.6, -24), (-0.2, -1.8, 4)]
    for ob, (x, z, ang) in zip(kit, spots):
        ob.location = (x, 0, z)
        ob.rotation_euler = (0, math.radians(ang), 0)
    marble = sphere("Marble", 0.2, (0.6 + 0.2 * math.sin(math.radians(24)), 0,
                                    -0.6 + 0.2 * math.cos(math.radians(24))), mat=GLASS)
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1350
    cam.data.lens = 40
    cam.rotation_euler = (math.radians(90 - 28), 0, 0)
    d = 9.0
    cam.location = Vector((0, -d * math.cos(math.radians(28)), d * math.sin(math.radians(28)) - 0.1))
    scene.render.filepath = os.path.join(OUT, "kit2_course.png")
    bpy.ops.render.render(write_still=True)
    for ob in (marble, wall):
        bpy.data.objects.remove(ob, do_unlink=True)


def check_envelope(kit):
    for ob in kit:
        xs = [v.co for v in ob.data.vertices]
        lo = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
        hi = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
        ok = hi.x <= HALF_W + 1e-3 and lo.x >= -HALF_W - 1e-3 and lo.z >= -THICK - 1e-3
        print(f"{ob.name}: x {lo.x:+.3f}..{hi.x:+.3f}  y {lo.y:+.3f}..{hi.y:+.3f}  z {lo.z:+.3f}..{hi.z:+.3f}",
              "OK" if ok else "OUTSIDE ENVELOPE")


clear_scene()
kit = [glockenspiel(), marimba(), piano(), steel_pan(), music_box(), crystal_bar()]
mid_key = piano_mid_key()
# Front-to-back depth capped at +-MAX_Y: the camera looks down 28 degrees, so depth
# projects onto the screen; 0.9-deep steel pans stacked in a drop overlapped ON
# SCREEN although they were clear in the course plane (course test 2026-12-12).
MAX_Y = 0.25
for ob in kit:
    ys = [v.co.y for v in ob.data.vertices]
    half = max(abs(min(ys)), abs(max(ys)))
    if half > MAX_Y:
        k = MAX_Y / half
        for v in ob.data.vertices:
            v.co.y *= k
        if ob.name == "Inst2_Piano":          # same squeeze for its separate middle key
            for v in mid_key.data.vertices:
                v.co.y *= k
mid_key["MMS_Instrument"] = mid_key.name
mid_key.parent = kit[2]                        # rides with the piano in the showcase
kit[0].color = (0.2, 0.55, 1.0, 1.0)          # preview colour; add_instruments sets one per note
for ob in kit:
    ob["MMS_Instrument"] = ob.name
check_envelope(kit)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "instruments_v2.blend"))
showcase(kit)
print("kit v2:", [o.name for o in kit])
