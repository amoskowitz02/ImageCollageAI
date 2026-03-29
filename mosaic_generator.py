"""
Mosaic generator - transforms full image into multiple styles,
then extracts tiles from each to create a mosaic.
"""

from PIL import Image
from typing import List, Tuple
from dataclasses import dataclass
import os

from image_modifier import transform_tile_stability


@dataclass
class StyledTile:
    """A tile extracted from a styled full image."""
    image: Image.Image
    row: int
    col: int
    theme: str


def generate_styled_image(
    full_image: Image.Image,
    theme: str,
    control_strength: float = 0.85
) -> Image.Image:
    """
    Transform the full image into a specific style.
    Returns the styled full image.
    """
    print(f"  Generating style: {theme}")
    return transform_tile_stability(full_image, theme, control_strength)


def extract_tile(
    image: Image.Image,
    row: int,
    col: int,
    rows: int,
    cols: int
) -> Image.Image:
    """
    Extract a specific tile from an image.
    """
    img_width, img_height = image.size
    tile_width = img_width // cols
    tile_height = img_height // rows

    x_offset = col * tile_width
    y_offset = row * tile_height

    return image.crop((
        x_offset,
        y_offset,
        x_offset + tile_width,
        y_offset + tile_height
    ))


def generate_mosaic(
    input_image_path: str,
    themes: List[str],
    rows: int,
    cols: int,
    control_strength: float = 0.85,
    output_dir: str = None
) -> Image.Image:
    """
    Generate a mosaic by:
    1. Creating styled versions of the full image for each theme
    2. Extracting the corresponding tile from each styled image
    3. Combining tiles into final mosaic

    Args:
        input_image_path: Path to the original image
        themes: List of themes (must have rows*cols themes)
        rows, cols: Grid dimensions
        strength: Style transfer strength (0.0-1.0)
        output_dir: Optional directory to save intermediate styled images

    Returns:
        Final mosaic PIL Image
    """
    total_tiles = rows * cols
    if len(themes) != total_tiles:
        raise ValueError(f"Need {total_tiles} themes for {rows}x{cols} grid, got {len(themes)}")

    # Load original image
    original = Image.open(input_image_path)
    print(f"Loaded image: {original.size}")

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Generate styled images and extract tiles
    tiles = []
    tile_idx = 0

    for row in range(rows):
        for col in range(cols):
            theme = themes[tile_idx]
            print(f"\n[{row},{col}] Processing theme: {theme}")

            # Generate full styled image
            styled_full = generate_styled_image(original, theme, control_strength)

            # Save intermediate if requested
            if output_dir:
                styled_path = os.path.join(output_dir, f"styled_{row}_{col}_{theme.replace(' ', '_')}.png")
                styled_full.save(styled_path)
                print(f"  Saved styled image: {styled_path}")

            # Extract the tile from this position
            tile_img = extract_tile(styled_full, row, col, rows, cols)
            print(f"  Extracted tile: {tile_img.size}")

            tiles.append(StyledTile(
                image=tile_img,
                row=row,
                col=col,
                theme=theme
            ))

            tile_idx += 1

    # Combine tiles into final mosaic
    print("\nCombining tiles into mosaic...")

    # Get tile dimensions from first tile
    tile_width = tiles[0].image.size[0]
    tile_height = tiles[0].image.size[1]

    canvas_width = cols * tile_width
    canvas_height = rows * tile_height

    canvas = Image.new("RGB", (canvas_width, canvas_height))

    for tile in tiles:
        x = tile.col * tile_width
        y = tile.row * tile_height
        canvas.paste(tile.image, (x, y))

    print(f"Final mosaic size: {canvas.size}")
    return canvas


if __name__ == "__main__":
    # Test with a single style first
    import sys
    from theme_generator import generate_themes

    if len(sys.argv) < 2:
        print("Usage: python mosaic_generator.py <image_path> [grid] [strength]")
        print("Example: python mosaic_generator.py input.jpg 3x3 0.5")
        sys.exit(1)

    image_path = sys.argv[1]
    grid = sys.argv[2] if len(sys.argv) > 2 else "3x3"
    strength = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5

    rows, cols = map(int, grid.split("x"))
    total = rows * cols

    print(f"Generating {total} themes...")
    themes = generate_themes(total)
    for i, t in enumerate(themes):
        print(f"  {i+1}. {t}")

    print(f"\nGenerating mosaic with strength={strength}...")
    result = generate_mosaic(
        image_path,
        themes,
        rows, cols,
        strength,
        output_dir="styled_images"
    )

    output_path = "mosaic_result.png"
    result.save(output_path)
    print(f"\nSaved to {output_path}")
