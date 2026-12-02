"""Experiment readout modules for CV8508."""

from src.measure.alignment import (
    affine_align_to_gt,
    erode_mask,
    masked_median,
    raw_to_depth_proxy,
)
from src.measure.exp1_metrics import (
    ball_depth_readout,
    cast_shadow_pull,
    shadow_slope_decomposition,
)
from src.measure.exp2_metrics import core_2x2_contrasts, logistic_shadow_size_fit
from src.measure.exp3_metrics import false_motion_ratio_pct
from src.measure.exp4_metrics import (
    above_vs_gravity_ratio,
    depth_relief_curvature,
    normal_radial_tilt,
    rotation_inconsistency_deg,
)
from src.measure.exp5_metrics import corridor_depth_ratio, shadow_log_multiplier

__all__ = [
    "affine_align_to_gt",
    "erode_mask",
    "masked_median",
    "raw_to_depth_proxy",
    "ball_depth_readout",
    "cast_shadow_pull",
    "shadow_slope_decomposition",
    "core_2x2_contrasts",
    "logistic_shadow_size_fit",
    "false_motion_ratio_pct",
    "above_vs_gravity_ratio",
    "depth_relief_curvature",
    "normal_radial_tilt",
    "rotation_inconsistency_deg",
    "corridor_depth_ratio",
    "shadow_log_multiplier",
]
