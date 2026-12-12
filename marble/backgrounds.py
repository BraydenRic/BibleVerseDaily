"""Background library for marble-music courses: pick one per song.

Why: the user wants "a few backgrounds that we can choose between depending
on the song", calm, some shiny/reflective (2026-12-12). Each preset restyles
the Marble Studio wall (MMS_Wall) and swaps the add-on's glasshouse HDRI for
clean studio light (its windows showed up in glossy walls).

Layers per preset:
- base: solid colour or a screen-space gradient (the camera follows the
  marble, so a wall-space gradient would never be seen),
- finish: roughness + clear coat (low = mirror-like, keys reflect in it),
- accent: soft bokeh discs or tiny sparkles / snow dots in wall space, so they
  drift past as the camera travels (gives depth and calm motion),
- vignette: darker screen edges to pull the eye to the marble,
- sky + sun: the light colour and strength.

Use from another script:  import backgrounds; backgrounds.apply(scene, "navy_bokeh")
Sheet of all presets:     blender.exe -b course.blend --python marble/backgrounds.py -- <out_dir> <frame>
"""
import os
import sys

import bpy

PRESETS = {
    # glossy deep navy with soft out-of-focus light discs: calm, the glow pops
    "navy_bokeh": dict(colours=((0.035, 0.05, 0.13), (0.01, 0.015, 0.05)), rough=0.04, coat=1.0,
                       accent=("bokeh", (0.55, 0.62, 1.0), 0.28), vignette=0.55,
                       sky=(0.40, 0.45, 0.75), sky_strength=0.55, sun=1.8, exposure=0.1),
    # glossy lilac fading to violet, soft vignette: dreamy, reflective
    "lilac_mirror": dict(colours=((0.78, 0.70, 1.0), (0.42, 0.33, 0.78)), rough=0.03, coat=1.0,
                         accent=("bokeh", (1.0, 0.92, 1.0), 0.18), vignette=0.35,
                         sky=(0.88, 0.82, 1.0), sky_strength=0.8, sun=2.0, exposure=-0.25),
    # peach-to-purple dusk with tiny sparkles: warm, sleepy
    "dusk_sparkle": dict(colours=((1.0, 0.68, 0.55), (0.30, 0.26, 0.66)), rough=0.35, coat=0.4,
                         accent=("sparkle", (1.0, 0.95, 0.85), 1.6), vignette=0.4,
                         sky=(1.0, 0.86, 0.80), sky_strength=0.8, sun=2.0, exposure=-0.25),
    # winter night: deep blue gradient with drifting snow dots (Snowman)
    # satin wall + darker sky light + stronger sun: the glossy version reflected blurry
    # ghost keys and read as fog (user 2026-12-12)
    "winter_night": dict(colours=((0.20, 0.30, 0.58), (0.03, 0.05, 0.16)), rough=0.35, coat=0.0,
                         accent=("snow", (0.95, 0.97, 1.0), 1.2), vignette=0.45,
                         sky=(0.55, 0.65, 0.95), sky_strength=0.25, sun=3.0, exposure=0.0),
    # mint to cream, satin, daytime and fresh
    "mint_cream": dict(colours=((0.98, 0.96, 0.88), (0.55, 0.85, 0.75)), rough=0.2, coat=0.6,
                       accent=("bokeh", (1.0, 1.0, 1.0), 0.14), vignette=0.25,
                       sky=(0.95, 1.0, 0.95), sky_strength=0.85, sun=2.1, exposure=-0.35),
}


def _node(nt, kind, name):
    n = nt.nodes.new(kind)
    n.name = n.label = "BG_" + name
    return n


def _studio_light(scene, p):
    world = bpy.data.worlds.get("BG_Studio") or bpy.data.worlds.new("BG_Studio")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*p["sky"], 1)
    bg.inputs[1].default_value = p["sky_strength"]
    scene.world = world
    sun = bpy.data.objects.get("BG_Sun")
    if sun is None:
        sun = bpy.data.objects.new("BG_Sun", bpy.data.lights.new("BG_Sun", "SUN"))
        scene.collection.objects.link(sun)
    sun.data.energy, sun.data.angle = p["sun"], 0.35
    sun.rotation_euler = (0.6, 0.35, 0.3)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = p["exposure"]
    if scene.camera is not None:
        reflection_lights(scene, scene.camera)


# Softboxes that ride with the camera and light mostly SPECULAR highlights
# (diffuse_factor low). Why: chrome, brass and anodized metal only look like
# metal when they reflect something bright; against the dark world they
# rendered navy (kit v2 test, 2026-12-12). EEVEE can't reflect emissive cards
# behind the camera (screen-space), but area lights' own highlights do show.
SOFTBOXES = (  # name, camera-local position, size, energy, diffuse share
    ("BG_Softbox_Top", (0.0, 3.2, -1.5), (6.0, 2.0), 900.0, 0.12),
    ("BG_Softbox_Left", (-3.6, 0.4, -1.0), (1.2, 5.0), 450.0, 0.08),
    ("BG_Softbox_Right", (3.4, 1.2, -1.2), (1.0, 4.0), 250.0, 0.06),
)


