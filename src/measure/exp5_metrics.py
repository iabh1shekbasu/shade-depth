"""Experiment 5 readouts: 2x2 factorial contrasts (b0, bA, bB, bAB), world omnibus test, and Holm correction."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.optimize import minimize

from src.stats.bootstrap import (
    bootstrap_ci,
    bootstrap_diff_ci,
    holm_bonferroni,
    paired_permutation_p,
    perm_test_two_group,
    perm_test_worlds_omnibus,
)

WORLD_ORDER = ("E1", "E2", "E3", "E4")


def core_2x2_contrasts(
    y_00: np.ndarray,
    y_10: np.ndarray,
    y_01: np.ndarray,
    y_11: np.ndarray,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Compute exact 2x2 factorial decomposition ``y = b0 + bA*A + bB*B + bAB*A*B``.

    Ported from ``exp2b_factorial/analyze_exp2b.py``. Note that ``y_01`` and ``y_11`` are the
    growing-size (approaching, ``lam > 0``) conditions that oppose a receding cast shadow, so
    ``bB < 0`` reflects normal size-distance opposition.

    Args:
        y_00: Layout-level normalized depth shift for (no shadow ``v=0``, constant size ``lam=0``).
        y_10: Layout-level normalized depth shift for (receding shadow ``v>0``, constant size ``lam=0``).
        y_01: Layout-level normalized depth shift for (no shadow ``v=0``, growing/approaching size ``lam>0``).
        y_11: Layout-level normalized depth shift for (receding shadow ``v>0``, growing/approaching size ``lam>0``).
        n_bootstrap: Number of layout-level bootstrap resamples.
        seed: Random seed.

    Returns:
        Dictionary of estimates, 95% CIs, and paired permutation p-values for ``b0, bA, bB, bAB``.
    """
    a00 = np.asarray(y_00, dtype=np.float64)
    a10 = np.asarray(y_10, dtype=np.float64)
    a01 = np.asarray(y_01, dtype=np.float64)
    a11 = np.asarray(y_11, dtype=np.float64)

    eff_0 = a00
    eff_a = a10 - a00
    eff_b = a01 - a00
    eff_ab = (a11 - a10) - (a01 - a00)

    b0, lo0, hi0 = bootstrap_ci(eff_0, np.mean, n_resamples=n_bootstrap, seed=seed)
    b_a, lo_a, hi_a = bootstrap_ci(eff_a, np.mean, n_resamples=n_bootstrap, seed=seed + 1)
    b_b, lo_b, hi_b = bootstrap_ci(eff_b, np.mean, n_resamples=n_bootstrap, seed=seed + 2)
    b_ab, lo_ab, hi_ab = bootstrap_ci(eff_ab, np.mean, n_resamples=n_bootstrap, seed=seed + 3)
    return {
        "b0": b0,
        "b0_ci_low": lo0,
        "b0_ci_high": hi0,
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


def analyze_exp5_world_heterogeneity(
    by_env: dict[str, list[dict[str, Any]]],
    v_hi: float = 1.0,
    lam_hi: float = 1.0,
    n_boot: int = 10000,
    n_perm: int = 10000,
    seed_off: int = 0,
) -> dict[str, Any]:
    """Compute per-world and pooled 2x2 factorial effects plus across-world permutation ANOVA.

    Ported verbatim from ``exp2b_factorial/analyze_exp2b.py:analyze_pair``.
    """
    k00 = (0.0, 0.0)
    k10 = (round(v_hi, 2), 0.0)
    k01 = (0.0, round(lam_hi, 2))
    k11 = (round(v_hi, 2), round(lam_hi, 2))

    per_world: dict[str, Any] = {}
    coefs_by_env: dict[str, dict[str, np.ndarray]] = {c: {} for c in ("b0", "bA", "bB", "bAB")}
    pooled_coefs: dict[str, list[np.ndarray]] = {c: [] for c in ("b0", "bA", "bB", "bAB")}

    for env in WORLD_ORDER:
        rows_e = [r for r in by_env.get(env, []) if all(k in r["dz"] for k in (k00, k10, k01, k11))]
        if not rows_e:
            continue
        y00 = np.array([r["dz"][k00] for r in rows_e], dtype=np.float64)
        y10 = np.array([r["dz"][k10] for r in rows_e], dtype=np.float64)
        y01 = np.array([r["dz"][k01] for r in rows_e], dtype=np.float64)
        y11 = np.array([r["dz"][k11] for r in rows_e], dtype=np.float64)
        arrs = {
            "b0": y00,
            "bA": y10 - y00,
            "bB": y01 - y00,
            "bAB": (y11 - y10) - (y01 - y00),
        }
        w_rec: dict[str, Any] = {"n": len(rows_e)}
        for ci, cname in enumerate(("b0", "bA", "bB", "bAB")):
            pt, lo, hi = bootstrap_ci(arrs[cname], np.mean, n_resamples=n_boot, seed=100 + seed_off + ci)
            w_rec[cname] = round(pt, 4)
            w_rec[f"{cname}_ci"] = [round(lo, 4), round(hi, 4)]
            coefs_by_env[cname][env] = arrs[cname]
            pooled_coefs[cname].append(arrs[cname])
        per_world[env] = w_rec

    pooled: dict[str, Any] = {"n": sum(len(x) for x in pooled_coefs["bA"])}
    for ci, cname in enumerate(("b0", "bA", "bB", "bAB")):
        arr = np.concatenate(pooled_coefs[cname]) if pooled_coefs[cname] else np.array([], dtype=np.float64)
        pt, lo, hi = bootstrap_ci(arr, np.mean, n_resamples=n_boot, seed=300 + seed_off + ci)
        pooled[cname] = round(pt, 4)
        pooled[f"{cname}_ci"] = [round(lo, 4), round(hi, 4)]

    world_tests: dict[str, Any] = {}
    for ci, cname in enumerate(("bA", "bB", "bAB")):
        ssb, p_omni = perm_test_worlds_omnibus(
            coefs_by_env[cname],
            group_order=WORLD_ORDER,
            n_perm=n_perm,
            seed=500 + seed_off + ci,
        )
        e1 = coefs_by_env[cname].get("E1", np.array([], dtype=np.float64))
        open_parts = [coefs_by_env[cname][e] for e in ("E2", "E3", "E4") if e in coefs_by_env[cname]]
        open_all = np.concatenate(open_parts) if open_parts else np.array([], dtype=np.float64)
        d_io, lo_io, hi_io = bootstrap_diff_ci(e1, open_all, n_resamples=n_boot, seed=600 + seed_off + ci)
        p_io = perm_test_two_group(e1, open_all, n_perm=n_perm, seed=700 + seed_off + ci)
        world_tests[cname] = {
            "omnibus_ssb": round(ssb, 5) if np.isfinite(ssb) else None,
            "omnibus_p_perm": round(p_omni, 5) if np.isfinite(p_omni) else None,
            "indoor_E1_minus_open_diff": round(d_io, 4) if np.isfinite(d_io) else None,
            "indoor_E1_minus_open_ci": [round(lo_io, 4), round(hi_io, 4)] if np.isfinite(lo_io) else [None, None],
            "indoor_E1_minus_open_p_perm": round(p_io, 5) if np.isfinite(p_io) else None,
        }
    return {"v": v_hi, "lam": lam_hi, "pooled": pooled, "per_world": per_world, "world_tests": world_tests}


def holm_across_models(
    model_records: list[dict[str, Any]],
    coef_names: tuple[str, ...] = ("bA", "bB", "bAB"),
    alpha: float = 0.05,
) -> list[dict[str, Any]]:
    """Apply Holm-Bonferroni correction across all models for each world-test coefficient."""
    for cname in coef_names:
        raw_ps = [
            float(r["world_tests"][cname]["omnibus_p_perm"])
            if r.get("world_tests", {}).get(cname, {}).get("omnibus_p_perm") is not None
            else float("nan")
            for r in model_records
        ]
        adj_ps, sigs = holm_bonferroni(raw_ps, alpha=alpha)
        for rec, p_adj, is_sig in zip(model_records, adj_ps, sigs):
            rec[f"holm_p_{cname}"] = round(float(p_adj), 5) if np.isfinite(p_adj) else None
            rec[f"holm_sig_{cname}"] = bool(is_sig)
    return model_records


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
        """Compute regularized negative log-likelihood."""
        logits = np.clip(x @ w, -30.0, 30.0)
        nll = np.mean(np.logaddexp(0.0, logits) - y * logits)
        return float(nll + 0.5 * l2_reg * np.dot(w[1:], w[1:]))

    res = minimize(_loss, np.zeros(3, dtype=np.float64), method="BFGS")
    b0, bs, bz = (float(res.x[0]), float(res.x[1]), float(res.x[2]))
    denom = abs(bs) + abs(bz)
    shadow_share = abs(bs) / denom if denom > 1e-12 else 0.0
    return {"b0": b0, "b_shadow": bs, "b_size": bz, "shadow_share": shadow_share}
