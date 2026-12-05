"""Wrapper for Marigold Depth (ens=10) and Marigold Normals diffusion pipelines."""

from __future__ import annotations

import numpy as np
import torch
from diffusers import MarigoldDepthPipeline, MarigoldNormalsPipeline
from PIL import Image

from src.models.base import BaseModelWrapper, ModelSpec


class MarigoldWrapper(BaseModelWrapper):
    """Diffusers Marigold wrapper for affine depth (0..1) or camera-frame surface normals."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load Marigold fp16 pipeline on GPU or fp32 on CPU."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        dtype = torch.float16 if str(device).startswith("cuda") else torch.float32
        cls = MarigoldNormalsPipeline if spec.is_normal else MarigoldDepthPipeline
        kwargs: dict[str, object] = {"torch_dtype": dtype, "local_files_only": local_files_only}
        if dtype == torch.float16:
            kwargs["variant"] = "fp16"
        self.pipe = cls.from_pretrained(spec.checkpoint_id, **kwargs).to(device)

    @torch.inference_mode()
    def predict(
        self,
        image: Image.Image,
        seed: int = 0,
        fx_px: float | None = None,
    ) -> np.ndarray:
        """Predict affine depth (H, W) or unit normals (H, W, 3) using deterministic generator."""
        gen = torch.Generator(device=self.device).manual_seed(seed)
        options = {"num_inference_steps": self.inference_steps} if hasattr(self, "inference_steps") else {}
        out = self.pipe(image.convert("RGB"), ensemble_size=10, generator=gen, **options)
        return np.squeeze(out.prediction).astype(np.float32)
