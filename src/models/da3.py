"""Wrapper for Depth Anything 3 (DA3-Large and DA3-Mono-Large)."""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image

from src.models.base import BaseModelWrapper, ModelSpec


class DepthAnything3Wrapper(BaseModelWrapper):
    """Depth Anything 3 wrapper returning relative depth (higher = farther)."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load Depth Anything 3 from the ``depth_anything_3`` package."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        from depth_anything_3.api import DepthAnything3

        self.model = DepthAnything3.from_pretrained(spec.checkpoint_id).to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict native float32 relative depth map resized to input resolution."""
        w, h = image.size
        if hasattr(self, "process_res"):
            # Match the original corridor inference and interpolation exactly.
            pred = self.model.inference([image.convert("RGB")], process_res=self.process_res).depth[0]
            tensor = torch.as_tensor(pred, dtype=torch.float32)[None, None]
            return torch.nn.functional.interpolate(
                tensor, size=(h, w), mode="bilinear", align_corners=False
            )[0, 0].cpu().numpy()
        pred = self.model.inference([image.convert("RGB")]).depth[0]
        arr = np.asarray(pred, dtype=np.float32)
        if arr.shape != (h, w):
            arr = np.asarray(Image.fromarray(arr).resize((w, h), Image.BILINEAR), dtype=np.float32)
        return arr
