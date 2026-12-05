"""Wrapper for Lotus Normals (1-step generative surface-normal diffusion)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from src.models.base import BaseModelWrapper, ModelSpec


class LotusNormalsWrapper(BaseModelWrapper):
    """Wrapper for ``jingheya/lotus-normal-g-v1-1`` returning camera-frame unit normals."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load LotusGPipeline from installed ``lotus`` package or ``MODEL_REPOS_DIR/Lotus``."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        repos_dir = os.environ.get("MODEL_REPOS_DIR")
        if repos_dir:
            lotus_path = Path(repos_dir) / "Lotus"
            if lotus_path.is_dir() and str(lotus_path) not in sys.path:
                sys.path.insert(0, str(lotus_path))
        from pipeline import LotusGPipeline

        dtype = torch.float16 if str(device).startswith("cuda") else torch.float32
        self.pipe = LotusGPipeline.from_pretrained(
            spec.checkpoint_id,
            torch_dtype=dtype,
            local_files_only=local_files_only,
        ).to(device)

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict unit surface normals (H, W, 3) with 1 denoising step."""
        rgb = np.asarray(image.convert("RGB"), dtype=np.float32) / 127.5 - 1.0
        tensor = torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0).to(self.device)
        gen = torch.Generator(device=self.device).manual_seed(seed)
        tensor = tensor.to(dtype=self.pipe.unet.dtype)
        task = torch.tensor([[1.0, 0.0]], device=self.device)
        pred = self.pipe(
            rgb_in=tensor,
            prompt="",
            num_inference_steps=1,
            generator=gen,
            output_type="np",
            timesteps=[999],
            task_emb=torch.cat([task.sin(), task.cos()], dim=-1).to(tensor.dtype),
        ).images[0]
        normals = pred.astype(np.float32) * 2.0 - 1.0
        norms = np.linalg.norm(normals, axis=-1, keepdims=True)
        return normals / np.maximum(norms, 1e-6)
