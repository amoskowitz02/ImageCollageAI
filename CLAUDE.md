# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Art Mosaic Generator - transforms images into mosaics where each tile has a unique AI-generated artistic style while preserving the original structure/composition.

## Commands

```bash
# Run the generator
python3 main.py image.jpg --grid 3x3 --strength 0.9

# WSL with Windows path
python3 main.py "/mnt/c/Users/OWNER/Downloads/photo.jpg" -g 3x3 -s 0.9

# Install dependencies
pip install -r requirements.txt
```

## Architecture

**Key insight:** We transform the FULL image N times (once per theme), then extract tiles from each - NOT transform individual tiles. This preserves context and structure.

Pipeline:
1. **Theme Generation** (`theme_generator.py`) → OpenAI GPT-4o-mini generates N artistic themes
2. **Style Transfer** (`image_modifier.py`) → Stability AI Control Structure API transforms full image per theme
3. **Tile Extraction** (`mosaic_generator.py`) → Extracts tile [row,col] from each styled full image
4. **Combination** → Assembles tiles into final mosaic

**API Endpoint:** `https://api.stability.ai/v2beta/stable-image/control/structure`

## Key Parameters

`control_strength` (0.0-1.0) - structure preservation:
- `0.7` = creative, may alter composition
- `0.85` = balanced
- `0.9` = recommended, strong preservation
- `0.95` = subtle changes only

## Output Structure

All outputs auto-save to `outputs/<image_name>_v<N>/`:
- `<image_name>_mosaic.png` - final mosaic
- `styled_<row>_<col>_<Theme_Name>.png` - full styled images

Version auto-increments for same image name.

## Environment Variables

Required in `.env`:
- `OPENAI_API_KEY` - theme generation
- `STABILITY_API_KEY` - style transfer
