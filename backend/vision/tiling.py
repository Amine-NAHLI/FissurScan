"""Image validation (F1) and edge-clamped tiling with zero artificial padding."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Union

from PIL import Image, ImageOps

ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})
ALLOWED_PIL_FORMATS: frozenset[str] = frozenset({"JPEG", "PNG"})
MAX_IMAGE_BYTES: int = 10 * 1024 * 1024  # 10 Mo per F1

ImageInput = Union[str, Path, bytes, io.BytesIO, Image.Image]


def load_and_validate_image(
    image_input: ImageInput,
    max_bytes: int = MAX_IMAGE_BYTES,
) -> Image.Image:
    """Validate format (JPG/PNG) & size (<= 10 Mo), apply EXIF transpose, and return RGB.

    Raises ValueError with a clear French/English message on invalid input (F1).
    """
    if isinstance(image_input, Image.Image):
        if image_input.format and image_input.format.upper() not in ALLOWED_PIL_FORMATS:
            raise ValueError(
                f"Format d'image non supporté ({image_input.format}). Formats acceptés : JPG, JPEG, PNG."
            )
        img = ImageOps.exif_transpose(image_input)
        return img.convert("RGB")

    if isinstance(image_input, (str, Path)):
        path = Path(image_input)
        if not path.is_file():
            raise ValueError(f"Fichier introuvable : {path}")
        ext = path.suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(
                f"Format non supporté ({ext or 'sans extension'}). Formats acceptés : JPG, JPEG, PNG."
            )
        size_bytes = path.stat().st_size
        if size_bytes > max_bytes:
            raise ValueError(
                f"Image trop volumineuse ({size_bytes / (1024 * 1024):.2f} Mo > "
                f"{max_bytes / (1024 * 1024):.1f} Mo maximum)."
            )
        try:
            with Image.open(path) as raw:
                if raw.format and raw.format.upper() not in ALLOWED_PIL_FORMATS:
                    raise ValueError(
                        f"Contenu d'image non supporté ({raw.format}). Formats acceptés : JPG, JPEG, PNG."
                    )
                raw.load()
                img = ImageOps.exif_transpose(raw).convert("RGB")
            return img
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Impossible de lire l'image '{path.name}' : {exc}") from exc

    if isinstance(image_input, (bytes, bytearray, io.BytesIO)):
        raw_bytes = (
            bytes(image_input)
            if isinstance(image_input, (bytes, bytearray))
            else image_input.getvalue()
        )
        if len(raw_bytes) > max_bytes:
            raise ValueError(
                f"Image trop volumineuse ({len(raw_bytes) / (1024 * 1024):.2f} Mo > "
                f"{max_bytes / (1024 * 1024):.1f} Mo maximum)."
            )
        try:
            with Image.open(io.BytesIO(raw_bytes)) as raw:
                if raw.format is None or raw.format.upper() not in ALLOWED_PIL_FORMATS:
                    raise ValueError(
                        f"Format d'image non supporté ({raw.format}). Formats acceptés : JPG, JPEG, PNG."
                    )
                raw.load()
                img = ImageOps.exif_transpose(raw).convert("RGB")
            return img
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Données d'image invalides : {exc}") from exc

    raise ValueError(f"Type d'entrée image non supporté : {type(image_input).__name__}")


def _axis_starts(length: int, tile_size: int, stride: int) -> list[int]:
    if length <= tile_size:
        return [0]
    starts = list(range(0, length - tile_size + 1, stride))
    if starts[-1] != length - tile_size:
        starts.append(length - tile_size)
    return starts


def tile_image(
    rgb_image: Image.Image,
    tile_size: int = 256,
    stride: int = 256,
) -> tuple[list[Image.Image], list[tuple[int, int, int, int]], tuple[int, int]]:
    """Slice an RGB image into edge-clamped (tile_size x tile_size) tiles without black padding.

    If min(W, H) < tile_size, upscales proportionally so shortest side == tile_size.
    Returns (tiles, boxes, processed_size) where boxes are (x1, y1, x2, y2).
    """
    if tile_size <= 0 or stride <= 0:
        raise ValueError("tile_size and stride must be positive integers.")

    img = rgb_image.convert("RGB") if rgb_image.mode != "RGB" else rgb_image
    w, h = img.size

    if min(w, h) < tile_size:
        scale = tile_size / float(min(w, h))
        new_w = max(tile_size, int(round(w * scale)))
        new_h = max(tile_size, int(round(h * scale)))
        img = img.resize((new_w, new_h), Image.Resampling.BICUBIC)
        w, h = img.size

    xs = _axis_starts(w, tile_size, stride)
    ys = _axis_starts(h, tile_size, stride)

    tiles: list[Image.Image] = []
    boxes: list[tuple[int, int, int, int]] = []
    for y1 in ys:
        for x1 in xs:
            box = (x1, y1, x1 + tile_size, y1 + tile_size)
            tiles.append(img.crop(box))
            boxes.append(box)

    return tiles, boxes, (w, h)
