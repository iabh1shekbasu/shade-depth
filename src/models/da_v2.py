"""Wrapper for Depth Anything V2 (Small, Base, Large) and rotation-fine-tuned checkpoints."""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation

from src.models.base import BaseModelWrapper, ModelSpec


class DepthAnythingV2Wrapper(BaseModelWrapper):
    """Hugging Face Depth Anything V2 wrapper returning native disparity (higher = closer)."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load Depth Anything V2 processor and model weights."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        hf_id = spec.checkpoint_id.split(" + ")[0]
        self.processor = AutoImageProcessor.from_pretrained(hf_id, local_files_only=local_files_only)
        self.model = AutoModelForDepthEstimation.from_pretrained(hf_id, local_files_only=local_files_only)
        if weights_path is not None:
            state = torch.load(weights_path, map_location="cpu", weights_only=True)
            self.model.load_state_dict(state.get("state_dict", state), strict=True)
        self.model = self.model.to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict native float32 relative disparity resized to the input PIL resolution."""
        w, h = image.size
        inputs = self.processor(images=image.convert("RGB"), return_tensors="pt").to(self.device)
        pred = self.model(**inputs).predicted_depth
        out = F.interpolate(pred.unsqueeze(1), size=(h, w), mode="bicubic", align_corners=False)
        return out.squeeze().detach().cpu().numpy().astype(np.float32)
