"""Temperature scaling, calibration metrics, and val-calibrated OOD/blur detection (F4)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class TemperatureScaler(nn.Module):
    """Post-hoc temperature scaling calibrated strictly on validation logits."""

    def __init__(self, initial_temperature: float = 1.0) -> None:
        super().__init__()
        if initial_temperature <= 0:
            raise ValueError("initial_temperature must be > 0.")
        self.log_temperature = nn.Parameter(
            torch.tensor([float(np.log(initial_temperature))], dtype=torch.float32)
        )

    @property
    def temperature(self) -> float:
        return float(torch.exp(self.log_temperature).item())

    def set_temperature(self, value: float) -> None:
        if value <= 0:
            raise ValueError("temperature must be > 0.")
        with torch.no_grad():
            self.log_temperature.fill_(float(np.log(value)))

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        temp = torch.exp(self.log_temperature.to(logits.device))
        return logits / temp

    def predict_probs(self, logits: torch.Tensor) -> torch.Tensor:
        return F.softmax(self.forward(logits), dim=-1)

    def fit(
        self,
        val_logits: torch.Tensor,
        val_labels: torch.Tensor,
        max_iter: int = 100,
    ) -> float:
        """Fit temperature scalar on validation logits + labels using LBFGS."""
        if val_logits.numel() == 0 or val_labels.numel() == 0:
            raise ValueError("val_logits and val_labels must be non-empty.")
        device = self.log_temperature.device
        logits = val_logits.detach().to(device=device, dtype=torch.float32)
        labels = val_labels.detach().to(device=device, dtype=torch.long)

        optimizer = torch.optim.LBFGS([self.log_temperature], lr=0.05, max_iter=max_iter)

        def _closure() -> torch.Tensor:
            optimizer.zero_grad()
            loss = F.cross_entropy(self.forward(logits), labels)
            loss.backward()
            return loss

        optimizer.step(_closure)
        return self.temperature


def compute_calibration_metrics(
    probs: np.ndarray | torch.Tensor,
    labels: np.ndarray | torch.Tensor,
    n_bins: int = 15,
) -> dict[str, float]:
    """Compute ECE, NLL, Brier score, and accuracy from probability predictions."""
    p = probs.detach().cpu().numpy() if isinstance(probs, torch.Tensor) else np.asarray(probs)
    y = labels.detach().cpu().numpy() if isinstance(labels, torch.Tensor) else np.asarray(labels)
    p = np.clip(p, 1e-12, 1.0)

    confidences = p.max(axis=1)
    preds = p.argmax(axis=1)
    accuracies = (preds == y).astype(np.float64)

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        in_bin = (confidences > lo) & (confidences <= hi) if i > 0 else (confidences >= lo) & (confidences <= hi)
        if np.any(in_bin):
            bin_acc = float(accuracies[in_bin].mean())
            bin_conf = float(confidences[in_bin].mean())
            ece += (float(in_bin.sum()) / max(n, 1)) * abs(bin_acc - bin_conf)

    nll = float(-np.log(p[np.arange(n), y]).mean())
    one_hot = np.eye(p.shape[1], dtype=np.float64)[y]
    brier = float(np.mean(np.sum((p - one_hot) ** 2, axis=1)))
    acc = float(accuracies.mean())
    return {"ece": ece, "nll": nll, "brier": brier, "accuracy": acc}


def compute_sharpness_score(images_tensor: torch.Tensor) -> torch.Tensor:
    """Compute Laplacian finite-difference variance per tile [B, 3, H, W] -> [B].

    Zero external dependencies (no cv2/scipy required). Flat or severely blurred
    images yield near-zero sharpness scores.
    """
    if images_tensor.ndim != 4 or images_tensor.shape[1] != 3:
        raise ValueError(f"Expected [B, 3, H, W] tensor, got {tuple(images_tensor.shape)}")

    weights = torch.tensor(
        [0.2989, 0.5870, 0.1140], dtype=images_tensor.dtype, device=images_tensor.device
    ).view(1, 3, 1, 1)
    gray = torch.sum(images_tensor * weights, dim=1, keepdim=True)

    lap_kernel = torch.tensor(
        [[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]],
        dtype=images_tensor.dtype,
        device=images_tensor.device,
    ).view(1, 1, 3, 3)
    lap = F.conv2d(gray, lap_kernel, padding=0)
    return torch.var(lap, dim=(1, 2, 3), unbiased=False)


class OODCalibrator:
    """Multi-signal OOD & blur detector calibrated strictly on train + val (zero leakage)."""

    def __init__(
        self,
        temperature: float = 1.0,
        class_centroids: np.ndarray | None = None,
        tau_msp: float = 0.5,
        tau_entropy: float = 0.75,
        tau_energy: float = -1.0,
        tau_cos_dist: float = 0.5,
        tau_blur: float = 1e-3,
        photo_doubt_ratio_thresh: float = 0.40,
    ) -> None:
        self.temperature = float(temperature)
        self.class_centroids = (
            np.asarray(class_centroids, dtype=np.float32) if class_centroids is not None else None
        )
        self.tau_msp = float(tau_msp)
        self.tau_entropy = float(tau_entropy)
        self.tau_energy = float(tau_energy)
        self.tau_cos_dist = float(tau_cos_dist)
        self.tau_blur = float(tau_blur)
        self.photo_doubt_ratio_thresh = float(photo_doubt_ratio_thresh)

    @staticmethod
    def _to_numpy(arr: torch.Tensor | np.ndarray) -> np.ndarray:
        if isinstance(arr, torch.Tensor):
            return arr.detach().cpu().numpy().astype(np.float32)
        return np.asarray(arr, dtype=np.float32)

    @staticmethod
    def _l2_normalize(mat: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-12)
        return mat / norms

    @staticmethod
    def _softmax_with_temp(logits: np.ndarray, temperature: float) -> np.ndarray:
        scaled = logits / max(temperature, 1e-6)
        scaled = scaled - np.max(scaled, axis=1, keepdims=True)
        exp_v = np.exp(scaled)
        return exp_v / np.sum(exp_v, axis=1, keepdims=True)

    @staticmethod
    def _energy(logits: np.ndarray, temperature: float) -> np.ndarray:
        t = max(temperature, 1e-6)
        scaled = logits / t
        m = np.max(scaled, axis=1, keepdims=True)
        lse = m.squeeze(1) + np.log(np.sum(np.exp(scaled - m), axis=1))
        return -t * lse

    def fit(
        self,
        train_features: torch.Tensor | np.ndarray,
        train_labels: torch.Tensor | np.ndarray,
        val_logits: torch.Tensor | np.ndarray,
        val_features: torch.Tensor | np.ndarray,
        val_sharpness: torch.Tensor | np.ndarray,
        num_classes: int = 6,
        temperature: float = 1.0,
        msp_quantile: float = 0.05,
        upper_quantile: float = 0.95,
        blur_quantile: float = 0.01,
        blur_scale: float = 0.5,
    ) -> "OODCalibrator":
        """Compute train centroids and calibrate all 5 thresholds strictly on val."""
        self.temperature = float(temperature)
        tr_feat = self._l2_normalize(self._to_numpy(train_features))
        tr_lbl = (
            train_labels.detach().cpu().numpy().astype(np.int64)
            if isinstance(train_labels, torch.Tensor)
            else np.asarray(train_labels, dtype=np.int64)
        )

        centroids = np.zeros((num_classes, tr_feat.shape[1]), dtype=np.float32)
        for c in range(num_classes):
            mask = tr_lbl == c
            if np.any(mask):
                mean_vec = tr_feat[mask].mean(axis=0, keepdims=True)
                centroids[c] = self._l2_normalize(mean_vec)[0]
        self.class_centroids = centroids

        v_logits = self._to_numpy(val_logits)
        v_feat = self._l2_normalize(self._to_numpy(val_features))
        v_sharp = self._to_numpy(val_sharpness).reshape(-1)

        probs = self._softmax_with_temp(v_logits, self.temperature)
        msp = probs.max(axis=1)
        norm_entropy = -np.sum(probs * np.log(np.clip(probs, 1e-12, 1.0)), axis=1) / np.log(
            max(probs.shape[1], 2)
        )
        energy = self._energy(v_logits, self.temperature)
        cos_sim = v_feat @ self.class_centroids.T
        min_cos_dist = 1.0 - cos_sim.max(axis=1)

        self.tau_msp = float(np.quantile(msp, msp_quantile))
        self.tau_entropy = float(np.quantile(norm_entropy, upper_quantile))
        self.tau_energy = float(np.quantile(energy, upper_quantile))
        self.tau_cos_dist = float(np.quantile(min_cos_dist, upper_quantile))
        self.tau_blur = max(1e-6, float(np.quantile(v_sharp, blur_quantile)) * float(blur_scale))
        return self

    def score_tiles(
        self,
        logits: torch.Tensor | np.ndarray,
        features: torch.Tensor | np.ndarray | None = None,
        sharpness: torch.Tensor | np.ndarray | None = None,
    ) -> dict[str, Any]:
        """Score tiles for calibrated probabilities and multi-signal OOD/blur doubt."""
        lg = self._to_numpy(logits)
        probs = self._softmax_with_temp(lg, self.temperature)
        msp = probs.max(axis=1)
        norm_entropy = -np.sum(probs * np.log(np.clip(probs, 1e-12, 1.0)), axis=1) / np.log(
            max(probs.shape[1], 2)
        )
        energy = self._energy(lg, self.temperature)

        n_tiles = lg.shape[0]
        if features is not None and self.class_centroids is not None:
            feat = self._l2_normalize(self._to_numpy(features))
            min_cos_dist = 1.0 - (feat @ self.class_centroids.T).max(axis=1)
            high_cos_dist = min_cos_dist > self.tau_cos_dist
        else:
            min_cos_dist = np.zeros(n_tiles, dtype=np.float32)
            high_cos_dist = np.zeros(n_tiles, dtype=bool)

        if sharpness is not None:
            sharp = self._to_numpy(sharpness).reshape(-1)
            low_sharpness = sharp < self.tau_blur
        else:
            sharp = np.full(n_tiles, np.nan, dtype=np.float32)
            low_sharpness = np.zeros(n_tiles, dtype=bool)

        low_msp = msp < self.tau_msp
        high_entropy = norm_entropy > self.tau_entropy
        high_energy = energy > self.tau_energy

        doubt_mask = low_msp | high_entropy | high_energy | high_cos_dist | low_sharpness

        reasons_list: list[list[str]] = []
        for i in range(n_tiles):
            reasons: list[str] = []
            if bool(low_msp[i]):
                reasons.append("low_msp")
            if bool(high_entropy[i]):
                reasons.append("high_entropy")
            if bool(high_energy[i]):
                reasons.append("high_energy")
            if bool(high_cos_dist[i]):
                reasons.append("high_cos_dist")
            if bool(low_sharpness[i]):
                reasons.append("blur_low_sharpness")
            reasons_list.append(reasons)

        return {
            "probs": probs,
            "msp": msp,
            "norm_entropy": norm_entropy,
            "energy": energy,
            "min_cos_dist": min_cos_dist,
            "sharpness": sharp,
            "doubt_mask": doubt_mask,
            "doubt_reasons": reasons_list,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "temperature": self.temperature,
            "tau_msp": self.tau_msp,
            "tau_entropy": self.tau_entropy,
            "tau_energy": self.tau_energy,
            "tau_cos_dist": self.tau_cos_dist,
            "tau_blur": self.tau_blur,
            "photo_doubt_ratio_thresh": self.photo_doubt_ratio_thresh,
            "class_centroids": (
                self.class_centroids.tolist() if self.class_centroids is not None else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OODCalibrator":
        centroids = data.get("class_centroids")
        return cls(
            temperature=float(data.get("temperature", 1.0)),
            class_centroids=np.asarray(centroids, dtype=np.float32) if centroids is not None else None,
            tau_msp=float(data.get("tau_msp", 0.5)),
            tau_entropy=float(data.get("tau_entropy", 0.75)),
            tau_energy=float(data.get("tau_energy", -1.0)),
            tau_cos_dist=float(data.get("tau_cos_dist", 0.5)),
            tau_blur=float(data.get("tau_blur", 1e-3)),
            photo_doubt_ratio_thresh=float(data.get("photo_doubt_ratio_thresh", 0.40)),
        )

    def save_json(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_json(cls, path: str | Path) -> "OODCalibrator":
        with Path(path).open("r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
