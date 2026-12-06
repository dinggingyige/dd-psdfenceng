# -*- coding: utf-8 -*-
"""Split a flat poster image into layered rasters (text / deco / subject / bg).

Run:
    python split_poster.py

Before running, edit the CONFIG block below for the target image:
source path, palette, element rectangles and (optional) subject polygon.

Outputs (under OUT_DIR/preview):
    text.npy / deco.npy / subject.npy / bg.npy / merged.npy
    layers/<name>.png transparent previews
    composite_check.png  - recomposite for visual QA
    unknown.png          - unclassified non-background pixels (checklist)
"""
import os
import numpy as np
from PIL import Image, ImageDraw

# ============================ CONFIG (edit per image) ============================
SOURCE = r"C:\path\to\poster.png"
OUT_DIR = r"C:\path\to\output"

# Background palette. LIGHT = main backdrop; DARK = bottom banner band (optional).
BG_LIGHT = np.array([249, 242, 206])
BG_DARK = np.array([253, 203, 70])
BG_TOL = 25  # color distance below which a pixel counts as background

# Subject (kept whole inside the region): list of (label, x1, y1, x2, y2)
SUBJECT_RECTS = [
    # ("photo_top_right", 310, 75, 648, 322),
]

# Optional tight polygon around an irregular main subject, original-image coords.
# Leave empty [] when not needed.
SUBJECT_POLY = [
    # (218, 280), (285, 292), ...
]

# Decoration icons / ornaments: classified BEFORE text so icons are not swallowed.
# (label, x1, y1, x2, y2)
DECO_RECTS = [
    # ("glasses", 265, 70, 350, 115),
]

# Standalone copy / logos / slogans.
TEXT_RECTS = [
    # ("headline", 15, 100, 235, 320),
]

# Pixels below this y that are unclassified fall back to background (banner noise).
BANNER_FALLBACK_Y = 1000
# ================================================================================

PREV = os.path.join(OUT_DIR, "preview")
LYR = os.path.join(PREV, "layers")
os.makedirs(LYR, exist_ok=True)

im = Image.open(SOURCE).convert("RGB")
arr = np.array(im)
H, W = arr.shape[:2]

dl = np.linalg.norm(arr.astype(int) - BG_LIGHT, axis=2)
dd = np.linalg.norm(arr.astype(int) - BG_DARK, axis=2)
nonbg = np.minimum(dl, dd) > BG_TOL


def rect_mask(rect):
    m = np.zeros((H, W), bool)
    x1, y1, x2, y2 = rect
    m[y1:y2, x1:x2] = True
    return m


def blank():
    return np.zeros((H, W, 4), np.uint8)


subject, text, deco = blank(), blank(), blank()
occupied = np.zeros((H, W), bool)

# 1. subject rectangles: keep whole region
for label, x1, y1, x2, y2 in SUBJECT_RECTS:
    m = rect_mask((x1, y1, x2, y2))
    subject[m, :3] = arr[m]
    subject[m, 3] = 255
    occupied |= m

# 2. optional subject polygon
if SUBJECT_POLY:
    pm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(pm).polygon(SUBJECT_POLY, fill=255)
    foxm = np.array(pm) > 127
    subject[foxm, :3] = arr[foxm]
    subject[foxm, 3] = 255
    occupied |= foxm


def fill(rects, target):
    global occupied
    for label, x1, y1, x2, y2 in rects:
        m = rect_mask((x1, y1, x2, y2)) & nonbg & ~occupied
        target[m, :3] = arr[m]
        target[m, 3] = 255
        occupied |= m


# 3. deco first, then text
fill(DECO_RECTS, deco)
fill(TEXT_RECTS, text)

# 4. unclassified non-background pixels (banner noise falls back to bg)
unknown = nonbg & ~occupied
unknown[BANNER_FALLBACK_Y:, :] &= False
print("unknown px:", int(unknown.sum()))

# ---- save layer rasters ----
def save_layer(rgba, name):
    Image.fromarray(rgba, "RGBA").save(os.path.join(LYR, name + ".png"))


save_layer(subject, "03_subject")
save_layer(text, "01_text")
save_layer(deco, "02_deco")
Image.fromarray((unknown.astype(np.uint8) * 255)).save(
    os.path.join(PREV, "unknown.png"))

# ---- background: light base + dark banner band ----
bg = np.zeros((H, W, 4), np.uint8)
bg[:, :, :3] = BG_LIGHT
bg[:, :, 3] = 255
for x in range(W):
    yline = BANNER_FALLBACK_Y - int(0.05 * (W / 2 - x))
    bg[yline:, x, :3] = BG_DARK
save_layer(bg, "05_background")

# ---- recomposite QA ----
comp = bg[:, :, :3].copy()


def overlay(base, rgba):
    a = rgba[:, :, 3:4].astype(float) / 255.0
    return (rgba[:, :, :3] * a + base * (1 - a)).astype(np.uint8)


comp = overlay(comp, subject)
comp = overlay(comp, deco)
comp = overlay(comp, text)
Image.fromarray(comp).save(os.path.join(PREV, "composite_check.png"))

np.save(os.path.join(PREV, "text.npy"), text)
np.save(os.path.join(PREV, "deco.npy"), deco)
np.save(os.path.join(PREV, "subject.npy"), subject)
np.save(os.path.join(PREV, "bg.npy"), bg)
np.save(os.path.join(PREV, "merged.npy"), comp)
print("split done ->", PREV)
