"""Wrapper for MoGe-2 (metric depth and camera-frame surface normals)."""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image

from src.models.base import BaseModelWrapper, ModelSpec


class MoGe2Wrapper(BaseModelWrapper):
    """Ruicheng/moge-2-vitl wrapper returning metric depth (metres) or unit surface normals."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load MoGe-2 checkpoint via the ``moge`` package."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        from moge.model.v2 import MoGeModel

        self.model = MoGeModel.from_pretrained(spec.checkpoint_id).to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict float32 metric depth (H, W) or unit normals (H, W, 3)."""
        arr = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
        tensor = torch.from_numpy(arr).permute(2, 0, 1).to(self.device)
        out = self.model.infer(tensor)
        if self.spec.is_normal:
            return out["normal"].detach().cpu().numpy().astype(np.float32)
        return out["depth"].detach().cpu().numpy().astype(np.float32)
