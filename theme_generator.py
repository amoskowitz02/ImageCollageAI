"""Generate artistic style themes via an LLM."""

from typing import List
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


DEFAULT_THEMES = [
    "Impressionist watercolor with soft brushstrokes",
    "Bold pop art with halftone dots and thick outlines",
    "Dark moody oil painting with chiaroscuro lighting",
    "Vibrant ukiyo-e Japanese woodblock print",
    "Glitchy vaporwave with pastel gradients",
    "Warm Studio Ghibli anime cel-shading",
    "Retro comic book with bold ink lines",
    "Ancient mosaic with tessellated stone tiles",
]


def generate_themes(count: int, client: OpenAI = None) -> List[str]:
    """Generate `count` style-only theme descriptions.

    Themes describe visual techniques (brushstrokes, palettes, rendering) —
    never scenes or subjects — so they can be applied to any photo without
    overriding what's in the image.
    """
    if client is None:
        client = OpenAI()

    prompt = f"""Generate exactly {count} unique, creative VISUAL STYLE descriptions for image transformation.

IMPORTANT: Generate STYLE/TECHNIQUE descriptions only — NOT scene or subject descriptions.
Each theme should describe HOW an image looks (colors, textures, brushstrokes, rendering technique),
NOT WHAT is in the image. The style will be applied to an existing photo, so it must work for any subject.

Examples of GOOD themes (style-only):
- Impressionist watercolor with soft visible brushstrokes
- Bold pop art with halftone dots and thick black outlines
- Dark moody oil painting with dramatic chiaroscuro lighting
- Vibrant ukiyo-e Japanese woodblock print
- Retro-futuristic chrome and neon digital art
- Warm cottagecore illustration with muted earth tones
- Glitchy vaporwave with pastel gradients and scan lines
- Ornate art nouveau with flowing gold linework
- Pixelated 16-bit retro video game style
- Chalk pastel on dark paper with soft smudged edges

Examples of BAD themes (scene-descriptive — DO NOT generate these):
- Cyberpunk neon city
- Psychedelic jungle fantasy
- Haunted gothic castle
- Bioluminescent underwater cave
- Steampunk Victorian laboratory

Return ONLY the themes, one per line, no numbers or bullets. Be creative and varied."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You are a creative art director who generates unique visual style themes. You describe artistic TECHNIQUES and VISUAL TREATMENTS, never scenes or subjects.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=1.0,
        max_tokens=500,
    )

    raw = response.choices[0].message.content.strip().split("\n")
    themes = [t.strip() for t in raw if t.strip()][:count]

    # Pad with defaults if the model returned fewer than requested
    for default in DEFAULT_THEMES:
        if len(themes) >= count:
            break
        if default not in themes:
            themes.append(default)

    return themes
