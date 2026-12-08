"""02 · Layer decomposition: one poster in, 4 registered full-canvas layers out.

layer_0 is the inpainted background; layers 1-3 are transparent RGBA foregrounds.
View them: python3 -m http.server 8000 (from the project root), then open /parallax/
"""
from config import (PARALLAX, DemoError, alpha_report, create_interaction, extract_outputs,
                    generate_once, image_input, save)

POSTER_PROMPT = (
    "A vintage Japanese travel poster in flat screen-print style. Misty mountains and a "
    "pagoda under a peach sunset sky, a vermilion torii gate in the midground, a calico "
    "cat sitting beside a stone lantern in the foreground, and bold 'KYOTO' title lettering."
)
SPLIT_PROMPT = (
    "Decompose this image into 4 separate full-canvas registered layers, keeping every "
    "element at its EXACT original pixel coordinates and scale (do not re-center, "
    "enlarge, or crop any layer): "
    "(1) the clean, fully inpainted background with all foreground subjects and text removed, "
    "(2) the vermilion torii gate isolated on a transparent background, "
    "(3) the calico cat and stone lantern isolated on a transparent background, and "
    "(4) the 'KYOTO' title lettering isolated on a transparent background."
)

# 1) Source poster: generated on the first run, reused after that
poster = generate_once("kyoto_poster.png", POSTER_PROMPT, aspect_ratio="3:4", image_size="2K")

# 2) Split it. `background` stays unset (auto): layer 0 opaque, layers 1-3 transparent.
resp = create_interaction(
    [image_input(poster), {"type": "text", "text": SPLIT_PROMPT}],
    thinking="high",        # tight spatial registration between layers
    aspect_ratio="3:4",     # match the source so nothing drifts
    mime_type="image/png",  # layer 0 as PNG instead of JPEG
    image_size="2K",        # drop to "1K" if you hit the 300 s timeout
)
layers = [data for _, data in extract_outputs(resp)]
if not layers:
    raise DemoError(f"No layers returned (status: {resp.get('status', '?')}). Rephrase, retry.")

# 3) Save in z-order for the parallax viewer
for old in PARALLAX.glob("layer_*.png"):
    old.unlink()
for i, data in enumerate(layers):
    alpha_report(save(data, f"layer_{i}.png", PARALLAX))

print(f"\n✅ {len(layers)} layers → open http://localhost:8000/parallax/")
if len(layers) != 4:
    print(f"⚠️  Expected 4 layers, got {len(layers)}")
