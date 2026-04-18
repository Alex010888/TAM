# -*- coding: utf-8 -*-
"""Redimensionado de imágenes subidas (taller / campo)."""
from io import BytesIO

from PIL import Image, ImageOps


def redimensionar_foto_bytes(raw: bytes, max_dimension: int, jpeg_quality: int) -> bytes:
    """
    Orienta según EXIF, limita el lado mayor a max_dimension y devuelve JPEG optimizado.
    """
    if not raw:
        raise ValueError("Archivo vacío")
    img = Image.open(BytesIO(raw))
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
    return buf.getvalue()
