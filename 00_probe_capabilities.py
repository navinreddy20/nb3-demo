"""00 · Probe: model access, thinking-level latency, and feature checks.

Every check prints OK or FAIL and the script keeps going, so it never crashes mid-take.
"""
import time
from functools import partial

import requests
from PIL import Image, ImageDraw

from config import (API_BASE, API_KEY, FAST_THINKING, HEADERS, MODEL_ID,
                    create_interaction, extract_outputs, first_image, image_input, save)

LEVELS = ["minimal", "medium", "high"]
PROMPT = "A tiny isometric lighthouse on a floating island, soft pastel palette."
results, latency, base = [], {}, {}


def check(name, fn):
    """Run one probe and record OK/FAIL with its timing instead of raising."""
    start = time.perf_counter()
    try:
        ok, detail = True, fn()
    except Exception as err:  # a probe must never crash
        ok, detail = False, str(err)[:160]
    secs = time.perf_counter() - start
    results.append((ok, name))
    print(f"{'✅ OK  ' if ok else '❌ FAIL'}  {name:<16} {secs:6.1f}s  {detail}\n")
    return ok, secs


def size_of(path):
    w, h = Image.open(path).size
    return f"{w}x{h}"


def model_info():
    r = requests.get(f"{API_BASE}/models/{MODEL_ID}", headers=HEADERS, timeout=60)
    r.raise_for_status()
    info = r.json()
    return f"{info.get('name')} · {info.get('displayName', '?')}"


def generate(level):
    resp = create_interaction(PROMPT, thinking=level, aspect_ratio="1:1",
                              image_size="1K", mime_type="image/png")
    base["path"] = save(first_image(resp), f"probe_thinking_{level}.png")
    return size_of(base["path"])


def base_image():
    """Latest generated 1K image, or a drawn stand-in if every generation failed."""
    if "path" not in base:
        img = Image.new("RGB", (1024, 1024), "#7fb3d5")
        ImageDraw.Draw(img).ellipse([312, 312, 712, 712], fill="#f4d03f")
        base["path"] = save(img, "probe_base.png")
    return base["path"]


def svg_layering():
    resp = create_interaction("A flat vector badge that reads 'HELLO'.", thinking=FAST_THINKING,
                              task="svg_layering", aspect_ratio="3:4", image_size="2K")
    mimes = [mime for mime, _ in extract_outputs(resp)]
    assert any("svg" in m for m in mimes), f"no SVG in outputs {mimes}"
    return ", ".join(mimes)


def hard_mask():
    src = base_image()
    w, h = Image.open(src).size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rectangle([w // 3, h // 3, 2 * w // 3, 2 * h // 3], fill=255)
    resp = create_interaction([
        {**image_input(src),
         "annotations": [{"type": "image_metadata", "reference_type": "base_image"}]},
        {**image_input(save(mask, "probe_mask.png")),
         "annotations": [{"type": "image_metadata", "reference_type": "mask"}]},
        {"type": "text", "text": "Put a small red hot-air balloon inside the masked area."},
    ], thinking=FAST_THINKING, mime_type="image/png", image_size="1K")
    return size_of(save(first_image(resp), "probe_hard_mask.png"))


def upscale():
    resp = create_interaction([image_input(base_image())],  # image only: no text, no aspect
                              task="upscale", modalities=["image"],
                              image_size="2K", mime_type="image/png")
    return size_of(save(first_image(resp), "probe_upscale_2k.png"))


def eight_k():
    resp = create_interaction("A wide alpine lake panorama at sunrise.", thinking=FAST_THINKING,
                              aspect_ratio="16:9", image_size="8K", mime_type="image/jpeg")
    path = save(first_image(resp), "probe_8k.jpg")
    return f"{size_of(path)}, {path.stat().st_size / 1e6:.1f} MB"


if not API_KEY:
    raise SystemExit("❌ GEMINI_API_KEY is not set. Copy .env.example to .env first.")
if not MODEL_ID:
    raise SystemExit("❌ MODEL_ID is not set. Add it to .env (see .env.example).")

print(f"\n🔎 Probing {MODEL_ID}\n\n── 1) Model access")
check("models.get", model_info)

print("── 2) Thinking levels (1:1 · 1K)")
for level in LEVELS:
    ok, secs = check(f"thinking={level}", partial(generate, level))
    if ok:
        latency[level] = secs

print("── 3) Feature checks")
for name, fn in [("svg_layering", svg_layering), ("hard_mask", hard_mask),
                 ("upscale", upscale), ("8K", eight_k)]:
    check(name, fn)

print("── Latency by thinking level")
slowest = max(latency.values(), default=1)
for level, secs in latency.items():
    print(f"   {level:<8} {secs:5.1f}s  {'█' * round(32 * secs / slowest)}")

print("\n── Summary")
for ok, name in results:
    print(f"   {'✅' if ok else '❌'} {name:<16} {'OK' if ok else 'FAIL'}")
