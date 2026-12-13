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


TEX_DIR = r"\\wsl.localhost\Ubuntu\home\lm1\textures\ph"   # Poly Haven 2k jpgs (CC0), packed into the .blend


def scanned_wood(name, asset, scale=2.5, tint=None, coat=1.0):
    """Real scanned wood (Poly Haven, CC0): colour + roughness + normal, box-projected
    in object space (the meshes have no UVs), under a clear lacquer coat.
    Why: the procedural grain read as "low effort" next to real references (user, 2026-12-12)."""
    m, nt, b = principled(name)
    N = nt.nodes
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(kind, colorspace):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX_DIR, f"{asset}_{kind}_2k.jpg"), check_existing=True)
        t.image.colorspace_settings.name = colorspace
        t.projection = "BOX"
        t.projection_blend = 0.3
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    diff, rough, nor = tex("diff", "sRGB"), tex("rough", "Non-Color"), tex("nor_gl", "Non-Color")
    if tint:
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(diff.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    else:
        nt.links.new(diff.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], b.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.6
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    set_in(b, coat=coat, coat_rough=0.03)
    return m


def object_colour_metal(name):
    """Anodized brushed metal; the colour comes from each object's Color (set per note)."""
    m, nt, b = principled(name)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(oi.outputs["Color"], b.inputs["Base Color"])
    # Cycles + the studio HDRI (photoreal pass): real metal now reads as metal. At
    # metallic 0.45 the bars looked like flat pastel plastic in the close-ups
    # (2026-12-12); 0.9 + brushed streaks + clear coat = anodized aluminium.
    set_in(b, metal=0.9, rough=0.22, aniso=0.0, coat=0.8, coat_rough=0.03)   # anisotropy made a radial swirl (no UV tangents); streaks come from the bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 300.0, 300.0)      # streaks along the bar
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 4.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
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
FELT_RED = flat_mat("K2 Red Felt", (0.30, 0.012, 0.02), rough=0.95, spec=0.15)   # deep red; brighter read as pink plastic
CORD = flat_mat("K2 Cord", (0.85, 0.12, 0.10), rough=0.6)
ROSEWOOD = scanned_wood("K2 Rosewood", "rosewood_veneer1", scale=2.0)
WALNUT = scanned_wood("K2 Walnut", "dark_wood", scale=1.6)
OAK = scanned_wood("K2 Oak", "oak_veneer_01", scale=2.5, coat=0.4)
ANODIZED = object_colour_metal("K2 Anodized")
LACQUER = flat_mat("K2 Black Lacquer", (0.012, 0.012, 0.016), rough=0.08, coat=1.0, coat_rough=0.02)
IVORY = flat_mat("K2 Ivory", (0.98, 0.96, 0.91), rough=0.1, coat=0.8, coat_rough=0.03, sss=0.12)
EBONY = flat_mat("K2 Ebony", (0.008, 0.008, 0.01), rough=0.12, coat=1.0, coat_rough=0.03)
HAMMERED = hammered_chrome("K2 Hammered Chrome")
CANDY_RED = flat_mat("K2 Candy Red", (0.42, 0.01, 0.03), rough=0.25, coat=1.0, coat_rough=0.03)   # deep lacquer red (0.85 read pink)
GLASS = glass_mat("K2 Glass")
CORE = glow_mat("K2 Crystal Core", (0.55, 0.78, 1.0), 5.0)
DARK = flat_mat("K2 Dark Gap", (0.02, 0.015, 0.01), rough=0.6)
STEEL = flat_mat("K2 Steel", (0.78, 0.79, 0.82), metal=1.0, rough=0.18)
GLASS_CLEAR = flat_mat("K2 Clear Glass", (1.0, 1.0, 1.0), rough=0.0, trans=1.0, ior=1.5)


# ------------------------------------------------------------ instruments --
def glockenspiel():
    """A polished glockenspiel bar, floating (colour set per note by add_instruments.py).
    No felt blocks / rails any more: the stands made every bar look like a toy bench
    ("a little bit cheaply made", user 2026-12-12). Crisp single-segment chamfer so a
    bright highlight line runs along every edge."""
    bar = box("Glock_bar", 0.96, 0.34, 0.085, loc=(0, 0, -0.0425), bevel=0.012, segs=1, mat=ANODIZED)
    parts = [bar]
    for x in (-0.3, 0.3):                                  # chrome rivets at the nodes
        parts.append(sphere("Glock_rivet", 0.026, (x, 0, -0.003), scale=(1, 1, 0.4), mat=CHROME))
    return join(parts, "Inst2_Glock")


def marimba():
    """Rosewood marimba bar with the arched underside, floating; brass grommets where
    the cord would pass (posts / rails removed: they read as cheap stands)."""
    def bottom(x):
        a = max(0.0, 1.0 - (x / 0.34) ** 2)            # arch in the middle third
        return -0.12 + 0.05 * a
    parts = [profile_bar("Marimba_bar", 0.98, 0.32, 0.0, bottom, mat=ROSEWOOD, bevel=0.01)]
    for x in (-0.36, 0.36):
        for sy in (-1, 1):
            parts.append(cyl("Marimba_grommet", 0.022, 0.012, loc=(x, sy * 0.163, -0.06), axis="Y", verts=32,
                             bevel=0.003, mat=BRASS))
    return join(parts, "Inst2_Marimba")


def tapered_key(name, x, y0, y1, z0, z1, w_bottom, w_top, mat):
    """A black key: narrower on top than at the base, like a real one."""
    bm = bmesh.new()
    vs = []
    for z, w in ((z0, w_bottom), (z1, w_top)):
        for yy in (y0, y1):
            for sx in (-1, 1):
                vs.append(bm.verts.new((x + sx * w / 2, yy, z)))
    bmesh.ops.convex_hull(bm, input=vs)
    ob = mesh_from_bm(name, bm)
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = 0.006, 3, "ANGLE"
    ob.data.materials.append(mat)
    return ob


PIANO_W = 0.105                     # white key pitch: 9 keys = 0.945 + two 0.0275 cheeks = 1.0
PIANO_Y0, PIANO_Y1 = -0.24, 0.215   # white key front / back


def white_key(name, i):
    x = (i - 4) * PIANO_W           # key 4 (G) sits at x = 0, under the strike point
    return box(name, PIANO_W - 0.006, PIANO_Y1 - PIANO_Y0, 0.07,
               loc=(x, (PIANO_Y0 + PIANO_Y1) / 2, -0.035), bevel=0.004, segs=3, mat=IVORY)


def piano():
    """A real-proportioned keyboard section (user 2026-12-12: the chunky 5-key piano
    looked "low quality and low effort"): nine slim ivory keys C..D with 6 mm gaps,
    six tapered ebony keys in the right pattern (C# D# F# G# A# C#), a black key
    slip under the front edge, rounded lacquer cheek blocks, fallboard with red
    felt and a brass pin-stripe. Black keys stay behind y = 0.105 so the marble
    (radius 0.2, centred at y = 0) never touches them."""
    parts = [white_key("Piano_white", i) for i in range(9) if i != 4]   # key 4 = piano_mid_key()
    for i in (0, 1, 3, 4, 5, 7):
        x = (i - 4) * PIANO_W + PIANO_W / 2
        parts.append(tapered_key("Piano_black", x, 0.105, PIANO_Y1 - 0.005, -0.03, 0.033, 0.064, 0.05, EBONY))
    parts.append(box("Piano_bed", 0.945, 0.49, 0.12, loc=(0, -0.005, -0.13), bevel=0.01, mat=LACQUER))
    parts.append(box("Piano_slip", 0.945, 0.018, 0.075, loc=(0, -0.249, -0.095), bevel=0.006, mat=LACQUER))
    for sx in (-1, 1):
        parts.append(box("Piano_cheek", 0.0275, 0.5, 0.2, loc=(sx * 0.48625, 0.0, -0.08), bevel=0.012, segs=4,
                         mat=LACQUER))
    parts.append(box("Piano_fall", 0.945, 0.035, 0.12, loc=(0, 0.2325, -0.005), bevel=0.01, mat=LACQUER))
    parts.append(box("Piano_felt", 0.945, 0.008, 0.012, loc=(0, 0.2155, -0.001), bevel=0.002, mat=FELT_RED))
    parts.append(box("Piano_stripe", 0.9, 0.003, 0.006, loc=(0, 0.2145, 0.035), bevel=0.0, mat=BRASS))
    return join(parts, "Inst2_Piano")


def piano_mid_key():
    """The white key under the strike point (the marble always lands at x = 0).
    Separate so add_strike_fx.py can press it down on the hit."""
    return join([white_key("Piano_white_mid", 4)], "Inst2_PianoKeyMid")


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
    # grooved borders around each note (what makes a real pan read as a pan)
    GROOVE = flat_mat("K2 Pan Groove", (0.25, 0.25, 0.27), metal=1.0, rough=0.35)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.113, minor_radius=0.0045, location=(0, 0, -0.0335),
                                     major_segments=96, minor_segments=8)
    g = bpy.context.active_object
    g.data.materials.append(GROOVE)
    parts.append(g)
    for i in range(7):
        a = i / 7 * math.tau
        bpy.ops.mesh.primitive_torus_add(major_radius=0.088, minor_radius=0.0045, major_segments=96, minor_segments=8,
                                         location=(0.26 * math.cos(a), 0.26 * math.sin(a), -0.029))
        g = bpy.context.active_object
        g.scale = (1.25, 0.8, 1.0)
        g.rotation_euler.z = a
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        g.data.materials.append(GROOVE)
        parts.append(g)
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


