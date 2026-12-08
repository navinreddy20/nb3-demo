"""03 · Precision editing, two ways.

  python3 03_segment_and_mask.py --mode segment   # red-box markup picks ONE bottle
  python3 03_segment_and_mask.py --mode mask      # binary mask locks every other pixel
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from config import (FAST_THINKING, alpha_report, create_interaction, first_image,
                    generate_once, image_input, save)

SHELF_PROMPT = (
    "A crowded wooden pantry shelf, straight-on view. Exactly 5 plain unlabeled glass "
    "bottles stand in one evenly spaced row filling the frame, left to right: sunflower "
    "yellow, tangerine orange, emerald green, cobalt blue, violet. Soft daylight."
)
SEGMENT_PROMPT = (
    "Image 1 is the clean original photo. Image 2 has a red box around one specific "
    "bottle. Extract ONLY the bottle indicated by the red box from Image 1 onto a "
    "completely transparent background, keeping its exact original canvas position, "
    "scale, and glass highlights. Do not include the red box or any neighboring objects."
)
RED_BOX = (0.39, 0.10, 0.61, 0.92)  # x0, y0, x1, y1 as canvas fractions: the middle bottle

DESK_PROMPT = (
    "A sunlit wooden workshop desk, straight-on view. A cracked blue ceramic mug sits at "
    "the exact center of the frame, surrounded by chisels, wood shavings, and a pencil."
)
EDIT_PROMPT = (
    "Replace the cracked blue mug inside the masked area with a matte terracotta ceramic "
    "mug with a carved leaf pattern, matching the soft workshop lighting."
)
MASK_BOX = (0.30, 0.25, 0.70, 0.75)  # editable zone around the centered mug


def pixel_box(frac, size):
    w, h = size
    return [round(f * s) for f, s in zip(frac, (w, h, w, h))]


def segment():
    clean = generate_once("shelf_clean.png", SHELF_PROMPT, aspect_ratio="16:9", image_size="2K")
    marked = Image.open(clean).convert("RGB")
    ImageDraw.Draw(marked).rectangle(pixel_box(RED_BOX, marked.size), outline=(255, 0, 0),
                                     width=max(6, marked.width // 120))
    marked_path = save(marked, "shelf_marked.png")

    resp = create_interaction(
        [image_input(clean),        # Image 1: clean pixels to cut from
         image_input(marked_path),  # Image 2: which bottle we mean
         {"type": "text", "text": SEGMENT_PROMPT}],
        thinking="high",  # careful pick in a crowded frame
        background="transparent", mime_type="image/png", image_size="2K",
    )
    cutout = save(first_image(resp), "bottle_cutout.png")
    alpha_report(cutout)

    r, g, b, a = np.asarray(Image.open(cutout).convert("RGBA"), dtype=int).transpose(2, 0, 1)
    bleed = int(((a > 16) & (r > 180) & (g < 70) & (b < 70)).sum())
    print(f"  🟥 red-box bleed: {bleed} px  {'✅' if bleed < 100 else '⚠️'}")


def mask():
    base_path = generate_once("desk.png", DESK_PROMPT, aspect_ratio="1:1", image_size="1K")
    base = ImageOps.exif_transpose(Image.open(base_path)).convert("RGB")  # API's view

    mask_img = Image.new("L", base.size, 0)                                       # black: locked
    ImageDraw.Draw(mask_img).rectangle(pixel_box(MASK_BOX, base.size), fill=255)  # white: edit
    mask_path = save(mask_img, "desk_mask.png")  # lossless PNG, exact base dimensions

    resp = create_interaction(
        [{**image_input(base_path),
          "annotations": [{"type": "image_metadata", "reference_type": "base_image"}]},
         {**image_input(mask_path),
          "annotations": [{"type": "image_metadata", "reference_type": "mask"}]},
         {"type": "text", "text": EDIT_PROMPT}],
        thinking=FAST_THINKING, mime_type="image/png", image_size="1K",
    )
    edited = Image.open(save(first_image(resp), "desk_edited.png")).convert("RGB")

    # Pixel-lock proof: every pixel outside the mask should be untouched
    if edited.size != base.size:
        print(f"  ↔  resizing {edited.size} → {base.size} for the diff")
        edited = edited.resize(base.size, Image.Resampling.LANCZOS)
    diff = np.abs(np.asarray(edited, dtype=int) - np.asarray(base, dtype=int)).max(axis=2)
    locked = np.asarray(mask_img) <= 127
    print(f"\n  🔒 unmasked: mean |Δ| {diff[locked].mean():.2f}, max {diff[locked].max()}, "
          f"{(diff[locked] <= 2).mean():.2%} within ±2")
    print(f"  🎨 masked:   mean |Δ| {diff[~locked].mean():.2f}  ← the edit")
    save(Image.fromarray(np.clip(diff * 8, 0, 255).astype(np.uint8)), "desk_diff.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Segmentation or hard-mask editing demo")
    parser.add_argument("--mode", choices=["segment", "mask"], required=True)
    if parser.parse_args().mode == "segment":
        segment()
    else:
        mask()
