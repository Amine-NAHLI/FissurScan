"""Verify dataset integrity, file sizes (<=10 MB per F1), MD5 uniqueness, and counts."""

from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path

from PIL import Image


def md5_file(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_tree(root: Path, label_depth: int = 1) -> tuple[Counter, dict[str, str], list[str]]:
    counts: Counter = Counter()
    hashes: dict[str, str] = {}
    errors: list[str] = []
    if not root.exists():
        return counts, hashes, errors
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        rel = p.relative_to(root)
        key = "/".join(rel.parts[:label_depth])
        counts[key] += 1
        if p.stat().st_size > 10 * 1024 * 1024:
            errors.append(f"Exceeds 10 MB (F1): {p}")
        try:
            with Image.open(p) as im:
                im.verify()
        except Exception as exc:
            errors.append(f"Corrupt image {p}: {exc}")
        digest = md5_file(p)
        if digest in hashes:
            errors.append(f"Duplicate MD5 {digest}: {p} == {hashes[digest]}")
        hashes[digest] = str(p)
    return counts, hashes, errors


def main() -> None:
    ext_counts, ext_hashes, ext_err = audit_tree(Path("data/processed/external_50"), label_depth=1)
    dbt_counts, dbt_hashes, dbt_err = audit_tree(Path("data/processed/doubt_20"), label_depth=1)
    sd_counts, sd_hashes, sd_err = audit_tree(Path("data/processed/sdnet2018_balanced"), label_depth=2)

    print("=== external_50 ===")
    for k, v in sorted(ext_counts.items()):
        print(f"  {k}: {v}")
    print(f"  TOTAL: {sum(ext_counts.values())}")

    print("\n=== doubt_20 ===")
    for k, v in sorted(dbt_counts.items()):
        print(f"  {k}: {v}")
    print(f"  TOTAL: {sum(dbt_counts.values())}")

    print("\n=== sdnet2018_balanced ===")
    if sd_counts:
        for k, v in sorted(sd_counts.items()):
            print(f"  {k}: {v}")
        print(f"  TOTAL: {sum(sd_counts.values())}")
    else:
        print("  NOT YET POPULATED (drop SDNET2018.zip into data/raw/sdnet2018/ and run scripts/prepare_sdnet2018.py)")

    cross_overlap = (set(ext_hashes) & set(dbt_hashes)) | (set(ext_hashes) & set(sd_hashes)) | (set(dbt_hashes) & set(sd_hashes))
    all_errors = ext_err + dbt_err + sd_err + [f"Cross-set duplicate MD5: {h}" for h in cross_overlap]

    # Write combined licenses_inventory.csv
    inv_rows = []
    for manifest_name, set_name in [
        ("external_50_manifest.csv", "external_50"),
        ("doubt_20_manifest.csv", "doubt_20"),
    ]:
        mp = Path("data/manifests") / manifest_name
        if mp.exists():
            with mp.open("r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    inv_rows.append(
                        {
                            "dataset": set_name,
                            "class_or_category": row.get("class_label") or row.get("category", ""),
                            "filename": row["filename"],
                            "source": row["source"],
                            "source_url": row["source_url"],
                            "license": row["license"],
                            "rel_path": row["rel_path"],
                        }
                    )

    # Append dataset-level & pretrained-weights license entries (Règles de prudence, p. 4)
    inv_rows.extend(
        [
            {
                "dataset": "sdnet2018_balanced",
                "class_or_category": "all_6_classes (12,132 tiles)",
                "filename": "DATA_Maguire_20180517_ALL.zip",
                "source": "SDNET2018 (Utah State University)",
                "source_url": "https://doi.org/10.15142/T3TD19",
                "license": "CC BY 4.0",
                "rel_path": "data/processed/sdnet2018_balanced",
            },
            {
                "dataset": "torchvision_pretrained",
                "class_or_category": "resnet34_imagenet1k_v1",
                "filename": "resnet34-b627a593.pth",
                "source": "Torchvision ImageNet-1K pretrained weights",
                "source_url": "https://github.com/pytorch/vision/blob/main/LICENSE",
                "license": "BSD-3-Clause",
                "rel_path": "models/vision/pretrained_best.pt",
            },
        ]
    )

    inv_path = Path("data/manifests/licenses_inventory.csv")
    with inv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "dataset",
                "class_or_category",
                "filename",
                "source",
                "source_url",
                "license",
                "rel_path",
            ],
        )
        writer.writeheader()
        writer.writerows(inv_rows)
    print(f"\nWrote unified license inventory ({len(inv_rows)} entries) -> {inv_path}")

    if all_errors:
        print("\nWARNINGS/ERRORS:")
        for e in all_errors:
            print(" ", e)
    else:
        print("\nALL INTEGRITY CHECKS PASSED (0 corrupt files, 0 duplicates, all <= 10 MB).")


if __name__ == "__main__":
    main()
