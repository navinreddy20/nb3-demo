"""05 · Direct upscale: image-only input, task="upscale", no text prompt, no aspect_ratio.

  python3 05_upscale.py                          # output/desk.png → output/desk_4k.png
  python3 05_upscale.py output/x.png --size 2K   # any PNG/JPEG → output/x_2k.png

1K sources upscale to 2K or 4K; 8K needs a source of 2K or larger.
"""
import argparse
from pathlib import Path

from PIL import Image

from config import OUT, DemoError, create_interaction, first_image, image_input, save

parser = argparse.ArgumentParser(description="Upscale an existing image")
parser.add_argument("source", nargs="?", type=Path, default=OUT / "desk.png")
parser.add_argument("--size", type=str.upper, choices=["2K", "4K", "8K"], default="4K")
args = parser.parse_args()

if not args.source.exists():
    raise DemoError(f"{args.source} not found. Run: python3 03_segment_and_mask.py --mode mask")

src = Image.open(args.source)
mime = "image/jpeg" if src.format == "JPEG" else "image/png"
size_mb = args.source.stat().st_size / 1e6
print(f"📥 {args.source.name}: {src.width}x{src.height}, {size_mb:.2f} MB")

resp = create_interaction(
    [image_input(args.source, mime)],  # the image only: the upscaler writes its own prompt
    task="upscale",
    modalities=["image"],
    image_size=args.size,              # no aspect_ratio: the source's ratio is kept
    mime_type="image/png",
)
out = Image.open(save(first_image(resp), f"{args.source.stem}_{args.size.lower()}.png"))
gain = (out.width * out.height) / (src.width * src.height)
print(f"📤 {out.width}x{out.height}: {gain:.0f}× the pixels")
