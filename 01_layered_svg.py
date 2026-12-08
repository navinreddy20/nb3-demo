"""01 · Layered SVG: one call returns an editable SVG plus a flattened PNG preview."""
import re

from config import FAST_THINKING, DemoError, create_interaction, extract_outputs, save

PROMPT = (
    "A bold Swiss-style developer conference poster with the headline 'DEV SUMMIT 2026', "
    "the tagline 'BUILD · SHIP · SCALE', and an abstract geometric circuit-board sunrise. "
    "Electric blue, coral, and off-white palette with generous whitespace."
)

resp = create_interaction(PROMPT, thinking=FAST_THINKING, task="svg_layering",
                          aspect_ratio="3:4", image_size="2K")

svg = None
for mime, data in extract_outputs(resp):
    if "svg" in mime:
        svg = data.decode("utf-8", errors="replace")
        save(data, "poster.svg")
    else:
        save(data, "poster_preview.png")  # flattened raster preview

if svg is None:
    raise DemoError("No image/svg+xml in the response.")

texts = re.findall(r"<text[\s>]", svg)
groups = re.findall(r"<g[\s>]", svg)
print(f"\n  <text> elements: {len(texts)}   <g> groups: {len(groups)}")
print("✅ Editable, layered SVG" if texts and groups else "⚠️  Missing <text> or <g> tags")
