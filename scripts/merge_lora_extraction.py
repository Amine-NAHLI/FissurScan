"""Merge the local LoRA adapter into Qwen2.5-3B-Instruct on CPU.

The handwritten test split is never read. Output stays under models/extraction/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.config import EXTRACTION_MODELS_DIR

BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
DEFAULT_BASE_DIR = EXTRACTION_MODELS_DIR / "base"
DEFAULT_OUT_DIR = EXTRACTION_MODELS_DIR / "merged"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-dir", type=Path, default=DEFAULT_BASE_DIR)
    parser.add_argument("--adapter-dir", type=Path, default=EXTRACTION_MODELS_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    adapter_weights = args.adapter_dir / "adapter_model.safetensors"
    adapter_config = args.adapter_dir / "adapter_config.json"
    if not adapter_weights.is_file() or not adapter_config.is_file():
        raise FileNotFoundError(f"Adaptateur LoRA absent dans {args.adapter_dir}")

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    base_source = str(args.base_dir) if (args.base_dir / "config.json").is_file() else BASE_MODEL_ID
    print(f"base={base_source}")
    print(f"adapter={args.adapter_dir}")
    tokenizer = AutoTokenizer.from_pretrained(base_source, trust_remote_code=True)
    base = AutoModelForCausalLM.from_pretrained(
        base_source,
        dtype=torch.float16,
        trust_remote_code=True,
        low_cpu_mem_usage=True,
    )
    model = PeftModel.from_pretrained(base, str(args.adapter_dir))
    merged = model.merge_and_unload()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(str(args.out_dir), safe_serialization=True)
    tokenizer.save_pretrained(str(args.out_dir))
    base_dir = Path(base_source)
    if base_dir.is_dir():
        for name in ("vocab.json", "merges.txt", "tokenizer_config.json"):
            src = base_dir / name
            if src.is_file():
                (args.out_dir / name).write_bytes(src.read_bytes())
    print(f"merged -> {args.out_dir}")


if __name__ == "__main__":
    main()
