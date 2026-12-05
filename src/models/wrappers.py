"""Inference-only imports. CPU evaluation needs only the model specifications."""

from src.models.base import BaseModelWrapper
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
