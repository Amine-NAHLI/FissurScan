"""Field metrics for note extraction. Scoring only; never used to retune on test."""

from __future__ import annotations

from collections import Counter
from typing import Any

from backend.priority.mapping import fold_text

FIELDS = ("ouvrage", "zone", "largeur_declaree", "evolution")


def normalize_value(value: object) -> str | None:
    if value is None:
        return None
    text = fold_text(str(value)).replace(" (declaree, non mesuree)", "").strip()
    return text or None


def field_match(key: str, expected: object, got: object) -> bool:
    exp = normalize_value(expected)
    pred = normalize_value(got)
    if exp is None or pred is None:
        return exp is None and pred is None
    if exp == pred:
        return True
    if key in {"evolution", "zone"} and (exp in pred or pred in exp):
        return True
    if key == "largeur_declaree":
        return exp.split()[0] in pred
    return False


def field_tokens(value: object) -> list[str]:
    text = normalize_value(value)
    if not text:
        return []
    return text.replace(",", " ").replace(";", " ").split()


def token_f1(expected: object, got: object) -> float:
    gold = field_tokens(expected)
    pred = field_tokens(got)
    if not gold and not pred:
        return 1.0
    if not gold or not pred:
        return 0.0
    overlap = sum((Counter(gold) & Counter(pred)).values())
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred)
    recall = overlap / len(gold)
    return 2 * precision * recall / (precision + recall)


def score_predictions(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Score already-produced predictions. Does not call the extractor."""
    exact = {key: 0 for key in FIELDS}
    f1_sum = {key: 0.0 for key in FIELDS}
    json_ok = 0
    for row in rows:
        expected = row.get("expected") or row.get("expected_json") or {}
        got = row.get("got") or {}
        valid = bool(row.get("json_valid", True)) and isinstance(got, dict) and "error" not in got
        if valid:
            json_ok += 1
        for key in FIELDS:
            pred = got.get(key) if valid else None
            gold = expected.get(key) if isinstance(expected, dict) else None
            if valid and field_match(key, gold, pred):
                exact[key] += 1
            f1_sum[key] += token_f1(gold, pred) if valid else 0.0
    total = len(rows) or 1
    return {
        "n": len(rows),
        "json_valid_rate": round(json_ok / total, 4),
        "field_exact": {key: round(exact[key] / total, 4) for key in FIELDS},
        "field_f1": {key: round(f1_sum[key] / total, 4) for key in FIELDS},
    }
