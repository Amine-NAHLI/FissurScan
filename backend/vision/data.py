"""Data loading, deterministic seeding, transforms, and C4 split verification."""

from __future__ import annotations

import csv
import os
import random
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

CLASSES: tuple[str, ...] = (
    "chaussee_fissuree",
    "chaussee_non_fissuree",
    "mur_fissure",
    "mur_non_fissure",
    "tablier_fissure",
    "tablier_non_fissure",
)

DISPLAY_NAMES: dict[str, str] = {
    "chaussee_fissuree": "Chaussée fissurée",
    "chaussee_non_fissuree": "Chaussée non fissurée",
    "mur_fissure": "Mur fissuré",
    "mur_non_fissure": "Mur non fissuré",
    "tablier_fissure": "Tablier fissuré",
    "tablier_non_fissure": "Tablier non fissuré",
}

CRACKED_CLASS_INDICES: tuple[int, ...] = (0, 2, 4)

IMAGENET_MEAN: tuple[float, float, float] = (0.485, 0.456, 0.406)
IMAGENET_STD: tuple[float, float, float] = (0.229, 0.224, 0.225)


def seed_everything(seed: int = 42, deterministic: bool = True) -> None:
    """Fix all RNG seeds for reproducibility (Constraint C9)."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    if deterministic:
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def build_transforms(img_size: int = 256) -> tuple[transforms.Compose, transforms.Compose]:
    """Return (train_transform, eval_transform) preserving fine concrete cracks.

    Training uses native 256x256 resolution, flips, +/-15 deg rotation with
    ImageNet-mean fill (avoiding artificial black corners), and mild jitter.
    """
    train_tf = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomVerticalFlip(p=0.5),
            transforms.RandomRotation(degrees=15, fill=(124, 116, 104)),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )
    eval_tf = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )
    return train_tf, eval_tf


def build_dataloaders(
    data_dir: str | Path,
    img_size: int = 256,
    batch_size: int = 64,
    num_workers: int = 2,
    pin_memory: bool | None = None,
) -> tuple[dict[str, DataLoader], dict[str, datasets.ImageFolder]]:
    """Build train/val/test ImageFolder datasets and DataLoaders."""
    root = Path(data_dir)
    if pin_memory is None:
        pin_memory = torch.cuda.is_available()

    train_tf, eval_tf = build_transforms(img_size=img_size)
    split_transforms = {"train": train_tf, "val": eval_tf, "test": eval_tf}

    image_datasets: dict[str, datasets.ImageFolder] = {}
    dataloaders: dict[str, DataLoader] = {}

    for split in ("train", "val", "test"):
        split_dir = root / split
        if not split_dir.is_dir():
            raise FileNotFoundError(f"Expected split directory not found: {split_dir}")
        ds = datasets.ImageFolder(split_dir, transform=split_transforms[split])
        if tuple(ds.classes) != CLASSES:
            raise ValueError(
                f"Class mismatch in {split_dir}: got {ds.classes}, expected {list(CLASSES)}"
            )
        image_datasets[split] = ds
        dataloaders[split] = DataLoader(
            ds,
            batch_size=batch_size,
            shuffle=(split == "train"),
            num_workers=num_workers,
            pin_memory=pin_memory,
            persistent_workers=(num_workers > 0),
        )
    return dataloaders, image_datasets


def verify_c4_split_disjointness(manifest_csv: str | Path) -> dict[str, Any]:
    """Verify zero parent_photo_id and zero MD5 overlap across train/val/test (C4)."""
    manifest_path = Path(manifest_csv)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    split_pids: dict[str, set[str]] = {"train": set(), "val": set(), "test": set()}
    split_md5s: dict[str, set[str]] = {"train": set(), "val": set(), "test": set()}
    split_counts: Counter = Counter()

    with manifest_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            split = row["split"].strip()
            if split not in split_pids:
                raise ValueError(f"Unexpected split '{split}' in {manifest_path}")
            split_pids[split].add(row["parent_photo_id"].strip())
            split_md5s[split].add(row["md5"].strip())
            split_counts[split] += 1

    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        pid_overlap = split_pids[a] & split_pids[b]
        if pid_overlap:
            raise AssertionError(
                f"C4 parent_photo_id leakage between {a} and {b}: {sorted(pid_overlap)[:5]}"
            )
        md5_overlap = split_md5s[a] & split_md5s[b]
        if md5_overlap:
            raise AssertionError(
                f"C4 MD5 duplicate leakage between {a} and {b}: {sorted(md5_overlap)[:5]}"
            )

    return {
        "counts": dict(split_counts),
        "unique_parent_photos": {k: len(v) for k, v in split_pids.items()},
        "unique_md5": {k: len(v) for k, v in split_md5s.items()},
        "disjoint": True,
    }
