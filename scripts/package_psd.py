# -*- coding: utf-8 -*-
"""Package split layer rasters into a layered PSD + export transparent PNGs.

Run AFTER split_poster.py. Reads the .npy arrays from OUT_DIR/preview and writes:
    <OUT_DIR>/<psd_name>.psd
    <OUT_DIR>/分层PNG/<layer>.png
"""
import os
import numpy as np
from PIL import Image
from psd_builder import build_psd

# Match the OUT_DIR used in split_poster.py
PREV = r"C:\path\to\output\preview"
OUT_DIR = r"C:\path\to\output"
PSD_NAME = "poster_split.psd"

# Panel top-to-bottom order: copy, deco, subject, background.
LAYER_DEFS = [
    ("01_文案", "text.npy"),
    ("02_设计元素", "deco.npy"),
    ("03_主题物品", "subject.npy"),
    ("05_背景", "bg.npy"),
]

png_dir = os.path.join(OUT_DIR, "分层PNG")
os.makedirs(png_dir, exist_ok=True)

layers = []
for name, npy in LAYER_DEFS:
    rgba = np.load(os.path.join(PREV, npy))
    layers.append((name, rgba))
    Image.fromarray(rgba, "RGBA").save(os.path.join(png_dir, name + ".png"))

merged = np.load(os.path.join(PREV, "merged.npy"))
out_psd = os.path.join(OUT_DIR, PSD_NAME)
build_psd(layers, merged, out_psd)
print("PSD saved:", out_psd, os.path.getsize(out_psd), "bytes")
