"""Zero-dependency native PyTorch Grad-CAM and top-K tile overlay compositing (F3)."""

from __future__ import annotations

from typing import Any, Sequence

import matplotlib
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

from .data import CRACKED_CLASS_INDICES


class GradCAM:
    """Native PyTorch Grad-CAM using forward + full-backward hooks."""

    def __init__(self, model: nn.Module, target_layer: nn.Module) -> None:
        for mod in model.modules():
            if hasattr(mod, "inplace") and getattr(mod, "inplace", False):
                raise ValueError(
                    f"GradCAM requires inplace=False across the model ({type(mod).__name__}) "
                    "to prevent backward hook autograd errors."
                )
        self.model = model
        self.target_layer = target_layer
        self._activations: torch.Tensor | None = None
        self._gradients: torch.Tensor | None = None

        self._fwd_handle = target_layer.register_forward_hook(self._save_activation)
        self._bwd_handle = target_layer.register_full_backward_hook(self._save_gradient)

    def _save_activation(
        self, _module: nn.Module, _inputs: tuple[torch.Tensor, ...], output: torch.Tensor
    ) -> None:
        self._activations = output.detach()

    def _save_gradient(
        self,
        _module: nn.Module,
        _grad_input: tuple[torch.Tensor | None, ...],
        grad_output: tuple[torch.Tensor | None, ...],
    ) -> None:
        if grad_output and grad_output[0] is not None:
            self._gradients = grad_output[0].detach()

    def remove_hooks(self) -> None:
        self._fwd_handle.remove()
        self._bwd_handle.remove()

    def __enter__(self) -> "GradCAM":
        return self

    def __exit__(self, *_args: Any) -> None:
        self.remove_hooks()

    def generate(
        self, input_tensor: torch.Tensor, target_class: int | None = None
    ) -> tuple[np.ndarray, int]:
        """Compute a [0, 1] Grad-CAM heatmap matching input_tensor spatial dimensions."""
        if input_tensor.ndim == 3:
            input_tensor = input_tensor.unsqueeze(0)
        if input_tensor.shape[0] != 1:
            raise ValueError(f"GradCAM.generate expects batch size 1, got {input_tensor.shape[0]}.")

        device = next(self.model.parameters()).device
        was_training = self.model.training
        self.model.eval()
        self._activations = None
        self._gradients = None

        try:
            with torch.enable_grad():
                x = input_tensor.detach().to(device).clone().requires_grad_(True)
                self.model.zero_grad(set_to_none=True)
                logits = self.model(x)
                resolved_class = (
                    int(logits.argmax(dim=1).item()) if target_class is None else int(target_class)
                )
                score = logits[0, resolved_class]
                score.backward()

            if self._activations is None or self._gradients is None:
                raise RuntimeError("GradCAM hooks failed to capture activations or gradients.")

            weights = self._gradients.mean(dim=(2, 3), keepdim=True)
            cam = torch.sum(weights * self._activations, dim=1, keepdim=True)
            cam = F.relu(cam)
            cam = F.interpolate(
                cam,
                size=(input_tensor.shape[2], input_tensor.shape[3]),
                mode="bilinear",
                align_corners=False,
            )
            cam_np = cam.squeeze(0).squeeze(0).detach().cpu().numpy().astype(np.float32)
            cam_min, cam_max = float(cam_np.min()), float(cam_np.max())
            if cam_max - cam_min > 1e-8:
                cam_np = (cam_np - cam_min) / (cam_max - cam_min)
            else:
                cam_np = np.zeros_like(cam_np, dtype=np.float32)
            return cam_np, resolved_class
        finally:
            self.model.train(was_training)


