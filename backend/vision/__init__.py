"""FissurScan Vision + Grad-CAM package."""

from .calibration import (
    OODCalibrator,
    TemperatureScaler,
    compute_calibration_metrics,
    compute_sharpness_score,
)
from .data import (
    CLASSES,
    CRACKED_CLASS_INDICES,
    DISPLAY_NAMES,
    build_dataloaders,
    build_transforms,
    seed_everything,
    verify_c4_split_disjointness,
)
from .gradcam_utils import GradCAM, generate_top_k_tile_cam_overlay, overlay_cam_on_image
from .models import (
    CrackCNN,
    build_pretrained_model,
    get_gradcam_target_layer,
    set_backbone_trainable,
)
from .pipeline import predict_photo
from .tiling import MAX_IMAGE_BYTES, load_and_validate_image, tile_image

__all__ = [
    "CLASSES",
    "CRACKED_CLASS_INDICES",
    "DISPLAY_NAMES",
    "MAX_IMAGE_BYTES",
    "CrackCNN",
    "GradCAM",
    "OODCalibrator",
    "TemperatureScaler",
    "build_dataloaders",
    "build_pretrained_model",
    "build_transforms",
    "compute_calibration_metrics",
    "compute_sharpness_score",
    "generate_top_k_tile_cam_overlay",
    "get_gradcam_target_layer",
    "load_and_validate_image",
    "overlay_cam_on_image",
    "predict_photo",
    "seed_everything",
    "set_backbone_trainable",
    "tile_image",
    "verify_c4_split_disjointness",
]
