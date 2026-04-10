#!/usr/bin/env python3
"""CLI entry point for the AI Art Mosaic Generator."""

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

OUTPUTS_DIR = Path(__file__).parent / "outputs"


def parse_grid(grid_str: str) -> tuple:
    """Parse a grid string like '3x3' into (rows, cols)."""
    try:
        parts = grid_str.lower().split("x")
        if len(parts) != 2:
            raise ValueError
        return int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        raise argparse.ArgumentTypeError(
            f"Invalid grid format '{grid_str}'. Use format like '3x3' (rows x cols)"
        )


def get_next_version(image_name: str) -> int:
    if not OUTPUTS_DIR.exists():
        return 1
    versions = [
        int(m.group(1))
        for folder in OUTPUTS_DIR.glob(f"{image_name}_v*")
        if (m := re.search(r"_v(\d+)$", folder.name))
    ]
    return max(versions, default=0) + 1


def create_output_dir(image_name: str) -> Path:
    version = get_next_version(image_name)
    output_dir = OUTPUTS_DIR / f"{image_name}_v{version}"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def main():
    parser = argparse.ArgumentParser(
        description="Transform an image into a mosaic of AI-generated artistic styles.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py photo.jpg --grid 3x3
    python main.py photo.jpg -g 4x4 -s 0.85
    python main.py "/mnt/c/Users/OWNER/Downloads/photo.jpg" -g 3x3 -s 0.9
        """,
    )
    parser.add_argument("input", type=str, help="Path to the input image")
    parser.add_argument(
        "--grid", "-g", type=str, default="3x3",
        help="Grid size as ROWSxCOLS (default: 3x3)",
    )
    parser.add_argument(
        "--strength", "-s", type=float, default=0.85,
        help="Structure preservation (0.1-1.0, default: 0.85)",
    )
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found")
        sys.exit(1)

    if not os.getenv("STABILITY_API_KEY"):
        print("Error: STABILITY_API_KEY not found in .env file")
        sys.exit(1)

    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in .env file")
        sys.exit(1)

    rows, cols = parse_grid(args.grid)
    total_tiles = rows * cols

    input_path = Path(args.input)
    output_dir = create_output_dir(input_path.stem)
    mosaic_output = output_dir / f"{input_path.stem}_mosaic.png"

    shutil.copy2(args.input, output_dir / f"original_{input_path.name}")

    print(f"Input:    {args.input}")
    print(f"Grid:     {rows}x{cols} ({total_tiles} tiles)")
    print(f"Strength: {args.strength}")
    print(f"Output:   {output_dir}/\n")

    print(f"Generating {total_tiles} themes...")
    themes = generate_themes(total_tiles)
    for i, theme in enumerate(themes, 1):
        print(f"  {i:2}. {theme}")

    print(f"\nGenerating mosaic ({total_tiles} API calls, this may take a while)...")
    result = generate_mosaic(
        args.input,
        themes,
        rows=rows,
        cols=cols,
        control_strength=args.strength,
        output_dir=str(output_dir),
    )

    result.save(str(mosaic_output))
    print(f"\nDone. Saved to {mosaic_output}")


if __name__ == "__main__":
    main()
