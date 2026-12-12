"""Render one still of a course in several calming background looks.

Why: the user found the plain beige/white wall bland and asked for "very
calming" backgrounds, maybe "reflective and very shiny" like the reference
videos, shown as a few options to pick from (2026-12-12).

    blender.exe -b course.blend --python marble/background_options.py -- <out_dir> <frame>
writes <out_dir>/bg_<name>.png
"""
import os
import sys

import bpy

out_dir, frame = sys.argv[sys.argv.index("--") + 1:][:2]
scene = bpy.context.scene
scene.frame_set(int(frame))
scene.render.resolution_percentage = 50          # quick look: 720x1280
scene.eevee.taa_render_samples = 64
# clean studio light instead of the add-on's glasshouse HDRI (its windows showed in glossy walls)
world = bpy.data.worlds.new("Studio")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
scene.world = world
sun = bpy.data.objects.new("Soft Sun", bpy.data.lights.new("Soft Sun", "SUN"))
sun.data.energy, sun.data.angle = 2.2, 0.35
sun.rotation_euler = (0.6, 0.35, 0.3)
scene.collection.objects.link(sun)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
wall = bpy.data.objects["MMS_Wall"]
wall_mat = next(m for m in wall.data.materials if m and m.node_tree)
nt = wall_mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def gradient(top, bottom):
    """Vertical colour gradient across the wall (object coordinates)."""
    for n in [n for n in nt.nodes if n.name.startswith("BG_")]:
        nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name = "BG_tc"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.name = "BG_sep"
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.name = "BG_map"
    # screen-space (Window) Y: the camera follows the marble, so a wall-space gradient never shows
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.name = "BG_ramp"
    ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])


def solid(colour):
    for l in [l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]]:
        nt.links.remove(l)
    bsdf.inputs["Base Color"].default_value = (*colour, 1)


OPTIONS = {
    # glossy mirror-like pastel wall: the keys and marble reflect in it
    "A_glossy_lilac": dict(colour=(0.55, 0.47, 0.82), rough=0.03, coat=1.0, exposure=-0.2, sky=(0.85, 0.80, 1.0)),
    # soft dusk gradient, matte: calm and dreamy
    "B_dusk_gradient": dict(grad=((0.98, 0.66, 0.55), (0.36, 0.33, 0.72)), rough=0.6, coat=0.0, exposure=-0.2, sky=(1.0, 0.85, 0.8)),
    # glossy deep navy: the candy colours and the glow pop, very calm
    "C_glossy_navy": dict(colour=(0.02, 0.03, 0.08), rough=0.04, coat=1.0, exposure=0.0, sky=(0.35, 0.40, 0.65), sky_strength=0.6),
    # snowy winter blue (fits Snowman), satin
    "D_winter_satin": dict(grad=((0.88, 0.94, 1.0), (0.48, 0.62, 0.88)), rough=0.25, coat=0.6, exposure=-0.25, sky=(0.85, 0.92, 1.0)),
}
for name, o in OPTIONS.items():
    if "grad" in o:
        gradient(*o["grad"])
    else:
        solid(o["colour"])
    bsdf.inputs["Roughness"].default_value = o["rough"]
    bsdf.inputs["Coat Weight"].default_value = o["coat"]
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    scene.view_settings.exposure = o["exposure"]
    bg.inputs[0].default_value = (*o["sky"], 1)
    bg.inputs[1].default_value = o.get("sky_strength", 0.9)
    scene.render.filepath = os.path.join(out_dir, f"bg_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
