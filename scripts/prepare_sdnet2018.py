"""Prepare a balanced, leakage-safe (C4) 6-class subset of SDNET2018.

Requirements satisfied from Projet_10_FissurScan.pdf:
- 6 classes: tablier_fissure (CD), tablier_non_fissure (UD), mur_fissure (CW),
  mur_non_fissure (UW), chaussee_fissuree (CP), chaussee_non_fissuree (UP).
- Balanced subset with <= 12,000 training images total (<= 2,000 per class).
- Constraint C4: photo-level grouping by true parent photo ID (e.g. D_7001,
  so cracked AND uncracked tiles from the same original photo stay together)
  + MD5 duplicate removal.
- Constraint C9: fixed random seed for reproducibility.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import random
import shutil
import zipfile
from collections import defaultdict
from pathlib import Path

SURFACE_MAP = {
    "D": {"CD": "tablier_fissure", "UD": "tablier_non_fissure"},
    "W": {"CW": "mur_fissure", "UW": "mur_non_fissure"},
    "P": {"CP": "chaussee_fissuree", "UP": "chaussee_non_fissuree"},
}


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_sdnet_root(raw_dir: Path) -> Path | None:
    candidates = [raw_dir, *(p for p in raw_dir.rglob("*") if p.is_dir())]
    for candidate in candidates:
        if all((candidate / s / c).is_dir() for s, cls_map in SURFACE_MAP.items() for c in cls_map):
            return candidate
    return None


def extract_zips_if_needed(raw_dir: Path) -> Path:
    root = find_sdnet_root(raw_dir)
    if root is not None:
        return root

    extracted_root = raw_dir / "extracted"
    for zpath in sorted(raw_dir.glob("*.zip")):
        if not extracted_root.exists():
            print(f"Extracting {zpath.name} ...")
            extracted_root.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(extracted_root)

    root = find_sdnet_root(raw_dir)
    if root is not None:
        return root

    # Handle nested zip (e.g., DATA_Maguire_20180517_ALL/SDNET2018.zip)
    for inner_zip in sorted(raw_dir.rglob("*.zip")):
        if inner_zip.parent == raw_dir:
            continue
        inner_out = inner_zip.parent / inner_zip.stem
        if not inner_out.exists():
            print(f"Extracting nested archive {inner_zip.name} ...")
            inner_out.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(inner_zip, "r") as zf:
                zf.extractall(inner_out)

    root = find_sdnet_root(raw_dir)
    if root is not None:
        return root
    raise FileNotFoundError(
        f"Could not find SDNET2018 folder structure (D/W/P) inside {raw_dir}."
    )


def parent_photo_id(surface: str, img_path: Path) -> str:
    stem = img_path.stem
    base = stem.rsplit("-", 1)[0] if "-" in stem else stem
    return f"{surface}_{base}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/sdnet2018"))
    parser.add_argument(
        "--out-dir", type=Path, default=Path("data/processed/sdnet2018_balanced")
    )
    parser.add_argument(
        "--manifest", type=Path, default=Path("data/manifests/sdnet2018_splits.csv")
    )
    parser.add_argument("--max-train-per-class", type=int, default=2000)
    parser.add_argument("--max-val-per-class", type=int, default=350)
    parser.add_argument("--max-test-per-class", type=int, default=350)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    sdnet_root = extract_zips_if_needed(args.raw_dir)
    print(f"Found SDNET2018 root at: {sdnet_root}")

    if args.out_dir.exists():
        shutil.rmtree(args.out_dir)

    seen_md5: set[str] = set()
    dup_count = 0

    # Collect tiles grouped by true parent photo ID (surface + base photo id)
    # surface_groups[surface][parent_id][class_label] = list[(path, md5, sdnet_code)]
    split_pools: dict[str, dict[str, list[tuple[Path, str, str, str]]]] = {
        "train": defaultdict(list),
        "val": defaultdict(list),
        "test": defaultdict(list),
    }

    for surf, cls_map in SURFACE_MAP.items():
        photo_groups: dict[str, dict[str, list[tuple[Path, str, str]]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for code, class_label in cls_map.items():
            folder = sdnet_root / surf / code
            for p in sorted(folder.iterdir()):
                if p.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                    continue
                digest = md5_file(p)
                if digest in seen_md5:
                    dup_count += 1
                    continue
                seen_md5.add(digest)
                pid = parent_photo_id(surf, p)
                photo_groups[pid][class_label].append((p, digest, code))

        pids = sorted(photo_groups.keys())
        rng.shuffle(pids)
        n_total = len(pids)
        n_test = max(1, round(n_total * 0.15))
        n_val = max(1, round(n_total * 0.15))

        assigned = {
            "test": pids[:n_test],
            "val": pids[n_test : n_test + n_val],
            "train": pids[n_test + n_val :],
        }
        print(
            f"Surface {surf}: {n_total} parent photos -> "
            f"train={len(assigned['train'])}, val={len(assigned['val'])}, test={len(assigned['test'])}"
        )
        for split_name, split_pids in assigned.items():
            for pid in split_pids:
                for class_label, items in photo_groups[pid].items():
                    for p, digest, code in items:
                        split_pools[split_name][class_label].append((p, digest, code, pid))

    # Balance all 6 classes identically within each split (up to configured caps)
    all_classes = [lbl for cls_map in SURFACE_MAP.values() for lbl in cls_map.values()]
    caps = {
        "train": args.max_train_per_class,
        "val": args.max_val_per_class,
        "test": args.max_test_per_class,
    }

    rows: list[dict[str, str]] = []
    split_pids_check: dict[str, set[str]] = defaultdict(set)

    for split_name in ("train", "val", "test"):
        min_avail = min(len(split_pools[split_name][c]) for c in all_classes)
        target_per_class = min(caps[split_name], min_avail)
        print(
            f"\n[{split_name}] min available across 6 classes={min_avail} -> "
            f"selecting {target_per_class} per class ({target_per_class * 6} total)"
        )
        for class_label in all_classes:
            pool = list(split_pools[split_name][class_label])
            rng.shuffle(pool)
            chosen = pool[:target_per_class]
            dest_dir = args.out_dir / split_name / class_label
            dest_dir.mkdir(parents=True, exist_ok=True)
            for src_path, digest, code, pid in chosen:
                dst_path = dest_dir / src_path.name
                shutil.copy2(src_path, dst_path)
                split_pids_check[split_name].add(pid)
                rows.append(
                    {
                        "split": split_name,
                        "class_label": class_label,
                        "sdnet_code": code,
                        "parent_photo_id": pid,
                        "filename": src_path.name,
                        "md5": digest,
                        "rel_path": str(dst_path).replace("\\", "/"),
                    }
                )

    # Assert strict C4 photo-level disjointness across splits
    assert not (split_pids_check["train"] & split_pids_check["val"]), "C4 leak train/val!"
    assert not (split_pids_check["train"] & split_pids_check["test"]), "C4 leak train/test!"
    assert not (split_pids_check["val"] & split_pids_check["test"]), "C4 leak val/test!"

    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with args.manifest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "split",
                "class_label",
                "sdnet_code",
                "parent_photo_id",
                "filename",
                "md5",
                "rel_path",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"\nC4 check PASSED (0 parent photo overlap across splits). "
        f"Removed {dup_count} MD5 duplicates. Wrote {len(rows)} rows -> {args.manifest}."
    )


if __name__ == "__main__":
    main()
