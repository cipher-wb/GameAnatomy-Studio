"""Universal DDS/BMP/TGA -> PNG converter & dominant color palette extractor using Pillow."""
from __future__ import annotations

import io
from pathlib import Path
from PIL import Image


def convert_bytes_to_png(raw: bytes, out_path: Path, max_size: int | None = None) -> tuple[int, int]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(io.BytesIO(raw)).convert("RGBA")
    if max_size and max(img.size) > max_size:
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    img.save(out_path, format="PNG", optimize=True)
    return img.size


def extract_palette_hex(img_path: Path, count: int = 5) -> list[str]:
    img = Image.open(img_path).convert("RGB").resize((64, 64))
    pal = img.quantize(colors=count).getpalette()[: count * 3]
    return [f"#{pal[i]:02x}{pal[i+1]:02x}{pal[i+2]:02x}" for i in range(0, len(pal), 3)]
