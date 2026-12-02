"""Experiment 2 readouts: 2x2 factorial contrasts (b_A, b_B, b_AB) and logistic fit."""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

from src.stats.bootstrap import bootstrap_ci, paired_permutation_p


def core_2x2_contrasts(
    y_00: np.ndarray,
    y_10: np.ndarray,
    y_01: np.ndarray,
    y_11: np.ndarray,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Compute paired factorial main effects (b_A shadow, b_B size) and interaction b_AB.

    Args:
        y_00: Layout-level depth-change response for (no shadow, constant size).
        y_10: Layout-level response for (moving shadow, constant size).
        y_01: Layout-level response for (no shadow, shrinking size).
        y_11: Layout-level response for (moving shadow, shrinking size).
        n_bootstrap: Number of layout-level bootstrap resamples.
        seed: Random seed.

    Returns:
        Dictionary of estimates, 95% CIs, and paired permutation p-values for b_A, b_B, b_AB.
    """
    a00 = np.asarray(y_00, dtype=np.float64)
    a10 = np.asarray(y_10, dtype=np.float64)
    a01 = np.asarray(y_01, dtype=np.float64)
    a11 = np.asarray(y_11, dtype=np.float64)

    eff_a = 0.5 * ((a10 - a00) + (a11 - a01))
    eff_b = 0.5 * ((a01 - a00) + (a11 - a10))
    eff_ab = (a11 - a01) - (a10 - a00)

    b_a, lo_a, hi_a = bootstrap_ci(eff_a, np.mean, n_resamples=n_bootstrap, seed=seed)
    b_b, lo_b, hi_b = bootstrap_ci(eff_b, np.mean, n_resamples=n_bootstrap, seed=seed)
    b_ab, lo_ab, hi_ab = bootstrap_ci(eff_ab, np.mean, n_resamples=n_bootstrap, seed=seed)
    return {
        "b_A": b_a,
        "b_A_ci_low": lo_a,
        "b_A_ci_high": hi_a,
        "p_A": paired_permutation_p(eff_a, n_perm=n_bootstrap, seed=seed),
        "b_B": b_b,
        "b_B_ci_low": lo_b,
        "b_B_ci_high": hi_b,
        "p_B": paired_permutation_p(eff_b, n_perm=n_bootstrap, seed=seed),
        "b_AB": b_ab,
        "b_AB_ci_low": lo_ab,
        "b_AB_ci_high": hi_ab,
        "p_AB": paired_permutation_p(eff_ab, n_perm=n_bootstrap, seed=seed),
    }


def logistic_shadow_size_fit(
    shadow_v: np.ndarray,
    size_lam: np.ndarray,
    recede_binary: np.ndarray,
    l2_reg: float = 1e-3,
) -> dict[str, float]:
    """Fit an L2-regularized logistic model P(recede) = sigmoid(b0 + b_s * v + b_z * lam)."""
    v = np.asarray(shadow_v, dtype=np.float64).ravel()
    lam = np.asarray(size_lam, dtype=np.float64).ravel()
    y = np.asarray(recede_binary, dtype=np.float64).ravel()
    x = np.column_stack([np.ones_like(v), v, lam])

    def _loss(w: np.ndarray) -> float:
        logits = np.clip(x @ w, -30.0, 30.0)
        nll = np.mean(np.logaddexp(0.0, logits) - y * logits)
        return float(nll + 0.5 * l2_reg * np.dot(w[1:], w[1:]))

    res = minimize(_loss, np.zeros(3, dtype=np.float64), method="BFGS")
    b0, bs, bz = (float(res.x[0]), float(res.x[1]), float(res.x[2]))
    denom = abs(bs) + abs(bz)
    shadow_share = abs(bs) / denom if denom > 1e-12 else 0.0
    return {"b0": b0, "b_shadow": bs, "b_size": bz, "shadow_share": shadow_share}
