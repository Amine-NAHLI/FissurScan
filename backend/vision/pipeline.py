"""Unified photo-level inference pipeline combining F1 (tiling), F2 (top-3), F3 (Grad-CAM), F4 (doubt)."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import torch
import torch.nn as nn

from .calibration import OODCalibrator, compute_sharpness_score
from .data import CLASSES, CRACKED_CLASS_INDICES, build_transforms
from .gradcam_utils import generate_top_k_tile_cam_overlay
from .models import get_gradcam_target_layer
from .tiling import ImageInput, load_and_validate_image, tile_image


def predict_photo(
    image_input: ImageInput,
    model: nn.Module,
    calib: OODCalibrator | None = None,
    target_layer: nn.Module | None = None,
    backbone: str | None = None,
    tile_size: int = 256,
    stride: int = 256,
    top_k_cam: int = 4,
    batch_size: int = 32,
    device: torch.device | str | None = None,
    class_names: Sequence[str] = CLASSES,
) -> dict[str, Any]:
    """Run F1-F4 end-to-end on a single JPG/PNG photo (<= 10 Mo).

    Returns a structured dict with per-tile Top-3 predictions, photo-level summary,
    multi-signal doubt diagnosis (F4), and a Top-K Grad-CAM overlay (F3).
    """
    resolved_device = (
        torch.device(device)
        if device is not None
        else next(model.parameters()).device
    )

    # F1: Load, validate (JPG/PNG, <= 10 Mo), EXIF-transpose, RGB, and edge-clamped tile
    rgb_img = load_and_validate_image(image_input)
    orig_size = rgb_img.size
    tiles, boxes, proc_size = tile_image(rgb_img, tile_size=tile_size, stride=stride)

    # Resize working canvas if tile_image upscaled a tiny image (< 256 px)
    work_img = (
        rgb_img.resize(proc_size)
        if proc_size != orig_size
        else rgb_img
    )

    _, eval_tf = build_transforms(img_size=tile_size)
    tile_tensors = torch.stack([eval_tf(t) for t in tiles], dim=0)

    # Batched forward pass for logits, features, and Laplacian sharpness
    was_training = model.training
    model.eval()
    logits_chunks: list[torch.Tensor] = []
    feat_chunks: list[torch.Tensor] = []
    sharp_chunks: list[torch.Tensor] = []

    has_extract_features = hasattr(model, "extract_features") and callable(model.extract_features)
    try:
        with torch.no_grad():
            for start in range(0, len(tile_tensors), batch_size):
                batch = tile_tensors[start : start + batch_size].to(resolved_device)
                logits_chunks.append(model(batch).detach().cpu())
                if has_extract_features:
                    feat_chunks.append(model.extract_features(batch).detach().cpu())
                sharp_chunks.append(compute_sharpness_score(batch).detach().cpu())
    finally:
        model.train(was_training)

    logits_all = torch.cat(logits_chunks, dim=0)
    features_all = torch.cat(feat_chunks, dim=0) if feat_chunks else None
    sharpness_all = torch.cat(sharp_chunks, dim=0)

    active_calib = calib if calib is not None else OODCalibrator()
    scores = active_calib.score_tiles(
        logits=logits_all,
        features=features_all,
        sharpness=sharpness_all,
    )

    probs = scores["probs"]
    msp = scores["msp"]
    norm_entropy = scores["norm_entropy"]
    energy = scores["energy"]
    min_cos_dist = scores["min_cos_dist"]
    sharpness = scores["sharpness"]
    doubt_mask = scores["doubt_mask"]
    doubt_reasons = scores["doubt_reasons"]

    # F2: Build Top-3 per tile
    tile_results: list[dict[str, Any]] = []
    for i, box in enumerate(boxes):
        order = np.argsort(-probs[i])
        top3 = [
            {"class": str(class_names[int(idx)]), "score": float(probs[i, idx])}
            for idx in order[:3]
        ]
        crack_prob = float(probs[i, CRACKED_CLASS_INDICES].sum())
        tile_results.append(
            {
                "tile_idx": i,
                "box": box,
                "top1_class": top3[0]["class"],
                "top1_score": top3[0]["score"],
                "top3": top3,
                "crack_prob": crack_prob,
                "is_doubtful": bool(doubt_mask[i]),
                "doubt_reasons": doubt_reasons[i],
                "msp": float(msp[i]),
                "norm_entropy": float(norm_entropy[i]),
                "energy": float(energy[i]),
                "min_cos_dist": float(min_cos_dist[i]),
                "sharpness": float(sharpness[i]),
            }
        )

    # Photo-level aggregation
    mean_probs = probs.mean(axis=0)
    photo_order = np.argsort(-mean_probs)
    photo_top3 = [
        {"class": str(class_names[int(idx)]), "score": float(mean_probs[idx])}
        for idx in photo_order[:3]
    ]
    crack_probs_per_tile = probs[:, CRACKED_CLASS_INDICES].sum(axis=1)
    max_crack_idx = int(np.argmax(crack_probs_per_tile))
    max_crack_prob = float(crack_probs_per_tile[max_crack_idx])
    cracked_tiles = [t for t in tile_results if t["top1_class"] in {class_names[j] for j in CRACKED_CLASS_INDICES}]

    # If any cracked tile exists with non-doubt confidence, highlight dominant cracked class;
    # otherwise fall back to photo-level top-1 class.
    if cracked_tiles:
        best_cracked = max(cracked_tiles, key=lambda t: t["crack_prob"])
        predicted_class = best_cracked["top1_class"]
        crack_detected = True
    else:
        predicted_class = photo_top3[0]["class"]
        crack_detected = predicted_class in {class_names[j] for j in CRACKED_CLASS_INDICES}

    # F4: Photo-level doubt aggregation
    doubt_ratio = float(np.mean(doubt_mask))
    mean_sharpness = float(np.mean(sharpness))
    mean_cos_dist = float(np.mean(min_cos_dist))
    photo_reasons: list[str] = sorted({r for rs in doubt_reasons for r in rs})

    has_centroids = features_all is not None and active_calib.class_centroids is not None
    is_photo_doubtful = bool(
        doubt_ratio >= active_calib.photo_doubt_ratio_thresh
        or mean_sharpness < active_calib.tau_blur
        or (has_centroids and mean_cos_dist > active_calib.tau_cos_dist)
        or float(np.max(msp)) < active_calib.tau_msp
    )
    doubt_message = (
        "Doute détecté (image floue, hors-sujet ou confiance insuffisante) : "
        "veuillez reprendre une photo rapprochée et nette de la surface en béton ou effectuer un contrôle visuel."
        if is_photo_doubtful
        else "Confiance satisfaisante sur la surface béton analysée."
    )

    # F3: Top-K Grad-CAM overlay
    cam_layer = (
        target_layer
        if target_layer is not None
        else get_gradcam_target_layer(model, backbone=backbone)
    )
    overlay_img, top_k_cam_records = generate_top_k_tile_cam_overlay(
        model=model,
        target_layer=cam_layer,
        rgb_img=work_img,
        tile_boxes=boxes,
        tile_tensors=tile_tensors,
        tile_probs=probs,
        top_k=top_k_cam,
    )

    return {
        "image_size": orig_size,
        "processed_size": proc_size,
        "num_tiles": len(tiles),
        "tile_boxes": boxes,
        "tiles": tile_results,
        "photo_top3": photo_top3,
        "predicted_class": predicted_class,
        "crack_detected": crack_detected,
        "max_crack_prob": max_crack_prob,
        "cracked_tile_count": len(cracked_tiles),
        "doubt": {
            "is_doubtful": is_photo_doubtful,
            "doubt_ratio": doubt_ratio,
            "mean_sharpness": mean_sharpness,
            "mean_cos_dist": mean_cos_dist,
            "reasons": photo_reasons,
            "message": doubt_message,
        },
        "gradcam_overlay": overlay_img,
        "top_k_cam_tiles": top_k_cam_records,
    }
