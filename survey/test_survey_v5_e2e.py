"""Playwright E2E + Independent Numerical Verification for SHADE Human Survey v5.

Runs full ?test=1 flow and ?debrief_demo=1 at 1440x900 (desktop) and 390x844 (mobile),
verifies zero console/network errors, zero Netlify POSTs in test mode, mandatory Part 2,
practice answer check + 2-wrong instruction repeat, zero horizontal overflow on mobile,
and independently recomputes EVERY debrief number against results/survey_v5_model_benchmarks.json.
"""

from __future__ import annotations

import csv
import functools
import http.server
import json
import math
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path("/vast/users/abhishek.basu/desktop/cv8505")
SURV_DIR = ROOT / "cv8508-size-task"
BENCH_RAW_PATH = ROOT / "cv8508-perceptual-priors" / "results" / "survey_v5_model_benchmarks.json"
OUT_DIR = Path(
    os.environ.get(
        "SURVEY_V5_SHOT_DIR",
        "/vast/users/abhishek.basu/.gemini/antigravity-cli/brain/46347cac-d146-4fca-8f5c-23458575df2f/scratch/survey_v5_e2e",
    )
)
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHROME = "/tmp/ugr-map-browser/browsers/chrome-headless-shell-linux64/chrome-headless-shell"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def start_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def gmean(xs: list[float]) -> float:
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def recompute_all(p1: dict[str, Any], p2: dict[str, Any], raw_bench: dict[str, Any]) -> dict[str, Any]:
    r_gt = float(p1["meta"]["R_GT"])
    p1_main = [t for t in p1["trials"] if not t["practice"] and not t["is_catch"]]
    p1_catch = [t for t in p1["trials"] if t["is_catch"]]

    off_rs = [t["s_final"] / t["far_scale"] for t in p1_main if t["condition"] == "shadow_off"]
    on_rs = [t["s_final"] / t["far_scale"] for t in p1_main if t["condition"] == "shadow_on"]
    r_off, r_on = gmean(off_rs), gmean(on_rs)
    pct_off = ((r_off - 1.0) / (r_gt - 1.0)) * 100.0
    pct_on = ((r_on - 1.0) / (r_gt - 1.0)) * 100.0
    th_off = math.log(r_off) / math.log(r_gt)
    th_on = math.log(r_on) / math.log(r_gt)

    per_corr = {}
    for cid in sorted({t["corridor_id"] for t in p1_main}):
        co = gmean([t["s_final"] / t["far_scale"] for t in p1_main if t["corridor_id"] == cid and t["condition"] == "shadow_off"])
        cn = gmean([t["s_final"] / t["far_scale"] for t in p1_main if t["corridor_id"] == cid and t["condition"] == "shadow_on"])
        per_corr[cid] = {
            "pct_off": ((co - 1.0) / (r_gt - 1.0)) * 100.0,
            "pct_on": ((cn - 1.0) / (r_gt - 1.0)) * 100.0,
            "th_off": math.log(co) / math.log(r_gt),
            "th_on": math.log(cn) / math.log(r_gt),
        }

    p2_main = [t for t in p2["trials"] if not t["is_practice"] and not t["is_catch"]]
    p2_catch = [t for t in p2["trials"] if t["is_catch"]]
    overhead = [t for t in p2_main if t["camera"] == "camA_nadir"]
    bump_share = {}
    for d in (0, 90, 180, 270):
        sub = [t for t in overhead if int(t["bright_dir_deg"]) == d]
        bump_share[str(d)] = sum(1 for t in sub if t["response"] == "bump") / len(sub)
    vx = bump_share["0"] - bump_share["180"]
    vy = bump_share["90"] - bump_share["270"]
    phi0 = math.degrees(math.atan2(vy, vx)) if math.hypot(vx, vy) > 1e-9 else float("nan")

    by_pair: dict[str, list[dict[str, Any]]] = {}
    for t in p2_main:
        by_pair.setdefault(t["pair_id"], []).append(t)

    def flip_pct(subset: str) -> float:
        ps = [v for v in by_pair.values() if len(v) == 2 and v[0]["subset"] == subset]
        return 100.0 * sum(1 for a, b in ps if a["response"] != b["response"]) / len(ps)

    cam_a_all = [v for v in by_pair.values() if len(v) == 2 and v[0]["camera"] == "camA_nadir"]
    cam_a_all_pct = 100.0 * sum(1 for a, b in cam_a_all if a["response"] != b["response"]) / len(cam_a_all)

    # Raw model benchmarks recomputed directly from cv8508-perceptual-priors/results/survey_v5_model_benchmarks.json
    m1 = raw_bench["part1_corridors"]["models"]
    ai_p1_off = sum(x["pct_of_truth_shadow_off"] for x in m1) / len(m1)
    ai_p1_on = sum(x["pct_of_truth_shadow_on"] for x in m1) / len(m1)
    ai_p1_th_off = sum(x["thouless_shadow_off"] for x in m1) / len(m1)
    ai_p1_th_on = sum(x["thouless_shadow_on"] for x in m1) / len(m1)

    m2_pass = [x for x in raw_bench["part2_footprints"]["models"] if x["pass_sphere_090"]]
    ai_p2_top = 100.0 * sum(x["bump_share_4dir"]["0"] for x in m2_pass) / len(m2_pass)
    ai_p2_bot = 100.0 * sum(x["bump_share_4dir"]["180"] for x in m2_pass) / len(m2_pass)
    ai_p2_camA = 100.0 * sum(x["camA_topbot_flip"] for x in m2_pass) / len(m2_pass)
    ai_p2_camB = 100.0 * sum(x["camB_frontback_flip"] for x in m2_pass) / len(m2_pass)

    return {
        "p1_pct_off": pct_off,
        "p1_pct_on": pct_on,
        "p1_th_off": th_off,
        "p1_th_on": th_on,
        "p1_per_corr": per_corr,
        "p1_catch_passed": sum(1 for t in p1_catch if not t["catch_failed"]),
        "p2_bump_share": bump_share,
        "p2_phi0_deg": phi0,
        "p2_camA_tb_flip_pct": flip_pct("camA_topbot"),
        "p2_camA_all_flip_pct": cam_a_all_pct,
        "p2_camB_flip_pct": flip_pct("camB_frontback"),
        "p2_catch_passed": sum(1 for t in p2_catch if t["correct"]),
        "ai_p1_off": ai_p1_off,
        "ai_p1_on": ai_p1_on,
        "ai_p1_th_off": ai_p1_th_off,
        "ai_p1_th_on": ai_p1_th_on,
        "ai_p2_top": ai_p2_top,
        "ai_p2_bot": ai_p2_bot,
        "ai_p2_camA": ai_p2_camA,
        "ai_p2_camB": ai_p2_camB,
    }


