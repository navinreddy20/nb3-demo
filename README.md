# Image Model Demo Workspace: Interactions API over raw REST

Six short Python scripts (a probe plus five demos) and two HTML pages for a 5-minute developer video.
Every call is a plain `requests.post` to `POST /v1beta/interactions`, with no SDK and no `.whl`.

`config.py` holds everything shared: `MODEL_ID` (read from `.env`), `FAST_THINKING`, the headers, and the
`create_interaction()`, `extract_outputs()`, and `save()` helpers.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # paste your key and model ID into .env, off camera
```

## Run order

| # | Command | What it shows | Writes |
|---|---|---|---|
| 0 | `python3 00_probe_capabilities.py` | Model access, latency per thinking level, OK/FAIL feature checks | `output/probe_*` |
| 1 | `python3 01_layered_svg.py` | `svg_layering`: editable SVG plus PNG preview | `output/poster.svg`, `output/poster_preview.png` |
| 2 | `python3 02_layer_decompose.py` | One poster split into 4 registered RGBA layers | `output/kyoto_poster.png`, `parallax/layer_0..3.png` |
| 3a | `python3 03_segment_and_mask.py --mode segment` | Red-box markup isolates one bottle from a crowded shelf | `output/shelf_*.png`, `output/bottle_cutout.png` |
| 3b | `python3 03_segment_and_mask.py --mode mask` | Hard-mask edit plus a NumPy pixel-lock diff | `output/desk*.png` |
| 4 | `python3 04_rgba_and_upscale.py --upscale 4K` | Transparent icon, chained edit, direct upscale (`4K` or `8K`) | `output/compass*.png` |
| 5 | `python3 05_upscale.py` | Image-only upscale of the 1K desk to 4K (run 3b first) | `output/desk_4k.png` |

## View the results

Start one server from the project root, the folder that contains `showcase.html`.
Don't use `--directory parallax`: that serves only the parallax folder, so `showcase.html` and
`output/` won't load.

```bash
cd nano-banana-3-demo        # the project root
python3 -m http.server 8000
```

| Page | URL | What it shows |
|---|---|---|
| Showcase | http://localhost:8000/showcase.html | All five demos, one per tab |
| Parallax viewer | http://localhost:8000/parallax/ | The `02` layers. `E` explodes them, `F` toggles foregrounds. |

`showcase.html` reads its images from `output/` and `parallax/`. Run the scripts below first, and
always open the page through the server: opening the file directly stops Tab 1 from loading the SVG.

| Showcase tab | Run first |
|---|---|
| 1. Editable SVG | `01_layered_svg.py` |
| 2. 3D Layers | `02_layer_decompose.py` |
| 3. Cutouts & Transparent | `03_segment_and_mask.py --mode segment` and `04_rgba_and_upscale.py` |
| 4. Locked Edit | `03_segment_and_mask.py --mode mask` |
| 5. 4K Upscale | `03_segment_and_mask.py --mode mask`, then `05_upscale.py` |

Tabs 3 to 5 show some results as fixed text: the red-pixel count, the edit and upscale times, the
91.55% figure, and file sizes. If you regenerate the images, update those numbers in `showcase.html`.

## Takes and timing

- Run `00` once off camera before recording. It makes 7 generation calls, including an 8K render.
- `02` runs at `thinking_level="high"` and can take 1.5 to 4 minutes. Plan a cut or a speed ramp.
- `02` and `03` reuse their source images (`kyoto_poster.png`, `shelf_clean.png`, `desk.png`)
  so re-takes match. Delete a file in `output/` to regenerate it.
- If the red box misses the middle bottle, check `output/shelf_marked.png` and nudge `RED_BOX`
  in `03_segment_and_mask.py`.
- Every POST uses a 300-second timeout. If one times out, use a smaller `image_size`.
- An empty response on a cutout or layer split is usually a false-positive block. Rephrase the
  prompt and run it again.

## Launch-night scrub checklist

- [ ] Set `MODEL_ID` in `.env` to the public model ID. It is the only place the ID lives.
- [ ] Check the launch docs for the endpoint path, the `Api-Revision` value, and field names
      (`image_config.task`, `background`, `image_size: "8K"`, `annotations`).
- [ ] Run `python3 00_probe_capabilities.py` against the public ID until every line is OK.
- [ ] Delete pre-launch outputs and regenerate them with the public model:
      `rm -rf output parallax/layer_*.png`, then rerun 01 to 05.
- [ ] Update the fixed numbers in `showcase.html` (Tabs 3 to 5) to match the new outputs.
- [ ] Move the early-access reference doc out of this folder.
- [ ] `grep -rniIw --exclude-dir=.venv -e <codename> -e eap .` finds nothing but this checklist,
      then delete this section.
- [ ] `.env` stays hidden in the Explorer (`.vscode/settings.json`). Never open, `cat`, `echo`,
      or `ls -a` it on screen. Rotate the key if it ever appeared.
- [ ] Clear terminal scrollback and shell history. Close AI Studio, Colab, and docs tabs.
- [ ] Check window titles, browser tabs, VS Code recent lists, and notifications for codenames
      or personal details.
