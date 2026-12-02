"""Wrapper for Intel DPT-Large (relative disparity)."""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation

from src.models.base import BaseModelWrapper, ModelSpec


class DPTLargeWrapper(BaseModelWrapper):
    """Hugging Face Intel/dpt-large wrapper returning native disparity (higher = closer)."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load DPT-Large processor and weights."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        self.processor = AutoImageProcessor.from_pretrained(spec.checkpoint_id, local_files_only=local_files_only)
        self.model = AutoModelForDepthEstimation.from_pretrained(
            spec.checkpoint_id,
            local_files_only=local_files_only,
        ).to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict native float32 disparity resized to input resolution."""
        w, h = image.size
        inputs = self.processor(images=image.convert("RGB"), return_tensors="pt").to(self.device)
        pred = self.model(**inputs).predicted_depth
        out = F.interpolate(pred.unsqueeze(1), size=(h, w), mode="bicubic", align_corners=False)
        return out.squeeze().detach().cpu().numpy().astype(np.float32)