def check_parity(label: str, disp_m: dict[str, Any], rec: dict[str, Any], dom_tiles: dict[str, str]) -> list[tuple[str, str, str, float]]:
    rows: list[tuple[str, str, str, float]] = []

    def chk(name: str, dval: float, rval: float, tol: float = 1e-4) -> None:
        diff = abs(dval - rval)
        rows.append((name, f"{dval:.4f}", f"{rval:.4f}", diff))
        assert diff <= tol, f"[{label}] MISMATCH on {name}: displayed={dval} vs recomputed={rval} (diff={diff})"

    chk("Part1 shadow_off Brunswik %", disp_m["p1"]["pct_off"], rec["p1_pct_off"])
    chk("Part1 shadow_on Brunswik %", disp_m["p1"]["pct_on"], rec["p1_pct_on"])
    chk("Part1 shadow_off Thouless", disp_m["p1"]["thouless_off"], rec["p1_th_off"])
    chk("Part1 shadow_on Thouless", disp_m["p1"]["thouless_on"], rec["p1_th_on"])
    for c in disp_m["p1"]["corridors"]:
        rc = rec["p1_per_corr"][c["id"]]
        chk(f"Part1 {c['short']} off %", c["pct_off"], rc["pct_off"])
        chk(f"Part1 {c['short']} on %", c["pct_on"], rc["pct_on"])
        chk(f"Part1 {c['short']} off Th", c["thouless_off"], rc["th_off"])
        chk(f"Part1 {c['short']} on Th", c["thouless_on"], rc["th_on"])
    for d in ("0", "90", "180", "270"):
        chk(f"Part2 bump_share {d} deg", disp_m["p2"]["bump_share"][d] * 100.0, rec["p2_bump_share"][d] * 100.0)
    if not math.isnan(rec["p2_phi0_deg"]):
        chk("Part2 phi0 (deg)", disp_m["p2"]["phi0_deg"], rec["p2_phi0_deg"])
    chk("Part2 camA topbot flip %", disp_m["p2"]["camA_tb_flip_pct"], rec["p2_camA_tb_flip_pct"])
    chk("Part2 camA all flip %", disp_m["p2"]["camA_all_flip_pct"], rec["p2_camA_all_flip_pct"])
    chk("Part2 camB upright flip %", disp_m["p2"]["camB_flip_pct"], rec["p2_camB_flip_pct"])
    chk("Checks passed total", float(disp_m["checks"]["total_passed"]), float(rec["p1_catch_passed"] + rec["p2_catch_passed"]))
    # AI benchmark parity against raw results/survey_v5_model_benchmarks.json
    b1 = disp_m["bench"]["part1"]["mean_6models"]
    b2 = disp_m["bench"]["part2"]["passing_mean"]
    chk("AI Part1 6-model mean off %", b1["pct_of_truth_shadow_off"], rec["ai_p1_off"], tol=0.02)
    chk("AI Part1 6-model mean on %", b1["pct_of_truth_shadow_on"], rec["ai_p1_on"], tol=0.02)
    chk("AI Part1 6-model mean off Th", b1["thouless_shadow_off"], rec["ai_p1_th_off"], tol=0.001)
    chk("AI Part1 6-model mean on Th", b1["thouless_shadow_on"], rec["ai_p1_th_on"], tol=0.001)
    chk("AI Part2 passing bump@0 %", b2["bump_share_4dir"]["0"] * 100.0, rec["ai_p2_top"], tol=0.02)
    chk("AI Part2 passing bump@180 %", b2["bump_share_4dir"]["180"] * 100.0, rec["ai_p2_bot"], tol=0.02)
    chk("AI Part2 passing camA flip %", b2["camA_topbot_flip"] * 100.0, rec["ai_p2_camA"], tol=0.02)
    chk("AI Part2 passing camB flip %", b2["camB_frontback_flip"] * 100.0, rec["ai_p2_camB"], tol=0.02)

    # Also verify actual visible DOM hero tiles match recomputed integers!
    exp_tile_p1 = f"{round(rec['p1_pct_on'])}%"
    exp_tile_th = f"{rec['p1_th_on']:.2f}"
    exp_tile_p2 = f"{round(rec['p2_camA_tb_flip_pct'])}%"
    exp_tile_chk = f"{rec['p1_catch_passed'] + rec['p2_catch_passed']} of 5"
    assert dom_tiles["p1"] == exp_tile_p1, f"DOM tile p1 {dom_tiles['p1']} != {exp_tile_p1}"
    assert dom_tiles["p1_th"] == exp_tile_th, f"DOM tile p1_th {dom_tiles['p1_th']} != {exp_tile_th}"
    assert dom_tiles["p2"] == exp_tile_p2, f"DOM tile p2 {dom_tiles['p2']} != {exp_tile_p2}"
    assert dom_tiles["checks"] == exp_tile_chk, f"DOM tile checks {dom_tiles['checks']} != {exp_tile_chk}"
    return rows


