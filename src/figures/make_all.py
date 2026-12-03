"""Generate all five CV8508 paper figures from ``results/*.json`` in presentation order (Exps 1 to 5)."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.figures.fig1_exp1_cast_shadow import make_figure1
from src.figures.fig2_exp2_corridors_ladder import make_figure2
from src.figures.fig3_exp3_rotation_footprints import make_figure3
from src.figures.fig4_exp4_moving_light import make_figure4
from src.figures.fig5_exp5_factorial import make_figure5


def make_all_figures(results_dir: Path, out_dir: Path) -> list[Path]:
    """Generate Figures 1 through 5 into ``out_dir`` and return written file paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    return [
        make_figure1(results_dir, out_dir / "fig1_exp1_cast_shadow.png"),
        make_figure2(results_dir, out_dir / "fig2_exp2_corridors_ladder.png"),
        make_figure3(results_dir, out_dir / "fig3_exp3_rotation_footprints.png"),
        make_figure4(results_dir, out_dir / "fig4_exp4_moving_light.png"),
        make_figure5(results_dir, out_dir / "fig5_exp5_factorial.png"),
    ]


def main() -> None:
    """CLI entry point to build all 5 paper figures."""
    parser = argparse.ArgumentParser(description="Build all 5 CV8508 paper figures.")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out-dir", default="figures_out")
    args = parser.parse_args()
    paths = make_all_figures(Path(args.results_dir), Path(args.out_dir))
    for path in paths:
        print(f"Generated {path}")


if __name__ == "__main__":
    main()
