"""Streamlit UI for the AI Art Mosaic Generator.

Run with: streamlit run app.py
"""

import base64
import io
import os
import random
import tempfile
import zipfile

import requests
import streamlit as st
from PIL import Image
from dotenv import load_dotenv

from image_modifier import analyze_full_image
from mosaic_generator import extract_tile, generate_styled_image
from theme_generator import generate_themes

load_dotenv()

STABILITY_API_KEY = os.getenv("STABILITY_API_KEY")
STABILITY_BALANCE_URL = "https://api.stability.ai/v1/user/balance"

# Empirical cost of one control/structure API call
CREDITS_PER_IMAGE = 3.7
COST_PER_CREDIT = 20.0 / 2000  # $20 for 2000 credits


def get_stability_balance():
    """Return the current Stability AI credit balance, or None on failure."""
    if not STABILITY_API_KEY:
        return None
    try:
        r = requests.get(
            STABILITY_BALANCE_URL,
            headers={"Authorization": f"Bearer {STABILITY_API_KEY}"},
            timeout=5,
        )
        if r.status_code == 200:
            return r.json().get("credits")
    except Exception:
        pass
    return None


def image_to_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def image_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def build_mosaic(styled_images, mapping, themes, rows, cols):
    """Extract tiles from styled images using `mapping` and paste them into a canvas.

    `mapping[i]` is the index of the styled image that provides the tile at
    linear position `i` — so shuffling the mapping rearranges which style
    appears in which position without any new API calls.
    """
    tiles = []
    for idx in range(rows * cols):
        row, col = idx // cols, idx % cols
        styled_idx = mapping[idx]
        tile_img = extract_tile(styled_images[styled_idx], row, col, rows, cols)
        tiles.append((tile_img, themes[styled_idx]))

    tile_w, tile_h = tiles[0][0].size
    canvas = Image.new("RGB", (cols * tile_w, rows * tile_h))
    for idx, (tile_img, _) in enumerate(tiles):
        row, col = idx // cols, idx % cols
        canvas.paste(tile_img, (col * tile_w, row * tile_h))

    return canvas, tiles


def build_zip(original_bytes, original_name, mosaic, styled_images, themes, rows, cols):
    """Bundle the original, final mosaic, and every styled full image into a ZIP."""
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        ext = os.path.splitext(original_name)[1] or ".png"
        zf.writestr(f"original{ext}", original_bytes)
        zf.writestr("mosaic.png", image_to_png_bytes(mosaic))

        for i, (styled_img, theme) in enumerate(zip(styled_images, themes)):
            safe_name = theme.replace(" ", "_").replace("/", "-").replace(",", "")[:60]
            row, col = i // cols, i % cols
            zf.writestr(
                f"styled/styled_{row}_{col}_{safe_name}.png",
                image_to_png_bytes(styled_img),
            )

    return zip_buf.getvalue()


def render_mosaic_html(tiles, cols):
    """Render the mosaic as a CSS grid of tiles with hover tooltips."""
    html = """
    <style>
        .mosaic-grid {
            display: grid;
            grid-template-columns: repeat(""" + str(cols) + """, 1fr);
            gap: 2px;
            width: 100%;
            background: #111;
        }
        .tile-wrap { position: relative; overflow: hidden; }
        .tile-wrap img { width: 100%; display: block; }
        .tile-wrap .label {
            position: absolute;
            bottom: 0; left: 0; right: 0;
            background: rgba(0, 0, 0, 0.8);
            color: #fff;
            padding: 6px 10px;
            font: 13px/1.4 -apple-system, BlinkMacSystemFont, sans-serif;
            opacity: 0;
            transition: opacity 0.2s ease;
            pointer-events: none;
        }
        .tile-wrap:hover .label { opacity: 1; }
    </style>
    <div class="mosaic-grid">
    """
    for tile_img, theme in tiles:
        b64 = image_to_b64(tile_img)
        safe_theme = theme.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
        html += f"""
        <div class="tile-wrap">
            <img src="data:image/png;base64,{b64}">
            <div class="label">{safe_theme}</div>
        </div>"""
    html += "\n    </div>"
    return html


st.set_page_config(page_title="AI Art Mosaic Generator", layout="wide")
st.title("AI Art Mosaic Generator")