FORM_NAMES = ["consent-registry", "part1-corridors", "part2-footprints"]


def check_csv_exports(state: dict[str, Any]) -> None:
    """Round-trip browser responses through the Netlify CSV and JSON readers."""
    with tempfile.TemporaryDirectory() as tmp:
        exports = Path(tmp)
        pid = state["p1Data"]["meta"]["participant_id"]
        bundle = {"participant_id": pid, "part1": state["p1Data"], "part2": state["p2Data"]}
        script = Path(__file__).with_name("analyze_survey_v5.py")
        cmd = [sys.executable, str(script), "--input-dir", str(exports)]
        backup = exports / "session.json"
        backup.write_text(json.dumps(bundle), encoding="utf-8")
        expected = subprocess.check_output(cmd)
        backup.unlink()
        (exports / "consent-registry.csv").write_text("participant_id,participant_name\n" + pid + ",Private\n")
        for i, form in enumerate(FORM_NAMES[1:], 1):
            with (exports / f"{form}.csv").open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["participant_id", "payload"])
                writer.writerow([pid, json.dumps(bundle[f"part{i}"])])
        actual = subprocess.check_output(cmd)
        assert actual == expected and b"Private" not in actual
        counts = json.loads(actual)
        assert counts["n_part1_total"] == counts["n_part2_total"] == 1


