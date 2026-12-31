"""Evaluate a frozen Ollama extractor.

Default split is validation. Pass --split test only after the extractor is
frozen. Do not change prompts, few-shot examples, or parsers from test errors.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.extraction.extract import (
    ExtractionError,
    extract_note,
    ollama_lora_ready,
    ollama_model_ready,
)
from backend.extraction.metrics import field_match, score_predictions

NOTES_DIR = ROOT_DIR / "data" / "fictif" / "notes_inspection"
OUT_DIR = ROOT_DIR / "data" / "eval"
FIELDS = ("ouvrage", "zone", "largeur_declaree", "evolution")


def load_notes(split: str) -> list[dict]:
    files = {
        "val": NOTES_DIR / "val_50.jsonl",
        "test": NOTES_DIR / "test_50.jsonl",
    }
    path = files.get(split)
    if path is None:
        raise ValueError(f"Split inconnu: {split}")
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def evaluate(split: str, backend: str) -> dict:
    if backend == "lora_gguf":
        if not ollama_lora_ready():
            raise RuntimeError("Ollama fissurscan-extract n'est pas pret.")
        os.environ["FISSURSCAN_EXTRACT_BACKEND"] = "lora_gguf"
    elif not ollama_model_ready():
        raise RuntimeError("Ollama qwen2.5:3b n'est pas pret.")
    else:
        os.environ["FISSURSCAN_EXTRACT_BACKEND"] = "ollama"
    rows = load_notes(split)
    exact = {key: 0 for key in FIELDS}
    json_ok = 0
    misses = []
    predictions = []
    started = time.time()
    for index, row in enumerate(rows, start=1):
        note = str(row["note"])
        expected = row["expected_json"]
        item_started = time.time()
        try:
            got = extract_note(note)
            valid = True
            json_ok += 1
        except ExtractionError as exc:
            got = {"error": str(exc)}
            valid = False
        elapsed = round(time.time() - item_started, 2)
        bad = []
        if valid:
            for key in FIELDS:
                if field_match(key, expected.get(key), got.get(key)):
                    exact[key] += 1
                else:
                    bad.append(
                        {
                            "field": key,
                            "expected": expected.get(key),
                            "got": got.get(key),
                        }
                    )
        else:
            bad.append({"field": "json", "expected": expected, "got": got})
        record = {
            "id": row["id"],
            "note": note,
            "expected": expected,
            "got": {key: got.get(key) for key in FIELDS} if valid else got,
            "source": got.get("source") if valid else None,
            "json_valid": valid,
            "seconds": elapsed,
            "errors": bad,
        }
        predictions.append(record)
        if bad:
            misses.append(record)
        print(f"{split} {index}/{len(rows)} {row['id']} {elapsed}s errors={len(bad)}", flush=True)
    total = len(rows) or 1
    return {
        "split": split,
        "n": len(rows),
        "backend": backend,
        "json_valid_rate": round(json_ok / total, 4),
        "field_exact": {key: round(exact[key] / total, 4) for key in FIELDS},
        "field_f1": score_predictions(predictions)["field_f1"],
        "mismatch_count": len(misses),
        "seconds_total": round(time.time() - started, 2),
        "seconds_mean": round((time.time() - started) / total, 2),
        "mismatches": misses,
        "predictions": predictions,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--backend", choices=("ollama_fewshot", "lora_gguf"), default="ollama_fewshot")
    args = parser.parse_args()
    if args.split == "test":
        print("ATTENTION: split test. Extracteur fige, ne pas regler ensuite.")
    report = evaluate(args.split, args.backend)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "lora_gguf" if args.backend == "lora_gguf" else "ollama"
    out_path = OUT_DIR / f"extraction_{suffix}_{args.split}.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {key: report[key] for key in report if key not in {"mismatches", "predictions"}}
    summary["mismatch_ids"] = [item["id"] for item in report["mismatches"]]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
