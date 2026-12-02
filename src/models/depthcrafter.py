"""Wrapper for DepthCrafter video diffusion depth (16-frame clips)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import torch

from src.models.base import BaseModelWrapper, ModelSpec


class DepthCrafterWrapper(BaseModelWrapper):
    """DepthCrafter SVD-XT video diffusion wrapper returning clip disparity (T, H, W)."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load DepthCrafter UNet and SVD-XT pipeline."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        repos_dir = os.environ.get("MODEL_REPOS_DIR")
        if repos_dir:
            dc_path = Path(repos_dir) / "DepthCrafter"
            if dc_path.is_dir() and str(dc_path) not in sys.path:
                sys.path.insert(0, str(dc_path))
        from depthcrafter.depth_crafter_ppl import DepthCrafterPipeline
        from depthcrafter.unet import DiffusersUNetSpatioTemporalConditionModelDepthCrafter

        dtype = torch.float16 if str(device).startswith("cuda") else torch.float32
        unet = DiffusersUNetSpatioTemporalConditionModelDepthCrafter.from_pretrained(
            "tencent/DepthCrafter",
            torch_dtype=dtype,
            local_files_only=local_files_only,
        )
        self.pipe = DepthCrafterPipeline.from_pretrained(
            "stabilityai/stable-video-diffusion-img2vid-xt",
            unet=unet,
            torch_dtype=dtype,
            variant="fp16" if dtype == torch.float16 else None,
            local_files_only=local_files_only,
        ).to(device)

    @torch.inference_mode()
    def predict_clip(
        self,
        frames: list[np.ndarray],
        seed: int = 42,
    ) -> np.ndarray:
        """Predict clip disparity of shape (T, H, W) using a deterministic seed."""
        arr = np.stack([np.asarray(f, dtype=np.float32) / 255.0 for f in frames], axis=0)
        h, w = arr.shape[1], arr.shape[2]
        h64 = max(64, (h // 64) * 64)
        w64 = max(64, (w // 64) * 64)
        gen = torch.Generator(device=self.device).manual_seed(seed)
        res = self.pipe(
            arr,
            height=h64,
            width=w64,
            output_type="np",
            guidance_scale=1.0,
            num_inference_steps=5,
            window_size=len(frames),
            overlap=0,
            generator=gen,
        ).frames[0]
        return np.asarray(res[..., 0], dtype=np.float32)
