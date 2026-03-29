"""
Image modifier module - transforms tiles using Stability AI img2img.
This preserves structure while applying artistic styles.
"""

import os
import base64
import io
import requests
from PIL import Image
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

STABILITY_API_KEY = os.getenv("STABILITY_API_KEY")


def image_to_base64(img: Image.Image, format: str = "PNG") -> str:
    """Convert a PIL Image to base64 string."""
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")


def base64_to_image(b64_string: str) -> Image.Image:
    """Convert a base64 string to PIL Image."""
    image_data = base64.standard_b64decode(b64_string)
    return Image.open(io.BytesIO(image_data))


def image_to_bytes(img: Image.Image, format: str = "PNG") -> bytes:
    """Convert a PIL Image to bytes."""
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    buffer.seek(0)
    return buffer.getvalue()


def transform_tile_stability(
    tile_image: Image.Image,
    theme: str,
    control_strength: float = 0.7
) -> Image.Image:
    """
    Transform an image using Stability AI's Control Structure endpoint.

    This maintains the structure/composition while applying artistic styles.
    Uses the v2beta control/structure endpoint for best results.

    Args:
        tile_image: PIL Image to transform
        theme: The artistic theme/style to apply
        control_strength: How much to preserve structure (0.0-1.0)
                         Higher = more structure preserved
                         0.7 is default, good balance

    Returns:
        Transformed PIL Image
    """
    if not STABILITY_API_KEY:
        raise ValueError("STABILITY_API_KEY not found in environment")

    # Convert to PNG bytes
    img_bytes = image_to_bytes(tile_image, "PNG")

    # Build the prompt for style transfer - emphasize preserving scene structure
    prompt = f"{theme} artistic style. Keep the exact same scene composition, background layout, sky position, horizon line, and subject placement. Apply the artistic style to textures and colors while maintaining the original scene structure. If image has people's faces, keep them recognizable but stylized."

    # Call Stability AI Control Structure API (v2beta)
    response = requests.post(
        "https://api.stability.ai/v2beta/stable-image/control/structure",
        headers={
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Accept": "image/*"
        },
        files={
            "image": ("image.png", img_bytes, "image/png")
        },
        data={
            "prompt": prompt,
            "control_strength": control_strength,
            "output_format": "png"
        }
    )

    if response.status_code != 200:
        raise Exception(f"Stability API error: {response.status_code} - {response.text}")

    # Response is raw image bytes
    result_img = Image.open(io.BytesIO(response.content))

    return result_img


def analyze_full_image(full_image: Image.Image, client: OpenAI = None) -> str:
    """
    Analyze the full image to get context for tile generation.
    Returns a description of the overall scene.
    """
    if client is None:
        client = OpenAI()

    b64_image = image_to_base64(full_image, "PNG")

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """Describe this image in detail. Focus on:
- What is the main subject/scene?
- What are the key elements and where are they positioned?
- What is the overall mood, colors, and lighting?

This description will be used to recreate portions of this image in different artistic styles.
Be specific about spatial layout (what's on the left, right, top, bottom, center)."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{b64_image}",
                            "detail": "high"
                        }
                    }
                ]
            }
        ],
        max_tokens=500
    )

    return response.choices[0].message.content


def get_position_description(row: int, col: int, total_rows: int, total_cols: int) -> str:
    """Get a human-readable description of tile position."""
    # Vertical position
    if row == 0:
        v_pos = "top"
    elif row == total_rows - 1:
        v_pos = "bottom"
    else:
        v_pos = "middle"

    # Horizontal position
    if col == 0:
        h_pos = "left"
    elif col == total_cols - 1:
        h_pos = "right"
    else:
        h_pos = "center"

    if v_pos == "middle" and h_pos == "center":
        return "center"
    elif h_pos == "center":
        return v_pos
    elif v_pos == "middle":
        return h_pos
    else:
        return f"{v_pos}-{h_pos}"


def transform_tile(
    tile_image: Image.Image,
    theme: str,
    client: OpenAI = None,
    full_image_context: str = None,
    row: int = None,
    col: int = None,
    total_rows: int = None,
    total_cols: int = None
) -> Image.Image:
    """
    Transform a tile image into a new artistic style.

    Context-aware: uses full image description and tile position to generate
    a fragment that fits within the larger mosaic.

    Args:
        tile_image: PIL Image of the tile to transform
        theme: The artistic theme/style to apply
        client: Optional OpenAI client
        full_image_context: Description of the full image (from analyze_full_image)
        row, col: Position of this tile in the grid
        total_rows, total_cols: Grid dimensions

    Returns:
        Transformed PIL Image
    """
    if client is None:
        client = OpenAI()

    return _transform_with_dalle_contextual(
        tile_image, theme, client,
        full_image_context, row, col, total_rows, total_cols
    )


def _transform_with_dalle_contextual(
    tile_image: Image.Image,
    theme: str,
    client: OpenAI,
    full_image_context: str = None,
    row: int = None,
    col: int = None,
    total_rows: int = None,
    total_cols: int = None
) -> Image.Image:
    """
    Context-aware generation: Uses full image context + tile position.

    This generates a FRAGMENT that fits in the larger mosaic, not a complete scene.
    """
    # Step 1: Analyze the tile with GPT-4o Vision
    b64_image = image_to_base64(tile_image, "PNG")

    # Build position context
    if row is not None and col is not None and total_rows and total_cols:
        position = get_position_description(row, col, total_rows, total_cols)
        position_context = f"This tile is from the {position} section of a {total_rows}x{total_cols} grid."
    else:
        position_context = ""
        position = "unknown"

    # Build full image context
    if full_image_context:
        scene_context = f"FULL IMAGE CONTEXT:\n{full_image_context}\n\n"
    else:
        scene_context = ""

    analysis_response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"""{scene_context}{position_context}

Describe what is visible in THIS SPECIFIC TILE. Focus on:
- What portion of the larger scene is visible here?
- What subjects/elements are partially or fully visible?
- Colors and textures in this section
- How this fragment connects to adjacent areas

Be specific. This is a FRAGMENT of a larger image, not a complete scene."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{b64_image}",
                            "detail": "high"
                        }
                    }
                ]
            }
        ],
        max_tokens=300
    )

    tile_description = analysis_response.choices[0].message.content

    # Step 2: Generate new image with DALL-E 3
    generation_prompt = f"""Generate ONLY the {position} FRAGMENT of a larger image in "{theme}" style.

FULL SCENE CONTEXT: {full_image_context if full_image_context else 'A detailed scene'}

THIS TILE SHOWS: {tile_description}

CRITICAL INSTRUCTIONS:
- This is the {position} PORTION of a {total_rows}x{total_cols} grid mosaic
- Generate ONLY what would appear in this fragment - NOT a complete scene
- Objects should be CROPPED at edges as they would be in a tile
- If a subject is partially visible, show only that partial view
- Match the composition - if something is cut off at the edge, keep it cut off
- Fill the entire canvas with just this fragment
- Apply "{theme}" style throughout
- No borders, frames, or complete compositions - this is ONE PIECE of a larger puzzle"""

    dalle_response = client.images.generate(
        model="dall-e-3",
        prompt=generation_prompt,
        size="1024x1024",
        quality="standard",
        n=1,
        response_format="b64_json"
    )

    # Decode and return the image
    image_b64 = dalle_response.data[0].b64_json
    return base64_to_image(image_b64)


if __name__ == "__main__":
    # Test the image modifier
    import sys
    if len(sys.argv) < 3:
        print("Usage: python image_modifier.py <image_path> <theme>")
        sys.exit(1)

    image_path = sys.argv[1]
    theme = sys.argv[2]

    img = Image.open(image_path)
    print(f"Transforming {image_path} to '{theme}' style...")

    result = transform_tile(img, theme)
    output_path = f"transformed_{os.path.basename(image_path)}"
    result.save(output_path)
    print(f"Saved to {output_path}")