def reflection_lights(scene, cam, target_dist=7.0):
    from mathutils import Vector
    target = Vector((0.0, 0.0, -target_dist))         # the course point the camera looks at, camera space
    for name, pos, (sx, sy), energy, diffuse in SOFTBOXES:
        ob = bpy.data.objects.get(name)
        if ob is None:
            light = bpy.data.lights.new(name, "AREA")
            ob = bpy.data.objects.new(name, light)
            scene.collection.objects.link(ob)
        light = ob.data
        light.shape = "RECTANGLE"
        light.size, light.size_y = sx, sy
        light.energy = energy
        light.diffuse_factor = diffuse
        light.specular_factor = 1.0
        ob.parent = cam
        ob.matrix_parent_inverse.identity()
        ob.location = pos
        ob.rotation_euler = (target - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def apply(scene, name):
    p = PRESETS[name]
    _studio_light(scene, p)
    wall = bpy.data.objects["MMS_Wall"]
    m = next(m for m in wall.data.materials if m and m.node_tree)
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.name.startswith("BG_")]:
        nt.nodes.remove(n)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for l in [l for l in nt.links if l.to_socket in (bsdf.inputs["Base Color"], bsdf.inputs["Emission Color"],
                                                       bsdf.inputs["Emission Strength"])]:
        nt.links.remove(l)
    tc = _node(nt, "ShaderNodeTexCoord", "tc")
    # base: screen-space vertical gradient
    sep = _node(nt, "ShaderNodeSeparateXYZ", "sep")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    ramp = _node(nt, "ShaderNodeValToRGB", "ramp")
    ramp.color_ramp.elements[0].color = (*p["colours"][1], 1)
    ramp.color_ramp.elements[1].color = (*p["colours"][0], 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    base = ramp.outputs["Color"]
    # vignette: distance from screen centre darkens the base
    if p["vignette"]:
        centre = _node(nt, "ShaderNodeVectorMath", "vcentre")
        centre.operation = "SUBTRACT"
        centre.inputs[1].default_value = (0.5, 0.5, 0.0)
        nt.links.new(tc.outputs["Window"], centre.inputs[0])
        dist = _node(nt, "ShaderNodeVectorMath", "vdist")
        dist.operation = "LENGTH"
        nt.links.new(centre.outputs[0], dist.inputs[0])
        vr = _node(nt, "ShaderNodeMapRange", "vmap")
        vr.inputs["From Min"].default_value, vr.inputs["From Max"].default_value = 0.25, 0.75
        vr.inputs["To Min"].default_value, vr.inputs["To Max"].default_value = 1.0, 1.0 - p["vignette"]
        nt.links.new(dist.outputs["Value"], vr.inputs["Value"])
        mul = _node(nt, "ShaderNodeMix", "vmul")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(base, mul.inputs["A"])
        nt.links.new(vr.outputs["Result"], mul.inputs["B"])
        base = mul.outputs["Result"]
    nt.links.new(base, bsdf.inputs["Base Color"])
    # accent: soft discs / sparkles / snow in wall (object) space, emitted lightly
    kind, colour, strength = p["accent"]
    # (voronoi scale, disc inner, disc outer, share of cells lit): many soft discs, dense fine snow
    scale, lo, hi, share = {"bokeh": (1.1, 0.05, 0.30, 0.45), "sparkle": (4.0, 0.0, 0.05, 0.35),
                            "snow": (3.2, 0.0, 0.06, 0.55)}[kind]
    vor = _node(nt, "ShaderNodeTexVoronoi", "vor")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = scale
    vor.inputs["Randomness"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    disc = _node(nt, "ShaderNodeMapRange", "disc")
    disc.inputs["From Min"].default_value, disc.inputs["From Max"].default_value = hi, lo   # inside = 1, soft edge
    nt.links.new(vor.outputs["Distance"], disc.inputs["Value"])
    # only some cells light up (Voronoi colour channel as a random mask)
    sepc = _node(nt, "ShaderNodeSeparateColor", "rand")
    nt.links.new(vor.outputs["Color"], sepc.inputs[0])
    gate = _node(nt, "ShaderNodeMath", "gate")
    gate.operation = "GREATER_THAN"
    gate.inputs[1].default_value = 1.0 - share
    nt.links.new(sepc.outputs["Red"], gate.inputs[0])
    lit = _node(nt, "ShaderNodeMath", "lit")
    lit.operation = "MULTIPLY"
    nt.links.new(disc.outputs["Result"], lit.inputs[0])
    nt.links.new(gate.outputs[0], lit.inputs[1])
    amt = _node(nt, "ShaderNodeMath", "amt")
    amt.operation = "MULTIPLY"
    amt.inputs[1].default_value = strength
    nt.links.new(lit.outputs[0], amt.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (*colour, 1)
    nt.links.new(amt.outputs[0], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Roughness"].default_value = p["rough"]
    bsdf.inputs["Coat Weight"].default_value = p["coat"]
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    return p


if __name__ == "__main__" and "--" in sys.argv:
    out_dir, frame = sys.argv[sys.argv.index("--") + 1:][:2]
    scene = bpy.context.scene
    scene.frame_set(int(frame))
    scene.render.resolution_percentage = 50
    scene.eevee.taa_render_samples = 64
    for name in PRESETS:
        apply(scene, name)
        scene.render.filepath = os.path.join(out_dir, f"bg2_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name)
