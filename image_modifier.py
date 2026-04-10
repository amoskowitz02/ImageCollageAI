"""Style transfer via Stability AI and image analysis via OpenAI."""

import os
import base64
import io
import requests
from PIL import Image
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

STABILITY_API_KEY = os.getenv("STABILITY_API_KEY")
STABILITY_URL = "https://api.stability.ai/v2beta/stable-image/control/structure"


def image_to_base64(img: Image.Image, format: str = "PNG") -> str:
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")


def image_to_bytes(img: Image.Image, format: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    return buffer.getvalue()


def transform_tile_stability(
    tile_image: Image.Image,
    theme: str,
    control_strength: float = 0.85,
    image_description: str = None,
) -> Image.Image:
    """Apply an artistic style to an image while preserving its structure."""
    if not STABILITY_API_KEY:
        raise ValueError("STABILITY_API_KEY not found in environment")

    if image_description:
        prompt = f"A {theme} — {image_description}."
    else:
        prompt = f"{theme}."

    response = requests.post(
        STABILITY_URL,
        headers={
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Accept": "image/*",
        },
        files={"image": ("image.png", image_to_bytes(tile_image), "image/png")},
        data={
            "prompt": prompt,
            "control_strength": control_strength,
            "output_format": "png",
        },
    )

    if response.status_code != 200:
        raise Exception(f"Stability API error: {response.status_code} - {response.text}")

    return Image.open(io.BytesIO(response.content))


def analyze_full_image(full_image: Image.Image, client: OpenAI = None) -> str:
    """Return a short, general description of the image to anchor style prompts."""
    if client is None:
        client = OpenAI()

    b64_image = image_to_base64(full_image, "PNG")

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """Describe this image in ONE concise sentence (under 25 words).
Use GENERAL categories for subjects (e.g. "a dog" not "a Pomeranian", "a person" not "a young woman",
"a bird" not "a scarlet macaw"). Include what subjects are doing and the setting.
Do NOT use overly abstract language like "form", "figure", "shape", or "textured layers".
Keep it simple and literal but general.

Examples:
"A small fluffy dog sitting on grass surrounded by autumn leaves"
"Two people smiling at the camera in a pumpkin patch"
"A colorful bird perched on a branch against a blue sky"
"A rover vehicle on a rocky red landscape with a planet in the sky"

Return ONLY the description, nothing else."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{b64_image}",
                            "detail": "low",
                        },
                    },
                ],
            }
        ],
        max_tokens=100,
    )

    return response.choices[0].message.content.strip()
