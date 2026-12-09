"""Общие настройки рендера для headless/CI (вызывается после скрипта сцены)."""
import os, bpy
sc = bpy.context.scene
engine = os.environ.get("RENDER_ENGINE", "CYCLES").upper()
if engine in ("EEVEE", "BLENDER_EEVEE_NEXT"):
    engine = "BLENDER_EEVEE"
sc.render.engine = engine
samples = int(os.environ.get("RENDER_SAMPLES", "32"))
if engine == "CYCLES":
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
else:
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
sc.render.image_settings.file_format = "PNG"
print(f"[apply_settings] engine={sc.render.engine} samples={samples} res={sc.render.resolution_x}x{sc.render.resolution_y} fps={sc.render.fps}")
