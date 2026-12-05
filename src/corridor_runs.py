"""Combine the frozen v1 measurements and the five supplemental runs."""
import json
from pathlib import Path
from statistics import mean

EXTRA = ("da2_small", "da2_base", "da2_large", "dpt_large", "marigold")
STUDY_MODELS = ("depthpro", "moge2", "da3_large", "metric3d_vitl", "da3mono_large", "zoedepth")


def add_corridor_runs(raw: dict, results_dir: Path) -> dict:
    """Average ratios over seeds within each scene. Never mix different scenes."""
    models = raw["corridors_per_model"]
    ref = models["depthpro"]["rows"]
    scenes = {r["scene"] for r in ref}
    if len(ref) != 4 or len(scenes) != 4:
        raise ValueError("Expected four unique corridors")
    runs = json.loads((results_dir / "exp2_calibration_runs.json").read_text())["models"]
    for key in EXTRA:
        if key in models:
            continue
        rows = runs[key]["rows"]
        seeds = (0, 1, 2) if key == "marigold" else (0,)
        indexed = {(r["scene"], r["state"], r["seed"]): r["R"] for r in rows}
        if len(rows) != 8 * len(seeds) or len(indexed) != len(rows):
            raise ValueError(f"Incomplete or duplicate measurements for {key}")
        models[key] = {"rows": [
            {"scene": r["scene"], "R_GT": r["R_GT"],
             **{"R_" + state: mean(indexed[r["scene"], state, i] for i in seeds)
                for state in ("noshadow", "shadow")}}
            for r in ref
        ]}
    for key in STUDY_MODELS + EXTRA:
        rows = models[key]["rows"]
        if len(rows) != 4 or {r["scene"] for r in rows} != scenes:
            raise ValueError(f"Corridor mismatch for {key}")
    return raw