with st.sidebar:
    st.header("Settings")
    uploaded = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png"])

    grid_options = [f"{n}x{n}" for n in range(2, 10)]
    grid_str = st.selectbox("Grid size", grid_options, index=1)

    strength = st.slider(
        "Structure strength",
        min_value=0.1, max_value=1.0, value=0.85, step=0.05,
        help="Lower = more creative styles. Higher = closer to original structure.",
    )

    rows, cols = map(int, grid_str.split("x"))
    total = rows * cols
    estimated_credits = total * CREDITS_PER_IMAGE
    estimated_cost = estimated_credits * COST_PER_CREDIT

    st.caption(
        f"**Estimated cost:** ~{estimated_credits:.0f} credits (${estimated_cost:.2f}) for {total} images"
    )

    balance = get_stability_balance()
    if balance is not None:
        remaining_runs = int(balance / estimated_credits) if estimated_credits > 0 else 0
        st.caption(f"**Balance:** {balance:.1f} credits (~{remaining_runs} runs of this size)")
        if balance < estimated_credits:
            st.error(
                f"Not enough credits. Need ~{estimated_credits:.0f}, have {balance:.1f}. "
                "[Buy more credits](https://platform.stability.ai/account/credits)"
            )
    elif not STABILITY_API_KEY:
        st.error("STABILITY_API_KEY not found in .env file.")

    if not os.getenv("OPENAI_API_KEY"):
        st.error("OPENAI_API_KEY not found in .env file.")

    generate_btn = st.button("Generate Mosaic", type="primary", use_container_width=True)

    if "description" in st.session_state:
        st.divider()
        st.caption(f"**Detected:** {st.session_state.description}")

if generate_btn and uploaded:
    balance = get_stability_balance()
    if balance is not None and balance < estimated_credits:
        st.error(
            f"Not enough Stability AI credits. Need ~{estimated_credits:.0f}, "
            f"have {balance:.1f}. [Buy more](https://platform.stability.ai/account/credits)"
        )
        st.stop()

    for key in ["styled_images", "themes", "mapping", "description", "original_bytes", "original_name"]:
        st.session_state.pop(key, None)

    original_bytes = uploaded.getvalue()
    temp_path = os.path.join(tempfile.gettempdir(), f"mosaic_input_{uploaded.name}")
    with open(temp_path, "wb") as f:
        f.write(original_bytes)

    original = Image.open(temp_path).convert("RGB")

    with st.spinner("Analyzing image..."):
        try:
            description = analyze_full_image(original)
        except Exception as e:
            st.error(f"OpenAI API error: {e}")
            st.stop()

    with st.spinner("Generating themes..."):
        try:
            themes = generate_themes(total)
        except Exception as e:
            st.error(f"OpenAI API error: {e}")
            st.stop()

    styled_images = []
    progress = st.progress(0, text="Starting style generation...")
    for i, theme in enumerate(themes):
        progress.progress(i / total, text=f"[{i+1}/{total}] {theme}")
        try:
            styled = generate_styled_image(
                original, theme, strength, image_description=description
            )
        except Exception as e:
            progress.empty()
            msg = str(e)
            if "402" in msg or "payment_required" in msg:
                st.error(
                    f"Ran out of Stability AI credits after {i}/{total} images. "
                    "[Buy more](https://platform.stability.ai/account/credits)"
                )
            else:
                st.error(f"Stability AI error on image {i+1}: {msg}")
            st.stop()
        styled_images.append(styled)
    progress.progress(1.0, text="Done!")

    st.session_state.styled_images = styled_images
    st.session_state.themes = themes
    st.session_state.rows = rows
    st.session_state.cols = cols
    st.session_state.mapping = list(range(total))
    st.session_state.description = description
    st.session_state.original_bytes = original_bytes
    st.session_state.original_name = uploaded.name
    st.rerun()

elif generate_btn and not uploaded:
    st.warning("Upload an image first.")

if "styled_images" in st.session_state:
    mapping = st.session_state.mapping
    styled_images = st.session_state.styled_images
    themes = st.session_state.themes
    r = st.session_state.rows
    c = st.session_state.cols

    mosaic, tiles = build_mosaic(styled_images, mapping, themes, r, c)

    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
    with btn_col1:
        if st.button("Shuffle", use_container_width=True):
            random.shuffle(st.session_state.mapping)
            st.rerun()
    with btn_col2:
        zip_data = build_zip(
            st.session_state.original_bytes,
            st.session_state.original_name,
            mosaic, styled_images, themes, r, c,
        )
        st.download_button(
            "Save ZIP",
            zip_data,
            file_name="mosaic_output.zip",
            mime="application/zip",
            use_container_width=True,
            key=f"download_{hash(tuple(mapping))}",
        )

    st.html(render_mosaic_html(tiles, c))

    with st.expander("Themes"):
        for i in range(r * c):
            row, col = i // c, i % c
            st.text(f"[{row},{col}] {themes[mapping[i]]}")

else:
    st.info(
        "Upload an image and click Generate to create your mosaic. "
        "Hover over tiles to see which style was used."
    )
