"""Complete 21-checkpoint registry mapping model keys to exact specs and wrappers."""

from __future__ import annotations

from src.models.base import BaseModelWrapper, ModelSpec
from src.models.da3 import DepthAnything3Wrapper
from src.models.da_v2 import DepthAnythingV2Wrapper
from src.models.depth_pro import DepthProWrapper
from src.models.depthcrafter import DepthCrafterWrapper
from src.models.dpt import DPTLargeWrapper
from src.models.dsine import DSINEWrapper
from src.models.lotus import LotusNormalsWrapper
from src.models.marigold import MarigoldWrapper
from src.models.metric3d_v2 import Metric3DV2Wrapper
from src.models.moge2 import MoGe2Wrapper
from src.models.vda import VideoDepthAnythingWrapper
from src.models.zoedepth import ZoeDepthWrapper

MODEL_SPECS: dict[str, ModelSpec] = {
    "da2_small": ModelSpec("da2_small", "DA-V2-Small", "relative", "depth-anything/Depth-Anything-V2-Small-hf", "24.8M", "disparity", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "da2_base": ModelSpec("da2_base", "DA-V2-Base", "relative", "depth-anything/Depth-Anything-V2-Base-hf", "97.5M", "disparity", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "da2_large": ModelSpec("da2_large", "DA-V2-Large", "relative", "depth-anything/Depth-Anything-V2-Large-hf", "335.3M", "disparity", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "da3_large": ModelSpec("da3_large", "DA3-Large", "relative", "depth-anything/DA3-LARGE", "410.9M (351.6M depth)", "depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "da3mono_large": ModelSpec("da3mono_large", "DA3-Mono-Large", "relative", "depth-anything/DA3MONO-LARGE", "334.2M", "depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "dpt_large": ModelSpec("dpt_large", "DPT-Large", "relative", "Intel/dpt-large", "343M", "disparity", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "depthpro": ModelSpec("depthpro", "Depth Pro", "metric", "apple/DepthPro-hf", "952M", "metric_depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "moge2": ModelSpec("moge2", "MoGe-2", "metric", "Ruicheng/moge-2-vitl", "331M", "metric_depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "metric3d_vitl": ModelSpec("metric3d_vitl", "Metric3D v2", "metric", "JUGGHM/Metric3D/metric_depth_vit_large_800k.pth", "304M", "metric_depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "zoedepth": ModelSpec("zoedepth", "ZoeDepth", "metric", "Intel/zoedepth-nyu-kitti", "345M", "metric_depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "marigold": ModelSpec("marigold", "Marigold (ens=10)", "diffusion", "prs-eth/marigold-depth-v1-1", "865.9M UNet (~1.3B full, 3 seeds)", "affine_depth", ("exp1", "exp2", "exp3", "exp4", "exp5")),
    "vda_small": ModelSpec("vda_small", "VDA-Small", "video", "depth-anything/Video-Depth-Anything-Small", "28.4M", "disparity", ("exp4", "exp5"), is_video=True),
    "vda_large": ModelSpec("vda_large", "VDA-Large", "video", "depth-anything/Video-Depth-Anything-Large", "381.8M", "disparity", ("exp4", "exp5"), is_video=True),
    "depthcrafter": ModelSpec("depthcrafter", "DepthCrafter", "video_diffusion", "tencent/DepthCrafter + svd-xt", "~1.5B (3 seeds)", "disparity", ("exp4", "exp5"), is_video=True),
    "dsine": ModelSpec("dsine", "DSINE", "normal", "hugoycj/DSINE-hub:DSINE", "72M", "normal", ("exp3",), is_normal=True),
    "moge2_normal": ModelSpec("moge2_normal", "MoGe-2 Normals", "normal", "Ruicheng/moge-2-vitl-normal", "331M", "normal", ("exp3",), is_normal=True),
    "marigold_normals": ModelSpec("marigold_normals", "Marigold Normals", "diffusion_normal", "prs-eth/marigold-normals-v1-1", "~1.3B (3 seeds)", "normal", ("exp3",), is_normal=True),
    "lotus_normals": ModelSpec("lotus_normals", "Lotus Normals", "diffusion_normal", "jingheya/lotus-normal-g-v1-1", "~1.3B (3 seeds)", "normal", ("exp3",), is_normal=True),
    "da2_small_rotft": ModelSpec("da2_small_rotft", "DA-V2-S (RotFT)", "finetuned", "depth-anything/Depth-Anything-V2-Small-hf + rotation fine-tune", "24.8M", "disparity", ("exp3",)),
    "da2_base_rotft": ModelSpec("da2_base_rotft", "DA-V2-B (RotFT)", "finetuned", "depth-anything/Depth-Anything-V2-Base-hf + rotation fine-tune", "97.5M", "disparity", ("exp3",)),
    "da2_large_rotft": ModelSpec("da2_large_rotft", "DA-V2-L (RotFT)", "finetuned", "depth-anything/Depth-Anything-V2-Large-hf + rotation fine-tune", "335.3M", "disparity", ("exp3",)),
}

_WRAPPER_BY_KEY: dict[str, type[BaseModelWrapper]] = {
    "da2_small": DepthAnythingV2Wrapper,
    "da2_base": DepthAnythingV2Wrapper,
    "da2_large": DepthAnythingV2Wrapper,
    "da2_small_rotft": DepthAnythingV2Wrapper,
    "da2_base_rotft": DepthAnythingV2Wrapper,
    "da2_large_rotft": DepthAnythingV2Wrapper,
    "da3_large": DepthAnything3Wrapper,
    "da3mono_large": DepthAnything3Wrapper,
    "dpt_large": DPTLargeWrapper,
    "depthpro": DepthProWrapper,
    "moge2": MoGe2Wrapper,
    "moge2_normal": MoGe2Wrapper,
    "metric3d_vitl": Metric3DV2Wrapper,
    "zoedepth": ZoeDepthWrapper,
    "marigold": MarigoldWrapper,
    "marigold_normals": MarigoldWrapper,
    "lotus_normals": LotusNormalsWrapper,
    "dsine": DSINEWrapper,
    "vda_small": VideoDepthAnythingWrapper,
    "vda_large": VideoDepthAnythingWrapper,
    "depthcrafter": DepthCrafterWrapper,
}


def list_models(experiment: str | None = None) -> list[str]:
    """Return ordered model keys, optionally filtered to one experiment."""
    if experiment is None:
        return list(MODEL_SPECS.keys())
    return [k for k, spec in MODEL_SPECS.items() if experiment in spec.experiments]


def load_model(
    key: str,
    device: str = "cpu",
    local_files_only: bool = False,
    weights_path: str | None = None,
) -> BaseModelWrapper:
    """Instantiate a model wrapper for any of the 21 registered checkpoints."""
    if key not in MODEL_SPECS:
        raise KeyError(f"Unknown model key '{key}'. Expected one of: {list(MODEL_SPECS)}")
    spec = MODEL_SPECS[key]
    cls = _WRAPPER_BY_KEY[key]
    return cls(spec=spec, device=device, local_files_only=local_files_only, weights_path=weights_path)
