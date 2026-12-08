"""04 · Native RGBA: transparent asset, chained edit, optional direct upscale.

  python3 04_rgba_and_upscale.py                # generate + edit
  python3 04_rgba_and_upscale.py --upscale 4K   # ...then upscale to 4K or 8K
"""
import argparse

from config import FAST_THINKING, alpha_report, create_interaction, first_image, image_input, save

# Transparency tip: describe only the subject. No backdrop words, no "checkerboard".
ICON_PROMPT = (
    "A brass steampunk compass game icon with crisp silhouette edges, "
    "zero white outline, zero outer glow, and zero drop shadow."
)
EDIT_PROMPT = (
    "Turn the brass into weathered verdigris copper. "
    "Keep the exact silhouette and transparency intact."
)

parser = argparse.ArgumentParser(description="RGBA generation, chained edit, upscale")
parser.add_argument("--upscale", type=str.upper, choices=["4K", "8K"])
args = parser.parse_args()

# 1) Generate a true RGBA PNG
icon = create_interaction(ICON_PROMPT, thinking=FAST_THINKING, background="transparent",
                          mime_type="image/png", aspect_ratio="1:1", image_size="2K")
alpha_report(save(first_image(icon), "compass.png"))

# 2) Chain an edit: no re-upload, just the previous interaction's id
edit = create_interaction(EDIT_PROMPT, previous_id=icon["id"], thinking=FAST_THINKING,
                          background="transparent", mime_type="image/png", image_size="2K")
verdigris = save(first_image(edit), "compass_verdigris.png")
alpha_report(verdigris)

# 3) Direct upscale: image-only input, task="upscale", no aspect_ratio
if args.upscale:
    up = create_interaction([image_input(verdigris)], task="upscale", modalities=["image"],
                            image_size=args.upscale, mime_type="image/png")
    alpha_report(save(first_image(up), f"compass_{args.upscale}.png"))
