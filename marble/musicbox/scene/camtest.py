import bpy, sys, os, json
from mathutils import Vector
sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu
a = sys.argv[sys.argv.index("--")+1:]
out, pct, spp, frame = a[0], int(a[1]), int(a[2]), int(a[3])
tests = json.loads(a[4])
sc = bpy.context.scene; cycles_gpu.enable(sc); sc.render.resolution_percentage = pct; sc.cycles.samples = spp
sc.frame_set(frame)
cam = sc.camera; tgt = bpy.data.objects["Look At"]
for ob in (cam, tgt): ob.animation_data_clear()
cam.data.animation_data_clear()
pane = bpy.data.objects["Glass Pane"]; pane.animation_data_clear(); pane.hide_render = True
# real positions from the scene
tip = bpy.data.objects["Tooth Pivot 64.0"].matrix_world.translation
for name, loc, look, lens, fstop in tests:
    cam.location = Vector(loc); tgt.location = Vector(look)
    cam.data.lens = lens; cam.data.dof.aperture_fstop = fstop
    sc.render.filepath = os.path.join(out, f"cam_{name}.png"); bpy.ops.render.render(write_still=True)
print("camtest done")
