"""Shared plumbing for every demo: one REST call, one response parser, one saver."""
import base64
import io
import os
import sys
import time
from pathlib import Path

import numpy as np
import requests
from dotenv import load_dotenv
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
PARALLAX = ROOT / "parallax"
load_dotenv(ROOT / ".env")

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
API_URL = f"{API_BASE}/interactions"
MODEL_ID = os.getenv("MODEL_ID", "")  # set in .env: the only place to change at launch
FAST_THINKING = "medium"        # minimal | medium | high (API default: high)
TIMEOUT = 300                   # seconds: 8K and layer splits can take minutes

API_KEY = os.getenv("GEMINI_API_KEY", "")
HEADERS = {
    "x-goog-api-key": API_KEY,
    "Content-Type": "application/json",
    "Api-Revision": "2026-05-20",  # splits `thought` steps from `model_output` steps
}


class DemoError(RuntimeError):
    """Expected failures (HTTP errors, empty responses): printed without a traceback."""


def create_interaction(prompt, *, thinking=None, task=None, previous_id=None,
                       modalities=("text", "image"), **response_format):
    """POST /v1beta/interactions. Extra keyword args become response_format fields.

    No temperature / top_p on purpose: this model ignores sampling params.
    """
    if not API_KEY:
        raise DemoError("GEMINI_API_KEY is not set. Copy .env.example to .env first.")
    if not MODEL_ID:
        raise DemoError("MODEL_ID is not set. Add it to .env (see .env.example).")

    body = {"model": MODEL_ID, "input": prompt, "response_modalities": list(modalities)}
    gen = {}
    if thinking:
        gen["thinking_level"] = thinking
    if task:
        gen["image_config"] = {"task": task}
    if gen:
        body["generation_config"] = gen
    if response_format:
        body["response_format"] = {"type": "image", **response_format}
    if previous_id:
        body["previous_interaction_id"] = previous_id

    tags = [task, thinking and f"thinking={thinking}", *response_format.values()]
    print(f"→ {MODEL_ID}  {' · '.join(str(t) for t in tags if t)} … ", end="", flush=True)
    start = time.perf_counter()
    try:
        r = requests.post(API_URL, headers=HEADERS, json=body, timeout=TIMEOUT)
    except requests.RequestException as err:
        print("✗")
        raise DemoError(f"Request failed: {err}") from None
    print(f"{time.perf_counter() - start:.1f}s")
    if not r.ok:
        raise DemoError(f"HTTP {r.status_code}: {_error_message(r)}")
    return r.json()


def extract_outputs(resp):
    """Final images/SVGs as [(mime_type, bytes)]. Thought steps are skipped."""
    items = [c for step in resp.get("steps", []) if step.get("type") == "model_output"
             for c in step.get("content", [])]
    if not items:  # fallback: top-level outputs[], minus thoughts
        items = [o for o in resp.get("outputs", []) if o.get("type") != "thought"]
    return [(i.get("mime_type", ""), base64.b64decode(i["data"]))
            for i in items if i.get("data")]


def first_image(resp):
    """Bytes of the first final image; fails loudly if the model returned none."""
    outputs = extract_outputs(resp)
    if not outputs:
        raise DemoError(f"No image returned (status: {resp.get('status', '?')}). "
                        "Rephrase the prompt and retry.")
    return outputs[0][1]


def image_input(src, mime="image/png"):
    """A file path (or raw bytes) → an Interactions API image block."""
    data = src if isinstance(src, bytes) else Path(src).read_bytes()
    return {"type": "image", "mime_type": mime, "data": base64.b64encode(data).decode()}


def save(data, name, folder=OUT):
    """Write bytes or a PIL image to folder/name. Non-PNG bytes become real PNGs."""
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, Image.Image):
        data.save(path)
    elif path.suffix == ".png" and not data.startswith(b"\x89PNG"):
        Image.open(io.BytesIO(data)).save(path)
    else:
        path.write_bytes(data)
    print(f"  💾 {path.relative_to(ROOT)}  ({path.stat().st_size / 1e6:.2f} MB)")
    return path


def generate_once(name, prompt, **response_format):
    """Text-to-image on the first run, then reuse the file so re-takes match."""
    path = OUT / name
    if path.exists():
        print(f"♻️  reusing output/{name} (delete it to regenerate)")
        return path
    resp = create_interaction(prompt, thinking=FAST_THINKING, mime_type="image/png",
                              **response_format)
    return save(first_image(resp), name)


def alpha_report(path):
    """Print real alpha stats: an RGBA PNG can still be 100% opaque."""
    img = Image.open(path)
    alpha = np.asarray(img.convert("RGBA"))[..., 3]
    print(f"  🔍 {img.width}x{img.height}  mode={img.mode}  alpha {alpha.min()}–{alpha.max()}"
          f"  transparent (α<16): {(alpha < 16).mean():.1%}")


def _error_message(r):
    try:
        return r.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return r.text[:300]


def _quiet_errors(kind, err, tb):
    if issubclass(kind, DemoError):
        print(f"\n❌ {err}", file=sys.stderr)
    else:
        sys.__excepthook__(kind, err, tb)


sys.excepthook = _quiet_errors
