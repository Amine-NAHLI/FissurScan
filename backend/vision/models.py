"""PyTorch vision architectures: CrackCNN (from scratch) and pretrained backbones (C3)."""

from __future__ import annotations

import types

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models


class CrackCNN(nn.Module):
    """4-block CNN trained from scratch for 6-class concrete crack classification.

    Architecture:
        4 conv blocks (3 -> 32 -> 64 -> 128 -> 256) with Conv(3x3, bias=False) ->
        BatchNorm2d -> ReLU(inplace=False) -> MaxPool2d(2), followed by
        AdaptiveAvgPool2d(1) -> Dropout(0.3) -> Linear(256, num_classes).
    Total parameters for num_classes=6: 390,438.
    """

    def __init__(self, num_classes: int = 6, dropout: float = 0.3) -> None:
        super().__init__()
        self.block1 = self._make_block(3, 32)
        self.block2 = self._make_block(32, 64)
        self.block3 = self._make_block(64, 128)
        # Keep block 4 layers explicit so Grad-CAM targets ReLU *before* final MaxPool2d(2)
        # yielding 32x32 spatial resolution on 256x256 input tiles.
        self.conv4 = nn.Conv2d(128, 256, kernel_size=3, padding=1, bias=False)
        self.bn4 = nn.BatchNorm2d(256)
        self.cam_layer = nn.ReLU(inplace=False)
        self.pool4 = nn.MaxPool2d(kernel_size=2, stride=2)

        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(p=dropout)
        self.fc = nn.Linear(256, num_classes)
        self.backbone_name = "crack_cnn"

    @staticmethod
    def _make_block(in_channels: int, out_channels: int) -> nn.Sequential:
        return nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=False),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )

    def _forward_backbone(self, x: torch.Tensor) -> torch.Tensor:
        x = self.block1(x)
        x = self.block2(x)
        x = self.block3(x)
        x = self.conv4(x)
        x = self.bn4(x)
        x = self.cam_layer(x)
        x = self.pool4(x)
        x = self.avgpool(x)
        return torch.flatten(x, 1)

    def extract_features(self, x: torch.Tensor) -> torch.Tensor:
        """Return L2-normalized 256-d penultimate embeddings for OOD cosine distance."""
        feat = self._forward_backbone(x)
        return F.normalize(feat, p=2, dim=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feat = self._forward_backbone(x)
        return self.fc(self.dropout(feat))

    def get_cam_target_layer(self) -> nn.Module:
        """Return block-4 ReLU layer (32x32 feature map for 256x256 input)."""
        return self.cam_layer


def _disable_inplace_activations(module: nn.Module) -> None:
    """Recursively set inplace=False so Grad-CAM full backward hooks are always safe."""
    for m in module.modules():
        if hasattr(m, "inplace") and getattr(m, "inplace", False):
            m.inplace = False


def build_pretrained_model(
    backbone: str = "resnet34",
    num_classes: int = 6,
    pretrained: bool = True,
    dropout: float = 0.3,
) -> nn.Module:
    """Build a torchvision pretrained classifier with L2-normalized feature extraction.

    Supported backbones: 'resnet34' (primary), 'efficientnet_b0', 'convnext_tiny'.
    """
    name = backbone.lower().strip()

    if name == "resnet34":
        weights = models.ResNet34_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.resnet34(weights=weights)
        in_features = model.fc.in_features
        model.fc = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, num_classes))

        def extract_features(self: nn.Module, x: torch.Tensor) -> torch.Tensor:
            x = self.conv1(x)
            x = self.bn1(x)
            x = self.relu(x)
            x = self.maxpool(x)
            x = self.layer1(x)
            x = self.layer2(x)
            x = self.layer3(x)
            x = self.layer4(x)
            x = self.avgpool(x)
            feat = torch.flatten(x, 1)
            return F.normalize(feat, p=2, dim=1)

    elif name == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.efficientnet_b0(weights=weights)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, num_classes))

        def extract_features(self: nn.Module, x: torch.Tensor) -> torch.Tensor:
            x = self.features(x)
            x = self.avgpool(x)
            feat = torch.flatten(x, 1)
            return F.normalize(feat, p=2, dim=1)

    elif name == "convnext_tiny":
        weights = models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.convnext_tiny(weights=weights)
        in_features = model.classifier[2].in_features
        model.classifier[2] = nn.Sequential(
            nn.Dropout(p=dropout), nn.Linear(in_features, num_classes)
        )

        def extract_features(self: nn.Module, x: torch.Tensor) -> torch.Tensor:
            x = self.features(x)
            x = self.avgpool(x)
            x = self.classifier[0](x)  # LayerNorm2d
            feat = self.classifier[1](x)  # Flatten
            return F.normalize(feat, p=2, dim=1)

    else:
        raise ValueError(
            f"Unsupported backbone '{backbone}'. Choose from: resnet34, efficientnet_b0, convnext_tiny."
        )

    _disable_inplace_activations(model)
    model.extract_features = types.MethodType(extract_features, model)
    model.backbone_name = name
    return model


def set_backbone_trainable(model: nn.Module, backbone: str, trainable: bool) -> None:
    """Freeze or unfreeze backbone parameters while keeping the classifier head trainable."""
    name = backbone.lower().strip()
    if name == "crack_cnn":
        for param in model.parameters():
            param.requires_grad = True
        return

    head_attr = "fc" if name == "resnet34" else "classifier"
    for param in model.parameters():
        param.requires_grad = trainable
    head_module = getattr(model, head_attr)
    for param in head_module.parameters():
        param.requires_grad = True


def get_gradcam_target_layer(model: nn.Module, backbone: str | None = None) -> nn.Module:
    """Return the canonical Grad-CAM target layer for CrackCNN or torchvision backbones."""
    if isinstance(model, CrackCNN) or getattr(model, "backbone_name", None) == "crack_cnn":
        return model.get_cam_target_layer()

    name = (backbone or getattr(model, "backbone_name", "resnet34")).lower().strip()
    if name == "resnet34":
        return model.layer4[-1]
    if name == "efficientnet_b0":
        return model.features[-1]
    if name == "convnext_tiny":
        return model.features[-1][-1]
    raise ValueError(f"Cannot resolve Grad-CAM target layer for backbone '{name}'.")
