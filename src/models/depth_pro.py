"""Wrapper for Apple Depth Pro (metric depth in metres)."""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image
from transformers import DepthProForDepthEstimation, DepthProImageProcessor

from src.models.base import BaseModelWrapper, ModelSpec


class DepthProWrapper(BaseModelWrapper):
    """Apple Depth Pro wrapper returning native metric depth in metres."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load Depth Pro image processor and fp32 weights."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        self.processor = DepthProImageProcessor.from_pretrained(spec.checkpoint_id, local_files_only=local_files_only)
        self.model = DepthProForDepthEstimation.from_pretrained(
            spec.checkpoint_id,
            torch_dtype=torch.float32,
            local_files_only=local_files_only,
        ).to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict float32 metric depth map (metres) at input PIL resolution."""
        w, h = image.size
        inputs = self.processor(images=image.convert("RGB"), return_tensors="pt").to(self.device)
        outputs = self.model(**inputs)
        post = self.processor.post_process_depth_estimation(outputs, target_sizes=[(h, w)])[0]
        return post["predicted_depth"].detach().cpu().numpy().astype(np.float32)
