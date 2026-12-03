#!/usr/bin/env python3
"""Single-pass, collision-free SHADE experiment renumbering tool.

Mapping (Old -> New, grouped by hypothesis):
  1 -> 1  (Cast shadows, H1)
  5 -> 2  (Corridors and contact shadows, ladder, H1)
  4 -> 3  (Light from above: 4a -> 3a discs/fine-tuning, 4b -> 3b reliefs, H2)
  3 -> 4  (Moving light, still ball, H2)
  2 -> 5  (Shadow vs size 2x2 across 4 worlds, H3)

Uses unique placeholder tokens (@@SHADE_NEW_N@@) in ONE pass so swapped pairs
(2 <-> 5 and 3 <-> 4) can never collide, while explicitly protecting archive
paths inside ``blender_cvpr_upgrade/``, world codes (E1..E4), lighting codes
(S1, S2a..S2c, S3_*, N1, N2, L), hypotheses (H1..H3), camera names (Cam A/B),
ladder stages (1..6), survey parts (Part 1/2), and locked survey version IDs.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

OLD_TO_NEW: dict[str, str] = {"1": "1", "2": "5", "3": "4", "4": "3", "5": "2"}

# Patterns that must NEVER be rewritten (protected with temporary shield tokens).
SHIELD_PATTERNS: list[re.Pattern[str]] = [
    # Read-only archive folder & script names inside blender_cvpr_upgrade/
    re.compile(
        r"(?:blender_cvpr_upgrade[^\s\"'`)\]>]*|"
        r"\b(?:exp1b_lighting|exp2b_factorial|exp3_cycles_moving_light|exp4b_relief|"
        r"exp5_cycles_emmert|exp5_cycles_human_survey_v4|exp1_cycles_cast_shadow|"
        r"exp4_light_prior|fixB_exp5_results|fixC_exp3_pure_refs|fixC_exp3_refs|"
        r"results_cycles_exp5|render_exp1b|render_cycles_exp[1-5]|analyze_exp[1-5]b|"
        r"a4_rotation_fix[a-z0-9_]*)\b)"
    ),
    # Locked survey JSON version fields (must stay untouched for saved responses)
    re.compile(r"\bexp4-relief-part2-v4(?:\.1)?\b"),
    re.compile(r"\bcycles-size-task-v4(?:\.1)?\b"),
    # Non-experiment codes explicitly protected by rule
    re.compile(r"\bE[1-4](?:_(?:kersten|open|granite)[a-z_]*)?\b"),
    re.compile(r"\b(?:S1|S2a|S2b|S2c|S3_hard|S3_med|S3_soft|N1|N2)\b"),
    re.compile(r"\bH[1-3]\b"),
    re.compile(r"\b(?:Cam\s*[AB]|cam[AB]_(?:nadir|oblique|crop))\b"),
    re.compile(r"\bStage\s+[1-6]\b"),
    re.compile(r"\bPart\s+[12]\b"),
    re.compile(r"\b(?:DA3|MoGe-2|Metric3D\s*v2|Blender\s*4\.3|v4(?:\.1)?)\b"),
]

# Files that must never be modified by bulk text rewriting
PROTECTED_FILENAMES = {
    "ANALYSIS_PLAN_V4.md",
    "EXPERIMENT_NUMBERING.md",
    "renumber_inventory.md",
    "renumber_experiments.py",
    "CHANGELOG.md",
}

TEXT_EXTENSIONS = {
    ".py", ".sh", ".sbatch", ".yaml", ".yml", ".json", ".js", ".csv",
    ".md", ".txt", ".tex", ".html", ".css",
}


def _ph(digit: str, suffix: str = "") -> str:
    return f"@@SHADE_NEW_{OLD_TO_NEW[digit]}{suffix}@@"


def _unph(text: str) -> str:
    return re.sub(r"@@SHADE_NEW_([1-5][a-zA-Z]?)@@", r"\1", text)


def _rewrite_multi_list(match: re.Match[str]) -> str:
    """Map multi-experiment prose phrases like 'Experiments 1, 2, 3' -> 'Experiments 1, 4, 5'."""
    prefix = match.group("prefix")
    sep0 = match.group("sep0")
    body = match.group("body")

    # Preserve full ranges like "1 to 5", "1-5", "1--5", "1..5", "1 through 5"
    if re.fullmatch(r"1\s*(?:to|through|-|--|\u2013|\.\.)\s*5", body.strip(), re.I):
        return match.group(0)

    # Extract items like "4a", "4b", "2", "3"
    items = re.findall(r"[1-5][abAB]?", body)
    if not items:
        return match.group(0)

    mapped = []
    for it in items:
        d = it[0]
        suf = it[1:]
        mapped.append((int(OLD_TO_NEW[d]), suf.lower(), f"{OLD_TO_NEW[d]}{suf}"))

    # Detect separator style (wrap every mapped token in @@SHADE_NEW_...@@ so later regexes NEVER double-map!)
    if "/" in body and "," not in body and "and" not in body.lower():
        mapped.sort()
        joined = "/".join(f"@@SHADE_NEW_{x[2]}@@" for x in mapped)
        return f"{prefix}{sep0}{joined}"
    if "and" in body.lower() or "," in body:
        mapped.sort()
        vals = [f"@@SHADE_NEW_{x[2]}@@" for x in mapped]
        if len(vals) == 2 and "," not in body:
            conj = " and " if " and " in body else " & "
            joined = f"{vals[0]}{conj}{vals[1]}"
        elif "and" in body.lower():
            ox = ", and " if ", and " in body else " and "
            joined = ", ".join(vals[:-1]) + ox + vals[-1]
        else:
            joined = ", ".join(vals)
        return f"{prefix}{sep0}{joined}"

    # Fallback: map in place without reordering
    def _sub_one(m: re.Match[str]) -> str:
        it = m.group(0)
        return _ph(it[0], it[1:])

    return prefix + sep0 + re.sub(r"[1-5][abAB]?", _sub_one, body)


def transform_text(text: str) -> str:
    """Apply collision-free single-pass experiment renumbering to ``text``."""
    shields: list[str] = []

    def _shield(m: re.Match[str]) -> str:
        idx = len(shields)
        shields.append(m.group(0))
        return f"@@SHADE_SHIELD_{idx}@@"

    work = text
    for pat in SHIELD_PATTERNS:
        work = pat.sub(_shield, work)

    # 1. Multi-experiment prose lists FIRST (e.g. "Experiments 1, 2, 3", "Exps. 4 and 5", "Exp 2 and Exp 3")
    work = re.sub(
        r"\b(?P<prefix>Experiments?|Exps?\.?|EXP)(?P<sep0>\s+|~)"
        r"(?P<body>[1-5][abAB]?(?:\s*(?:,\s*(?:and\s+)?|\s+and\s+|\s*/\s*)[1-5][abAB]?)+)\b",
        _rewrite_multi_list,
        work,
    )
    # Paired "Exp 2 and Exp 3" / "Exp.~2 and Exp.~3" -> sort ascending
    def _rewrite_paired_exp(m: re.Match[str]) -> str:
        p1, s1, n1, conj, p2, s2, n2 = m.groups()
        m1 = f"{OLD_TO_NEW[n1[0]]}{n1[1:]}"
        m2 = f"{OLD_TO_NEW[n2[0]]}{n2[1:]}"
        pair = sorted([(int(m1[0]), m1, p1, s1), (int(m2[0]), m2, p2, s2)], key=lambda t: t[0])
        return f"{pair[0][2]}{pair[0][3]}@@SHADE_NEW_{pair[0][1]}@@{conj}{pair[1][2]}{pair[1][3]}@@SHADE_NEW_{pair[1][1]}@@"

    work = re.sub(
        r"\b(Experiments?|Exps?\.?)(\s+|~)([1-5][abAB]?)(\s+and\s+)(Experiments?|Exps?\.?)(\s+|~)([1-5][abAB]?)\b",
        _rewrite_paired_exp,
        work,
    )

    # 2. Compound filenames / identifiers / labels (use placeholders!)
    # Notebook prefixes: 01_exp1_, 02_exp2_, ..., 05_exp5_
    work = re.sub(
        r"\b0([1-5])_exp([1-5])_",
        lambda m: f"0{_ph(m.group(1))}_exp{_ph(m.group(2))}_",
        work,
    )
    # Figure scripts/files: fig1_exp1_ .. fig5_exp5_, fig_supp_exp4_ ..
    work = re.sub(
        r"\b(fig)([1-5])_(exp)([1-5])\b",
        lambda m: f"{m.group(1)}{_ph(m.group(2))}_{m.group(3)}{_ph(m.group(4))}",
        work,
    )
    work = re.sub(
        r"\b(fig)([1-5])_(exp)([1-5])_",
        lambda m: f"{m.group(1)}{_ph(m.group(2))}_{m.group(3)}{_ph(m.group(4))}_",
        work,
    )
    # Function names: render_experiment1..5, analyze_exp1..5, run_exp1..5, finetune_exp4, _infer_exp1..5
    work = re.sub(
        r"\b(render_experiment)([1-5])\b",
        lambda m: f"{m.group(1)}{_ph(m.group(2))}",
        work,
    )
    # General expN / ExpN / EXP_N / expN_... / expNa / expNb / #expN / tbl-expN / sec:expN / fig:expN / tab:supp_expN
    work = re.sub(
        r"(?<![A-Za-z0-9])(exp|Exp|EXP)([1-5])([abAB])?(?![0-9])",
        lambda m: f"{m.group(1)}{_ph(m.group(2), m.group(3) or '')}",
        work,
    )
    # Underscore-prefixed expN inside compound identifiers (e.g. analyze_exp2, run_exp5, _infer_exp3, tab:supp_exp4, fig_supp_exp5)
    work = re.sub(
        r"([_:/-])(exp|Exp|EXP)([1-5])([abAB])?(?![0-9])",
        lambda m: f"{m.group(1)}{m.group(2)}{_ph(m.group(3), m.group(4) or '')}",
        work,
    )
    # Prose single experiment: "Experiment 2", "Exp 4a", "Exp. 5", "Exp.~3", "EXP 2"
    work = re.sub(
        r"\b(Experiments?|Exps?\.?|EXP)(\s+|~)([1-5])([abAB])?\b",
        lambda m: f"{m.group(1)}{m.group(2)}{_ph(m.group(3), m.group(4) or '')}",
        work,
    )
    # Shorthand Python variable prefixes e1_ref..e5_ref, e1_json..e5_json, e1_pub..e5_pub, EXP1_..EXP5_
    work = re.sub(
        r"\b(EXP)([1-5])_",
        lambda m: f"{m.group(1)}{_ph(m.group(2))}_",
        work,
    )
    work = re.sub(
        r"\b(e)([1-5])_(ref|json|pub|meas|stim|map|dir|out|results)\b",
        lambda m: f"{m.group(1)}{_ph(m.group(2))}_{m.group(3)}",
        work,
    )

    # 3. Unwrap placeholders to final numbers
    work = _unph(work)

    # 4. Restore shielded spans verbatim (in reverse order in case of nested indices)
    for idx in range(len(shields) - 1, -1, -1):
        work = work.replace(f"@@SHADE_SHIELD_{idx}@@", shields[idx])

    return work


def run_self_test() -> None:
    """Verify collision-free single-pass mapping and protection rules."""
    cases = [
        ("Exp 1, Exp 2, Exp 3, Exp 4, Exp 5", "Exp 1, Exp 5, Exp 4, Exp 3, Exp 2"),
        ("Experiments 1, 2, 3", "Experiments 1, 4, 5"),
        ("Experiments 2, 4", "Experiments 3, 5"),
        ("Exps. 4 and 5", "Exps. 2 and 3"),
        ("Exps 2, 3, and 4", "Exps 3, 4, and 5"),
        ("Exp 2 and Exp 3", "Exp 4 and Exp 5"),
        ("Exp.~2 and Exp.~3", "Exp.~4 and Exp.~5"),
        ("Exp 4a and Exp 4b", "Exp 3a and Exp 3b"),
        ("Exps 4a/4b", "Exps 3a/3b"),
        ("Experiments 1 to 5", "Experiments 1 to 5"),
        ("analyze_exp2.py analyze_exp5.py", "analyze_exp5.py analyze_exp2.py"),
        ("fig2_exp2_factorial.py fig5_exp5_corridors_ladder.py", "fig5_exp5_factorial.py fig2_exp2_corridors_ladder.py"),
        ("02_exp2_shadow_vs_size.ipynb 05_exp5_corridors.ipynb", "05_exp5_shadow_vs_size.ipynb 02_exp2_corridors.ipynb"),
        (r"\label{sec:exp4} \ref{tab:supp_exp2} #exp5 tbl-exp3", r"\label{sec:exp3} \ref{tab:supp_exp5} #exp2 tbl-exp4"),
        # Protected spans MUST NOT change
        ("E1 E2 E3 E4 E3_open_wood_plank S1 S2a S2b S2c S3_med N1 N2 H1 H2 H3 Cam A Cam B Stage 5 Part 2",
         "E1 E2 E3 E4 E3_open_wood_plank S1 S2a S2b S2c S3_med N1 N2 H1 H2 H3 Cam A Cam B Stage 5 Part 2"),
        ("blender_cvpr_upgrade/exp2b_factorial/full exp5_cycles_emmert/results_cycles_exp5.json",
         "blender_cvpr_upgrade/exp2b_factorial/full exp5_cycles_emmert/results_cycles_exp5.json"),
        ("exp4-relief-part2-v4.1 cycles-size-task-v4.1 DA3 MoGe-2 Metric3D v2 Blender 4.3",
         "exp4-relief-part2-v4.1 cycles-size-task-v4.1 DA3 MoGe-2 Metric3D v2 Blender 4.3"),
    ]
    for src, expected in cases:
        got = transform_text(src)
        assert got == expected, f"SELF-TEST FAILED:\n  src     : {src}\n  expected: {expected}\n  got     : {got}"
    print(f"SELF-TEST PASSED ({len(cases)} cases, 0 collisions, all protections intact).")


def iter_files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            for fp in sorted(p.rglob("*")):
                if not fp.is_file():
                    continue
                if any(part in {".git", "__pycache__", "node_modules"} for part in fp.parts):
                    continue
                if fp.name in PROTECTED_FILENAMES:
                    continue
                if fp.suffix.lower() in TEXT_EXTENSIONS:
                    out.append(fp)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Single-pass SHADE experiment renumbering tool.")
    ap.add_argument("paths", nargs="*", help="Files or directories to scan/update.")
    ap.add_argument("--dry-run", action="store_true", help="Print unified diff summary per file without modifying files.")
    ap.add_argument("--apply", action="store_true", help="Apply renumbering changes in place.")
    ap.add_argument("--self-test", action="store_true", help="Run built-in mapping and protection unit tests.")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        if not args.paths:
            return

    if not args.dry_run and not args.apply:
        ap.error("Specify --dry-run, --apply, or --self-test.")
    if args.dry_run and args.apply:
        ap.error("Specify only one of --dry-run or --apply.")

    files = iter_files([Path(p) for p in args.paths])
    n_changed = 0
    for fp in files:
        old_txt = fp.read_text(encoding="utf-8", errors="ignore")
        new_txt = transform_text(old_txt)
        if new_txt == old_txt:
            continue
        n_changed += 1
        if args.dry_run:
            diff = list(difflib.unified_diff(
                old_txt.splitlines(),
                new_txt.splitlines(),
                fromfile=str(fp),
                tofile=str(fp),
                n=1,
            ))
            adds = sum(1 for ln in diff if ln.startswith("+") and not ln.startswith("+++"))
            dels = sum(1 for ln in diff if ln.startswith("-") and not ln.startswith("---"))
            print(f"[DRY-RUN] {fp}: +{adds}/-{dels} lines")
            for ln in diff[:18]:
                print("  " + ln)
            if len(diff) > 18:
                print(f"  ... ({len(diff) - 18} more diff lines)")
        elif args.apply:
            fp.write_text(new_txt, encoding="utf-8")
            print(f"[APPLIED] {fp}")

    print(f"Summary: {n_changed} / {len(files)} files {'would change' if args.dry_run else 'updated'}.")


if __name__ == "__main__":
    main()
