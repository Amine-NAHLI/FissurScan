"""Download Qwen2.5-3B-Instruct weights for local LoRA merge. No test notes."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from huggingface_hub import snapshot_download

from backend.config import EXTRACTION_MODELS_DIR

BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
OUT_DIR = EXTRACTION_MODELS_DIR / "base"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=BASE_MODEL_ID,
        local_dir=str(OUT_DIR),
        ignore_patterns=["*.gguf", "*.onnx", "*.ot"],
    )
    print(f"base -> {OUT_DIR}")


if __name__ == "__main__":
    main()
