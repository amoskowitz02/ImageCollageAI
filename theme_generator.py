"""
Theme generator module - generates random artistic themes using an LLM.
"""

import os
from typing import List
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


def generate_themes(count: int, client: OpenAI = None) -> List[str]:
    """
    Generate a list of unique, creative artistic themes.

    Args:
        count: Number of themes to generate
        client: Optional OpenAI client (creates one if not provided)

    Returns:
        List of theme strings
    """
    if client is None:
        client = OpenAI()

    prompt = f"""Generate exactly {count} unique, creative artistic themes/styles for image transformation.
Each theme should be distinct and visually interesting.

Examples of good themes:
- Cyberpunk neon city
- Impressionist watercolor
- Art deco golden age
- Steampunk Victorian
- Vaporwave aesthetic
- Studio Ghibli anime
- Tim Burton gothic
- Pop art comic book
- Ancient Egyptian hieroglyphic
- Ukiyo-e Japanese woodblock

Return ONLY the themes, one per line, no numbers or bullets. Be creative and varied."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a creative art director who generates unique visual style themes."},
            {"role": "user", "content": prompt}
        ],
        temperature=1.0,  # High temperature for creativity
        max_tokens=500
    )

    # Parse the response - split by newlines and clean up
    raw_themes = response.choices[0].message.content.strip().split("\n")
    themes = [theme.strip() for theme in raw_themes if theme.strip()]

    # Ensure we have exactly the right count
    if len(themes) > count:
        themes = themes[:count]
    elif len(themes) < count:
        # If we got fewer themes than requested, pad with some defaults
        defaults = [
            "Cyberpunk neon city",
            "Impressionist watercolor",
            "Art deco golden age",
            "Steampunk Victorian",
            "Vaporwave aesthetic",
            "Studio Ghibli anime",
            "Pop art comic book",
            "Ancient mosaic",
        ]
        while len(themes) < count:
            for default in defaults:
                if default not in themes and len(themes) < count:
                    themes.append(default)

    return themes


if __name__ == "__main__":
    # Test the theme generator
    import sys
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5

    print(f"Generating {count} themes...")
    themes = generate_themes(count)
    for i, theme in enumerate(themes, 1):
        print(f"  {i}. {theme}")
