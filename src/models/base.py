"""Base interfaces and metadata types for all 21 CV8508 model wrappers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class ModelSpec:
    """Immutable specification of one evaluated model checkpoint."""

    key: str
    label: str
    family: str
    checkpoint_id: str
    params: str
    raw_output_type: str
    experiments: tuple[str, ...]
    is_video: bool = False
    is_normal: bool = False


class BaseModelWrapper:
    """Common interface for single-frame, video, and surface-normal model wrappers."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Initialize wrapper metadata without eagerly downloading weights."""
        self.spec = spec
        self.device = device
        self.local_files_only = local_files_only
        self.weights_path = weights_path

    @property
    def raw_output_type(self) -> str:
        """Return native output representation (disparity, depth, metric_depth, affine_depth, normal)."""
        return self.spec.raw_output_type

    def metadata(self) -> dict[str, Any]:
        """Return serializable metadata attached to raw prediction archives."""
        return {
            "model": self.spec.key,
            "label": self.spec.label,
            "family": self.spec.family,
            "checkpoint_id": self.spec.checkpoint_id,
            "raw_output_type": self.spec.raw_output_type,
            "is_video": self.spec.is_video,
            "is_normal": self.spec.is_normal,
        }

    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Run single-frame inference returning float32 native output."""
        raise NotImplementedError(f"{self.spec.key} does not implement single-frame predict().")

    def predict_clip(
        self,
        frames: list[np.ndarray],
        seed: int = 0,
    ) -> np.ndarray:
        """Run multi-frame clip inference returning float32 array of shape (T, H, W)."""
        raise NotImplementedError(f"{self.spec.key} does not implement video predict_clip().")
