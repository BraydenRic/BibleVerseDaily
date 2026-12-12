"""Run inside Blender (background) on a course.blend: render the loop to MP4
with the song audio that Marble Studio placed in the sequencer.
    blender.exe -b course.blend --python marble/render_course.py -- OUT.mp4
"""
import sys

import bpy

sys.path.insert(0, __import__("os").path.dirname(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]
scene = bpy.context.scene
if len(args) > 1 and args[1].isdigit():   # quick tests: e.g. 75 renders a 1440p course at 1080p
    scene.render.resolution_percentage = int(args[1])
if scene.render.engine == "CYCLES":
    import cycles_gpu
    cycles_gpu.enable(scene)
seq = scene.sequence_editor
print("sound strips:", [(s.name, s.frame_start) for s in (seq.strips_all if seq else [])])
r = scene.render
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
# 3rd arg "hq": near-lossless master (then re-encode with x264 crf 16 for upload);
# Blender's HIGH gave ~9.6 Mbps at 1440x2560 60 fps, thin for dark gradients
r.ffmpeg.constant_rate_factor = "PERC_LOSSLESS" if "hq" in args[1:] else "HIGH"
r.ffmpeg.ffmpeg_preset = "GOOD"
r.ffmpeg.audio_codec = "AAC"
r.ffmpeg.audio_bitrate = 256
r.filepath = out
print("frames", scene.frame_start, scene.frame_end, "fps", r.fps)
bpy.ops.render.render(animation=True)
