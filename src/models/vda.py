"""Wrapper for Video Depth Anything (Small and Large, 16-frame clips)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import torch

from src.models.base import BaseModelWrapper, ModelSpec


class VideoDepthAnythingWrapper(BaseModelWrapper):
    """Video Depth Anything wrapper returning temporally aligned clip disparity (T, H, W)."""

    def __init__(
        self,
        spec: ModelSpec,
        device: str = "cpu",
        local_files_only: bool = False,
        weights_path: str | None = None,
    ) -> None:
        """Load Video Depth Anything from installed package or ``MODEL_REPOS_DIR/Video-Depth-Anything``."""
        super().__init__(spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
        repos_dir = os.environ.get("MODEL_REPOS_DIR")
        if repos_dir:
            vda_path = Path(repos_dir) / "Video-Depth-Anything"
            if vda_path.is_dir() and str(vda_path) not in sys.path:
                sys.path.insert(0, str(vda_path))
        from video_depth_anything.video_depth import VideoDepthAnything

        encoder = "vits" if "small" in spec.key else "vitl"
        features = 64 if encoder == "vits" else 256
        out_channels = [48, 96, 192, 384] if encoder == "vits" else [256, 512, 1024, 1024]
        self.model = VideoDepthAnything(encoder=encoder, features=features, out_channels=out_channels)
        if weights_path is None:
            raise ValueError("VideoDepthAnythingWrapper requires weights_path pointing to the downloaded .pth file.")
        state = torch.load(weights_path, map_location="cpu", weights_only=True)
        self.model.load_state_dict(state, strict=True)
        self.model = self.model.to(device).eval()

    @torch.inference_mode()
    def predict_clip(
        self,
        frames: list[np.ndarray],
        seed: int = 0,
    ) -> np.ndarray:
        """Predict native clip disparity of shape (T, H, W)."""
        stack = np.stack([np.asarray(f, dtype=np.uint8) for f in frames], axis=0)
        depths, _ = self.model.infer_video_depth(stack, target_fps=16, input_size=518, device=self.device)
        return np.asarray(depths, dtype=np.float32)
