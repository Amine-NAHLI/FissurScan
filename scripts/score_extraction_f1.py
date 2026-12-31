"""Score frozen extraction predictions. Does not call the model or retune anything."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.extraction.metrics import score_predictions

EVAL_DIR = ROOT_DIR / "data" / "eval"
OUT_DIR = ROOT_DIR / "shared_docs" / "extraction"
COLAB_SUMMARY = ROOT_DIR / "models" / "extraction" / "eval_summary.json"


def load_report(prefix: str, split: str) -> dict:
    path = EVAL_DIR / f"extraction_{prefix}_{split}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Predictions figees absentes : {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("val", "test", "both"), default="both")
    args = parser.parse_args()
    splits = ("val", "test") if args.split == "both" else (args.split,)
    payload: dict = {
        "seed": 42,
        "note": (
            "F1 token par champ sur les predictions deja enregistrees. "
            "Le jeu de test n'a pas servi a regler l'extracteur."
        ),
        "ollama_fewshot": {},
        "lora_gguf": {},
    }
    for split in splits:
        report = load_report("ollama", split)
        scored = score_predictions(report.get("predictions") or [])
        scored["split"] = split
        scored["backend"] = report.get("backend")
        scored["seconds_mean"] = report.get("seconds_mean")
        payload["ollama_fewshot"][split] = scored
        print(json.dumps(scored, ensure_ascii=False, indent=2))
        lora_path = EVAL_DIR / f"extraction_lora_gguf_{split}.json"
        if lora_path.is_file():
            lora_report = load_report("lora_gguf", split)
            lora_scored = score_predictions(lora_report.get("predictions") or [])
            lora_scored["split"] = split
            lora_scored["backend"] = lora_report.get("backend")
            lora_scored["seconds_mean"] = lora_report.get("seconds_mean")
            payload["lora_gguf"][split] = lora_scored
            print(json.dumps(lora_scored, ensure_ascii=False, indent=2))
    if COLAB_SUMMARY.is_file():
        colab = json.loads(COLAB_SUMMARY.read_text(encoding="utf-8"))
        payload["colab"] = {
            "baseline_fewshot": colab.get("baseline_fewshot"),
            "lora": colab.get("lora"),
            "metric_exportee": "field_exact",
            "f1_token": None,
            "pourquoi": (
                "Le notebook Colab n'a exporte que l'exactitude par champ. "
                "Les predictions note par note n'ont pas ete conservees, "
                "donc le F1 token avant/apres LoRA ne peut pas etre recalcule ici."
            ),
        }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "eval_scores.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
