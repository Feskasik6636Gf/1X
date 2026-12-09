"""Пост как в референсе (rea-video look: высокая насыщенность, низкий контраст, мягкий свет):
мягкое свечение (bloom), подъём чёрного, лёгкий тёплый тон, плёночное зерно.
Usage: post.py <in_dir> <out_dir>"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
rng = np.random.default_rng(3)
for f in sorted(os.listdir(src)):
    if not f.endswith(".png"): continue
    im = Image.open(os.path.join(src, f)).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255
    # bloom: размытая копия ярких зон, экраном
    bright = np.clip((a - 0.62) / 0.38, 0, 1)
    rad = max(4, im.width // 90)
    blur = np.asarray(Image.fromarray((bright * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))).astype(np.float32) / 255
    a = 1 - (1 - a) * (1 - blur * 0.35)
    # низкий контраст: подъём чёрного, лёгкое сжатие светов
    a = 0.06 + a * 0.92
    # тёплый тон в светах, чуть лиловый в тенях
    lum = a.mean(axis=2, keepdims=True)
    a += (lum - 0.5) * np.array([0.03, 0.0, -0.03]) + (0.5 - lum).clip(0) * np.array([0.01, -0.01, 0.025])
    # насыщенность +8%
    a = lum + (a - lum) * 1.08
    # зерно
    a += rng.normal(0, 0.012, a.shape[:2])[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(dst, f))
print("post done", dst)
