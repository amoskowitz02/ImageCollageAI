# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project overview

AI Art Mosaic Generator — turns an image into a mosaic where each tile is rendered in a different artistic style while keeping the original structure intact.

## Commands

```bash
# Install
pip install -r requirements.txt

# Web UI (Streamlit)
streamlit run app.py

# CLI
python main.py photo.jpg --grid 3x3 --strength 0.85
python main.py "/mnt/c/Users/OWNER/Downloads/photo.jpg" -g 4x4 -s 0.85
```

No test suite.

## Architecture

**Key insight:** the pipeline transforms the full image N times (once per theme), then extracts a tile from each styled version. It does NOT transform individual tiles in isolation — that approach loses context and produces disjointed results.

### Pipeline

```
main.py / app.py
      │
      ├─ analyze_full_image()  (image_modifier.py, gpt-4o-mini vision)
      │     └─ short general description like "a dog on grass with autumn leaves"
      │
      ├─ generate_themes()     (theme_generator.py, gpt-4o-mini)
      │     └─ N style-only themes like "Impressionist watercolor with soft brushstrokes"
      │
      └─ for each theme:
            transform_tile_stability()  (image_modifier.py, Stability AI)
                  └─ full styled image
            extract_tile()  (mosaic_generator.py)
                  └─ crop tile at [row, col]
      
      assemble tiles → final mosaic
```

### Prompt formula

The Stability AI Control Structure API gets one prompt per tile:

```
A {theme} — {image_description}.
```

This is a balance we landed on empirically:

- **Style-only themes** ("Bold pop art with halftone dots") — not scene-descriptive ("Cyberpunk neon city"), which would override the subject entirely.
- **General subject descriptions** ("a fluffy dog") — not species-specific ("a Pomeranian", locks into photorealism) and not abstract ("a fluffy form", too vague for the model to know what to draw).
- **No "preserve the subject" language** — the `control_strength` parameter already handles structural preservation; adding it to the prompt over-constrains the model and kills style variation.

### Web UI specifics (app.py)

The Streamlit app stores all generated styled full images in session state, so the **Shuffle** button can reassign which style goes in which tile position without any new API calls. It just re-extracts tiles using a randomized mapping.

Hover tooltips on each tile show which theme produced that style (rendered as a CSS grid via `st.html`).

The sidebar fetches the live Stability AI balance from `GET /v1/user/balance` and shows the estimated cost before each run.

## Key parameters

- `--grid` / `-g` (default `3x3`) — format is `ROWSxCOLS`. `5x6` means 5 rows, 6 columns, 30 tiles.
- `--strength` / `-s` (default `0.85`) — Stability AI `control_strength`:
  - `0.95` = barely changes the image
  - `0.85` = recommended default, clear style transfer with preserved structure
  - `0.7` = noticeable transformation
  - `0.3` = dramatic, may drift from subject

## Output structure

`outputs/<image_name>_v<N>/` contains:
- `<image_name>_mosaic.png` — final mosaic
- `original_<filename>` — copy of input
- `styled_<row>_<col>_<theme>.png` — intermediate full styled images

Version auto-increments via regex `_v(\d+)$` on existing folder names.

## APIs

- **Stability AI:** `POST https://api.stability.ai/v2beta/stable-image/control/structure` — multipart form with image, prompt, control_strength, output_format. Balance check at `GET /v1/user/balance`.
- **OpenAI:** `gpt-4o-mini` for both theme generation (text) and image analysis (vision with `detail: "low"`).

## Cost

Each tile is ~3.7 Stability AI credits (~$0.04). OpenAI calls are negligible. A 3x3 grid is ~$0.33, a 5x5 is ~$0.93.

## Environment

`.env` must contain `OPENAI_API_KEY` and `STABILITY_API_KEY`.
