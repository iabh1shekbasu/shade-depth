"""Wrapper for Intel ZoeDepth (metric depth in metres)."""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image
from transformers import ZoeDepthForDepthEstimation, ZoeDepthImageProcessor

from src.models.base import BaseModelWrapper, ModelSpec


class ZoeDepthWrapper(BaseModelWrapper):
    """Hugging Face Intel/zoedepth-nyu-kitti wrapper returning metric depth in metres."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load ZoeDepth processor and checkpoint."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        self.processor = ZoeDepthImageProcessor.from_pretrained(spec.checkpoint_id, local_files_only=local_files_only)
        self.model = ZoeDepthForDepthEstimation.from_pretrained(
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
        """Predict float32 metric depth (metres) resized to input PIL resolution."""
        w, h = image.size
        inputs = self.processor(images=image.convert("RGB"), return_tensors="pt").to(self.device)
        outputs = self.model(**inputs)
        post = self.processor.post_process_depth_estimation(
            outputs,
            source_sizes=[(h, w)],
            target_sizes=[(h, w)],
        )[0]
        return post["predicted_depth"].detach().cpu().numpy().astype(np.float32)
