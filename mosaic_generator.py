"""Mosaic pipeline: style the full image N times, extract tiles, assemble."""

from PIL import Image
from typing import List
from dataclasses import dataclass
import os

from image_modifier import transform_tile_stability, analyze_full_image


@dataclass
class StyledTile:
    image: Image.Image
    row: int
    col: int
    theme: str


def generate_styled_image(
    full_image: Image.Image,
    theme: str,
    control_strength: float = 0.85,
    image_description: str = None,
) -> Image.Image:
    print(f"  Generating style: {theme}")
    return transform_tile_stability(
        full_image, theme, control_strength, image_description=image_description
    )


def extract_tile(image: Image.Image, row: int, col: int, rows: int, cols: int) -> Image.Image:
    img_width, img_height = image.size
    tile_width = img_width // cols
    tile_height = img_height // rows
    x = col * tile_width
    y = row * tile_height
    return image.crop((x, y, x + tile_width, y + tile_height))


def generate_mosaic(
    input_image_path: str,
    themes: List[str],
    rows: int,
    cols: int,
    control_strength: float = 0.85,
    output_dir: str = None,
) -> Image.Image:
    """Build a mosaic by styling the full image once per theme and extracting tiles."""
    total_tiles = rows * cols
    if len(themes) != total_tiles:
        raise ValueError(f"Need {total_tiles} themes for {rows}x{cols} grid, got {len(themes)}")

    original = Image.open(input_image_path)
    print(f"Loaded image: {original.size}")

    print("Analyzing image content...")
    image_description = analyze_full_image(original)
    print(f"Image description: {image_description}")

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    tiles = []
    for idx, theme in enumerate(themes):
        row = idx // cols
        col = idx % cols
        print(f"\n[{row},{col}] Processing theme: {theme}")

        styled_full = generate_styled_image(
            original, theme, control_strength, image_description=image_description
        )

        if output_dir:
            safe_name = theme.replace(" ", "_").replace("/", "-")[:60]
            styled_path = os.path.join(output_dir, f"styled_{row}_{col}_{safe_name}.png")
            styled_full.save(styled_path)

        tile_img = extract_tile(styled_full, row, col, rows, cols)
        tiles.append(StyledTile(image=tile_img, row=row, col=col, theme=theme))

    # Assemble mosaic
    tile_w, tile_h = tiles[0].image.size
    canvas = Image.new("RGB", (cols * tile_w, rows * tile_h))
    for tile in tiles:
        canvas.paste(tile.image, (tile.col * tile_w, tile.row * tile_h))

    print(f"Final mosaic size: {canvas.size}")
    return canvas
