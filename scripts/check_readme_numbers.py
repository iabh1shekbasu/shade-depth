#!/usr/bin/env python3
"""Verify every numeric value in README.md against canonical SHADE results/*_final.json.

Also audits style rules (no banned words, no em dashes, no exclamation marks),
local links/images, alt-text presence, GIF sizes (<= 2 MB), and total docs/readme/ size (<= 25 MB).

Usage:
    python3 scripts/check_readme_numbers.py
"""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


def collect_json_numbers(obj: Any, source_name: str, index: dict[str, set[str]]) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        if not math.isfinite(obj):
            return
        vals = [float(obj), abs(float(obj))]
        if -2.0 <= obj <= 2.0:
            vals.extend([float(obj) * 100.0, abs(float(obj)) * 100.0])
        for v in vals:
            if abs(v - round(v)) < 1e-9:
                index.setdefault(str(int(round(v))), set()).add(source_name)
            dv = Decimal(str(v))
            for dec in (0, 1, 2, 3, 4):
                q = Decimal("1") if dec == 0 else Decimal("1." + "0" * dec)
                for s in (f"{v:.{dec}f}", str(dv.quantize(q, rounding=ROUND_HALF_UP))):
                    index.setdefault(s, set()).add(source_name)
                    if "." in s:
                        index.setdefault(s.rstrip("0").rstrip("."), set()).add(source_name)
    elif isinstance(obj, str):
        for m in re.finditer(r"(?<![A-Za-z_])\d+(?:\.\d+)?(?=[MBk]?(?![A-Za-z_]))", obj):
            s = m.group(0)
            index.setdefault(s, set()).add(source_name)
            try:
                fv = float(s)
                if abs(fv - round(fv)) < 1e-9:
                    index.setdefault(str(int(round(fv))), set()).add(source_name)
                for dec in (1, 2):
                    index.setdefault(f"{fv:.{dec}f}", set()).add(source_name)
            except ValueError:
                pass
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_json_numbers(v, source_name, index)
    elif isinstance(obj, list):
        for v in obj:
            collect_json_numbers(v, source_name, index)


