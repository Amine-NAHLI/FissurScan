"""Module Extraction (F5, C5) : petit LLM ouvert (1B-3B) affine par LoRA/QLoRA -> JSON {ouvrage, zone, largeur_declaree, evolution}."""

from backend.extraction.extract import ExtractionError, extract_note, ollama_available
from backend.extraction.schema import (
    FIELDS,
    SYSTEM_PROMPT,
    is_valid_extraction,
    normalize_extraction,
    parse_and_normalize,
)

__all__ = [
    "FIELDS",
    "SYSTEM_PROMPT",
    "ExtractionError",
    "extract_note",
    "is_valid_extraction",
    "normalize_extraction",
    "ollama_available",
    "parse_and_normalize",
]
