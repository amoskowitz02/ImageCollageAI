#!/usr/bin/env python3
"""
AI Art Mosaic Generator

Transforms an image into a mosaic where each tile has a unique AI-generated
artistic style, while preserving the overall structure.

Usage:
    python main.py input.jpg --grid 5x6 --strength 0.9

Requirements:
    - STABILITY_API_KEY in .env file (for image transformation)
    - OPENAI_API_KEY in .env file (for theme generation)
"""

import argparse
import os
import sys
import re
import shutil
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from mosaic_generator import generate_mosaic
from theme_generator import generate_themes

# Base output directory
OUTPUTS_DIR = Path(__file__).parent / "outputs"


def parse_grid(grid_str: str) -> tuple:
    """Parse grid string like '5x6' into (rows, cols)."""
    try:
        parts = grid_str.lower().split("x")
        if len(parts) != 2:
            raise ValueError()
        # Format is ROWSxCOLS (heightxwidth)
        return int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        raise argparse.ArgumentTypeError(
            f"Invalid grid format '{grid_str}'. Use format like '5x6' (rows x cols)"
        )


def get_next_version(image_name: str) -> int:
    """Find the next available version number for this image."""
    if not OUTPUTS_DIR.exists():
        return 1

    existing = list(OUTPUTS_DIR.glob(f"{image_name}_v*"))
    if not existing:
        return 1

    versions = []
    for folder in existing:
        match = re.search(r'_v(\d+)$', folder.name)
        if match:
            versions.append(int(match.group(1)))

    return max(versions, default=0) + 1


def create_output_dir(image_name: str) -> Path:
    """Create and return the output directory for this run."""
    version = get_next_version(image_name)
    output_dir = OUTPUTS_DIR / f"{image_name}_v{version}"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def main():
    parser = argparse.ArgumentParser(
        description="Transform an image into a mosaic of AI-generated artistic styles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py photo.jpg --grid 3x3
    python main.py photo.jpg --grid 5x6 --strength 0.9
    python main.py photo.jpg -g 4x4 -s 0.85

Control Strength:
    0.7  = More creative, styles may change composition slightly
    0.85 = Balanced style and structure
    0.9  = Strong structure preservation (recommended)
    0.95 = Very close to original, subtle style changes

Output:
    All outputs go to: outputs/<image_name>_v<N>/
    Contains: styled images + final mosaic
        """
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to the input image"
    )
    parser.add_argument(
        "--grid", "-g",
        type=str,
        default="3x3",
        help="Grid size as ROWSxCOLS (default: 3x3)"
    )
    parser.add_argument(
        "--strength", "-s",
        type=float,
        default=0.9,
        help="Structure preservation strength 0.0-1.0 (default: 0.9)"
    )

    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found")
        sys.exit(1)

    # Check API keys
    if not os.getenv("STABILITY_API_KEY"):
        print("Error: STABILITY_API_KEY not found in environment")
        print("Add it to your .env file: STABILITY_API_KEY=sk-your-key")
        sys.exit(1)

    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in environment")
        print("Add it to your .env file: OPENAI_API_KEY=sk-your-key")
        sys.exit(1)

    # Parse grid size
    rows, cols = parse_grid(args.grid)
    total_tiles = rows * cols

    # Create output directory
    input_path = Path(args.input)
    image_name = input_path.stem
    output_dir = create_output_dir(image_name)
    mosaic_output = output_dir / f"{image_name}_mosaic.png"

    # Copy original image to output folder
    original_copy = output_dir / f"original_{input_path.name}"
    shutil.copy2(args.input, original_copy)

    print("=" * 50)
    print("AI Art Mosaic Generator")
    print("=" * 50)
    print(f"Input:    {args.input}")
    print(f"Grid:     {rows}x{cols} ({total_tiles} tiles)")
    print(f"Strength: {args.strength}")
    print(f"Output:   {output_dir}/")
    print()

    # Generate themes
    print(f"Generating {total_tiles} artistic themes...")
    themes = generate_themes(total_tiles)
    print("Themes:")
    for i, theme in enumerate(themes, 1):
        print(f"  {i:2}. {theme}")
    print()

    # Generate mosaic
    print(f"Generating mosaic ({total_tiles} API calls, this may take a while)...")
    print()

    result = generate_mosaic(
        args.input,
        themes,
        rows=rows,
        cols=cols,
        control_strength=args.strength,
        output_dir=str(output_dir)
    )

    # Save result
    result.save(str(mosaic_output))
    print()
    print("=" * 50)
    print(f"Done! Output folder: {output_dir}/")
    print(f"  - Original: {original_copy.name}")
    print(f"  - Mosaic: {mosaic_output.name}")
    print(f"  - Styled images: {total_tiles} files")
    print(f"  - Final size: {result.size[0]}x{result.size[1]}")
    print("=" * 50)


if __name__ == "__main__":
    main()
