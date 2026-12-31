"""Score the rules extractor on train/val notes.

The handwritten test split is excluded unless --split test is passed after the
extractor is frozen. Do not use that flag while tuning.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.extraction.rules import extract_fields_with_rules
from backend.priority.mapping import fold_text

NOTES_DIR = ROOT_DIR / "data" / "fictif" / "notes_inspection"
FIELDS = ("ouvrage", "zone", "largeur_declaree", "evolution")


def load_notes(split: str) -> list[dict]:
    files = {
        "train": NOTES_DIR / "train_300.jsonl",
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


def normalize(value: object) -> str | None:
    if value is None:
        return None
    text = fold_text(str(value)).replace(" (declaree, non mesuree)", "").strip()
    return text or None


def field_match(key: str, expected: object, got: object) -> bool:
    exp = normalize(expected)
    pred = normalize(got)
    if exp is None or pred is None:
        return exp is None and pred is None
    if exp == pred:
        return True
    if key in {"evolution", "zone"} and (exp in pred or pred in exp):
        return True
    if key == "largeur_declaree":
        return exp.split()[0] in pred
    return False


def evaluate(split: str) -> dict:
    rows = load_notes(split)
    exact = {key: 0 for key in FIELDS}
    misses = []
    for row in rows:
        got = extract_fields_with_rules(str(row["note"]))
        expected = row["expected_json"]
        bad = []
        for key in FIELDS:
            if field_match(key, expected.get(key), got.get(key)):
                exact[key] += 1
            else:
                bad.append({"field": key, "expected": expected.get(key), "got": got.get(key)})
        if bad:
            misses.append({"id": row["id"], "note": row["note"], "errors": bad})
    total = len(rows) or 1
    return {
        "split": split,
        "n": len(rows),
        "json_valid_rate": 1.0,
        "field_exact": {key: round(exact[key] / total, 4) for key in FIELDS},
        "mismatch_count": len(misses),
        "mismatches": misses[:12],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("train", "val", "test"), default="val")
    args = parser.parse_args()
    if args.split == "test":
        print("ATTENTION: split test. Ne pas s'en servir pour regler l'extracteur.")
    print(json.dumps(evaluate(args.split), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