def velvet_mat(name, color):
    m, _, b = principled(name)
    set_in(b, base=color, rough=1.0, spec=0.2)
    b.inputs["Sheen Weight"].default_value = 1.0
    b.inputs["Sheen Tint"].default_value = (1.0, 0.75, 0.75, 1)
    return m


def music_box():
    """A walnut music box with a GLASS lid showing the mechanism: brass pinned
    cylinder, steel comb, spring barrel and gear on red velvet (user 2026-12-12:
    "can't we make them better?" -> the classic luxury music-box look). The glass
    top is the strike face (z = 0); brass corners, keyhole and crank outside."""
    W, D = 0.94, 0.6
    parts = []
    # walls + floor (open-top box)
    t = 0.035
    parts += [box("MB_wall", W, t, 0.16, loc=(0, sy * (D - t) / 2, -0.11), bevel=0.008, mat=WALNUT) for sy in (-1, 1)]
    parts += [box("MB_wall", t, D - 2 * t, 0.16, loc=(sx * (W - t) / 2, 0, -0.11), bevel=0.008, mat=WALNUT)
              for sx in (-1, 1)]
    parts.append(box("MB_floor", W, D, 0.02, loc=(0, 0, -0.18), bevel=0.006, mat=WALNUT))
    parts.append(box("MB_velvet", W - 2 * t, D - 2 * t, 0.012, loc=(0, 0, -0.164), bevel=0.003,
                     mat=velvet_mat("K2 Velvet", (0.40, 0.02, 0.04))))
    # lid: walnut frame + glass pane, flush top at z = 0
    rim = 0.05
    parts += [box("MB_lidrim", W + 0.02, rim, 0.03, loc=(0, sy * (D + 0.02 - rim) / 2, -0.015), bevel=0.008, mat=WALNUT)
              for sy in (-1, 1)]
    parts += [box("MB_lidrim", rim, D + 0.02 - 2 * rim, 0.03, loc=(sx * (W + 0.02 - rim) / 2, 0, -0.015), bevel=0.008,
                  mat=WALNUT) for sx in (-1, 1)]
    parts.append(box("MB_glass", W + 0.02 - 2 * rim + 0.01, D + 0.02 - 2 * rim + 0.01, 0.012, loc=(0, 0, -0.006),
                     bevel=0.002, mat=GLASS_CLEAR))
    parts.append(box("MB_seam", W + 0.005, D + 0.005, 0.005, loc=(0, 0, -0.0315), bevel=0.0, mat=DARK))
    # hidden warm LED strips under the lid rim: light the mechanism like a display
    # case (without them the glass only reflected the room and the inside stayed dark)
    LED = glow_mat("K2 Box LED", (1.0, 0.72, 0.42), 35.0)
    for sy in (-1, 1):
        parts.append(box("MB_led", W - 2 * t - 0.02, 0.008, 0.006, loc=(0, sy * (D / 2 - t - 0.006), -0.042),
                         bevel=0.0, mat=LED))
    # mechanism: pinned brass cylinder
    cz, cy, cr, clen = -0.1, 0.06, 0.045, 0.52
    parts.append(cyl("MB_cylinder", cr, clen, loc=(0, cy, cz), axis="X", verts=64, bevel=0.003, mat=BRASS))
    import random as _r
    _r.seed(4)
    for _ in range(140):                                   # the pins that pluck the comb
        x = _r.uniform(-clen / 2 + 0.02, clen / 2 - 0.02)
        a = _r.uniform(0, math.tau)
        pin = cyl("MB_pin", 0.0035, 0.012, loc=(0, 0, 0), axis="Z", verts=8, mat=CHROME)
        pin.rotation_euler = (a, 0, 0)
        pin.location = (x, cy + math.sin(a) * -(cr + 0.004), cz + math.cos(a) * (cr + 0.004))
        parts.append(pin)
    parts.append(cyl("MB_axle", 0.008, clen + 0.12, loc=(0, cy, cz), axis="X", verts=24, mat=CHROME))
    # steel comb: base block + teeth reaching toward the cylinder
    parts.append(box("MB_combbase", clen, 0.05, 0.03, loc=(0, -0.11, -0.12), bevel=0.004, mat=BRASS))
    n_teeth = 24
    for i in range(n_teeth):
        x = -clen / 2 + (i + 0.5) * clen / n_teeth
        length = 0.13 - 0.03 * i / n_teeth                # longer teeth = lower notes
        parts.append(box("MB_tooth", clen / n_teeth - 0.004, length, 0.006,
                         loc=(x, -0.085 + length / 2 - 0.02, -0.103), bevel=0.0015, mat=STEEL))
    # spring barrel + gear
    parts.append(cyl("MB_barrel", 0.05, 0.06, loc=(-0.37, cy - 0.03, -0.11), axis="X", verts=48, bevel=0.004, mat=BRASS))
    gear = cyl("MB_gear", 0.055, 0.012, loc=(0.36, cy, cz), axis="X", verts=64, bevel=0.002, mat=BRASS)
    parts.append(gear)
    for k in range(28):
        a = k / 28 * math.tau
        tooth = box("MB_gtooth", 0.012, 0.012, 0.012, loc=(0, 0, 0), bevel=0.0, mat=BRASS)
        tooth.location = (0.36, cy + math.sin(a) * 0.06, cz + math.cos(a) * 0.06)
        tooth.rotation_euler = (-a, 0, 0)
        parts.append(tooth)
    # outside: brass corners, keyhole, crank
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (-0.02, -0.165):
                parts.append(box("MB_corner", 0.05, 0.05, 0.05, loc=(sx * 0.467, sy * 0.297, z), bevel=0.012,
                                 mat=BRASS))
    parts.append(box("MB_plate", 0.07, 0.008, 0.07, loc=(0, -0.304, -0.1), bevel=0.004, mat=BRASS))
    parts.append(box("MB_keyhole", 0.012, 0.01, 0.028, loc=(0, -0.308, -0.1), bevel=0.0, mat=DARK))
    parts.append(cyl("MB_crank", 0.012, 0.02, loc=(0.476, 0.1, -0.11), axis="X", verts=16, mat=BRASS))
    parts.append(box("MB_crank_wing", 0.01, 0.07, 0.025, loc=(0.49, 0.1, -0.11), bevel=0.004, mat=BRASS))
    for p in parts:                                     # bake the pin / gear-tooth rotations before joining
        if any(abs(r) > 1e-6 for r in p.rotation_euler):
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = p
            p.select_set(True)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return join(parts, "Inst2_MusicBox")


def crystal_bar():
    """A faceted crystal bar with a glowing core, floating (chrome clamps removed)."""
    def bottom(x):
        return -0.11
    parts = [profile_bar("Crystal_bar", 0.96, 0.3, 0.0, bottom, n=8, mat=GLASS, bevel=0.03)]
    parts.append(cyl("Crystal_core", 0.035, 0.82, loc=(0, 0, -0.055), axis="X", verts=32, mat=CORE))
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
bpy.ops.file.pack_all()           # the scanned textures travel inside the kit file
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "instruments_v2.blend"))
showcase(kit)
print("kit v2:", [o.name for o in kit])