def overlay_cam_on_image(
    rgb_image: Image.Image | np.ndarray,
    heatmap: np.ndarray,
    alpha: float = 0.45,
) -> Image.Image:
    """Blend a [0, 1] 2D heatmap onto an RGB image using a jet colormap."""
    if isinstance(rgb_image, Image.Image):
        img_np = np.asarray(rgb_image.convert("RGB"), dtype=np.float32) / 255.0
    else:
        arr = np.asarray(rgb_image)
        scale = 255.0 if (arr.dtype == np.uint8 or float(np.max(arr)) > 1.0) else 1.0
        img_np = arr.astype(np.float32) / scale
    h_map = np.clip(np.asarray(heatmap, dtype=np.float32), 0.0, 1.0)
    if h_map.shape != img_np.shape[:2]:
        h_pil = Image.fromarray((h_map * 255.0).astype(np.uint8), mode="L").resize(
            (img_np.shape[1], img_np.shape[0]), Image.Resampling.BILINEAR
        )
        h_map = np.asarray(h_pil, dtype=np.float32) / 255.0

    cmap = matplotlib.colormaps.get_cmap("jet")
    colored = cmap(h_map)[..., :3].astype(np.float32)
    # Weight alpha by heatmap intensity slightly so untouched areas stay crisp
    blend_alpha = alpha * np.where(h_map > 0.05, 1.0, 0.25)[..., None]
    blended = np.clip((1.0 - blend_alpha) * img_np + blend_alpha * colored, 0.0, 1.0)
    return Image.fromarray((blended * 255.0).round().astype(np.uint8), mode="RGB")


def generate_top_k_tile_cam_overlay(
    model: nn.Module,
    target_layer: nn.Module,
    rgb_img: Image.Image,
    tile_boxes: Sequence[tuple[int, int, int, int]],
    tile_tensors: torch.Tensor,
    tile_probs: np.ndarray,
    top_k: int = 4,
    target_classes: Sequence[int] | None = None,
    alpha: float = 0.45,
) -> tuple[Image.Image, list[dict[str, Any]]]:
    """Run Grad-CAM only on the top-K highest-risk/confidence tiles and composite overlay."""
    n_tiles = len(tile_boxes)
    if n_tiles == 0:
        return rgb_img.copy(), []

    crack_scores = tile_probs[:, CRACKED_CLASS_INDICES].sum(axis=1)
    top1_scores = tile_probs.max(axis=1)
    priority_scores = crack_scores + 0.5 * top1_scores
    k = min(max(1, top_k), n_tiles)
    top_indices = np.argsort(-priority_scores)[:k].tolist()

    w, h = rgb_img.size
    canvas = np.zeros((h, w), dtype=np.float32)
    counts = np.zeros((h, w), dtype=np.float32)
    records: list[dict[str, Any]] = []

    with GradCAM(model, target_layer) as cam_engine:
        for idx in top_indices:
            x1, y1, x2, y2 = tile_boxes[idx]
            tgt = (
                int(target_classes[idx])
                if target_classes is not None
                else int(np.argmax(tile_probs[idx]))
            )
            heatmap, resolved_cls = cam_engine.generate(tile_tensors[idx : idx + 1], target_class=tgt)
            box_h, box_w = y2 - y1, x2 - x1
            if heatmap.shape != (box_h, box_w):
                h_pil = Image.fromarray((heatmap * 255.0).astype(np.uint8), mode="L").resize(
                    (box_w, box_h), Image.Resampling.BILINEAR
                )
                heatmap = np.asarray(h_pil, dtype=np.float32) / 255.0
            canvas[y1:y2, x1:x2] += heatmap
            counts[y1:y2, x1:x2] += 1.0
            records.append(
                {
                    "tile_idx": int(idx),
                    "box": (x1, y1, x2, y2),
                    "target_class_idx": resolved_cls,
                    "crack_prob": float(crack_scores[idx]),
                    "top1_prob": float(top1_scores[idx]),
                }
            )

    valid = counts > 0
    canvas[valid] = canvas[valid] / counts[valid]
    overlay_img = overlay_cam_on_image(rgb_img, canvas, alpha=alpha)
    return overlay_img, records
