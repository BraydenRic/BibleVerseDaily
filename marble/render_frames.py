"""Render a course as a PNG frame sequence that can be STOPPED AND RESUMED any time.

Why (user, 2026-12-12): a full photoreal render takes hours and the user wants to
play games meanwhile. render_course.py writes one MP4, so stopping it means starting
over. Here every finished frame is a file; Blender skips frames that already exist
(no overwrite + placeholders), so re-running the same command continues where it
stopped. encode_frames.sh then joins the PNGs with the audio.

    blender.exe -b course_photo.blend --python marble/render_frames.py -- <windows_out_dir>

To pause: kill this Blender (its PID only). To resume: run the same command again.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cycles_gpu  # noqa: E402

out_dir = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
if sc.render.engine == "CYCLES":
    cycles_gpu.enable(sc)          # the GPU is a per-session preference, never saved in the .blend
r = sc.render
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.color_depth = "8"
r.image_settings.compression = 15
r.use_overwrite = False            # existing frames are skipped -> resumable
r.use_placeholder = True           # a frame being rendered is claimed by an empty file first
r.filepath = os.path.join(out_dir, "f_")
done = len([f for f in os.listdir(out_dir) if f.startswith("f_") and os.path.getsize(os.path.join(out_dir, f)) > 0]) \
    if os.path.isdir(out_dir) else 0
print(f"frames {sc.frame_start}-{sc.frame_end} at {sc.render.fps} fps -> {out_dir} ({done} already done)", flush=True)
bpy.ops.render.render(animation=True)
