# AI Art Mosaic Generator

Turn any photo into a mosaic where each tile is rendered in a different artistic style, while keeping the original composition intact.

![Example](outputs/bird-8788491_1280_v1/bird-8788491_1280_mosaic.png)

## How it works

1. A vision model generates a short, general description of the image (e.g. "a small fluffy dog sitting on grass with autumn leaves").
2. An LLM generates N style-only themes (e.g. "Impressionist watercolor with soft brushstrokes") — one per tile.
3. For each theme, Stability AI's Control Structure API renders the full image in that style, preserving the composition.
4. The corresponding tile is cropped from each styled image and pasted into the final mosaic.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your API keys:

```
OPENAI_API_KEY=sk-...
STABILITY_API_KEY=sk-...
```

- OpenAI key: https://platform.openai.com/api-keys
- Stability AI key: https://platform.stability.ai/account/keys

## Usage

### Web UI (recommended)

```bash
streamlit run app.py
```

Opens a browser app where you can upload an image, pick a grid size and strength, generate the mosaic, hover tiles to see which style was used, shuffle the tile arrangement, and download everything as a ZIP.

### CLI

```bash
python main.py photo.jpg --grid 3x3 --strength 0.85
```

| Option | Description | Default |
|--------|-------------|---------|
| `--grid`, `-g` | Grid size as `ROWSxCOLS` | `3x3` |
| `--strength`, `-s` | Structure preservation (0.1–1.0) | `0.85` |

Results are saved to `outputs/<image_name>_v<N>/` with the final mosaic, the original, and every styled full image as intermediate artifacts. The version number auto-increments on each run.

## Structure strength

The `--strength` parameter controls how tightly Stability AI preserves the original structure. Higher means more faithful to the original, lower means more creative freedom.

| Strength | Effect |
|----------|--------|
| 0.95 | Subtle style changes, almost identical to original |
| **0.85** | Balanced — recommended default |
| 0.7 | Noticeable transformation, may reimagine details |
| 0.3 | Dramatic style, may drift from the subject |

## Cost

Each tile is one Stability AI API call (~3.7 credits, about $0.04 at $20 per 2000 credits). The OpenAI calls for theme generation and image analysis are negligible (fractions of a cent). Example costs:

- 3x3 grid (9 tiles): ~33 credits (~$0.33)
- 4x4 grid (16 tiles): ~60 credits (~$0.60)
- 5x5 grid (25 tiles): ~93 credits (~$0.93)

The web UI shows your current Stability AI balance and estimated cost before you hit generate.
