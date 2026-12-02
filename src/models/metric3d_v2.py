"""Wrapper for Metric3D v2 ViT-Large (canonical focal metric depth)."""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from src.models.base import BaseModelWrapper, ModelSpec

_IMAGENET_MEAN = np.array([123.675, 116.28, 103.53], dtype=np.float32)
_IMAGENET_STD = np.array([58.395, 57.12, 57.375], dtype=np.float32)


class Metric3DV2Wrapper(BaseModelWrapper):
    """Metric3D v2 ViT-Large wrapper with canonical-camera focal rescaling."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load Metric3D v2 ViT-Large via torch.hub."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        self.model = torch.hub.load("yvanyin/metric3d", "metric3d_vit_large", pretrain=True).to(device).eval()

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict metric depth (metres), rescaling by ``fx_px / 1000.0`` when supplied."""
        rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
        orig_h, orig_w = rgb.shape[:2]
        in_h, in_w = 616, 1064
        scale = min(in_h / orig_h, in_w / orig_w)
        new_h, new_w = int(round(orig_h * scale)), int(round(orig_w * scale))
        resized = np.asarray(image.convert("RGB").resize((new_w, new_h), Image.BILINEAR), dtype=np.float32)
        pad_h = in_h - new_h
        pad_w = in_w - new_w
        top, left = pad_h // 2, pad_w // 2
        canvas = np.full((in_h, in_w, 3), _IMAGENET_MEAN, dtype=np.float32)
        canvas[top : top + new_h, left : left + new_w] = resized
        normed = (canvas - _IMAGENET_MEAN) / _IMAGENET_STD
        tensor = torch.from_numpy(normed).permute(2, 0, 1).unsqueeze(0).to(self.device)
        pred_depth, _, _ = self.model.inference({"input": tensor})
        unpadded = pred_depth[:, :, top : top + new_h, left : left + new_w]
        out = F.interpolate(unpadded, size=(orig_h, orig_w), mode="bilinear", align_corners=False)
        depth = out.squeeze().detach().cpu().numpy().astype(np.float32)
        if fx_px is not None:
            depth = depth * float((fx_px * scale) / 1000.0)
        return depth
