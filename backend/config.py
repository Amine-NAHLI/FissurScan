"""Central configuration for the FissurScan backend (paths, seeds, safety constants)."""

from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CORPUS_DIR = DATA_DIR / "corpus"
MODELS_DIR = ROOT_DIR / "models"
SHARED_DOCS_DIR = ROOT_DIR / "shared_docs"
CONFIGS_DIR = ROOT_DIR / "configs"

VISION_MODELS_DIR = MODELS_DIR / "vision"
EXTRACTION_MODELS_DIR = MODELS_DIR / "extraction"
PLANNING_DB_PATH = DATA_DIR / "planning" / "fissurscan.db"
RAG_INDEX_DIR = DATA_DIR / "rag_index"

SEED = 42
MAX_AGENT_TOOL_CALLS = 6  # Contrainte C7
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # Exigence F1 (10 Mo)
