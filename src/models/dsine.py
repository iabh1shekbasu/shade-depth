"""Wrapper for DSINE camera-frame surface-normal estimation."""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image

from src.models.base import BaseModelWrapper, ModelSpec


class DSINEWrapper(BaseModelWrapper):
    """Wrapper for ``hugoycj/DSINE-hub:DSINE`` returning camera-frame unit normals."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load DSINE predictor via torch.hub."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        self.predictor = torch.hub.load("hugoycj/DSINE-hub", "DSINE", trust_repo=True)
        self.predictor.model = self.predictor.model.to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict camera-frame surface normals of shape (H, W, 3)."""
        out = self.predictor.infer_pil(np.array(image.convert("RGB")))[0]
        return out.permute(1, 2, 0).detach().cpu().numpy().astype(np.float32)