def main() -> None:
    raw_bench = json.loads(BENCH_RAW_PATH.read_text(encoding="utf-8"))
    httpd, port = start_server(SURV_DIR)
    base_url = f"http://127.0.0.1:{port}"
    print(f"Serving {SURV_DIR} at {base_url}")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, headless=True)

            # -----------------------------------------------------------------
            # Netlify scans static forms before the survey JavaScript runs.
            static = browser.new_page(java_script_enabled=False)
            static.goto(f"{base_url}/index.html")
            forms = static.locator('form[data-netlify="true"][method="POST" i]')
            assert forms.count() == len(FORM_NAMES)
            for i, name in enumerate(FORM_NAMES):
                form = forms.nth(i)
                assert form.get_attribute("name") == name
                assert form.locator('input[type="hidden"][name="form-name"]').input_value() == name
                assert form.locator('[name="participant_name"]').count() == int(i == 0)
                assert form.locator('[name="payload"]').count() == int(i != 0)
            static.close()
            print("Static Netlify forms verified", FORM_NAMES)

            # 1. FULL E2E TEST MODE (?test=1&seed=12345) AT 1440x900 DESKTOP
            # -----------------------------------------------------------------
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            errors: list[str] = []
            posts: list[str] = []
            not_founds: list[str] = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
            page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
            page.on("response", lambda r: not_founds.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            page.goto(f"{base_url}/index.html?test=1&seed=12345", wait_until="networkidle")
            assert page.locator("#mode_banner").is_visible()
            page.fill("#pname", "Test Participant Private Name")
            page.check("#chk_consent")
            page.click("#b_intro")
            page.wait_for_selector("#p_cal", state="visible")
            page.click("#b_cal_done")
            page.wait_for_selector("#p_instr1", state="visible")
            instr1_txt = page.locator("#p_instr1").inner_text()
            assert "look the same size, as objects in the scene" in instr1_txt
            assert "on screen" not in instr1_txt.lower()
            page.screenshot(path=str(OUT_DIR / "part1_instr_desktop.png"))
            page.click("#b_instr1")
            page.wait_for_selector("#stage1.on")

            shot_p1_done = False
            for i in range(21):
                # Wait until active1 becomes true
                page.wait_for_function("() => document.querySelector('#hud1_bot').textContent.length > 0")
                if i == 0:
                    # Confirm desktop shows the same Smaller / Bigger / Confirm buttons as mobile
                    assert page.locator(".p1-touch").is_visible()
                    assert page.locator("#t_down").is_visible()
                    assert page.locator("#t_up").is_visible()
                    assert page.locator("#t_ok").is_visible()
                if not shot_p1_done and i == 3:
                    page.screenshot(path=str(OUT_DIR / "part1_corridor_desktop.png"))
                    shot_p1_done = True
                if i == 0:
                    # Test desktop button clicks alongside keyboard controls
                    page.click("#t_up")
                    page.click("#t_up")
                    page.click("#t_down")
                    page.click("#t_ok")
                else:
                    # Press ArrowUp a deterministic number of times so shadow_on > shadow_off
                    n_up = 5 if (i % 2 == 0) else 2
                    for _ in range(n_up):
                        page.keyboard.press("ArrowUp")
                    page.keyboard.press("Enter")
                # Check if break screen appeared
                time.sleep(0.05)
                if page.locator("#p_break1").is_visible():
                    page.click("#b_break1")

            page.wait_for_selector("#p_demo", state="visible")
            page.check('input[name="q_device"][value="laptop"]')
            page.check('input[name="q_vision"][value="yes"]')
            page.click("#b_demo")
            page.wait_for_selector("#p_p2_intro", state="visible")
            page.wait_for_function("() => !document.querySelector('#b_start_p2').disabled")
            page.screenshot(path=str(OUT_DIR / "part2_instr_desktop.png"))

            # Verify Part 2 is mandatory (no skip/decline button)
            intro_text = page.locator("#p_p2_intro").inner_text().lower()
            assert "skip part 2" not in intro_text and "finish without" not in intro_text

            # Start Part 2 and deliberately get BOTH practice trials WRONG to verify repeat screen
            page.click("#b_start_p2")
            page.wait_for_selector("#stage2.on")
            for pi in range(2):
                page.wait_for_function("() => document.querySelector('#p2_img').style.visibility === 'visible'")
                true_pol = page.evaluate("() => window.__v5.trials2[window.__v5.p2Data.trials.length].true_polarity")
                wrong_btn = "#b_bump" if true_pol == "dent" else "#b_dent"
                page.click(wrong_btn)
                page.wait_for_function("() => document.querySelector('#p2_check').textContent.includes('Not quite')")
                time.sleep(0.95)

            # Verify instruction repeat screen appeared after 2 wrong practice answers!
            page.wait_for_selector("#p_p2_repeat", state="visible")
            assert page.evaluate("() => window.__v5.p2InstrRepeated") is True
            page.click("#b_continue_p2_repeat")
            page.wait_for_selector("#stage2.on")

            shot_p2_done = False
            for mi in range(34):
                page.wait_for_function("() => document.querySelector('#p2_img').style.visibility === 'visible'")
                if not shot_p2_done and mi == 1:
                    page.screenshot(path=str(OUT_DIR / "part2_trial_desktop.png"))
                    shot_p2_done = True
                # Answer realistically: follow bright_dir_deg == 0 -> bump on overhead, true_polarity on angled & catch
                btn = page.evaluate("""() => {
                    const t = window.__v5.trials2[window.__v5.p2Data.trials.length];
                    if (t.is_catch || t.camera === 'camB_oblique') return t.true_polarity === 'bump' ? '#b_bump' : '#b_dent';
                    return t.bright_dir_deg === 0 || t.bright_dir_deg === 270 ? '#b_bump' : '#b_dent';
                }""")
                page.click(btn)
                time.sleep(0.04)
                if page.locator("#p_break2").is_visible():
                    page.click("#b_break2")

            page.wait_for_selector("#p_end", state="visible")
            page.wait_for_selector("#deb_tile_p1", state="visible")

            # Expand both model toggles to verify all 6 + 18 model rows render cleanly
            page.click("#btn_toggle_p1_models")
            page.click("#btn_toggle_p2_models")
            assert page.locator("#box_p1_models tbody tr").count() == 6
            assert page.locator("#box_p2_models tbody tr.row-fail").count() == 5

            # Extract saved session JSON & debrief metrics & verify privacy (name NEVER stored!)
            state = page.evaluate("""() => ({
                p1Data: window.__v5.p1Data,
                p2Data: window.__v5.p2Data,
                debriefMetrics: window.__v5.debriefMetrics,
                skippedPosts: window.__v5.testModeSkippedPosts,
                cardUrl: window.SHADE_DEBRIEF_V5.renderResultsCardDataUrl(window.__v5.debriefMetrics),
                domTiles: {
                    p1: document.querySelector('#deb_tile_p1').textContent.trim(),
                    p1_th: document.querySelector('#deb_tile_p1_th').textContent.trim(),
                    p2: document.querySelector('#deb_tile_p2').textContent.trim(),
                    checks: document.querySelector('#deb_tile_checks').textContent.trim()
                },
                overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth
            })""")
            assert state["p1Data"]["meta"]["instr"] == "objective_scene", f"Unexpected instr: {state['p1Data']['meta']['instr']}"
            assert "Test Participant Private Name" not in json.dumps(state["p1Data"])
            assert "Test Participant Private Name" not in json.dumps(state["p2Data"])
            assert len(posts) == 0, f"Unexpected real POSTs in test mode: {posts}"
            assert [post["formName"] for post in state["skippedPosts"]] == FORM_NAMES
            check_csv_exports(state)
            print("Netlify CSV and JSON analysis match")
            assert state["cardUrl"].startswith("data:image/png;base64,")
            assert state["overflow"] <= 2, f"Desktop horizontal overflow: {state['overflow']}"
            assert not errors, f"Desktop console/page errors: {errors}"
            assert not not_founds, f"Desktop 404s: {not_founds}"

            rec_test = recompute_all(state["p1Data"], state["p2Data"], raw_bench)
            rows_test = check_parity("TEST_MODE_1440", state["debriefMetrics"], rec_test, state["domTiles"])
            print("\n=== TEST MODE (?test=1, 1440px) DISPLAYED vs RECOMPUTED ===")
            for k, dv, rv, diff in rows_test:
                print(f"  {k:34s} | displayed={dv:>10s} | recomputed={rv:>10s} | diff={diff:.6f}")

            page.screenshot(path=str(OUT_DIR / "test_mode_debrief_desktop.png"), full_page=True)
            ctx.close()

            # -----------------------------------------------------------------
            # 2. DEBRIEF DEMO (?debrief_demo=1) AT 1440x900 DESKTOP
            # -----------------------------------------------------------------
            ctx_d = browser.new_context(viewport={"width": 1440, "height": 900})
            pd = ctx_d.new_page()
            errs_d: list[str] = []
            pd.on("pageerror", lambda e: errs_d.append(str(e)))
            pd.on("console", lambda m: errs_d.append(m.text) if m.type == "error" else None)
            pd.goto(f"{base_url}/index.html?debrief_demo=1", wait_until="networkidle")
            pd.wait_for_selector("#deb_tile_p1", state="visible")
            pd.screenshot(path=str(OUT_DIR / "debrief_demo_desktop_top.png"))
            pd.click("#btn_toggle_p1_models")
            pd.click("#btn_toggle_p2_models")
            deb_txt = pd.locator("#p_end").inner_text()
            assert "Experiment 1" not in deb_txt and " N2" not in deb_txt
            assert "looked equal in size on screen" not in deb_txt
            assert "much closer to full 3D geometry" not in deb_txt
            assert "People usually see partial depth in flat pictures" in deb_txt
            p2_headers = [h.strip() for h in pd.locator("#box_p2_models thead th").all_inner_texts()]
            assert len(p2_headers) == 6 and not any("4-dir" in h for h in p2_headers), f"Unexpected p2 headers: {p2_headers}"
            pd.locator("#sec-what").screenshot(path=str(OUT_DIR / "debrief_changed_what.png"))
            pd.locator("#sec-p1").screenshot(path=str(OUT_DIR / "debrief_changed_p1.png"))
            pd.locator("#sec-ai").screenshot(path=str(OUT_DIR / "debrief_changed_ai.png"))
            pd.screenshot(path=str(OUT_DIR / "debrief_demo_desktop_full.png"), full_page=True)
            demo_state = pd.evaluate("""() => ({
                p1Data: window.__v5.p1Data,
                p2Data: window.__v5.p2Data,
                debriefMetrics: window.__v5.debriefMetrics,
                domTiles: {
                    p1: document.querySelector('#deb_tile_p1').textContent.trim(),
                    p1_th: document.querySelector('#deb_tile_p1_th').textContent.trim(),
                    p2: document.querySelector('#deb_tile_p2').textContent.trim(),
                    checks: document.querySelector('#deb_tile_checks').textContent.trim()
                },
                overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth
            })""")
            assert demo_state["overflow"] <= 2, f"Demo desktop overflow: {demo_state['overflow']}"
            assert not errs_d, f"Demo desktop errors: {errs_d}"
            rec_demo = recompute_all(demo_state["p1Data"], demo_state["p2Data"], raw_bench)
            rows_demo = check_parity("DEMO_1440", demo_state["debriefMetrics"], rec_demo, demo_state["domTiles"])
            print("\n=== DEBRIEF DEMO (?debrief_demo=1, 1440px) DISPLAYED vs RECOMPUTED ===")
            for k, dv, rv, diff in rows_demo:
                print(f"  {k:34s} | displayed={dv:>10s} | recomputed={rv:>10s} | diff={diff:.6f}")
            ctx_d.close()

            # -----------------------------------------------------------------
            # 3. MOBILE (390x844): DEBRIEF DEMO + PART 1 & PART 2 TOUCH FLOW
            # -----------------------------------------------------------------
            ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            pm = ctx_m.new_page()
            pm.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
            errs_m: list[str] = []
            pm.on("pageerror", lambda e: errs_m.append(str(e)))
            pm.on("console", lambda m: errs_m.append(m.text) if m.type == "error" else None)

            pm.goto(f"{base_url}/index.html?debrief_demo=1", wait_until="networkidle")
            pm.wait_for_selector("#deb_tile_p1", state="visible")
            ov_m = pm.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert ov_m <= 2, f"Mobile debrief horizontal overflow: {ov_m}"
            pm.screenshot(path=str(OUT_DIR / "debrief_demo_mobile_top.png"))
            pm.screenshot(path=str(OUT_DIR / "debrief_demo_mobile_full.png"), full_page=True)

            # Mobile test-mode start screen + Part 1 corridor touch stage
            pm.goto(f"{base_url}/index.html?test=1&seed=54321", wait_until="networkidle")
            ov_m1 = pm.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert ov_m1 <= 2, f"Mobile intro horizontal overflow: {ov_m1}"
            pm.check("#chk_consent")
            pm.click("#b_intro")
            pm.wait_for_selector("#p_cal", state="visible")
            pm.click("#b_cal_skip")
            pm.wait_for_selector("#p_instr1", state="visible")
            pm.click("#b_instr1")
            pm.wait_for_selector("#stage1.on")
            pm.wait_for_function("() => document.querySelector('#hud1_bot').textContent.length > 0")
            assert pm.locator(".p1-touch").is_visible()
            pm.screenshot(path=str(OUT_DIR / "part1_corridor_mobile.png"))
            for _ in range(21):
                pm.wait_for_function("() => document.querySelector('#hud1_bot').textContent.length > 0")
                pm.tap("#t_up")
                pm.tap("#t_ok")
                if pm.locator("#p_break1").is_visible():
                    pm.tap("#b_break1")
            pm.check('input[name="q_device"][value="laptop"]')
            pm.check('input[name="q_vision"][value="yes"]')
            pm.tap("#b_demo")
            pm.tap("#b_start_p2")
            for i in range(36):
                pm.wait_for_function("() => document.querySelector('#p2_img').style.visibility === 'visible'")
                choice = pm.evaluate("i => window.__v5.trials2[i].true_polarity", i)
                pm.tap("#b_bump" if choice == "bump" else "#b_dent")
                pm.wait_for_function("i => window.__v5.p2Data.trials.length === i + 1", arg=i)
                if i < 2:
                    pm.wait_for_function("() => document.querySelector('#p2_img').style.visibility === 'hidden'")
                if pm.locator("#p_break2").is_visible():
                    pm.tap("#b_break2")
            pm.wait_for_selector("#deb_tile_p1", state="visible")
            assert pm.evaluate("() => window.__v5.testModeSkippedPosts.map(p => p.formName)") == FORM_NAMES
            assert not posts, f"Unexpected submissions: {posts}"
            assert not errs_m, f"Mobile errors: {errs_m}"
            ctx_m.close()

            browser.close()
    finally:
        httpd.shutdown()

    # Build clean 4-panel composite for paper supplement & website (replacing placeholder!)
    print("\n=== Building real Survey v5 composite figure ===")
    panels = [
        (OUT_DIR / "part1_corridor_desktop.png", "A. Part 1: 4 Corridors (Shadow Off vs On)"),
        (OUT_DIR / "part2_instr_desktop.png", "B. Part 2: Mandatory Instructions & Examples"),
        (OUT_DIR / "part2_trial_desktop.png", "C. Part 2: Overhead & Upright Angled Footprints"),
        (OUT_DIR / "debrief_demo_desktop_top.png", "D. Personal Debrief (Brunswik, Thouless & Models)"),
    ]
    pw, ph = 640, 400
    pad, hdr = 18, 36
    canvas = Image.new("RGB", (pw * 2 + pad * 3, ph * 2 + hdr * 2 + pad * 3), (248, 250, 252))
    draw = ImageDraw.Draw(canvas)
    for idx, (ppath, title) in enumerate(panels):
        r, c = divmod(idx, 2)
        x0 = pad + c * (pw + pad)
        y0 = pad + r * (ph + hdr + pad)
        draw.text((x0 + 4, y0 + 8), title, fill=(15, 23, 42))
        im = Image.open(ppath).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0, y0 + hdr))
        draw.rectangle([x0, y0 + hdr, x0 + pw, y0 + hdr + ph], outline=(203, 213, 225), width=2)

    composite_targets = [OUT_DIR / "survey_v5_composite.png"]
    if os.environ.get("UPDATE_SITE_AND_PAPER_COMPOSITE") == "1":
        composite_targets.extend([
            ROOT / "cv8505_paper_repo" / "figures" / "fig_supp_survey.png",
            ROOT / "cv8505_project_website" / "img" / "figures" / "survey_screens.png",
        ])
    for dst in composite_targets:
        canvas.save(dst, optimize=True)
        print(f"  Saved {dst} ({dst.stat().st_size // 1024} KB)")

    print("\nALL SURVEY V5 PLAYWRIGHT E2E + NUMERICAL PARITY CHECKS PASSED (1440px & 390px)!")


if __name__ == "__main__":
    main()