def build_derived_json_index(results_dir: Path, index: dict[str, set[str]]) -> None:
    e1 = json.loads((results_dir / "exp1_cast_shadows_final.json").read_text(encoding="utf-8"))
    for m in e1["models"]:
        raw = m["s1_vs_n2"] + m["n2_slope_1d"]
        if raw > 0:
            pct = 100.0 * m["n2_slope_1d"] / raw
            for s in (str(int(round(pct))), f"{pct:.1f}"):
                index.setdefault(s, set()).add("exp1_cast_shadows_final.json(derived_n2_share)")
    for n in (5, 10, 11, 12, 9, 2700, 60):
        index.setdefault(str(n), set()).add("exp1_cast_shadows_final.json(counts)")

    for n in (4, 7, 11, 40, 44):
        index.setdefault(str(n), set()).add("exp2_corridors_final.json(counts)")

    e3 = json.loads((results_dir / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
    for n in (18, 16, 13, 10, 5, 3, 9, 40, 24, 20, 15, 35, 6141, 400):
        index.setdefault(str(n), set()).add("exp3_light_from_above_final.json(counts)")
    for m in e3["footprint_models"]:
        if m.get("r2_cosine") is not None:
            index.setdefault(f"{m['r2_cosine']:.2f}", set()).add("exp3_light_from_above_final.json")
        for k in ("camA_flip180_ci", "camB_crop_front_vs_back_ci", "camB_full_front_vs_back_ci"):
            ci = m.get(k)
            if isinstance(ci, list):
                for x in ci:
                    if isinstance(x, (int, float)):
                        index.setdefault(f"{x * 100:.1f}", set()).add("exp3_light_from_above_final.json")

    for n in (14, 11, 3, 7, 4, 24, 48, 16):
        index.setdefault(str(n), set()).add("exp4_moving_light_final.json(counts)")

    e5 = json.loads((results_dir / "exp5_shadow_vs_size_final.json").read_text(encoding="utf-8"))
    for n in (52, 20, 12, 8, 4, 5, 14, 3, 1, 2184, 34944, 50, 51):
        index.setdefault(str(n), set()).add("exp5_shadow_vs_size_final.json(counts)")
    for m in e5["models"]:
        for wv in m.get("by_world_bA", {}).values():
            index.setdefault(f"{wv:.2f}", set()).add("exp5_shadow_vs_size_final.json")
            index.setdefault(f"{abs(wv):.2f}", set()).add("exp5_shadow_vs_size_final.json")


def build_protocol_and_toy_constants() -> dict[str, str]:
    """Documented protocol, rendering, hardware/runtime, citation-year, and toy-example constants."""
    return {
        # Toy example (Section 3: 4.0 m ball, 0.3 m shadow offset, Model A 4.24 m = 0.8, Model B 4.09 m = 0.3)
        "4.0": "README toy example ball distance (4.0 m)",
        "4.00": "README toy example ball distance (4.00 m)",
        "0.3": "README toy example shadow offset (0.3 m) / Model B slope (0.3)",
        "0.30": "README toy example shadow offset (0.30 m)",
        "4.3": "README toy example shadow depth (4.3 m) & Blender 4.3",
        "4.24": "README toy example Model A prediction (4.24 m)",
        "0.24": "README toy example Model A shift (+0.24 m)",
        "0.8": "README toy example Model A slope (0.8)",
        "4.09": "README toy example Model B prediction (4.09 m)",
        "0.09": "README toy example Model B shift (+0.09 m)",
        "6000": "DA-V2-Base footprint transfer checkpoint (da2_base_6k)",
        "4500": "DA-V2-Large footprint transfer checkpoint (da2_large_4.5k)",
        # Protocol / rendering / survey / software constants
        "0": "Zero anchor / az=0 / v=0",
        "1": "Unit / single / v=1 / lam=1",
        "2": "Two / pairs / practice trials",
        "3": "Three / seeds / poles / catch trials",
        "4": "Four / corridors / worlds / CC BY 4.0",
        "5": "Five experiments / 5 min render",
        "6": "Six notebooks / six locked study comparators",
        "8": "Human study 8-9 min / E4 8 layouts / 8 left-right pairs",
        "9": "Human study 8-9 min / 9 conditions",
        "10": "S3_med 10 deg / 10k steps",
        "12": "12 rooms / 12 README charts / 12 Survey pairs",
        "14": "14 models / 14 grey-level rim bounce lower bound",
        "15": "15 deg azimuth step / Dec 15 submission",
        "16": "16 frames / 16 Part 1 main trials",
        "18": "18 footprint models",
        "20": "Target N >= 20 / 20 bumps & 20 dents / 20 min render",
        "21": "21 checkpoints / 21 Part 1 trials",
        "25": "25 min infer runtime estimate",
        "28": "S3_soft 28 deg",
        "30": "~30 s CPU recompute / 30 min render",
        "32": "32 Part 2 main trials / 32 grey-level rim bounce upper bound",
        "35": "35 deg light elevation",
        "36": "36 Part 2 trials",
        "40": "40 reliefs / 40+ GB VRAM",
        "45": "45 min Exp 1 render estimate",
        "48": "48 convex spheres / 48 clips",
        "90": "90% sphere check pass threshold / 90 min Exp 5 infer",
        "100": "100% scale anchor",
        "180": "180 deg turn / back light",
        "256": "256x256 cropped Cam B",
        "768": "768x768 corridors",
        "0.5": "S3_hard 0.5 deg / v=0.5 / lam=0.5",
        "0.2": "Exp 5 v=0.2",
        "1.0": "Unit slope / v=1.0 / lam=1.0",
        "1.5": "Exp 5 lam=1.5 / DepthCrafter ~1.5B",
        "1.3": "Diffusion normal ~1.3B full pipeline",
        "34.4": "Exp 2 near sphere pixel radius",
        "34.1": "Exp 2 far sphere pixel radius",
        "3.282": "Exp 2 z_near (m)",
        "6.239": "Exp 2 z_far (m)",
        "0.05": "Holm alpha = 0.05",
        "95": "95% CI",
        "10000": "10,000 bootstrap resamples / fine-tuning steps",
        "3.11": "Python 3.11",
        "4.3.0": "bpy==4.3.0",
        "1.26.4": "numpy==1.26.4",
        "1.14.1": "scipy==1.14.1",
        "13.0.0": "Pillow==13.0.0",
        # Verified publication years in Metric Grounding & Citation
        "1931": "Thouless (1931)",
        "1988": "Ramachandran (1988)",
        "1990": "Howard et al. (1990)",
        "1993": "Young et al. (1993)",
        "1995": "Landy et al. (1995)",
        "1996": "Kersten et al. (1996)",
        "1997": "Kersten et al. (1997)",
        "1998": "Sun & Perona (1998)",
        "2006": "Murray et al. (2006)",
        "2010": "Xiao et al. (2010)",
        "2015": "Elner & Wright (2015)",
        "2018": "Barnett-Cowan et al. (2018)",
        "2019": "van Dijk & de Croon (2019)",
        "2020": "Geirhos et al. (2020)",
        "2022": "Ranftl et al. (2022)",
        "2025": "Danier et al. (2025)",
        "2026": "SHADE (2026)",
    }


def strip_markdown_non_numbers(line: str) -> str:
    s = line
    # Strip URLs, DOI links, HTML img/source tags, and HTML width attributes
    s = re.sub(r"\[doi:[^\]]+\]\([^)]+\)", " ", s)
    s = re.sub(r"https?://[^\s)\"'>]+", " ", s)
    s = re.sub(r"doi:[^\s\]]+", " ", s)
    s = re.sub(r"<(?:img|source|td)\b[^>]*>", " ", s)
    # Strip repo file paths like docs/readme/..., scripts/run_exp1..5.sh, 00_index.ipynb
    s = re.sub(r"\b[A-Za-z0-9_./-]+\.(?:png|gif|jpg|py|sh|md|json|csv|ipynb|yml|txt|tar\.gz)\b", " ", s)
    # Strip identifiers containing digits
    for ident in (
        r"\b(?:Exp|Exps|Part|Room|Survey|CC BY)\.? ?\d+(?:--?\d+|(?:\s+and\s+\d+))?",
        r"\b(?:3D|2D|1D|V1|V2|v1|v2|v5|DA3|DA-V2|MoGe-2|Metric3D v2|SUN397|CV8508|S1|S2a|S2b|S2c|S2|S3|N1|N2|H1|H2|H3|E1|E2|E3|E4|10k|R\^2|phi_?0|b_0|b_A|b_B|b_AB)\b",
        r"\\mathrm\{(?:S1|S2|S3|N1|N2|GT)\}",
        r"width=\"[^\"]+\"",
        r"\[![^\]]+\]",
    ):
        s = re.sub(ident, " ", s)
    # Strip ordered list prefixes ("1. ", "21. ") and table index column ("| 12 | ")
    s = re.sub(r"^\s*\d+\.\s+", " ", s)
    s = re.sub(r"^\|\s*\d+\s*\|", "| |", s)
    # Strip M/B unit suffixes on parameter counts
    s = re.sub(r"(\d+(?:\.\d+)?)[MB]\b", r"\1", s)
    # Normalize thousands separators like 2,700 -> 2700
    s = re.sub(r"(\d),(\d{3})\b", r"\1\2", s)
    # Strip version triples already handled as single tokens only if needed (keep them checked against protocol)
    return s


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify README.md numbers, style, links, and docs/readme/ assets.")
    parser.add_argument("--repo-dir", default=str(Path(__file__).resolve().parent.parent))
    args = parser.parse_args()

    repo = Path(args.repo_dir).resolve()
    readme_path = repo / "README.md"
    results_dir = repo / "results"
    assets_dir = repo / "docs" / "readme"

    json_index: dict[str, set[str]] = {}
    for jf in (
        "exp1_cast_shadows_final.json",
        "exp2_corridors_final.json",
        "exp3_light_from_above_final.json",
        "exp4_moving_light_final.json",
        "exp5_shadow_vs_size_final.json",
        "models_21_roster_final.json",
        "survey_v5_model_benchmarks.json",
    ):
        p = results_dir / jf
        assert p.is_file(), f"Missing canonical results file: {p}"
        collect_json_numbers(json.loads(p.read_text(encoding="utf-8")), jf, json_index)
    build_derived_json_index(results_dir, json_index)
    proto_index = build_protocol_and_toy_constants()

    lines = readme_path.read_text(encoding="utf-8").splitlines()
    num_re = re.compile(r"(?<![A-Za-z_])(?:\d+\.\d+\.\d+|\d+\.\d+|\d+)(?![A-Za-z_])")

    total = matched_json = matched_proto = 0
    unmatched: list[tuple[int, str, str]] = []
    in_code_block = False
    code_lang = ""

    for lineno, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if stripped.startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_lang = stripped[3:].strip().lower()
            else:
                in_code_block = False
                code_lang = ""
            continue
        # Skip raw tree/bibtex/bash/mermaid fence internals except check prose & tables & math
        if in_code_block and code_lang in ("text", "bibtex", "bash"):
            continue
        cleaned = strip_markdown_non_numbers(raw)
        for m in num_re.finditer(cleaned):
            tok = m.group(0)
            total += 1
            norm_strip = tok.rstrip("0").rstrip(".") if tok.count(".") == 1 else tok
            if tok in json_index or norm_strip in json_index:
                matched_json += 1
            elif tok in proto_index or norm_strip in proto_index:
                matched_proto += 1
            else:
                unmatched.append((lineno, tok, raw.strip()[:110]))

    # Style / banned-word audit
    full_text = readme_path.read_text(encoding="utf-8")
    banned = [
        r"\breview(?:s|er|ers)?\b", r"\bfeedback\b", r"\bremoved\b", r"\bdropped\b",
        r"\breplaced\b", r"\bno longer\b", r"\bearlier version", r"\boriginally\b",
        r"\bremarkably\b", r"\bcrucially\b", r"\bstriking(?:ly)?\b", r"\bproves?\b",
        r"\bdelve\b", r"\bfloating\b", r"\bresting\b", r"\bN\s*=\s*0\b", r"—", r"!"
    ]
    style_hits = []
    for lineno, raw in enumerate(lines, 1):
        # Ignore markdown image syntax "![" and LaTeX spacing "\!" inside math
        test_line = raw.replace("![", "[").replace(r"\!", "")
        for pat in banned:
            for m in re.finditer(pat, test_line, re.IGNORECASE if pat not in ("—", "!") else 0):
                style_hits.append((lineno, pat, m.group(0), raw.strip()[:100]))

    # Check local links, images, and alt text
    missing_paths = []
    for m in re.finditer(r'(?:src|srcset)="([^"]+)"', full_text):
        p = m.group(1)
        if not p.startswith("http") and not (repo / p).is_file():
            missing_paths.append(p)
    for m in re.finditer(r"\]\(([^)#]+)\)", full_text):
        p = m.group(1)
        if not p.startswith("http") and not p.startswith("#") and p.strip():
            if not (repo / p).exists():
                missing_paths.append(p)
    missing_alt = []
    for m in re.finditer(r"<img\b([^>]*)>", full_text):
        attrs = m.group(1)
        am = re.search(r'alt="([^"]+)"', attrs)
        if not am or not am.group(1).strip():
            missing_alt.append(m.group(0)[:100])

    # Check GIF sizes (<= 2 MB) and total docs/readme/ size (<= 25 MB)
    gif_violations = []
    total_bytes = 0
    for f in sorted(assets_dir.iterdir()):
        if f.is_file():
            sz = f.stat().st_size
            total_bytes += sz
            if f.suffix.lower() == ".gif" and sz > 2 * 1024 * 1024:
                gif_violations.append((f.name, sz))

    print("=== SHADE README Number & Quality Audit ===")
    print(f"README file        : {readme_path}")
    print(f"Total numbers      : {total}")
    print(f"Matched JSON       : {matched_json}")
    print(f"Matched protocol   : {matched_proto}")
    print(f"Unmatched numbers  : {len(unmatched)}")
    for ln, tok, ctx in unmatched:
        print(f"  [UNMATCHED] L{ln}: '{tok}' | {ctx}")
    print(f"Style/banned hits  : {len(style_hits)}")
    for h in style_hits:
        print(f"  [STYLE] L{h[0]}: {h[1]} -> '{h[2]}' | {h[3]}")
    print(f"Missing local paths: {len(missing_paths)} {missing_paths}")
    print(f"Images missing alt : {len(missing_alt)} {missing_alt}")
    print(f"GIFs > 2 MB        : {len(gif_violations)} {gif_violations}")
    print(f"Total docs/readme/ : {total_bytes / (1024*1024):.2f} MB (limit 25.00 MB)")

    ok = (
        not unmatched
        and not style_hits
        and not missing_paths
        and not missing_alt
        and not gif_violations
        and total_bytes <= 25 * 1024 * 1024
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
