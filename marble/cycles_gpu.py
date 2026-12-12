"""Turn on Cycles GPU rendering (OptiX, else CUDA) for THIS Blender session.

Why: the compute device is a user PREFERENCE, not saved in the .blend. A course
saved with device=GPU silently rendered on the CPU in the next session
(38 s/frame instead of ~2; 2026-12-12). Call enable() in every script that renders.
"""
import bpy


def enable(scene=None):
    scene = scene or bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            names = [d.name for d in gpus]
            print("cycles GPU:", kind, names)
            return names
    print("cycles GPU: none found, rendering on CPU")
    return []
