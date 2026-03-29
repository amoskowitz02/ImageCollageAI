"""
Image combiner module - reassembles transformed tiles into a final image.
"""

from PIL import Image
from typing import List, Tuple
from dataclasses import dataclass


@dataclass
class TransformedTile:
    """Represents a transformed tile ready to be combined."""
    image: Image.Image  # The transformed image (may be different size)
    row: int
    col: int
    target_width: int   # Original tile width (what we need to resize to)
    target_height: int  # Original tile height
    x_offset: int       # Where to place in final image
    y_offset: int


def resize_tile(tile: TransformedTile) -> Image.Image:
    """
    Resize a transformed tile to match its original dimensions.

    Uses LANCZOS resampling for high-quality downscaling.
    """
    return tile.image.resize(
        (tile.target_width, tile.target_height),
        Image.Resampling.LANCZOS
    )


def combine_tiles(
    tiles: List[TransformedTile],
    canvas_width: int,
    canvas_height: int
) -> Image.Image:
    """
    Combine transformed tiles back into a single image.

    Args:
        tiles: List of transformed tiles with position metadata
        canvas_width: Width of the final image
        canvas_height: Height of the final image

    Returns:
        Combined PIL Image
    """
    # Create a new canvas
    canvas = Image.new("RGB", (canvas_width, canvas_height))

    for tile in tiles:
        # Resize tile to match original dimensions
        resized = resize_tile(tile)

        # Paste onto canvas at the correct position
        canvas.paste(resized, (tile.x_offset, tile.y_offset))

    return canvas


def calculate_canvas_size(rows: int, cols: int, tile_width: int, tile_height: int) -> Tuple[int, int]:
    """
    Calculate the canvas size based on grid and tile dimensions.

    Note: This may be slightly smaller than the original image if
    the original dimensions weren't evenly divisible by the grid size.
    """
    return (cols * tile_width, rows * tile_height)


if __name__ == "__main__":
    # Test with dummy tiles
    print("Combiner module - use with main.py for full pipeline")
