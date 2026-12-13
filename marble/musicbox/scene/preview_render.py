import bpy, sys, os
sys.path.insert(0, r"\\wsl.localhost\Ubuntu\home\lm1\BibleVerseDaily\marble")
import cycles_gpu
out = sys.argv[sys.argv.index("--")+1]
sc = bpy.context.scene; cycles_gpu.enable(sc)
sc.render.resolution_percentage = 34
sc.cycles.samples = 16
sc.cycles.adaptive_threshold = 0.05
sc.frame_step = 2
sc.render.use_motion_blur = False
r = sc.render; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
r.filepath = os.path.join(out, "p_")
bpy.ops.render.render(animation=True)
print("preview done")
