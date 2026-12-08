> ## AI Agent Context
> - Full documentation index: https://aistudio.google.com/llms.txt
> - Gemini Docs MCP server (consistent live info): https://gemini-api-docs-mcp.dev
> - Coding agent skills & setup guide: https://aistudio.google.com/docs/coding-agents.md
> - Step-by-step agent setup instructions: https://aistudio.google.com/docs/agent-setup-prompt.md

# paper-volcano (EAP)

{% callout type="warning" %}
  **Confidential Early Access Program:** Per the [Early Access Program terms](/docs/eap#program-rules), do not publicly share or publish information about this model, its codename (`paper-volcano`), or its outputs until given express permission by the Gemini Developer team.

{% /callout %}

{% button href="https://aistudio.google.com/prompts/new_chat?model=paper-volcano-eap" icon="play_arrow" target="_blank" tooltip="Try paper-volcano in AI Studio" variant="ais" %}Try in AI Studio{% /button %} {% button href="https://colab.research.google.com/drive/1jnEohWLuw5jq2oiZecJ4jNCx4wJzIRKg?resourcekey=0-PNcbEqRkv8X0hjZysC_Gog" icon="code" target="_blank" tooltip="Open the Python SDK Interactions API Colab notebook" variant="secondary" %}Open Python SDK Colab{% /button %} {% button href="https://colab.research.google.com/drive/1nVHTnGBO5NQ1Dt00XKZDOD1DqRAVOF3f?resourcekey=0-rP5yzrH9PdJlplVQ0dSp8A" icon="auto_awesome" target="_blank" tooltip="Open the full showcase Colab notebook" variant="secondary" %}Open Full Colab{% /button %} {% button href="https://colab.research.google.com/drive/1zChPTrLlAxC_eH_G0dwrfEkxIvylA5gB?resourcekey=0-F1VLOMf3smMys7YKSaXEKg" icon="terminal" target="_blank" tooltip="Open the REST Interactions API Colab notebook" variant="secondary" %}Open REST Colab{% /button %}

`paper-volcano-eap` runs on the Gemini Interactions API (`POST /v1beta/interactions`) with typed pre-release EAP SDKs (Python and JavaScript/TypeScript) and raw REST support:

*   **Hard mask-based editing:** Tag a `base_image` and a binary PNG `mask` so edits apply strictly inside white (`> 127`) mask pixels while black pixels stay untouched.
*   **Direct upscaling:** Set `generation_config.image_config.task: "upscale"` to upscale an existing image directly to `"2K"`, `"4K"`, or `"8K"` without changing its layout or content.
*   **Layered SVG generation:** Set `generation_config.image_config.task: "svg_layering"` to generate a self-contained layered `image/svg+xml` (with editable `<text>` and `<g>` groups) alongside a flattened PNG preview.
*   **8K ultra-high-resolution output:** Generate `"8K"` images (up to `10880x6120` at `16:9`) via `response_format.image_size: "8K"`.
*   **Thinking levels for speed vs. reasoning:** `generation_config.thinking_level` defaults to `"high"` when omitted. Set `"low"` or `"minimal"` to cut latency by 40% to 70% for faster iteration.
*   **Native alpha transparency:** Control true RGBA PNG output through `response_format.background` (`"transparent"`, `"auto"`, or `"opaque"`), and edit transparent assets without losing their alpha channel.
*   **Layer decomposition:** Split an existing image into 3 to 6 full-canvas raster PNG layers (an inpainted background plus individual transparent foreground layers) in one request.
*   **Object segmentation:** Isolate one or more objects from a scene onto clean transparent backgrounds, with optional visual markup to disambiguate crowded frames.

## Setup (EAP SDKs and REST)  {% id="setup" %}

`paper-volcano-eap` is served on the Gemini Interactions API `v1beta` endpoint (`POST https://generativelanguage.googleapis.com/v1beta/interactions`). Calls to `/v1/` return `404 NOT_FOUND`.

Install the pre-release EAP SDK packages from the allowlisted Cloud Storage bucket (accessible with your EAP Google account):

*   **Python (`google-genai==3.6.2a2`):** [Download Python `.whl`](https://storage.cloud.google.com/gemini-api-eap/paper-volcano/google_genai-3.6.2a2-py3-none-any.whl) (`gs://gemini-api-eap/paper-volcano/google_genai-3.6.2a2-py3-none-any.whl`)
*   **JavaScript / TypeScript (`@google/genai@3.6.2-eap.2`):** [Download JavaScript/TS `.tgz`](https://storage.cloud.google.com/gemini-api-eap/paper-volcano/google-genai-3.6.2-eap.2.tgz) (`gs://gemini-api-eap/paper-volcano/google-genai-3.6.2-eap.2.tgz`)

Both EAP SDKs expose typed EAP models (`ImageResponseFormat`, `ImageConfig`, `ImageMetadata`, `GenerationConfig`), route Interactions calls to `v1beta`, and return structured `steps[]` natively without requiring an `Api-Revision` header. Raw REST (`curl`) calls still pass `-H "Api-Revision: 2026-05-20"` to separate `thought` steps from `model_output` steps.

Pass `"model": "paper-volcano-eap"` without a `models/` prefix, using an API key created in the GCP project number registered for your EAP. First confirm your project can access the model:

```bash
export GEMINI_API_KEY="YOUR_API_KEY"

curl -sS \
  "https://generativelanguage.googleapis.com/v1beta/models/paper-volcano-eap" \
  -H "x-goog-api-key: $GEMINI_API_KEY" | jq '{name, displayName}'
```

If you receive `403 PERMISSION_DENIED` or `404 NOT_FOUND`, verify your project number, then contact [gemini-api-eap-support@google.com](mailto:gemini-api-eap-support@google.com).

Then generate and save your first transparent asset (`compass_icon.png`):

{% tabs %}
  {% tab label="Python" %}
  ```python
  # gcloud storage cp gs://gemini-api-eap/paper-volcano/google_genai-3.6.2a2-py3-none-any.whl .
  # pip install --force-reinstall --no-cache-dir ./google_genai-3.6.2a2-py3-none-any.whl pillow
  import base64
  from io import BytesIO
  import os
  
  from google import genai
  from google.genai import interactions, types
  from PIL import Image
  
  client = genai.Client(
      api_key=os.environ["GEMINI_API_KEY"],
      http_options=types.HttpOptions(api_version="v1beta", timeout=300_000),
  )
  
  interaction = client.interactions.create(
      model="paper-volcano-eap",
      input="A brass steampunk compass game icon with crisp silhouette edges and no drop shadow.",
      response_modalities=["text", "image"],
      generation_config=interactions.GenerationConfig(thinking_level="low"),
      response_format=interactions.ImageResponseFormat(
          background="transparent",
          mime_type="image/png",
          aspect_ratio="1:1",
          image_size="2K",
      ),
  )
  
  raw = interaction.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("compass_icon.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  // gcloud storage cp gs://gemini-api-eap/paper-volcano/google-genai-3.6.2-eap.2.tgz .
  // npm install ./google-genai-3.6.2-eap.2.tgz
  import { writeFileSync } from "node:fs";
  import { GoogleGenAI } from "@google/genai";
  
  const ai = new GoogleGenAI({
    apiKey: process.env.GEMINI_API_KEY,
    apiVersion: "v1beta",
    httpOptions: { timeout: 300_000 },
  });
  
  const interaction = await ai.interactions.create({
    model: "paper-volcano-eap",
    input: "A brass steampunk compass game icon with crisp silhouette edges and no drop shadow.",
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "low" },
    response_format: {
      type: "image",
      background: "transparent",
      mime_type: "image/png",
      aspect_ratio: "1:1",
      image_size: "2K",
    },
  });
  
  for (const step of interaction.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("compass_icon.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d '{
      "model": "paper-volcano-eap",
      "input": "A brass steampunk compass game icon with crisp silhouette edges and no drop shadow.",
      "response_modalities": ["text", "image"],
      "generation_config": {
        "thinking_level": "low"
      },
      "response_format": {
        "type": "image",
        "background": "transparent",
        "mime_type": "image/png",
        "aspect_ratio": "1:1",
        "image_size": "2K"
      }
    }' -o /tmp/compass_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/compass_resp.json | base64 -d > compass_icon.png
  ```

  {% /tab %}

{% /tabs %}

{% callout type="note" %}
  **Raise client timeouts and send large payloads from disk:** At the default `"high"` thinking level, complex requests (especially `"8K"` outputs, layered SVG, and multi-layer decomposition) can take 2 to 4 minutes. Set `timeout=300_000` (milliseconds) in the SDKs or `--max-time 300` in `curl`. For image inputs in `curl`, write the JSON body to a file with `jq --rawfile` and pass `-d @request.json` so large 2K or 4K base64 strings do not hit your shell's argument-length limit (`ARG_MAX`).

{% /callout %}

## Thinking levels and latency tuning  {% id="thinking-levels" %}

When `generation_config.thinking_level` is omitted, **`paper-volcano-eap` defaults to `"high"` thinking**. Leaving it unset gives strong spatial planning and instruction following on complex tasks, at the cost of higher latency.

For faster responses in interactive apps, batch prototyping, or straightforward prompts, set `generation_config.thinking_level` to **`"low"`** or **`"minimal"`**. Across EAP partner benchmarks, switching from the `"high"` default to `"low"` or `"minimal"` cuts end-to-end latency by **40% to 70%**.

| `generation_config.thinking_level` | Typical latency (1K–2K) | Best for |
| :--- | :--- | :--- |
| `"minimal"` | ~7–14s | Fastest drafts, rapid UI previews, and straightforward visual prompts. |
| `"low"` | ~10–18s | **Recommended speed/quality balance** for most generation, hard-mask edits, SVG layering, and 8K drafts. |
| `"medium"` | ~15–25s | Structured edits and moderate multi-object scenes. |
| `"high"` **(default)** | ~20–45s+ (1.5–4 min for multi-layer) | Complex spatial reasoning, strict item counts, dense typography, and registered layer decomposition. |

{% tabs %}
  {% tab label="Python" %}
  ```python
  interaction = client.interactions.create(
      model="paper-volcano-eap",
      input="An isometric Parisian corner bakery at golden hour with croissants in the window.",
      response_modalities=["text", "image"],
      generation_config=interactions.GenerationConfig(thinking_level="low"),
      response_format=interactions.ImageResponseFormat(aspect_ratio="4:3", image_size="2K"),
  )
  
  raw = interaction.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("bakery_fast.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  const interaction = await ai.interactions.create({
    model: "paper-volcano-eap",
    input: "An isometric Parisian corner bakery at golden hour with croissants in the window.",
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "low" },
    response_format: { type: "image", aspect_ratio: "4:3", image_size: "2K" },
  });
  
  for (const step of interaction.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("bakery_fast.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d '{
      "model": "paper-volcano-eap",
      "input": "An isometric Parisian corner bakery at golden hour with croissants in the window.",
      "response_modalities": ["text", "image"],
      "generation_config": {
        "thinking_level": "low"
      },
      "response_format": {
        "type": "image",
        "aspect_ratio": "4:3",
        "image_size": "2K"
      }
    }' -o /tmp/fast_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/fast_resp.json | base64 -d > bakery_fast.png
  ```

  {% /tab %}

{% /tabs %}

## 8K ultra-high-resolution output  {% id="resolution-8k" %}

`paper-volcano-eap` supports native **`"8K"`** image generation via `response_format.image_size: "8K"` (producing up to `10880x6120` pixels at `16:9`).

{% tabs %}
  {% tab label="Python" %}
  ```python
  interaction = client.interactions.create(
      model="paper-volcano-eap",
      input=(
          "Ultra-detailed architectural photograph of a sunlit Victorian botanical "
          "conservatory with wrought-iron filigree arches and brass botanical plaques."
      ),
      response_modalities=["text", "image"],
      generation_config=interactions.GenerationConfig(thinking_level="low"),
      response_format=interactions.ImageResponseFormat(
          aspect_ratio="16:9",
          image_size="8K",
          mime_type="image/png",
      ),
  )
  
  raw = interaction.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("conservatory_8k.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  const interaction = await ai.interactions.create({
    model: "paper-volcano-eap",
    input:
      "Ultra-detailed architectural photograph of a sunlit Victorian botanical " +
      "conservatory with wrought-iron filigree arches and brass botanical plaques.",
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "low" },
    response_format: {
      type: "image",
      aspect_ratio: "16:9",
      image_size: "8K",
      mime_type: "image/png",
    },
  });
  
  for (const step of interaction.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("conservatory_8k.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d '{
      "model": "paper-volcano-eap",
      "input": "Ultra-detailed architectural photograph of a sunlit Victorian botanical conservatory with wrought-iron filigree arches and brass botanical plaques.",
      "response_modalities": ["text", "image"],
      "generation_config": {
        "thinking_level": "low"
      },
      "response_format": {
        "type": "image",
        "aspect_ratio": "16:9",
        "image_size": "8K",
        "mime_type": "image/png"
      }
    }' -o /tmp/conservatory_8k_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/conservatory_8k_resp.json | base64 -d > conservatory_8k.png
  ```

  {% /tab %}

{% /tabs %}

*   **Pair `"8K"` with `"low"` thinking while iterating:** Save `"high"` thinking for final passes that require dense signage, small typography, or tight spatial constraints.
*   **Plan for larger payloads and timeouts:** `"8K"` images return multi-megabyte base64 responses and add upsampling time. Keep your client timeout at 300 seconds or higher.

## Hard mask-based editing  {% id="hard-mask-editing" %}

Hard mask-based editing restricts edits strictly to the white region of a binary PNG mask while keeping unmasked black pixels preserved. Tag one input image with `reference_type="base_image"` and a matching-size binary PNG with `reference_type="mask"` using `ImageMetadata` annotations.

{% tabs %}
  {% tab label="Python" %}
  ```python
  with open("base_photo.png", "rb") as f:
      base_bytes = f.read()
  with open("binary_mask.png", "rb") as f:
      mask_bytes = f.read()
  
  interaction = client.interactions.create(
      model="paper-volcano-eap",
      input=[
          interactions.ImageContent(
              mime_type="image/png",
              data=base_bytes,
              annotations=[interactions.ImageMetadata(reference_type="base_image")],
          ),
          interactions.ImageContent(
              mime_type="image/png",
              data=mask_bytes,
              annotations=[interactions.ImageMetadata(reference_type="mask")],
          ),
          interactions.TextContent(
              text="Replace the cracked blue mug inside the masked area with a matte terracotta ceramic mug with a carved leaf pattern, matching the soft workshop lighting."
          ),
      ],
      response_modalities=["text", "image"],
      response_format=interactions.ImageResponseFormat(mime_type="image/png", image_size="2K"),
      generation_config=interactions.GenerationConfig(thinking_level="low"),
  )
  
  raw = interaction.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("edited_mug.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  import { readFileSync, writeFileSync } from "node:fs";
  
  const baseB64 = readFileSync("base_photo.png").toString("base64");
  const maskB64 = readFileSync("binary_mask.png").toString("base64");
  
  const interaction = await ai.interactions.create({
    model: "paper-volcano-eap",
    input: [
      {
        type: "image",
        mime_type: "image/png",
        data: baseB64,
        annotations: [{ type: "image_metadata", reference_type: "base_image" }],
      },
      {
        type: "image",
        mime_type: "image/png",
        data: maskB64,
        annotations: [{ type: "image_metadata", reference_type: "mask" }],
      },
      {
        type: "text",
        text: "Replace the cracked blue mug inside the masked area with a matte terracotta ceramic mug with a carved leaf pattern, matching the soft workshop lighting.",
      },
    ],
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "low" },
    response_format: { type: "image", mime_type: "image/png", image_size: "2K" },
  });
  
  for (const step of interaction.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("edited_mug.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  base64 < base_photo.png | tr -d '\n' > /tmp/base.b64
  base64 < binary_mask.png | tr -d '\n' > /tmp/mask.b64
  
  jq -n --rawfile base /tmp/base.b64 --rawfile mask /tmp/mask.b64 '{
    model: "paper-volcano-eap",
    input: [
      {
        type: "image",
        mime_type: "image/png",
        data: $base,
        annotations: [{type: "image_metadata", reference_type: "base_image"}]
      },
      {
        type: "image",
        mime_type: "image/png",
        data: $mask,
        annotations: [{type: "image_metadata", reference_type: "mask"}]
      },
      {
        type: "text",
        text: "Replace the cracked blue mug inside the masked area with a matte terracotta ceramic mug with a carved leaf pattern, matching the soft workshop lighting."
      }
    ],
    response_modalities: ["text", "image"],
    generation_config: {thinking_level: "low"},
    response_format: {type: "image", mime_type: "image/png", image_size: "2K"}
  }' > /tmp/hard_mask_req.json
  
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d @/tmp/hard_mask_req.json \
    -o /tmp/hard_mask_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/hard_mask_resp.json | base64 -d > edited_mug.png
  ```

  {% /tab %}

{% /tabs %}

![](https://www.gstatic.com/cloud-cms/72c9611eef878942b98e8dd901462bd0.png)

**Hard mask requirements:**

*   **Lossless PNG mask with exact dimensions:** The `mask` image must be `image/png` and match the EXIF-oriented pixel width and height of `base_image`. Apply EXIF transposition before generating the mask if your base image is a camera JPEG.
*   **Mask polarity:** White pixels (`> 127`) are editable; black pixels (`<= 127`) remain untouched. At least one white pixel is required.
*   **Base image resolution limits:** `base_image` must fall between `512x512` and the `2K` patch budget, with at most an `8:1` aspect ratio.

## Direct upscaling  {% id="direct-upscaling" %}

Set `generation_config.image_config.task: "upscale"` to upscale an existing image directly to `"2K"`, `"4K"`, or `"8K"` while preserving its exact framing and composition.

{% tabs %}
  {% tab label="Python" %}
  ```python
  with open("input_1k.jpg", "rb") as f:
      src_bytes = f.read()
  
  upscaled = client.interactions.create(
      model="paper-volcano-eap",
      input=[
          interactions.ImageContent(mime_type="image/jpeg", data=src_bytes),
      ],
      response_modalities=["image"],
      generation_config=interactions.GenerationConfig(
          image_config=interactions.ImageConfig(task="upscale"),
      ),
      response_format=interactions.ImageResponseFormat(
          image_size="4K",
          mime_type="image/png",
      ),
  )
  
  raw = upscaled.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("upscaled_4k.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  import { readFileSync, writeFileSync } from "node:fs";
  
  const srcB64 = readFileSync("input_1k.jpg").toString("base64");
  
  const upscaled = await ai.interactions.create({
    model: "paper-volcano-eap",
    input: [{ type: "image", mime_type: "image/jpeg", data: srcB64 }],
    response_modalities: ["image"],
    generation_config: { image_config: { task: "upscale" } },
    response_format: { type: "image", image_size: "4K", mime_type: "image/png" },
  });
  
  for (const step of upscaled.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("upscaled_4k.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  base64 < input_1k.jpg | tr -d '\n' > /tmp/input_1k.b64
  
  jq -n --rawfile img /tmp/input_1k.b64 '{
    model: "paper-volcano-eap",
    input: [
      {type: "image", mime_type: "image/jpeg", data: $img}
    ],
    response_modalities: ["image"],
    generation_config: {
      image_config: {task: "upscale"}
    },
    response_format: {
      type: "image",
      image_size: "4K",
      mime_type: "image/png"
    }
  }' > /tmp/upscale_req.json
  
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d @/tmp/upscale_req.json \
    -o /tmp/upscale_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/upscale_resp.json | base64 -d > upscaled_4k.png
  ```

  {% /tab %}

{% /tabs %}

**Direct upscaling requirements:**

*   **Image-only input (no text prompt):** Do not send a `text` content block — the upsampler automatically generates its own detail-enrichment prompt from the source image. You can also pass `previous_interaction_id` to upscale the image from a prior turn.
*   **Omit `aspect_ratio`:** Upscaling strictly preserves the input image's aspect ratio; passing `aspect_ratio` is rejected.
*   **Supported size jumps:** `1K` inputs upscale to `"2K"` or `"4K"`; `2K` inputs upscale to `"4K"` or `"8K"`. Requesting `"8K"` on an input smaller than `2K` returns `400 INVALID_ARGUMENT`.

## Layered SVG generation  {% id="svg-layering" %}

Set `generation_config.image_config.task: "svg_layering"` to generate a **self-contained layered SVG (`image/svg+xml`)** with editable `<text>` elements and `<g>` groups, alongside a flattened PNG preview in `steps[]`.

{% tabs %}
  {% tab label="Python" %}
  ```python
  svg_interaction = client.interactions.create(
      model="paper-volcano-eap",
      input=(
          "A minimalist mid-century modern poster for a jazz festival in Paris, "
          "bold geometric saxophone silhouette, warm terracotta, navy, and cream palette, "
          "clean title 'PARIS JAZZ 2026'."
      ),
      response_modalities=["text", "image"],
      generation_config=interactions.GenerationConfig(
          image_config=interactions.ImageConfig(task="svg_layering"),
          thinking_level="low",
      ),
      response_format=interactions.ImageResponseFormat(
          aspect_ratio="3:4",
          image_size="2K",
      ),
  )
  
  for step in svg_interaction.steps or []:
      if step.type != "model_output":
          continue
      for item in step.content or []:
          if item.type != "image" or not item.data:
              continue
          raw = base64.b64decode(item.data) if isinstance(item.data, str) else bytes(item.data)
          if "svg" in str(item.mime_type or ""):
              with open("layered_poster.svg", "wb") as f:
                  f.write(raw)
          else:
              with open("layered_poster_preview.png", "wb") as f:
                  f.write(raw)
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  const svgInteraction = await ai.interactions.create({
    model: "paper-volcano-eap",
    input:
      "A minimalist mid-century modern poster for a jazz festival in Paris, " +
      "bold geometric saxophone silhouette, warm terracotta, navy, and cream palette, " +
      "clean title 'PARIS JAZZ 2026'.",
    response_modalities: ["text", "image"],
    generation_config: {
      image_config: { task: "svg_layering" },
      thinking_level: "low",
    },
    response_format: {
      type: "image",
      aspect_ratio: "3:4",
      image_size: "2K",
    },
  });
  
  for (const step of svgInteraction.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type !== "image" || !item.data) continue;
      const out = String(item.mime_type ?? "").includes("svg")
        ? "layered_poster.svg"
        : "layered_poster_preview.png";
      writeFileSync(out, Buffer.from(item.data, "base64"));
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d '{
      "model": "paper-volcano-eap",
      "input": "A minimalist mid-century modern poster for a jazz festival in Paris, bold geometric saxophone silhouette, warm terracotta, navy, and cream palette, clean title '\''PARIS JAZZ 2026'\''.",
      "response_modalities": ["text", "image"],
      "generation_config": {
        "image_config": {"task": "svg_layering"},
        "thinking_level": "low"
      },
      "response_format": {
        "type": "image",
        "aspect_ratio": "3:4",
        "image_size": "2K"
      }
    }' -o /tmp/svg_resp.json
  
  # Extract the layered SVG (image/svg+xml) and the flattened PNG preview
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image" and (.mime_type | contains("svg")))][0].data' \
    /tmp/svg_resp.json | base64 -d > layered_poster.svg
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image" and (.mime_type | contains("svg") | not))][0].data' \
    /tmp/svg_resp.json | base64 -d > layered_poster_preview.png
  ```

  {% /tab %}

{% /tabs %}

![](https://www.gstatic.com/cloud-cms/864a5b92ba8d9bfcde718c708473e423.png)

{% callout type="note" %}
  **Single-turn only:** Multi-turn chaining (`previous_interaction_id`) is not supported yet when `image_config.task` is `"svg_layering"`.

{% /callout %}

## Native alpha transparency  {% id="transparency" %}

Set `response_format.background` (with `"type": "image"`) to force an RGBA PNG with a real alpha channel, enforce an opaque background, or let the model decide from your prompt and input image.

The following table shows how `response_format.background` interacts with `response_format.mime_type` when omitted or explicitly set:

| `response_format.background` | Behavior | Default MIME type (when `mime_type` is unset) | Allowed `response_format.mime_type` |
| :--- | :--- | :--- | :--- |
| `"auto"` (default) | Model chooses transparent or opaque from the prompt and input alpha channel | `image/png` (transparent) or `image/jpeg` (opaque) | `"image/png"`, `"image/jpeg"`, or unset |
| `"transparent"` | Forces a transparent background (overrides prompt ambiguity) | `image/png` | `"image/png"` or unset (`"image/jpeg"` returns `400 INVALID_ARGUMENT`) |
| `"opaque"` | Forces an opaque background (even when editing an RGBA input) | `image/jpeg` | `"image/png"`, `"image/jpeg"`, or unset |

### Generate a transparent RGBA asset  {% id="generate-transparent" %}

Pass `background="transparent"` inside `response_format`. Setting `mime_type="image/png"` is optional because omitting `mime_type` already returns `image/png` when `background` is `"transparent"`.

{% tabs %}
  {% tab label="Python" %}
  ```python
  compass = client.interactions.create(
      model="paper-volcano-eap",
      input="A brass steampunk compass game icon with crisp silhouette edges, zero white outline, zero outer glow, and zero drop shadow.",
      response_modalities=["text", "image"],
      generation_config=interactions.GenerationConfig(thinking_level="low"),
      response_format=interactions.ImageResponseFormat(
          background="transparent",
          mime_type="image/png",
          aspect_ratio="1:1",
          image_size="2K",
      ),
  )
  
  raw = compass.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("compass_icon.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  const compass = await ai.interactions.create({
    model: "paper-volcano-eap",
    input: "A brass steampunk compass game icon with crisp silhouette edges, zero white outline, zero outer glow, and zero drop shadow.",
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "low" },
    response_format: {
      type: "image",
      background: "transparent",
      mime_type: "image/png",
      aspect_ratio: "1:1",
      image_size: "2K",
    },
  });
  
  for (const step of compass.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("compass_icon.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d '{
      "model": "paper-volcano-eap",
      "input": [{
        "type": "text",
        "text": "A brass steampunk compass game icon with crisp silhouette edges, zero white outline, zero outer glow, and zero drop shadow."
      }],
      "response_modalities": ["text", "image"],
      "response_format": {
        "type": "image",
        "background": "transparent",
        "mime_type": "image/png",
        "aspect_ratio": "1:1",
        "image_size": "2K"
      }
    }' -o /tmp/compass_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/compass_resp.json | base64 -d > compass_icon.png
  ```

  {% /tab %}

{% /tabs %}

### Edit an existing transparent PNG  {% id="edit-transparent" %}

When you pass an RGBA PNG in `input` (or chain via `previous_interaction_id`), `paper-volcano-eap` preserves the alpha channel across material, color, lighting, and style edits. Set `"background": "transparent"` to guarantee a transparent output, or switch to `"background": "opaque"` to place that same asset onto a new full-scene background.

{% tabs %}
  {% tab label="Python" %}
  ```python
  edited = client.interactions.create(
      model="paper-volcano-eap",
      previous_interaction_id=compass.id,
      input="Turn the brass into weathered verdigris copper. Keep the exact silhouette and transparency intact.",
      response_modalities=["text", "image"],
      generation_config=interactions.GenerationConfig(thinking_level="low"),
      response_format=interactions.ImageResponseFormat(
          background="transparent",
          mime_type="image/png",
          image_size="2K",
      ),
  )
  
  raw = edited.output_image.data
  img_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
  Image.open(BytesIO(img_bytes)).save("compass_verdigris.png")
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  const edited = await ai.interactions.create({
    model: "paper-volcano-eap",
    previous_interaction_id: compass.id,
    input: "Turn the brass into weathered verdigris copper. Keep the exact silhouette and transparency intact.",
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "low" },
    response_format: {
      type: "image",
      background: "transparent",
      mime_type: "image/png",
      image_size: "2K",
    },
  });
  
  for (const step of edited.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync("compass_verdigris.png", Buffer.from(item.data, "base64"));
        break;
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  PREV_ID=$(jq -r '.id' /tmp/compass_resp.json)
  
  jq -n --arg prev "$PREV_ID" '{
    model: "paper-volcano-eap",
    previous_interaction_id: $prev,
    input: [
      {type: "text", text: "Turn the brass into weathered verdigris copper. Keep the exact silhouette and transparency intact."}
    ],
    response_modalities: ["text", "image"],
    response_format: {
      type: "image",
      background: "transparent",
      mime_type: "image/png",
      image_size: "2K"
    }
  }' > /tmp/edit_stateful_req.json
  
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d @/tmp/edit_stateful_req.json \
    -o /tmp/edit_stateful_resp.json
  
  jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
    /tmp/edit_stateful_resp.json | base64 -d > compass_verdigris.png
  ```

  {% /tab %}

{% /tabs %}

![](https://www.gstatic.com/cloud-cms/904b8b223cfa08cd127ebe4f23b1f97f.png)

### Transparency prompting and alpha tips  {% id="transparency-tips" %}

Even with `"background": "transparent"` set in config, conflicting wording in your prompt can degrade edge cleanliness:

*   **Never mention `"checkerboard"`:** The model can paint literal grey-and-white squares into the RGB pixels.
*   **Avoid `"white background"`, `"black background"`, or `"solid background"`:** Mixed cues can leave light or dark fringes around the silhouette, even on light-colored subjects.
*   **Partial alpha for glass, smoke, and soft shadows:** Describe both the material and its alpha behavior (for example, `"a crystal goblet, semi-transparent in the alpha channel"`). Alpha stores see-through coverage rather than refraction, so composite semi-transparent assets onto backgrounds with matching lighting.
*   **Threshold empty pixels at `alpha < 16`:** Fully transparent areas can contain trace pixels with alpha values between 1 and 5. Treat `alpha < 16` as empty when computing tight bounding boxes or slicing sprite sheets.
*   **Inspect alpha values, not only PNG mode:** An opaque PNG can still carry an RGBA channel with `255` everywhere. Inspect the min and max alpha range rather than assuming RGBA implies transparency.

## Layer decomposition  {% id="layer-decomposition" %}

Layer decomposition splits one input image into 3 to 6 full-canvas raster PNG layers in a single Interactions API response:

*   **Layer 0 (first returned image):** The mended (inpainted) background with all foreground subjects removed and filled in cleanly.
*   **Layers 1 to N:** Each foreground subject, prop, or graphic element isolated onto a full-canvas transparent RGBA PNG at its original canvas position and scale.

Stack the layers back in order (Layer 0 at the bottom, Layers 1 to N above it) to rebuild the composition, drive parallax motion, or edit individual elements without touching the rest of the scene.

{% callout type="caution" %}
  **Leave `response_format.background` unset (or `"auto"`) for layer decomposition:** Do not set `"background": "transparent"` on a decomposition call unless your base background layer itself should be transparent. Leaving `background` unset or `"auto"` keeps Layer 0 opaque while returning every foreground layer as a transparent RGBA PNG. Set `response_format.mime_type` to `"image/png"` so Layer 0 is also returned as `image/png` instead of `image/jpeg`.

{% /callout %}

### Decompose an image into RGBA layers  {% id="decompose-layers" %}

Pass the source image in `input`, match its `aspect_ratio` in `response_format`, use `thinking_level: "high"` for tight spatial registration, and explicitly instruct the model not to re-center, enlarge, or crop foreground layers.

{% tabs %}
  {% tab label="Python" %}
  ```python
  with open("poster.png", "rb") as f:
      poster_bytes = f.read()
  
  layers_resp = client.interactions.create(
      model="paper-volcano-eap",
      input=[
          interactions.ImageContent(mime_type="image/png", data=poster_bytes),
          interactions.TextContent(
              text="Decompose this image into 4 separate full-canvas registered layers, keeping every "
                   "element at its EXACT original pixel coordinates and scale (do not re-center, "
                   "enlarge, or crop any layer): "
                   "(1) the clean, fully inpainted background with all foreground subjects and text removed, "
                   "(2) the vermilion torii gate isolated at its exact original position and size on a transparent background, "
                   "(3) the calico cat and stone lantern isolated at their exact original position and size on a transparent background, and "
                   "(4) the 'KYOTO' title lettering isolated at its exact original position and size on a transparent background."
          ),
      ],
      response_modalities=["text", "image"],
      response_format=interactions.ImageResponseFormat(
          aspect_ratio="3:4",
          mime_type="image/png",
          image_size="2K",
      ),
      generation_config=interactions.GenerationConfig(thinking_level="high"),
  )
  
  layer_idx = 0
  for step in layers_resp.steps or []:
      if step.type != "model_output":
          continue
      for item in step.content or []:
          if item.type == "image" and item.data:
              raw = base64.b64decode(item.data) if isinstance(item.data, str) else bytes(item.data)
              with open(f"layer_{layer_idx}.png", "wb") as f:
                  f.write(raw)
              layer_idx += 1
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  import { readFileSync, writeFileSync } from "node:fs";
  
  const posterB64 = readFileSync("poster.png").toString("base64");
  
  const layersResp = await ai.interactions.create({
    model: "paper-volcano-eap",
    input: [
      { type: "image", mime_type: "image/png", data: posterB64 },
      {
        type: "text",
        text:
          "Decompose this image into 4 separate full-canvas registered layers, keeping every " +
          "element at its EXACT original pixel coordinates and scale (do not re-center, " +
          "enlarge, or crop any layer): (1) the clean, fully inpainted background with all " +
          "foreground subjects and text removed, and (2-4) each foreground subject, midground " +
          "prop, and title graphic isolated on a completely transparent background.",
      },
    ],
    response_modalities: ["text", "image"],
    generation_config: { thinking_level: "high" },
    response_format: {
      type: "image",
      aspect_ratio: "3:4",
      mime_type: "image/png",
      image_size: "2K",
    },
  });
  
  let layerIdx = 0;
  for (const step of layersResp.steps ?? []) {
    if (step.type !== "model_output") continue;
    for (const item of step.content ?? []) {
      if (item.type === "image" && item.data) {
        writeFileSync(`layer_${layerIdx++}.png`, Buffer.from(item.data, "base64"));
      }
    }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  base64 < poster.png | tr -d '\n' > /tmp/poster.b64
  
  jq -n --rawfile img /tmp/poster.b64 '{
    model: "paper-volcano-eap",
    input: [
      {type: "image", mime_type: "image/png", data: $img},
      {type: "text", text: "Decompose this image into 4 separate full-canvas registered layers, keeping every element at its EXACT original pixel coordinates and scale (do not re-center, enlarge, or crop any layer): (1) the clean, fully inpainted background with all foreground subjects and text removed, and (2-4) each foreground subject, midground prop, and title graphic isolated on a completely transparent background at its exact original canvas position and scale."}
    ],
    response_modalities: ["text", "image"],
    generation_config: {
      thinking_level: "high"
    },
    response_format: {
      type: "image",
      aspect_ratio: "3:4",
      mime_type: "image/png",
      image_size: "2K"
    }
  }' > /tmp/decompose_req.json
  
  curl -sS --max-time 300 -X POST \
    "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H "Content-Type: application/json" \
    -H "Api-Revision: 2026-05-20" \
    -d @/tmp/decompose_req.json \
    -o /tmp/decompose_resp.json
  
  # Save each layer to disk in z-order (layer_0.png = opaque background)
  i=0
  jq -r '.steps[] | select(.type == "model_output") | .content[] | select(.type == "image") | .data' \
    /tmp/decompose_resp.json | while read -r b64; do
    printf '%s' "$b64" | base64 -d > "layer_${i}.png"
    i=$((i + 1))
  done
  ```

  {% /tab %}

{% /tabs %}

![](https://www.gstatic.com/cloud-cms/80f33f80eeab4e7f540b0c0d1b141a59.png)

### Layer compositing tips  {% id="layer-tips" %}

*   **Prevent layer drift and re-centering:** Pass the source image's exact `aspect_ratio`, use `thinking_level: "high"`, and explicitly tell the model not to re-center, enlarge, or crop foreground elements.
*   **Name foreground groups explicitly:** Listing the elements to separate (for example, background, torii gate, foreground cat, and title lettering) produces cleaner boundaries than asking generically to `"split into layers"`.
*   **Preserve untouched background pixels:** Layer 0 is regenerated across the whole frame, so untouched pixels outside removed objects can shift. If your workflow needs byte-exact preservation of untouched areas, keep the original image and blend Layer 0 only inside a dilated mask of the foreground layers.
*   **Raster PNG layers vs. layered SVG:** Layer decomposition returns raster PNG layers. If you want editable vector typography and `<g>` groups in one turn, use [Layered SVG generation](/docs/eap/paper-volcano/paper-volcano#svg-layering) (`image_config.task: "svg_layering"`).

## Object segmentation  {% id="object-segmentation" %}

Object segmentation extracts one or more subjects from a scene onto clean transparent RGBA PNGs while preserving fine boundaries such as hair, fur, foliage, and semi-transparent glass.

### Extract a single object  {% id="segment-single" %}

Combine a clear target description with `"background": "transparent"` so the API guarantees an RGBA PNG cutout. Specify whether you want canvas-aligned placement (for re-compositing onto the original image) or a centered standalone cutout (for e-commerce catalogs, stickers, or UI icons).

```bash
base64 < scene.jpg | tr -d '\n' > /tmp/scene.b64

jq -n --rawfile img /tmp/scene.b64 '{
  model: "paper-volcano-eap",
  input: [
    {type: "image", mime_type: "image/jpeg", data: $img},
    {type: "text", text: "Segment and extract only the red espresso machine onto a completely transparent background. Keep the object at its exact original canvas position, scale, lighting, and edge detail. Remove all other objects, shadows on the counter, and background."}
  ],
  response_modalities: ["text", "image"],
  response_format: {
    type: "image",
    background: "transparent",
    mime_type: "image/png",
    image_size: "2K"
  }
}' > /tmp/segment_single_req.json

curl -sS --max-time 300 -X POST \
  "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Api-Revision: 2026-05-20" \
  -d @/tmp/segment_single_req.json \
  -o /tmp/segment_single_resp.json

jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
  /tmp/segment_single_resp.json | base64 -d > espresso_machine.png
```

![](https://www.gstatic.com/cloud-cms/5f904590ec338c0a7b97d4628a474557.png)

For a standalone catalog or icon cutout instead of in-place compositing, replace the placement sentence with `"Center the isolated object on the canvas with even transparent margins and preserve all fine details."`

### Extract multiple objects in one call  {% id="segment-multi" %}

When you need several objects segmented from the same scene, request one separate transparent image per object in a single call. Setting `"background": "transparent"` applies to every output image returned in that response.

```bash
base64 < living_room.jpg | tr -d '\n' > /tmp/room.b64

jq -n --rawfile img /tmp/room.b64 '{
  model: "paper-volcano-eap",
  input: [
    {type: "image", mime_type: "image/jpeg", data: $img},
    {type: "text", text: "Extract 3 separate full-canvas transparent cutouts from this image, returning one image per object in order: (1) the mustard velvet armchair, (2) the ceramic floor lamp on the right, and (3) the potted monstera plant. Keep each object at its exact original position and scale on a completely transparent background."}
  ],
  response_modalities: ["text", "image"],
  generation_config: {
    thinking_level: "high"
  },
  response_format: {
    type: "image",
    background: "transparent",
    mime_type: "image/png",
    image_size: "2K"
  }
}' > /tmp/segment_multi_req.json

curl -sS --max-time 300 -X POST \
  "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Api-Revision: 2026-05-20" \
  -d @/tmp/segment_multi_req.json \
  -o /tmp/segment_multi_resp.json

i=0
jq -r '.steps[] | select(.type == "model_output") | .content[] | select(.type == "image") | .data' \
  /tmp/segment_multi_resp.json | while read -r b64; do
  printf '%s' "$b64" | base64 -d > "object_${i}.png"
  i=$((i + 1))
done
```

![](https://www.gstatic.com/cloud-cms/3e02f68c1251cb7a32708fa8c00549ec.png)

### Disambiguate crowded scenes with visual markup  {% id="segment-markup" %}

When a scene contains visually similar objects (such as a row of chairs or shelves of bottles), text descriptions alone can pick the wrong item. Draw a bold red box, circle, or arrow on a copy of the image, send both the clean original (Image 1) and the annotated copy (Image 2), and ask the model to extract the marked object from Image 1 without the markup.

```bash
base64 < shelf_clean.png | tr -d '\n' > /tmp/shelf_clean.b64
base64 < shelf_marked.png | tr -d '\n' > /tmp/shelf_marked.b64

jq -n \
  --rawfile clean /tmp/shelf_clean.b64 \
  --rawfile marked /tmp/shelf_marked.b64 '{
  model: "paper-volcano-eap",
  input: [
    {type: "image", mime_type: "image/png", data: $clean},
    {type: "image", mime_type: "image/png", data: $marked},
    {type: "text", text: "Image 1 is the clean original photo. Image 2 has a red box around one specific bottle. Extract ONLY the bottle indicated by the red box from Image 1 onto a completely transparent background, keeping its exact original canvas position, scale, and glass highlights. Do not include the red box or any neighboring objects."}
  ],
  response_modalities: ["text", "image"],
  response_format: {
    type: "image",
    background: "transparent",
    mime_type: "image/png",
    image_size: "2K"
  }
}' > /tmp/segment_markup_req.json

curl -sS --max-time 300 -X POST \
  "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Api-Revision: 2026-05-20" \
  -d @/tmp/segment_markup_req.json \
  -o /tmp/segment_markup_resp.json

jq -r '[.steps[] | select(.type == "model_output") | .content[] | select(.type == "image")][0].data' \
  /tmp/segment_markup_resp.json | base64 -d > selected_bottle.png
```

![](https://www.gstatic.com/cloud-cms/3a26a3b88d5d8ea3c2b0beb7fe5026c0.png)

Passing the clean original as Image 1 prevents red pixels from bleeding onto the extracted object's edges.

## Parameter reference  {% id="parameter-reference" %}

All field names below follow the `snake_case` schema of `POST /v1beta/interactions`, matching both the pre-release EAP SDKs (`google-genai==3.6.2a2`, `@google/genai@3.6.2-eap.2`) and raw REST JSON.

| Field | Supported values | Notes |
| :--- | :--- | :--- |
| `model` | `"paper-volcano-eap"` | Omit the `models/` prefix on `POST /v1beta/interactions`. |
| `input` | String or array of `text` and `image` blocks | For `task="upscale"`, pass image(s) only (no text prompt). |
| `input[].annotations` | `[{"type": "image_metadata", "reference_type": "base_image" | "mask"}]` | Hard mask-based editing (`interactions.ImageMetadata` in Python). `mask` must be a lossless PNG with exact matching base dimensions (`white > 127` edits, `black` stays untouched). |
| `previous_interaction_id` | Interaction ID string (from `.id`) | Chains follow-up edits or upscales without re-uploading image bytes. Not supported for `task="svg_layering"`. |
| `response_modalities` | `["text", "image"]` or `["image"]` | Required to receive generated outputs in `steps[].content[]`. |
| `response_format.type` | `"image"` | Required whenever specifying `response_format` image options (`interactions.ImageResponseFormat` sets it automatically). |
| `response_format.background` | `"auto"` (default), `"transparent"`, `"opaque"` | Controls alpha transparency. Leave unset or `"auto"` for layer decomposition. |
| `response_format.mime_type` | `"image/png"`, `"image/jpeg"` | Optional. Pairing `"image/jpeg"` with `background: "transparent"` returns `400 INVALID_ARGUMENT`. |
| `response_format.image_size` | `"1K"` (default), `"2K"`, `"4K"`, `"8K"` | Prototype at `"1K"` or `"2K"`; `"4K"` and `"8K"` increase latency and payload size. |
| `response_format.aspect_ratio` | `"1:1"`, `"2:3"`, `"3:2"`, `"3:4"`, `"4:3"`, `"4:5"`, `"5:4"`, `"9:16"`, `"16:9"`, `"21:9"`, `"1:4"`, `"4:1"`, `"1:8"`, `"8:1"` | Omit for `task="upscale"`. Match the source image aspect ratio on layer decomposition to avoid spatial drift. |
| `generation_config.image_config.task` | `"upscale"`, `"svg_layering"` | Optional task routing (`interactions.ImageConfig(task=...)`). Leave unset for standard generation, editing, transparency, segmentation, or raster layer decomposition. |
| `generation_config.thinking_level` | `"minimal"`, `"low"`, `"medium"`, `"high"` **(default)** | **Defaults to `"high"`.** Set `"low"` or `"minimal"` for 40% to 70% lower latency; keep `"high"` for dense layouts, strict counts, and registered layer decomposition. |
| `generation_config.thinking_summaries` | `"auto"`, `"none"` | Optional. Controls thought summaries in `steps[]` where `type == "thought"`; final images and SVGs live in `type == "model_output"`. |

## Limitations  {% id="limitations" %}

`paper-volcano-eap` is an experimental EAP preview. Keep these constraints in mind while testing:

*   **Use the pre-release EAP SDKs or `v1beta` REST:** Send requests to `POST /v1beta/interactions` with `"model": "paper-volcano-eap"` (no `models/` prefix). Calls to `/v1/` return `404 NOT_FOUND`. The EAP Python (`3.6.2a2`) and JavaScript (`3.6.2-eap.2`) SDKs handle `steps[]` natively without an `Api-Revision` header; raw REST `curl` calls should still pass `Api-Revision: 2026-05-20`.
*   **Thinking defaults to `"high"`:** Omitting `generation_config.thinking_level` runs at `"high"` thinking. Multi-layer decomposition, `"4K"`, and `"8K"` outputs can exceed 2 minutes at `"high"`. Set a 300-second timeout and pass `"thinking_level": "low"` or `"minimal"` whenever faster latency matters.
*   **Hard mask constraints:** The `mask` must be a lossless PNG matching the EXIF-oriented dimensions of `base_image` (white `> 127` edits, black stays preserved, at least one white pixel). Base images must fall between `512x512` and the `2K` patch budget with at most an `8:1` aspect ratio.
*   **Direct upscaling constraints:** Pass image input(s) only (no text prompt) and omit `aspect_ratio`. Target `"8K"` requires a `>= 2K` input image (`1K` inputs upscale to `"2K"` or `"4K"`).
*   **Layered SVG constraints:** Single-turn only (`previous_interaction_id` is not supported yet).
*   **Transparent background requires PNG output:** Combining `response_format.background: "transparent"` with `response_format.mime_type: "image/jpeg"` returns `400 INVALID_ARGUMENT`.
*   **Keep `background` unset or `"auto"` for layer decomposition:** Setting `"background": "transparent"` forces alpha transparency across every image in the turn, including the base background layer.
*   **Occasional recitation blocks on transparent outputs and layer decomposition:** False-positive recitation blocks can occur on isolated cutouts or decomposed layers during the EAP. Rephrasing the prompt or framing usually unblocks the call, and reporting affected prompts helps us fix the root cause faster.
*   **Trace alpha pixels in empty space:** Background regions can contain sparse pixels with alpha `1` to `5`. Use `alpha < 16` as your emptiness threshold for cropping and bounding-box calculations.
*   **Sampling parameters are ignored:** `temperature` and `top_p` are ignored on this model. Tune output behavior through `generation_config.thinking_level` instead.
*   **Not for production traffic:** EAP endpoints have lower rate limits, may change without notice, and are not covered by an SLA.

## Feedback and support  {% id="feedback" %}

Your testing directly shapes what ships at general availability.

{% button href="https://docs.google.com/forms/d/e/1FAIpQLSc6xR96Xx72H5g69nVRA1OEv-q-Vnjsn5Zx4k7gJ9kf_1LqcQ/viewform" icon="open_in_new" target="_blank" variant="ais" %}Open the paper-volcano feedback form{% /button %} {% button href="mailto:gemini-api-eap-support@google.com" icon="mail" variant="secondary" %}Email gemini-api-eap-support@google.com{% /button %}

*   **Share feedback:** Submit results and edge cases through the [paper-volcano feedback form](https://docs.google.com/forms/d/e/1FAIpQLSc6xR96Xx72H5g69nVRA1OEv-q-Vnjsn5Zx4k7gJ9kf_1LqcQ/viewform).
*   **Report bugs:** Email [gemini-api-eap-support@google.com](mailto:gemini-api-eap-support@google.com) with your request JSON, HTTP status code, and output images (redacting your API key).

We are looking for feedback on:

*   **Hard mask-based editing precision:** Boundary blending at mask edges and pixel preservation outside the white mask region.
*   **Direct upscaling & layered SVG quality:** Fine detail recovery at `"4K"`/`"8K"` upscales and SVG layer structure/text editability from `task="svg_layering"`.
*   **8K resolution and `thinking_level` tradeoffs:** Detail quality at `"8K"` and how `"low"` or `"minimal"` thinking compares to the `"high"` default on latency-sensitive workflows.
*   **Pre-release EAP SDK ergonomics:** Typed Interactions API experience in the Python `.whl` (`3.6.2a2`) and JavaScript/TypeScript `.tgz` (`3.6.2-eap.2`).
*   **Alpha edge quality, layer decomposition, and segmentation:** Hair, fur, glass, smoke, alignment fidelity across layers, and multi-object or visual-markup extraction accuracy.

## What's next  {% id="whats-next" %}

*   Run every feature with the EAP Python SDK in the [paper-volcano Python SDK Colab notebook](https://colab.research.google.com/drive/1jnEohWLuw5jq2oiZecJ4jNCx4wJzIRKg?resourcekey=0-PNcbEqRkv8X0hjZysC_Gog).
*   Explore end-to-end visual proof demos in the [paper-volcano Full Showcase Colab notebook](https://colab.research.google.com/drive/1nVHTnGBO5NQ1Dt00XKZDOD1DqRAVOF3f?resourcekey=0-rP5yzrH9PdJlplVQ0dSp8A).
*   Prefer raw HTTP requests? Try the [paper-volcano REST Colab notebook](https://colab.research.google.com/drive/1zChPTrLlAxC_eH_G0dwrfEkxIvylA5gB?resourcekey=0-F1VLOMf3smMys7YKSaXEKg).
*   Read the [Gemini API image generation guide](/docs/image-generation) for general image concepts and prompting patterns that also apply to `paper-volcano-eap`.
*   Review the [Early Access Program rules](/docs/eap#program-rules) for confidentiality and evaluation guidelines.

