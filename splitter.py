"""
Image splitter module - splits an image into a grid of tiles.
"""

from PIL import Image
from dataclasses import dataclass
from typing import List
import io


@dataclass
class Tile:
    """Represents a single tile from the split image."""
    image: Image.Image
    row: int
    col: int
    width: int
    height: int
    x_offset: int  # Original position in source image
    y_offset: int


def split_image(image_path: str, rows: int, cols: int) -> tuple[List[Tile], int, int]:
    """
    Split an image into a grid of tiles.

    Args:
        image_path: Path to the input image
        rows: Number of rows in the grid
        cols: Number of columns in the grid

    Returns:
        Tuple of (list of Tiles, original image width, original image height)
    """
    img = Image.open(image_path)
    img_width, img_height = img.size

    # Calculate tile dimensions (round down to fit evenly)
    tile_width = img_width // cols
    tile_height = img_height // rows

    tiles = []

    for row in range(rows):
        for col in range(cols):
            # Calculate crop coordinates
            x_offset = col * tile_width
            y_offset = row * tile_height

            # Crop the tile
            tile_img = img.crop((
                x_offset,
                y_offset,
                x_offset + tile_width,
                y_offset + tile_height
            ))

            tile = Tile(
                image=tile_img,
                row=row,
                col=col,
                width=tile_width,
                height=tile_height,
                x_offset=x_offset,
                y_offset=y_offset
            )
            tiles.append(tile)

    return tiles, img_width, img_height


def tile_to_bytes(tile: Tile, format: str = "PNG") -> bytes:
    """Convert a tile's image to bytes for API calls."""
    buffer = io.BytesIO()
    tile.image.save(buffer, format=format)
    return buffer.getvalue()


if __name__ == "__main__":
    # Test the splitter
    import sys
    if len(sys.argv) < 4:
        print("Usage: python splitter.py <image_path> <rows> <cols>")
        sys.exit(1)

    image_path = sys.argv[1]
    rows = int(sys.argv[2])
    cols = int(sys.argv[3])

    tiles, orig_w, orig_h = split_image(image_path, rows, cols)
    print(f"Split {image_path} ({orig_w}x{orig_h}) into {len(tiles)} tiles")
    for tile in tiles:
        print(f"  Tile ({tile.row}, {tile.col}): {tile.width}x{tile.height} at ({tile.x_offset}, {tile.y_offset})")
