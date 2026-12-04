/* SHADE Visual Perception Study v5 - Debrief, Synthetic Demo & Results Card
 * Read-only model numbers come strictly from window.MODEL_BENCHMARKS_V5 (copied from
 * cv8508-perceptual-priors/results/survey_v5_model_benchmarks.json).
 * Displays ONLY this participant's own data plus AI model benchmarks. Never includes participant name.
 */
(function () {
  'use strict';

  const COLORS = {
    off: '#2563eb',
    offSoft: '#dbeafe',
    on: '#ea580c',
    onSoft: '#ffedd5',
    aiDark: '#475569',
    aiLight: '#94a3b8',
    truth: '#15803d',
    ink: '#1e293b',
    muted: '#526071',
    grid: '#e2e8f0'
  };

  function gmean(arr) {
    if (!arr || !arr.length) return NaN;
    let sum = 0;
    for (let i = 0; i < arr.length; i++) sum += Math.log(arr[i]);
    return Math.exp(sum / arr.length);
  }

  function brunswikPct(r, rGt) {
    return ((r - 1.0) / (rGt - 1.0)) * 100.0;
  }

  function thoulessRatio(r, rGt) {
    return Math.log(r) / Math.log(rGt);
  }

  function rInt(x) {
    return Number.isFinite(x) ? Math.round(x) : 0;
  }

  function fmtPct(x) {
    return Number.isFinite(x) ? (Math.round(x) + '%') : 'N/A';
  }

  function fmtDec1(x) {
    return Number.isFinite(x) ? x.toFixed(1) : 'N/A';
  }

  function fmtDec2(x) {
    return Number.isFinite(x) ? x.toFixed(2) : 'N/A';
  }

  function fmtDeg(x) {
    if (!Number.isFinite(x)) return 'N/A';
    const v = Math.round(x * 10) / 10;
    return (v > 0 ? '+' : '') + v.toFixed(1) + ' deg';
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function capFirst(s) {
    return s ? s.charAt(0).toUpperCase() + s.slice(1) : '';
  }

  // Deterministic synthetic session strictly for ?debrief_demo=1 (never real participant data)
  function buildSyntheticDemoSession(design) {
    const D1 = design.part1;
    const D2 = design.part2;
    const R_GT = D1.R_GT;

    // Synthetic human profile (% of truth targets per corridor and condition)
    const targetPct = {
      '01_oak_parquet_gallery|shadow_off': 38,
      '01_oak_parquet_gallery|shadow_on': 54,
      '02_travertine_courtyard|shadow_off': 24,
      '02_travertine_courtyard|shadow_on': 48,
      '04_polished_terrazzo_hall|shadow_off': 30,
      '04_polished_terrazzo_hall|shadow_on': 50,
      '05_industrial_concrete_loft|shadow_off': 20,
      '05_industrial_concrete_loft|shadow_on': 44
    };
    const p1Trials = [];
    let idx = 0;
    let sidx = 1;

    D1.practice.forEach((c, i) => {
      const sf = Number((c.far_scale * (i === 0 ? 1.15 : 1.32)).toFixed(5));
      p1Trials.push({
        idx: idx++, scored_idx: null, trial_key: c.trial_key,
        corridor_id: c.corridor_id, corridor_short: c.corridor_short, corridor_label: c.corridor_label,
        condition: c.condition, rep: c.rep, bg: c.bg,
        practice: true, is_catch: false, far_scale: c.far_scale,
        start_side: c.start_side_assigned, s_start: Number((c.far_scale * (c.start_side_assigned === 'above' ? 1.34 : 0.74)).toFixed(4)),
        s_final: sf, pse: Number((sf / c.far_scale).toFixed(5)), catch_failed: false, n_keys: 9, rt_ms: 4200
      });
    });

    D1.conditions.forEach((c, i) => {
      const key = c.corridor_id + '|' + c.condition;
      const baseR = 1.0 + (targetPct[key] / 100.0) * (R_GT - 1.0);
      const jitter = c.rep === 1 ? 1.02 : 0.98;
      const pse = baseR * jitter;
      const sf = Number((c.far_scale * pse).toFixed(5));
      const side = c.start_side_assigned;
      p1Trials.push({
        idx: idx++, scored_idx: sidx++, trial_key: c.trial_key,
        corridor_id: c.corridor_id, corridor_short: c.corridor_short, corridor_label: c.corridor_label,
        condition: c.condition, rep: c.rep, bg: c.bg,
        practice: false, is_catch: false, far_scale: c.far_scale,
        start_side: side, s_start: Number((c.far_scale * (side === 'above' ? 1.36 : 0.72)).toFixed(4)),
        s_final: sf, pse: Number((sf / c.far_scale).toFixed(5)), catch_failed: false, n_keys: 11, rt_ms: 4800
      });
    });

    const catchMults = [1.02, 0.98, 1.03];
    D1.catch.forEach((c, i) => {
      const sf = Number((c.far_scale * catchMults[i]).toFixed(5));
      const pse = sf / c.far_scale;
      const fail = Math.abs(Math.log(pse)) > D1.catch_fail_log_tol;
      p1Trials.push({
        idx: idx++, scored_idx: sidx++, trial_key: c.trial_key,
        corridor_id: c.corridor_id, corridor_short: c.corridor_short, corridor_label: c.corridor_label,
        condition: c.condition, rep: c.rep, bg: c.bg,
        practice: false, is_catch: true, far_scale: c.far_scale,
        start_side: c.start_side_assigned, s_start: Number((c.far_scale * (c.start_side_assigned === 'above' ? 1.30 : 0.75)).toFixed(4)),
        s_final: sf, pse: Number(pse.toFixed(5)), catch_failed: fail, n_keys: 8, rt_ms: 3400
      });
    });

    const p1Data = {
      meta: {
        participant_id: 'DEMO_V5_01',
        version: D1.version,
        seed: 20261204,
        instr: 'apparent',
        calibration_status: 'done',
        calibration_slider_moved: true,
        px_per_mm: 3.7734,
        default_px_per_mm: 3.7734,
        stim_mm_requested: 160,
        stim_css_px: 604,
        stim_mm_actual: 160,
        viewing_distance_cm: 57,
        screen: [1440, 900],
        window: [1440, 900],
        dpr: 2,
        ua: 'SyntheticDemoV5/1.0',
        started: '2026-12-04T12:00:00.000Z',
        finished: '2026-12-04T12:05:15.000Z',
        R_GT: R_GT
      },
      demographics: { device_type: 'laptop', normal_or_corrected_vision: 'yes', age_range: '25-34' },
      catch_summary: { n_catch: 3, n_failed: 0, flagged: false },
      trials: p1Trials
    };

    // Part 2 synthetic human profile:
    // - Overhead top/bottom (6 pairs): strong light-from-above bias (bright at 0 deg -> 5/6 bump, bright at 180 deg -> 1/6 bump; 5/6 pairs flip)
    // - Overhead left/right (4 pairs): slight left-of-top bias (bright at 270 deg -> 3/4 bump, bright at 90 deg -> 1/4 bump; 2/4 pairs flip)
    // - Upright angled front/back (6 pairs): strong perspective rescue (only 1/6 pair flips)
    const camATopDent = new Set(['V5R009']); // one bright_dir=180 kept as bump? wait: check V5R ids below
    const p2Trials = [];
    let p2i = 0;
    let p2s = 1;

    D2.practice.forEach(t => {
      p2Trials.push({
        idx: p2i++, scored_idx: null,
        trial_id: t.trial_id, pair_id: t.pair_id, subset: t.subset, scene_id: t.scene_id,
        material: t.material, shape: t.shape, camera: t.camera,
        az_deg: t.az_deg, rot_deg: t.rot_deg, eff_light_az: t.eff_light_az,
        bright_dir_deg: t.bright_dir_deg, true_polarity: t.true_polarity,
        is_practice: true, is_catch: false, response: t.true_polarity, correct: true, rt_ms: 1750
      });
    });

    // Deterministic human-like choices on the 32 main trials
    const camBFlipPairs = new Set(['S20_mud_footprint_L_dent__camB__upright_fb']);
    const camATopBotNoFlip = new Set(['S31_snow_footprint_L_bump__camA__az000']);
    const camALrBump270 = new Set(['V5R013', 'V5R014', 'V5R017']);
    const camALrBump90 = new Set(['V5R012']);

    D2.trials.forEach(t => {
      let resp;
      if (t.subset === 'camA_topbot') {
        if (camATopBotNoFlip.has(t.pair_id)) {
          resp = t.true_polarity;
        } else {
          resp = (t.bright_dir_deg === 0) ? 'bump' : 'dent';
        }
      } else if (t.subset === 'camA_leftright') {
        if (t.bright_dir_deg === 270) resp = camALrBump270.has(t.trial_id) ? 'bump' : 'dent';
        else resp = camALrBump90.has(t.trial_id) ? 'bump' : 'dent';
      } else {
        // camB_frontback (upright angled)
        if (camBFlipPairs.has(t.pair_id) && t.az_deg === 180) {
          resp = (t.true_polarity === 'bump') ? 'dent' : 'bump';
        } else {
          resp = t.true_polarity;
        }
      }
      const ok = (resp === t.true_polarity);
      p2Trials.push({
        idx: p2i++, scored_idx: p2s++,
        trial_id: t.trial_id, pair_id: t.pair_id, subset: t.subset, scene_id: t.scene_id,
        material: t.material, shape: t.shape, camera: t.camera,
        az_deg: t.az_deg, rot_deg: t.rot_deg, eff_light_az: t.eff_light_az,
        bright_dir_deg: t.bright_dir_deg, true_polarity: t.true_polarity,
        is_practice: false, is_catch: false, response: resp, correct: ok, rt_ms: t.subset === 'camB_frontback' ? 1480 : 1960
      });
    });

    D2.catch.forEach(t => {
      p2Trials.push({
        idx: p2i++, scored_idx: p2s++,
        trial_id: t.trial_id, pair_id: t.pair_id, subset: t.subset, scene_id: t.scene_id,
        material: t.material, shape: t.shape, camera: t.camera,
        az_deg: t.az_deg, rot_deg: t.rot_deg, eff_light_az: t.eff_light_az,
        bright_dir_deg: t.bright_dir_deg, true_polarity: t.true_polarity,
        is_practice: false, is_catch: true, response: t.true_polarity, correct: true, rt_ms: 1120
      });
    });

    const p2Data = {
      meta: {
        participant_id: 'DEMO_V5_01',
        version: D2.version,
        seed: 20261204,
        instr_repeated: false,
        started: '2026-12-04T12:05:30.000Z',
        finished: '2026-12-04T12:08:10.000Z'
      },
      catch_summary: { n_catch: 2, n_failed: 0, flagged: false },
      trials: p2Trials
    };

    return { p1Data, p2Data };
  }

  // Exact independent statistics used across all debrief sections and PNG summary card
  function computeMetrics(p1Data, p2Data, design, bench) {
    const R_GT = Number(p1Data && p1Data.meta && p1Data.meta.R_GT) || (design ? design.part1.R_GT : 1.901);
    const p1All = (p1Data && p1Data.trials) ? p1Data.trials : [];
    const p1Main = p1All.filter(t => !t.practice && !t.is_catch && (t.s_final / t.far_scale) > 0);
    const p1Catch = p1All.filter(t => t.is_catch);

    const corridorsList = (design && design.part1 && design.part1.corridors) ? design.part1.corridors : [];
    const p1Corridors = corridorsList.map(c => {
      const offRs = p1Main.filter(t => t.corridor_id === c.id && t.condition === 'shadow_off').map(t => t.s_final / t.far_scale);
      const onRs = p1Main.filter(t => t.corridor_id === c.id && t.condition === 'shadow_on').map(t => t.s_final / t.far_scale);
      const rOff = gmean(offRs);
      const rOn = gmean(onRs);
      const offPct = Number.isFinite(rOff) ? brunswikPct(rOff, R_GT) : NaN;
      const onPct = Number.isFinite(rOn) ? brunswikPct(rOn, R_GT) : NaN;
      const offTh = Number.isFinite(rOff) ? thoulessRatio(rOff, R_GT) : NaN;
      const onTh = Number.isFinite(rOn) ? thoulessRatio(rOn, R_GT) : NaN;
      return {
        id: c.id, short: c.short, label: c.label, desc: c.desc,
        thumb_off: c.thumb_off, thumb_on: c.thumb_on,
        n_off: offRs.length, n_on: onRs.length,
        R_off: rOff, R_on: rOn,
        pct_off: offPct, pct_on: onPct,
        thouless_off: offTh, thouless_on: onTh,
        delta_pct: (Number.isFinite(onPct) && Number.isFinite(offPct)) ? (onPct - offPct) : NaN,
        delta_thouless: (Number.isFinite(onTh) && Number.isFinite(offTh)) ? (onTh - offTh) : NaN
      };
    });

    const allOffRs = p1Main.filter(t => t.condition === 'shadow_off').map(t => t.s_final / t.far_scale);
    const allOnRs = p1Main.filter(t => t.condition === 'shadow_on').map(t => t.s_final / t.far_scale);
    const meanROff = gmean(allOffRs);
    const meanROn = gmean(allOnRs);
    const meanPctOff = Number.isFinite(meanROff) ? brunswikPct(meanROff, R_GT) : NaN;
    const meanPctOn = Number.isFinite(meanROn) ? brunswikPct(meanROn, R_GT) : NaN;
    const meanThOff = Number.isFinite(meanROff) ? thoulessRatio(meanROff, R_GT) : NaN;
    const meanThOn = Number.isFinite(meanROn) ? thoulessRatio(meanROn, R_GT) : NaN;

    const validCorrs = p1Corridors.filter(c => Number.isFinite(c.delta_pct));
    const nShadowInc = validCorrs.filter(c => c.pct_on > c.pct_off).length;

    const p1CatchOrder = ['catch|neutral_eq', 'catch|neutral_big', 'catch|neutral_small'];
    const p1CatchLabels = {
      'catch|neutral_eq': 'Neutral grey: equal size (1.00x)',
      'catch|neutral_big': 'Neutral grey: upper sphere bigger (1.35x)',
      'catch|neutral_small': 'Neutral grey: upper sphere smaller (0.72x)'
    };
    const p1CatchRows = p1Catch.slice().sort((a, b) => p1CatchOrder.indexOf(a.trial_key) - p1CatchOrder.indexOf(b.trial_key)).map(t => ({
      trial_key: t.trial_key,
      label: p1CatchLabels[t.trial_key] || t.corridor_label || t.trial_key,
      far_scale: t.far_scale,
      s_final: t.s_final,
      pse: t.s_final / t.far_scale,
      passed: !t.catch_failed
    }));
    const p1CatchPassed = p1CatchRows.filter(c => c.passed).length;

    // Part 2 metrics (32 main trials: 20 overhead + 12 upright angled)
    const p2All = (p2Data && p2Data.trials) ? p2Data.trials : [];
    const p2Main = p2All.filter(t => !t.is_practice && !t.is_catch);
    const p2Catch = p2All.filter(t => t.is_catch);
    const p2CatchPassed = p2Catch.filter(t => t.correct).length;

    const fileByTrialId = {};
    if (design && design.part2 && design.part2.trials) {
      design.part2.trials.forEach(t => { fileByTrialId[t.trial_id] = t.file; });
    }

    // Overhead bump-answer share per cardinal bright-side direction (0, 90, 180, 270)
    const overheadTrials = p2Main.filter(t => t.camera === 'camA_nadir');
    const dirOrder = [0, 90, 180, 270];
    const dirNames = {
      0: 'Top (0 deg)',
      90: 'Right (90 deg)',
      180: 'Bottom (180 deg)',
      270: 'Left (270 deg)'
    };
    const bumpShare = {};
    const bumpCounts = {};
    dirOrder.forEach(d => {
      const sub = overheadTrials.filter(t => Number(t.bright_dir_deg) === d);
      const nb = sub.filter(t => t.response === 'bump').length;
      bumpShare[String(d)] = sub.length ? (nb / sub.length) : NaN;
      bumpCounts[String(d)] = { bump: nb, total: sub.length, pct: sub.length ? (100.0 * nb / sub.length) : NaN, label: dirNames[d] };
    });

    // Preferred light direction phi0 via circular mean of cardinal bump shares
    const s0 = Number.isFinite(bumpShare['0']) ? bumpShare['0'] : 0;
    const s90 = Number.isFinite(bumpShare['90']) ? bumpShare['90'] : 0;
    const s180 = Number.isFinite(bumpShare['180']) ? bumpShare['180'] : 0;
    const s270 = Number.isFinite(bumpShare['270']) ? bumpShare['270'] : 0;
    const vx = s0 - s180;
    const vy = s90 - s270;
    const phi0Deg = (Math.hypot(vx, vy) > 1e-9) ? (Math.atan2(vy, vx) * 180.0 / Math.PI) : NaN;

    // Pair flip metrics: overhead top/bottom (6), overhead left/right (4), upright angled front/back (6)
    const pairMap = {};
    p2Main.forEach(t => {
      if (!pairMap[t.pair_id]) {
        pairMap[t.pair_id] = {
          pair_id: t.pair_id, subset: t.subset, camera: t.camera,
          scene_id: t.scene_id, material: t.material, shape: t.shape, true_polarity: t.true_polarity,
          items: []
        };
      }
      pairMap[t.pair_id].items.push(Object.assign({ file: t.file || fileByTrialId[t.trial_id] || '' }, t));
    });

    const pairs = Object.values(pairMap).filter(p => p.items.length === 2).map(p => {
      let a, b;
      if (p.camera === 'camA_nadir') {
        a = p.items.find(x => Number(x.rot_deg) === 0) || p.items[0];
        b = p.items.find(x => Number(x.rot_deg) === 180) || p.items[1];
      } else {
        a = p.items.find(x => Number(x.az_deg) === 0) || p.items[0];
        b = p.items.find(x => Number(x.az_deg) === 180) || p.items[1];
      }
      p.a = a;
      p.b = b;
      p.flipped = (a.response !== b.response);
      return p;
    });

    const camATbPairs = pairs.filter(p => p.subset === 'camA_topbot');
    const camALrPairs = pairs.filter(p => p.subset === 'camA_leftright');
    const camAAllPairs = pairs.filter(p => p.camera === 'camA_nadir');
    const camBPairs = pairs.filter(p => p.subset === 'camB_frontback');

    const camATbFlips = camATbPairs.filter(p => p.flipped).length;
    const camALrFlips = camALrPairs.filter(p => p.flipped).length;
    const camAAllFlips = camAAllPairs.filter(p => p.flipped).length;
    const camBFlips = camBPairs.filter(p => p.flipped).length;

    const camATbFlipPct = camATbPairs.length ? (100.0 * camATbFlips / camATbPairs.length) : NaN;
    const camAAllFlipPct = camAAllPairs.length ? (100.0 * camAAllFlips / camAAllPairs.length) : NaN;
    const camBFlipPct = camBPairs.length ? (100.0 * camBFlips / camBPairs.length) : NaN;

    const showcaseCamA = camATbPairs.find(p => p.flipped) || camATbPairs[0] || null;
    const showcaseCamB = camBPairs.find(p => !p.flipped) || camBPairs[0] || null;
    const p2ThumbTrial = p2Main.find(t => t.camera === 'camB_oblique' && Number(t.az_deg) === 0) || p2Main[0] || null;
    const p2ThumbFile = p2ThumbTrial ? (p2ThumbTrial.file || fileByTrialId[p2ThumbTrial.trial_id] || '') : '';

    return {
      participant_id: (p1Data && p1Data.meta && p1Data.meta.participant_id) || 'UNKNOWN',
      R_GT,
      counts: {
        p1_total: p1All.length,
        p1_main: p1Main.length,
        p2_total: p2All.length,
        p2_main: p2Main.length,
        p2_scored_and_catch: p2All.filter(t => !t.is_practice).length
      },
      checks: {
        p1_passed: p1CatchPassed,
        p1_total: p1CatchRows.length,
        p2_passed: p2CatchPassed,
        p2_total: p2Catch.length,
        total_passed: p1CatchPassed + p2CatchPassed,
        total_checks: p1CatchRows.length + p2Catch.length
      },
      p1: {
        corridors: p1Corridors,
        R_off: meanROff,
        R_on: meanROn,
        pct_off: meanPctOff,
        pct_on: meanPctOn,
        thouless_off: meanThOff,
        thouless_on: meanThOn,
        delta_pct: (Number.isFinite(meanPctOn) && Number.isFinite(meanPctOff)) ? (meanPctOn - meanPctOff) : NaN,
        delta_thouless: (Number.isFinite(meanThOn) && Number.isFinite(meanThOff)) ? (meanThOn - meanThOff) : NaN,
        n_shadow_increased: nShadowInc,
        n_corridors_valid: validCorrs.length,
        catch_rows: p1CatchRows
      },
      p2: {
        bump_share: bumpShare,
        bump_counts: bumpCounts,
        phi0_deg: phi0Deg,
        camA_tb_flips: camATbFlips, camA_tb_pairs: camATbPairs.length, camA_tb_flip_pct: camATbFlipPct,
        camA_lr_flips: camALrFlips, camA_lr_pairs: camALrPairs.length,
        camA_all_flips: camAAllFlips, camA_all_pairs: camAAllPairs.length, camA_all_flip_pct: camAAllFlipPct,
        camB_flips: camBFlips, camB_pairs: camBPairs.length, camB_flip_pct: camBFlipPct,
        showcase_camA: showcaseCamA,
        showcase_camB: showcaseCamB,
        thumb_file: p2ThumbFile
      },
      bench: bench || null
    };
  }

  function buildPart1Insights(m) {
    const out = [];
    if (Number.isFinite(m.p1.pct_off) && Number.isFinite(m.p1.pct_on)) {
      const diff = m.p1.delta_pct;
      if (diff >= 5) {
        out.push('Across the 4 corridors, turning the contact shadow on increased the depth you saw from ' + rInt(m.p1.pct_off) + '% of truth (Thouless ' + fmtDec2(m.p1.thouless_off) + ') to ' + rInt(m.p1.pct_on) + '% of truth (Thouless ' + fmtDec2(m.p1.thouless_on) + '), raising your score in ' + m.p1.n_shadow_increased + ' of ' + m.p1.n_corridors_valid + ' rooms.');
      } else if (diff <= -5) {
        out.push('Across the 4 corridors, your shadow off score (' + rInt(m.p1.pct_off) + '%, Thouless ' + fmtDec2(m.p1.thouless_off) + ') was slightly higher than your shadow on score (' + rInt(m.p1.pct_on) + '%, Thouless ' + fmtDec2(m.p1.thouless_on) + ').');
      } else {
        out.push('Across the 4 corridors, your shadow off score (' + rInt(m.p1.pct_off) + '%, Thouless ' + fmtDec2(m.p1.thouless_off) + ') and shadow on score (' + rInt(m.p1.pct_on) + '%, Thouless ' + fmtDec2(m.p1.thouless_on) + ') were closely matched.');
      }
    }
    out.push('Partial depth scaling in pictures is expected because the screen itself is flat and your eyes also sense the flat surface.');
    return out;
  }

  function buildPart2Insights(m) {
    const out = [];
    const topP = rInt(m.p2.bump_counts['0'].pct);
    const botP = rInt(m.p2.bump_counts['180'].pct);
    if (topP - botP >= 25) {
      out.push('In overhead photos, you called shapes a bump ' + topP + '% of the time when the bright side sat on top, versus ' + botP + '% when the bright side sat on the bottom. That gap is the light-from-above assumption in action.');
    } else {
      out.push('In overhead photos, your bump-answer share was ' + topP + '% with the bright side on top and ' + botP + '% with the bright side on the bottom.');
    }
    if (Number.isFinite(m.p2.phi0_deg)) {
      out.push('Your estimated preferred light direction is ' + fmtDeg(m.p2.phi0_deg) + ' (0 deg is straight overhead; small negative angles lean slightly to the upper left).');
    }
    const fA = rInt(m.p2.camA_tb_flip_pct);
    const fB = rInt(m.p2.camB_flip_pct);
    if (fA - fB >= 15) {
      out.push('Viewing the ground from an upright angle helped: your answer flipped on ' + m.p2.camB_flips + ' of ' + m.p2.camB_pairs + ' upright angled pairs (' + fB + '%) compared to ' + m.p2.camA_tb_flips + ' of ' + m.p2.camA_tb_pairs + ' overhead pairs (' + fA + '%).');
    } else {
      out.push('Your flip rate was ' + fA + '% (' + m.p2.camA_tb_flips + ' of ' + m.p2.camA_tb_pairs + ') on overhead top/bottom pairs and ' + fB + '% (' + m.p2.camB_flips + ' of ' + m.p2.camB_pairs + ') on upright angled front-vs-behind pairs.');
    }
    out.push('On the 2 easy crater check photos, you passed ' + m.checks.p2_passed + ' of ' + m.checks.p2_total + '.');
    return out;
  }

  function buildComparisonInsights(m) {
    if (!m.bench) return [];
    const out = [];
    const ai1 = m.bench.part1.mean_6models;
    const ai2 = m.bench.part2.passing_mean;

    if (Number.isFinite(m.p1.pct_on)) {
      const gapOn = ai1.pct_of_truth_shadow_on - m.p1.pct_on;
      if (gapOn > 10) {
        out.push('With shadows on across the 4 corridors, the 6 depth models reached ' + rInt(ai1.pct_of_truth_shadow_on) + '% of truth (Thouless ' + fmtDec2(ai1.thouless_shadow_on) + '), much closer to full 3D geometry than your ' + rInt(m.p1.pct_on) + '% (Thouless ' + fmtDec2(m.p1.thouless_on) + ').');
      } else if (Math.abs(gapOn) <= 10) {
        out.push('With shadows on across the 4 corridors, your score (' + rInt(m.p1.pct_on) + '%, Thouless ' + fmtDec2(m.p1.thouless_on) + ') closely matched the 6-model average (' + rInt(ai1.pct_of_truth_shadow_on) + '%, Thouless ' + fmtDec2(ai1.thouless_shadow_on) + ').');
      } else {
        out.push('With shadows on across the 4 corridors, you saw even more depth (' + rInt(m.p1.pct_on) + '%) than the 6-model average (' + rInt(ai1.pct_of_truth_shadow_on) + '%).');
      }
    }
    if (Number.isFinite(m.p1.delta_pct)) {
      const aiBoost = ai1.pct_of_truth_shadow_on - ai1.pct_of_truth_shadow_off;
      out.push('Switching shadows on boosted the 6 models by +' + rInt(aiBoost) + ' percentage points on average (from ' + rInt(ai1.pct_of_truth_shadow_off) + '% to ' + rInt(ai1.pct_of_truth_shadow_on) + '%), compared to ' + (m.p1.delta_pct >= 0 ? '+' : '') + rInt(m.p1.delta_pct) + ' percentage points for you.');
    }

    const aiTop = Math.round(ai2.bump_share_4dir['0'] * 100);
    const aiBot = Math.round(ai2.bump_share_4dir['180'] * 100);
    const aiFlipA = Math.round(ai2.camA_topbot_flip * 100);
    const aiFlipB = Math.round(ai2.camB_frontback_flip * 100);
    out.push('On the exact same 32 Part 2 photos, the ' + ai2.n_passing + ' sphere-passing AI models called top-lit shapes a bump ' + aiTop + '% of the time versus ' + aiBot + '% when lit from the bottom, and flipped ' + aiFlipA + '% of overhead pairs versus ' + aiFlipB + '% of upright angled pairs.');
    return out;
  }

  function buildCorridorDiagramSvg() {
    return (
      '<svg class="svg-diagram" viewBox="0 0 720 235" role="img" aria-label="Side view of the 3D corridor showing why two equal screen sizes imply a larger far ball">' +
      '<defs>' +
      '  <linearGradient id="floorGrad" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#e2e8f0"/><stop offset="100%" stop-color="#cbd5e1"/></linearGradient>' +
      '  <radialGradient id="ballGrad" cx="35%" cy="30%" r="70%"><stop offset="0%" stop-color="#f8fafc"/><stop offset="65%" stop-color="#94a3b8"/><stop offset="100%" stop-color="#475569"/></radialGradient>' +
      '</defs>' +
      '<rect x="0" y="0" width="720" height="235" rx="12" fill="#f8fafc" stroke="#dbe3ee"/>' +
      '<rect x="195" y="178" width="490" height="16" rx="3" fill="url(#floorGrad)"/>' +
      '<line x1="195" y1="178" x2="685" y2="178" stroke="#64748b" stroke-width="2"/>' +
      '<text x="488" y="190" text-anchor="middle" font-size="10.5" fill="#475569" font-weight="700">Corridor floor (3D scene)</text>' +
      '<circle cx="48" cy="116" r="14" fill="#ffffff" stroke="#1e293b" stroke-width="2.2"/>' +
      '<circle cx="53" cy="116" r="5.5" fill="#2563eb"/>' +
      '<text x="48" y="147" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">Your eye</text>' +
      '<line x1="185" y1="32" x2="185" y2="196" stroke="#2563eb" stroke-width="3"/>' +
      '<text x="185" y="22" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">Flat screen</text>' +
      '<polygon points="48,116 365,134 365,176" fill="#2563eb" fill-opacity="0.10"/>' +
      '<line x1="48" y1="116" x2="365" y2="134" stroke="#2563eb" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<line x1="48" y1="116" x2="365" y2="176" stroke="#2563eb" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<polygon points="48,116 610,92 610,174" fill="#ea580c" fill-opacity="0.10"/>' +
      '<line x1="48" y1="116" x2="610" y2="92" stroke="#ea580c" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<line x1="48" y1="116" x2="610" y2="174" stroke="#ea580c" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<rect x="180" y="106" width="10" height="19" rx="2" fill="#ea580c"/>' +
      '<rect x="180" y="128" width="10" height="19" rx="2" fill="#2563eb"/>' +
      '<rect x="86" y="54" width="90" height="34" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>' +
      '<text x="131" y="68" text-anchor="middle" font-size="10.5" font-weight="700" fill="#c2410c">Equal size</text>' +
      '<text x="131" y="82" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1d4ed8">on screen</text>' +
      '<line x1="176" y1="74" x2="184" y2="104" stroke="#94a3b8" stroke-width="1"/>' +
      '<ellipse cx="365" cy="178" rx="22" ry="4.5" fill="#1e293b" fill-opacity="0.45"/>' +
      '<ellipse cx="610" cy="178" rx="40" ry="6" fill="#1e293b" fill-opacity="0.45"/>' +
      '<circle cx="365" cy="154" r="22" fill="url(#ballGrad)" stroke="#334155" stroke-width="1.5"/>' +
      '<text x="365" y="118" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">Near ball</text>' +
      '<text x="365" y="216" text-anchor="middle" font-size="11.5" fill="#2563eb" font-weight="700">3.28 m away</text>' +
      '<circle cx="610" cy="134" r="42" fill="url(#ballGrad)" stroke="#334155" stroke-width="1.5"/>' +
      '<text x="610" y="72" text-anchor="middle" font-size="12" font-weight="700" fill="#1e293b">Far ball (1.90x farther)</text>' +
      '<text x="610" y="85" text-anchor="middle" font-size="11" fill="#526071">Must be 1.90x wider in 3D</text>' +
      '<text x="610" y="216" text-anchor="middle" font-size="11.5" fill="#ea580c" font-weight="700">6.24 m away (1.90x)</text>' +
      '<line x1="365" y1="201" x2="610" y2="201" stroke="#15803d" stroke-width="1.6" stroke-dasharray="4 3"/>' +
      '</svg>'
    );
  }

  function buildPart1ChartHtml(m, includeModels) {
    const aiMean = (includeModels && m.bench) ? m.bench.part1.mean_6models : null;
    const rows = [
      {
        id: 'OVERALL',
        label: '4-Corridor Average',
        desc: 'Geometric mean across all 4 rooms',
        thumb: m.p1.corridors[0] ? m.p1.corridors[0].thumb_on : '',
        pct_off: m.p1.pct_off, pct_on: m.p1.pct_on,
        th_off: m.p1.thouless_off, th_on: m.p1.thouless_on,
        ai_off: aiMean ? aiMean.pct_of_truth_shadow_off : NaN,
        ai_on: aiMean ? aiMean.pct_of_truth_shadow_on : NaN,
        ai_th_off: aiMean ? aiMean.thouless_shadow_off : NaN,
        ai_th_on: aiMean ? aiMean.thouless_shadow_on : NaN,
        isOverall: true
      }
    ].concat(m.p1.corridors.map(c => {
      const aic = (aiMean && aiMean.by_corridor && aiMean.by_corridor[c.id]) ? aiMean.by_corridor[c.id] : null;
      return {
        id: c.id, label: c.label, desc: c.desc, thumb: c.thumb_on,
        pct_off: c.pct_off, pct_on: c.pct_on,
        th_off: c.thouless_off, th_on: c.thouless_on,
        ai_off: aic ? aic.pct_of_truth_shadow_off : NaN,
        ai_on: aic ? aic.pct_of_truth_shadow_on : NaN,
        ai_th_off: aic ? aic.thouless_shadow_off : NaN,
        ai_th_on: aic ? aic.thouless_shadow_on : NaN,
        isOverall: false
      };
    }));

    const allVals = [0, 100];
    rows.forEach(r => {
      [r.pct_off, r.pct_on, r.ai_off, r.ai_on].forEach(v => { if (Number.isFinite(v)) allVals.push(v); });
    });
    const minX = Math.min(-20, Math.floor((Math.min.apply(null, allVals) - 8) / 10) * 10);
    const maxX = Math.max(120, Math.ceil((Math.max.apply(null, allVals) + 14) / 10) * 10);
    const span = maxX - minX;
    const toPct = v => ((v - minX) / span) * 100;

    function renderBarSvg(bars, svgHeight) {
      const W = 440;
      const xOf = v => ((v - minX) / span) * W;
      const x0 = xOf(0);
      let svg = '<svg class="bar-svg" viewBox="0 0 ' + W + ' ' + svgHeight + '" preserveAspectRatio="none">';
      svg += '<defs><pattern id="aiHatchV5" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#cbd5e1"/><line x1="0" y1="0" x2="0" y2="6" stroke="#64748b" stroke-width="2.2"/></pattern></defs>';
      [0, 25, 50, 75, 100].forEach(tk => {
        if (tk < minX || tk > maxX) return;
        const xt = xOf(tk);
        if (tk === 100) svg += '<line x1="' + xt.toFixed(1) + '" y1="0" x2="' + xt.toFixed(1) + '" y2="' + svgHeight + '" stroke="' + COLORS.truth + '" stroke-width="2" stroke-dasharray="5 4"/>';
        else if (tk === 0) svg += '<line x1="' + xt.toFixed(1) + '" y1="0" x2="' + xt.toFixed(1) + '" y2="' + svgHeight + '" stroke="#94a3b8" stroke-width="1.5"/>';
        else svg += '<line x1="' + xt.toFixed(1) + '" y1="0" x2="' + xt.toFixed(1) + '" y2="' + svgHeight + '" stroke="#e2e8f0" stroke-width="1"/>';
      });
      bars.forEach(r => {
        const val = Number.isFinite(r.val) ? r.val : 0;
        const rVal = Math.round(val) === 0 ? 0 : Math.round(val);
        const xv = xOf(val);
        const bx = Math.min(x0, xv);
        const bw = Math.max(2, Math.abs(xv - x0));
        svg += '<rect x="' + bx.toFixed(1) + '" y="' + r.y + '" width="' + bw.toFixed(1) + '" height="' + r.h + '" rx="3" fill="' + r.fill + '"' + (r.stroke ? ' stroke="' + r.stroke + '" stroke-width="1"' : '') + '/>';
        const onRight = rVal >= 0;
        const tx = onRight ? Math.min(W - 88, bx + bw + 5) : Math.max(4, bx - 80);
        svg += '<text x="' + tx.toFixed(1) + '" y="' + (r.y + r.h - 2) + '" font-size="10.5" font-weight="700" fill="' + r.textCol + '">' + r.lbl + '</text>';
      });
      svg += '</svg>';
      return svg;
    }

    const legendItems = [
      '<span class="leg-item"><span class="swatch" style="background:' + COLORS.off + '"></span>You, shadow off</span>',
      '<span class="leg-item"><span class="swatch" style="background:' + COLORS.on + '"></span>You, shadow on</span>'
    ];
    if (aiMean) {
      legendItems.push('<span class="leg-item"><span class="swatch swatch-hatch"></span>AI avg (6 models), shadow off</span>');
      legendItems.push('<span class="leg-item"><span class="swatch" style="background:' + COLORS.aiDark + '"></span>AI avg (6 models), shadow on</span>');
    }
    legendItems.push('<span class="leg-item"><span class="swatch-line"></span>100% true 3D depth (R_GT = 1.901)</span>');

    let html = '<div class="chart-legend">' + legendItems.join('') + '</div>';
    html += '<div class="p1-chart-wrap">';
    html += '<div class="p1-axis-row"><div></div><div class="p1-axis-track">' +
      '<span class="ax-tick" style="left:' + toPct(0).toFixed(1) + '%">0% (flat)</span>' +
      '<span class="ax-tick" style="left:' + toPct(50).toFixed(1) + '%">50%</span>' +
      '<span class="ax-tick ax-truth" style="left:' + toPct(100).toFixed(1) + '%">100% truth</span>' +
      '</div></div>';

    rows.forEach(r => {
      const bars = [];
      let svgH = 44;
      if (aiMean) {
        svgH = 78;
        bars.push({ val: r.pct_off, y: 4,  h: 13, fill: COLORS.off, textCol: COLORS.off, lbl: rInt(r.pct_off) + '% (T ' + fmtDec2(r.th_off) + ')' });
        bars.push({ val: r.ai_off,  y: 20, h: 12, fill: 'url(#aiHatchV5)', stroke: COLORS.aiDark, textCol: COLORS.aiDark, lbl: rInt(r.ai_off) + '% (T ' + fmtDec2(r.ai_th_off) + ')' });
        bars.push({ val: r.pct_on,  y: 40, h: 13, fill: COLORS.on,  textCol: COLORS.on,  lbl: rInt(r.pct_on) + '% (T ' + fmtDec2(r.th_on) + ')' });
        bars.push({ val: r.ai_on,   y: 56, h: 12, fill: COLORS.aiDark, textCol: COLORS.aiDark, lbl: rInt(r.ai_on) + '% (T ' + fmtDec2(r.ai_th_on) + ')' });
      } else {
        bars.push({ val: r.pct_off, y: 4,  h: 16, fill: COLORS.off, textCol: COLORS.off, lbl: rInt(r.pct_off) + '% (T ' + fmtDec2(r.th_off) + ')' });
        bars.push({ val: r.pct_on,  y: 24, h: 16, fill: COLORS.on,  textCol: COLORS.on,  lbl: rInt(r.pct_on) + '% (T ' + fmtDec2(r.th_on) + ')' });
      }
      html += '<div class="p1-row' + (r.isOverall ? ' p1-row-overall' : '') + '">' +
        '<div class="p1-label">' +
        (r.thumb ? '  <img class="p1-thumb" src="img_v5/' + esc(r.thumb) + '" alt="' + esc(r.label) + '">' : '') +
        '  <div class="p1-lname"><b>' + esc(r.label) + '</b><span class="p1-lclue">' + esc(r.desc) + '</span></div>' +
        '</div>' +
        '<div class="p1-bars">' + renderBarSvg(bars, svgH) + '</div>' +
        '</div>';
    });
    html += '</div>';
    return html;
  }

  function buildPctBarsHtml(items) {
    return '<div class="p2-chart">' + items.map(it => {
      const p = Math.max(0, Math.min(100, Number.isFinite(it.pct) ? it.pct : 0));
      return '<div class="p2-bar-row">' +
        '<div class="p2-bar-meta"><span>' + esc(it.label) + '</span><b>' + esc(it.valText) + '</b></div>' +
        '<div class="p2-track"><div class="p2-fill" style="width:' + p.toFixed(1) + '%;background:' + it.color + '"></div></div>' +
        '</div>';
    }).join('') + '</div>';
  }

  function buildGroupedComparisonHtml(groups) {
    return '<div class="grp-chart">' + groups.map(g => {
      const uP = Math.max(0, Math.min(100, Number.isFinite(g.youPct) ? g.youPct : 0));
      const aP = Math.max(0, Math.min(100, Number.isFinite(g.aiPct) ? g.aiPct : 0));
      return '<div class="grp-item">' +
        '<div class="grp-title">' + esc(g.title) + '</div>' +
        '<div class="grp-subrow"><span class="grp-who">You</span>' +
        '  <div class="p2-track"><div class="p2-fill" style="width:' + uP.toFixed(1) + '%;background:' + g.youColor + '"></div></div>' +
        '  <span class="grp-num" style="color:' + g.youColor + '">' + rInt(g.youPct) + '%</span></div>' +
        '<div class="grp-subrow"><span class="grp-who">AI avg</span>' +
        '  <div class="p2-track"><div class="p2-fill" style="width:' + aP.toFixed(1) + '%;background:' + COLORS.aiDark + '"></div></div>' +
        '  <span class="grp-num" style="color:' + COLORS.aiDark + '">' + rInt(g.aiPct) + '%</span></div>' +
        '</div>';
    }).join('') + '</div>';
  }

  function renderDebrief(container, opts) {
    const p1Data = opts.p1Data;
    const p2Data = opts.p2Data;
    const design = opts.design || window.DESIGN_V5;
    const bench = opts.bench || window.MODEL_BENCHMARKS_V5;
    const m = computeMetrics(p1Data, p2Data, design, bench);

    const p1Insights = buildPart1Insights(m);
    const p2Insights = buildPart2Insights(m);
    const cmpInsights = buildComparisonInsights(m);

    const corridorsList = (design && design.part1 && design.part1.corridors) ? design.part1.corridors : [];

    // Part 1 per-model table (6 models, showing both Brunswik % of truth and Thouless ratio)
    const p1ExpandRows = bench ? bench.part1.models.map(mod => {
      const corrCells = corridorsList.map(c => {
        const pc = mod.per_corridor.find(x => x.corridor === c.id);
        if (!pc) return '<td>-</td>';
        return '<td><span style="color:' + COLORS.off + '">' + rInt(pc.pct_of_truth_shadow_off) + '%</span> / <span style="color:' + COLORS.on + '">' + rInt(pc.pct_of_truth_shadow_on) + '%</span><div class="m-blurb">T ' + pc.thouless_shadow_off.toFixed(2) + ' / ' + pc.thouless_shadow_on.toFixed(2) + '</div></td>';
      }).join('');
      return '<tr><td><b>' + esc(mod.label) + '</b><div class="m-blurb">' + esc(mod.blurb) + '</div></td>' +
        '<td><b><span style="color:' + COLORS.off + '">' + fmtDec1(mod.pct_of_truth_shadow_off) + '%</span> / <span style="color:' + COLORS.on + '">' + fmtDec1(mod.pct_of_truth_shadow_on) + '%</span></b><div class="m-blurb">T ' + mod.thouless_shadow_off.toFixed(2) + ' / ' + mod.thouless_shadow_on.toFixed(2) + '</div></td>' +
        corrCells + '</tr>';
    }).join('') : '';

    // Part 2 per-model table (18 models, sphere-check failures greyed out)
    const p2PassModels = bench ? bench.part2.models.filter(x => x.pass_sphere_090) : [];
    const p2FailModels = bench ? bench.part2.models.filter(x => !x.pass_sphere_090) : [];
    function renderP2ModelRow(mod, isFail) {
      const cls = isFail ? ' class="row-fail"' : '';
      const badge = isFail ? 'pill-fail' : 'pill-ok';
      return '<tr' + cls + '><td><b>' + esc(mod.label) + '</b><div class="m-blurb">' + esc(mod.blurb) + '</div></td>' +
        '<td>' + Math.round(mod.bump_share_4dir['0'] * 100) + '%</td>' +
        '<td>' + Math.round(mod.bump_share_4dir['180'] * 100) + '%</td>' +
        '<td>' + fmtDeg(mod.phi0_4dir_deg) + '</td>' +
        '<td>' + Math.round(mod.camA_topbot_flip * 100) + '%</td>' +
        '<td>' + Math.round(mod.camB_frontback_flip * 100) + '%</td>' +
        '<td><span class="' + badge + '">' + Math.round(mod.sphere_frac * 100) + '%</span></td></tr>';
    }
    const p2PassRows = p2PassModels.map(mod => renderP2ModelRow(mod, false)).join('');
    const p2FailRows = p2FailModels.map(mod => renderP2ModelRow(mod, true)).join('');

    // Part 1 4-corridor visual strip
    const corrStripHtml = '<div class="corr-strip">' + corridorsList.map(c => (
      '<div class="corr-card">' +
      '  <div class="corr-pair">' +
      '    <div><img src="img_v5/' + esc(c.thumb_off) + '" alt="' + esc(c.label) + ' shadow off"><div class="corr-tag tag-off">Shadow off</div></div>' +
      '    <div><img src="img_v5/' + esc(c.thumb_on) + '" alt="' + esc(c.label) + ' shadow on"><div class="corr-tag tag-on">Shadow on</div></div>' +
      '  </div>' +
      '  <div class="corr-name">' + esc(c.label) + '</div>' +
      '</div>'
    )).join('') + '</div>';

    // Part 2 real paired showcase from participant's session
    const spA = m.p2.showcase_camA;
    const spB = m.p2.showcase_camB;
    const showcaseHtml = (spA ? (
      '<div class="pair-showcase">' +
      '  <div class="pair-head">Overhead view: same photo, turned 180 degrees. What did you see?</div>' +
      '  <div class="pair-grid">' +
      '    <div class="pair-card">' +
      '      <img src="img_p2_v5/' + esc(spA.a.file) + '" alt="Overhead upright photo from your session">' +
      '      <div class="pair-cap"><b>Upright (0 deg)</b> (bright side at ' + spA.a.bright_dir_deg + ' deg)<br>' +
      '      You answered: <span class="ans-tag">' + esc(capFirst(spA.a.response)) + '</span><br>' +
      '      <span class="small">True shape: ' + esc(spA.true_polarity) + '</span></div>' +
      '    </div>' +
      '    <div class="pair-card">' +
      '      <img src="img_p2_v5/' + esc(spA.b.file) + '" alt="Same overhead photo turned 180 degrees from your session">' +
      '      <div class="pair-cap"><b>Turned 180 deg</b> (bright side at ' + spA.b.bright_dir_deg + ' deg)<br>' +
      '      You answered: <span class="ans-tag">' + esc(capFirst(spA.b.response)) + '</span><br>' +
      '      <span class="small">True shape: ' + esc(spA.true_polarity) + '</span></div>' +
      '    </div>' +
      '  </div>' +
      '  <div class="pair-verdict">' + (spA.flipped
        ? 'Your answer flipped from <b>' + esc(spA.a.response) + '</b> to <b>' + esc(spA.b.response) + '</b> when this overhead picture was rotated 180 degrees.'
        : 'You gave the same answer (<b>' + esc(spA.a.response) + '</b>) in both overhead orientations of this scene.') + '</div>' +
      '</div>'
    ) : '') + (spB ? (
      '<div class="pair-showcase">' +
      '  <div class="pair-head">Upright angled view: light from the front vs light from behind</div>' +
      '  <div class="pair-grid">' +
      '    <div class="pair-card">' +
      '      <img src="img_p2_v5/' + esc(spB.a.file) + '" alt="Upright angled photo lit from front">' +
      '      <div class="pair-cap"><b>Upright, lit from front (az 0 deg)</b><br>' +
      '      You answered: <span class="ans-tag">' + esc(capFirst(spB.a.response)) + '</span><br>' +
      '      <span class="small">True shape: ' + esc(spB.true_polarity) + '</span></div>' +
      '    </div>' +
      '    <div class="pair-card">' +
      '      <img src="img_p2_v5/' + esc(spB.b.file) + '" alt="Upright angled photo lit from behind">' +
      '      <div class="pair-cap"><b>Upright, lit from behind (az 180 deg)</b><br>' +
      '      You answered: <span class="ans-tag">' + esc(capFirst(spB.b.response)) + '</span><br>' +
      '      <span class="small">True shape: ' + esc(spB.true_polarity) + '</span></div>' +
      '    </div>' +
      '  </div>' +
      '  <div class="pair-verdict">' + (spB.flipped
        ? 'Your answer flipped from <b>' + esc(spB.a.response) + '</b> to <b>' + esc(spB.b.response) + '</b> when the light moved from front to behind.'
        : 'You kept the same answer (<b>' + esc(spB.a.response) + '</b>) even when the light moved behind the shape.') + '</div>' +
      '</div>'
    ) : '');

    const catchHtml = '<div class="catch-box"><b>Your attention checks (Part 1, neutral grey background):</b>' +
      '<div class="catch-grid">' + m.p1.catch_rows.map(c => (
        '<div class="catch-item">' +
        '  <div class="catch-lbl">' + esc(c.label) + '</div>' +
        '  <div class="catch-vals">Target: <b>' + c.far_scale.toFixed(2) + 'x</b> &middot; Your match: <b>' + c.s_final.toFixed(2) + 'x</b> ' +
        '  <span class="' + (c.passed ? 'pill-ok' : 'pill-fail') + '">' + (c.passed ? 'Passed' : 'Missed') + '</span></div>' +
        '</div>'
      )).join('') + '</div></div>';

    const aiP2 = bench ? bench.part2.passing_mean : null;
    const srcInfo = bench ? bench.source : null;

    container.innerHTML =
      '<nav class="deb-toc" aria-label="Results sections">' +
      '  <a href="#sec-what">What you did</a>' +
      '  <span class="toc-dot">&middot;</span><a href="#sec-p1">Part 1</a>' +
      '  <span class="toc-dot">&middot;</span><a href="#sec-p2">Part 2</a>' +
      '  <span class="toc-dot">&middot;</span><a href="#sec-ai">AI models</a>' +
      '  <span class="toc-dot">&middot;</span><a href="#sec-why">Why it matters</a>' +
      '  <span class="toc-dot">&middot;</span><a href="#sec-more">Learn more</a>' +
      '</nav>' +

      // SECTION A: Thank you hero
      '<section class="deb-card deb-hero" id="sec-hero">' +
      '  <h1>Thank you for taking part</h1>' +
      '  <p class="hero-lead">You completed <b>' + m.counts.p1_total + ' corridor size judgments</b> and <b>' + m.counts.p2_scored_and_catch + ' surface shape judgments</b>. Below are your personal results alongside the AI depth models tested on the exact same pictures.</p>' +
      '  <div class="tile-grid">' +
      '    <div class="tile tile-orange">' +
      '      <div class="tile-label">Corridor depth with shadows on</div>' +
      '      <div class="tile-num" id="deb_tile_p1">' + fmtPct(m.p1.pct_on) + '</div>' +
      '      <div class="tile-sub">Brunswik (% of truth) &middot; Thouless <b id="deb_tile_p1_th">' + fmtDec2(m.p1.thouless_on) + '</b></div>' +
      '    </div>' +
      '    <div class="tile tile-blue">' +
      '      <div class="tile-label">Overhead 180-deg flip rate</div>' +
      '      <div class="tile-num" id="deb_tile_p2">' + fmtPct(m.p2.camA_tb_flip_pct) + '</div>' +
      '      <div class="tile-sub" id="deb_tile_p2_sub">' + m.p2.camA_tb_flips + ' of ' + m.p2.camA_tb_pairs + ' overhead pairs &middot; angled: ' + fmtPct(m.p2.camB_flip_pct) + '</div>' +
      '    </div>' +
      '    <div class="tile tile-green">' +
      '      <div class="tile-label">Attention checks passed</div>' +
      '      <div class="tile-num" id="deb_tile_checks">' + m.checks.total_passed + ' of ' + m.checks.total_checks + '</div>' +
      '      <div class="tile-sub">easy check trials across both parts</div>' +
      '    </div>' +
      '  </div>' +
      '</section>' +

      // SECTION B: What you just did
      '<section class="deb-card" id="sec-what">' +
      '  <h2>What you just did</h2>' +
      '  <div class="two-col">' +
      '    <div class="sub-card">' +
      '      <div class="sub-card-media"><img src="img_v5/' + esc(corridorsList[0] ? corridorsList[0].thumb_on : '') + '" alt="Example Part 1 corridor picture"></div>' +
      '      <h3>Part 1: Corridors size matching</h3>' +
      '      <ul>' +
      '        <li>You resized the lower sphere until both spheres looked equal in size on screen.</li>' +
      '        <li>You judged 4 path-traced corridors in two conditions: <b>shadow off</b> (identical scene and light, only the spheres&rsquo; cast shadows switched off, matching Experiment 1 N2) and <b>shadow on</b>.</li>' +
      '        <li>Three neutral-grey check trials confirmed the task controls were clear.</li>' +
      '      </ul>' +
      '    </div>' +
      '    <div class="sub-card">' +
      '      <div class="sub-card-media">' + (m.p2.thumb_file ? '<img src="img_p2_v5/' + esc(m.p2.thumb_file) + '" alt="Example Part 2 ground surface photo">' : '') + '</div>' +
      '      <h3>Part 2: Footprints and craters</h3>' +
      '      <ul>' +
      '        <li>You judged whether shapes in sand, plaster, mud, and snow stuck up (bump) or sank down (dent).</li>' +
      '        <li>Overhead photos appeared upright and turned 180 degrees; angled photos stayed upright and compared light from the front versus light from behind.</li>' +
      '        <li>Two large-crater check photos confirmed the shapes looked clear.</li>' +
      '      </ul>' +
      '    </div>' +
      '  </div>' +
      '</section>' +

      // SECTION C + D: Part 1 illusion & personal results
      '<section class="deb-card" id="sec-p1">' +
      '  <h2>The illusion in Part 1: why the far sphere looks bigger</h2>' +
      '  <div class="callout-surprise">In every corridor picture, both spheres started at the exact same diameter on your screen (~68 pixels).</div>' +
      '  <p>Distant objects normally project smaller images onto your eye. When a sphere farther down a hallway matches the screen width of a near sphere, your visual system infers that the far sphere must be larger in 3D space (<b>size constancy</b>, also described by <b>Emmert&rsquo;s law</b>).</p>' +
      '  <div class="diagram-wrap">' + buildCorridorDiagramSvg() + '</div>' +
      '  <div class="scale-box">' +
      '    <p style="margin:0 0 8px"><b>Two standard ways we score what you saw (true distance ratio R_GT = 1.901):</b></p>' +
      '    <ul style="margin:0;padding-left:20px">' +
      '      <li><b>Brunswik ratio (% of truth):</b> <code>(R - 1) / (1.901 - 1)</code>. 0% means a flat pixel match (R = 1.0); 100% matches the full 3D distance ratio (R = 1.901).</li>' +
      '      <li><b>Thouless ratio (T):</b> <code>ln(R) / ln(1.901)</code>, a logarithmic constancy scale (Thouless, 1931; Elner &amp; Wright, 2014) where 0.00 = flat match and 1.00 = full 3D scaling.</li>' +
      '    </ul>' +
      '  </div>' +
      '  <h3>The 4 corridors: shadow off vs shadow on</h3>' +
      '  <p class="muted">In <b>shadow off</b>, the room, camera, and light stay identical and only the spheres&rsquo; shadows are switched off (the same control as Experiment 1 N2). In <b>shadow on</b>, each sphere casts its physical contact shadow onto the floor.</p>' +
      corrStripHtml +
      '  <hr class="sec-div">' +
      '  <h2>Your Part 1 results</h2>' +
      '  <p class="muted">Your personal constancy scores across the 4 corridors (practice and check trials excluded; each bar prints Brunswik % of truth and Thouless ratio T).</p>' +
      buildPart1ChartHtml(m, false) +
      '  <div class="insights-box">' + p1Insights.map(s => '<p>' + esc(s) + '</p>').join('') + '</div>' +
      catchHtml +
      '</section>' +

      // SECTION E + F: Part 2 illusion & personal results
      '<section class="deb-card" id="sec-p2">' +
      '  <h2>The illusion in Part 2: light from above</h2>' +
      '  <p>Because sunlight and indoor lamps usually come from overhead, people tend to assume light comes from above (Ramachandran, 1988; Sun &amp; Perona, 1998). A bump lit from above has a bright upper edge and dark lower edge. Turning an overhead photo 180 degrees flips the bright side to the bottom, making the exact same shape appear inverted. Viewing the ground from an upright angle adds ground-plane slant and horizon cues that help disambiguate the relief.</p>' +
      showcaseHtml +
      '  <hr class="sec-div">' +
      '  <h2>Your Part 2 results</h2>' +
      '  <div class="two-col">' +
      '    <div class="chart-panel">' +
      '      <h3>Bump-answer share by bright-side direction (overhead)</h3>' +
      '      <p class="small" style="margin:0 0 10px">Estimated preferred light direction: <b id="deb_p2_phi0">' + fmtDeg(m.p2.phi0_deg) + '</b></p>' +
      buildPctBarsHtml([
        { label: 'Bright on Top (0 deg)',    pct: m.p2.bump_counts['0'].pct,   valText: rInt(m.p2.bump_counts['0'].pct) + '% (' + m.p2.bump_counts['0'].bump + ' of ' + m.p2.bump_counts['0'].total + ')',     color: COLORS.on },
        { label: 'Bright on Right (90 deg)', pct: m.p2.bump_counts['90'].pct,  valText: rInt(m.p2.bump_counts['90'].pct) + '% (' + m.p2.bump_counts['90'].bump + ' of ' + m.p2.bump_counts['90'].total + ')',   color: '#64748b' },
        { label: 'Bright on Bottom (180 deg)', pct: m.p2.bump_counts['180'].pct, valText: rInt(m.p2.bump_counts['180'].pct) + '% (' + m.p2.bump_counts['180'].bump + ' of ' + m.p2.bump_counts['180'].total + ')', color: COLORS.off },
        { label: 'Bright on Left (270 deg)', pct: m.p2.bump_counts['270'].pct, valText: rInt(m.p2.bump_counts['270'].pct) + '% (' + m.p2.bump_counts['270'].bump + ' of ' + m.p2.bump_counts['270'].total + ')', color: '#64748b' }
      ]) +
      '    </div>' +
      '    <div class="chart-panel">' +
      '      <h3>Flip rate: overhead vs upright angled</h3>' +
      '      <p class="small" style="margin:0 0 10px">How often your bump/dent answer reversed within a matched pair.</p>' +
      buildPctBarsHtml([
        { label: 'Overhead top/bottom 180 deg (' + m.p2.camA_tb_pairs + ' pairs)', pct: m.p2.camA_tb_flip_pct, valText: rInt(m.p2.camA_tb_flip_pct) + '% (' + m.p2.camA_tb_flips + ' of ' + m.p2.camA_tb_pairs + ')', color: COLORS.on },
        { label: 'All overhead 180 deg (' + m.p2.camA_all_pairs + ' pairs)',        pct: m.p2.camA_all_flip_pct, valText: rInt(m.p2.camA_all_flip_pct) + '% (' + m.p2.camA_all_flips + ' of ' + m.p2.camA_all_pairs + ')', color: '#d97706' },
        { label: 'Upright angled front vs behind (' + m.p2.camB_pairs + ' pairs)', pct: m.p2.camB_flip_pct, valText: rInt(m.p2.camB_flip_pct) + '% (' + m.p2.camB_flips + ' of ' + m.p2.camB_pairs + ')', color: COLORS.off }
      ]) +
      '    </div>' +
      '  </div>' +
      '  <div class="insights-box">' + p2Insights.map(s => '<p>' + esc(s) + '</p>').join('') + '</div>' +
      '</section>' +

      // SECTION G: How AI depth models did
      '<section class="deb-card" id="sec-ai">' +
      '  <h2>How AI depth models did on the exact same pictures</h2>' +
      '  <p>A <b>depth model</b> estimates distance to every pixel from a single photo. We evaluated 6 depth models on the exact 4 corridors from Part 1, and 18 depth and surface-normal models on the exact 32 photos from Part 2.</p>' +
      '  <div class="match-pill">Matched stimulus check: every model score below comes directly from the exact corridor renders and 32 footprint/crater photos shown in this study.</div>' +
      '  <h3>Part 1: You vs 6 AI depth models</h3>' +
      '  <p class="muted">Each row compares your personal score (blue = shadow off, orange = shadow on) against the 6-model average (hatched grey = shadow off, charcoal = shadow on), showing both Brunswik % of truth and Thouless ratio (T).</p>' +
      buildPart1ChartHtml(m, true) +
      '  <div class="toggle-wrap">' +
      '    <button type="button" class="toggle-btn" id="btn_toggle_p1_models" aria-expanded="false">Show each model (6 AI models)</button>' +
      '    <div class="expand-box" id="box_p1_models" style="display:none">' +
      '      <div class="table-scroll"><table class="mod-tbl"><thead><tr><th>Model</th><th>4-Corridor Avg<br><span class="th-sub">off / on (% &amp; T)</span></th>' +
             corridorsList.map(c => '<th>' + esc(c.label.split(' ')[0]) + '<br><span class="th-sub">off / on</span></th>').join('') +
      '      </tr></thead><tbody>' + p1ExpandRows + '</tbody></table></div>' +
      '    </div>' +
      '  </div>' +
      '  <hr class="sec-div">' +
      '  <h3>Part 2: You vs ' + (aiP2 ? (aiP2.n_passing + ' of ' + aiP2.n_total) : '13 of 18') + ' AI models</h3>' +
      '  <p class="muted">Before scoring bumps and dents, every model took a basic <b>sphere check</b> (verifying that it sees an ordinary lit sphere as sticking out rather than concave). Only <b>' + (aiP2 ? (aiP2.n_passing + ' of ' + aiP2.n_total) : '13 of 18') + ' models</b> passed (&ge; 90%); their average appears below next to your results.</p>' +
      (aiP2 ? (
        '<div class="two-col">' +
        '  <div class="chart-panel"><h4>Bump-answer share by bright side (overhead)</h4>' +
        buildGroupedComparisonHtml([
          { title: 'Bright on Top (0 deg)',      youPct: m.p2.bump_counts['0'].pct,   aiPct: aiP2.bump_share_4dir['0'] * 100,   youColor: COLORS.on },
          { title: 'Bright on Right (90 deg)',   youPct: m.p2.bump_counts['90'].pct,  aiPct: aiP2.bump_share_4dir['90'] * 100,  youColor: '#64748b' },
          { title: 'Bright on Bottom (180 deg)', youPct: m.p2.bump_counts['180'].pct, aiPct: aiP2.bump_share_4dir['180'] * 100, youColor: COLORS.off },
          { title: 'Bright on Left (270 deg)',   youPct: m.p2.bump_counts['270'].pct, aiPct: aiP2.bump_share_4dir['270'] * 100, youColor: '#64748b' }
        ]) +
        '  </div>' +
        '  <div class="chart-panel"><h4>Flip rates: overhead vs upright angled</h4>' +
        buildGroupedComparisonHtml([
          { title: 'Overhead top/bottom (180 deg)', youPct: m.p2.camA_tb_flip_pct,  aiPct: aiP2.camA_topbot_flip * 100,  youColor: COLORS.on },
          { title: 'All overhead pairs (180 deg)',  youPct: m.p2.camA_all_flip_pct, aiPct: aiP2.camA_all_flip * 100,     youColor: '#d97706' },
          { title: 'Upright angled (front vs behind)', youPct: m.p2.camB_flip_pct,  aiPct: aiP2.camB_frontback_flip * 100, youColor: COLORS.off }
        ]) +
        '  </div>' +
        '</div>'
      ) : '') +
      '  <div class="toggle-wrap">' +
      '    <button type="button" class="toggle-btn" id="btn_toggle_p2_models" aria-expanded="false">Show each model (all ' + (aiP2 ? aiP2.n_total : 18) + ' models)</button>' +
      '    <div class="expand-box" id="box_p2_models" style="display:none">' +
      '      <div class="table-scroll"><table class="mod-tbl"><thead><tr><th>Model</th><th>Bump @ 0&deg;</th><th>Bump @ 180&deg;</th><th>&phi;0 (4-dir)</th><th>Overhead flip</th><th>Angled flip</th><th>Sphere check</th></tr></thead><tbody>' +
             p2PassRows +
      '      <tr class="fail-sep"><td colspan="7">Failed sphere check (below 90%): these models do not reliably reconstruct a lit sphere as convex, so their relief signs are greyed out.</td></tr>' +
             p2FailRows +
      '      </tbody></table></div>' +
      '    </div>' +
      '  </div>' +
      '  <div class="insights-box">' + cmpInsights.map(s => '<p>' + esc(s) + '</p>').join('') + '</div>' +
      (srcInfo ? '<p class="source-note"><b>Model data source:</b> <code>' + esc(srcInfo.repo) + '/' + esc(srcInfo.results_file) + '</code> (from <code>' + esc(srcInfo.part1_source) + '</code> and <code>' + esc(srcInfo.part2_source) + '</code>, R_GT = ' + srcInfo.R_GT + ').</p>' : '') +
      '</section>' +

      // SECTION H: Why this matters
      '<section class="deb-card" id="sec-why">' +
      '  <h2>Why this matters</h2>' +
      '  <p>This study tests whether single-image depth models infer true 3D scene geometry or rely on the same lighting and shadow shortcuts used by human vision. Comparing physical truth, human perception, and AI models on identical natural scenes reveals where models match human vision and where they diverge.</p>' +
      '</section>' +

      // SECTION I: Want to learn more?
      '<section class="deb-card" id="sec-more">' +
      '  <h2>Want to learn more?</h2>' +
      '  <p class="muted">Three classic visual illusions behind this study:</p>' +
      '  <div class="learn-grid">' +
      '    <a class="learn-item" href="https://en.wikipedia.org/wiki/Moon_illusion" target="_blank" rel="noopener noreferrer"><b>The Moon illusion</b><span>Why the moon looks larger near the horizon even though its angular width stays constant.</span></a>' +
      '    <a class="learn-item" href="https://gandalf.psych.umn.edu/users/kersten/kersten-lab/demos/shadows.html" target="_blank" rel="noopener noreferrer"><b>Kersten&rsquo;s ball-in-a-box</b><span>How a cast shadow alone alters perceived height and depth of a stationary ball.</span></a>' +
      '    <a class="learn-item" href="https://en.wikipedia.org/wiki/Crater_illusion" target="_blank" rel="noopener noreferrer"><b>Ramachandran&rsquo;s crater illusion</b><span>How the brain&rsquo;s light-from-above assumption turns dents into bumps when a photo is rotated.</span></a>' +
      '  </div>' +
      '  <p class="project-line">SHADE, CV8508 Perceptual Cognition for Computer Vision, MBZUAI, by Arina Kharlamova, Guoran Hu, and Abhishek Basu.</p>' +
      '</section>' +

      // SECTION J: Keep or save your results
      '<section class="deb-card" id="sec-save">' +
      '  <h2>Keep or save your results</h2>' +
      '  <p class="muted">Download a clean one-page PNG summary card of your personal results alongside the AI models (random study ID only, never your name), or keep the full JSON backup of your session.</p>' +
      '  <div class="btn-row">' +
      '    <button type="button" class="primary" id="btn_save_card">Save my results (.png card)</button>' +
      '    <button type="button" class="secondary" id="btn_dl_json_bottom">Download Backup Copy (.json, ID only)</button>' +
      '  </div>' +
      '</section>';

    // Wire expandable model toggles
    const t1 = container.querySelector('#btn_toggle_p1_models');
    const b1 = container.querySelector('#box_p1_models');
    if (t1 && b1) {
      t1.onclick = () => {
        const open = b1.style.display !== 'none';
        b1.style.display = open ? 'none' : 'block';
        t1.setAttribute('aria-expanded', String(!open));
        t1.textContent = open ? 'Show each model (6 AI models)' : 'Hide individual models';
      };
    }
    const t2 = container.querySelector('#btn_toggle_p2_models');
    const b2 = container.querySelector('#box_p2_models');
    if (t2 && b2) {
      t2.onclick = () => {
        const open = b2.style.display !== 'none';
        b2.style.display = open ? 'none' : 'block';
        t2.setAttribute('aria-expanded', String(!open));
        t2.textContent = open ? ('Show each model (all ' + (aiP2 ? aiP2.n_total : 18) + ' models)') : 'Hide individual models';
      };
    }

    const saveBtn = container.querySelector('#btn_save_card');
    if (saveBtn) saveBtn.onclick = () => downloadResultsCard(m);
    const dlBtn = container.querySelector('#btn_dl_json_bottom');
    if (dlBtn && typeof opts.onDownloadJson === 'function') dlBtn.onclick = opts.onDownloadJson;

    return { metrics: m };
  }

  // Generate crisp one-page PNG summary card via HTML5 Canvas (study ID ONLY, zero name)
  function renderResultsCardDataUrl(m) {
    const W = 1200, H = 1480;
    const cv = document.createElement('canvas');
    cv.width = W;
    cv.height = H;
    const g = cv.getContext('2d');

    function roundRect(x, y, w, h, r, fill, stroke) {
      g.beginPath();
      g.moveTo(x + r, y);
      g.arcTo(x + w, y, x + w, y + h, r);
      g.arcTo(x + w, y + h, x, y + h, r);
      g.arcTo(x, y + h, x, y, r);
      g.arcTo(x, y, x + w, y, r);
      g.closePath();
      if (fill) { g.fillStyle = fill; g.fill(); }
      if (stroke) { g.strokeStyle = stroke; g.lineWidth = 1.5; g.stroke(); }
    }

    g.fillStyle = '#f4f6f9';
    g.fillRect(0, 0, W, H);

    // Header
    roundRect(40, 36, W - 80, 118, 16, '#1e293b', null);
    g.fillStyle = '#ffffff';
    g.font = '700 32px system-ui, -apple-system, Segoe UI, Roboto, sans-serif';
    g.fillText('SHADE Visual Perception Study v5: Your Results', 72, 90);
    g.fillStyle = '#cbd5e1';
    g.font = '500 18px system-ui, -apple-system, Segoe UI, Roboto, sans-serif';
    g.fillText('Study ID: ' + m.participant_id + '   |   ' + m.counts.p1_total + ' corridor trials and ' + m.counts.p2_scored_and_catch + ' footprint/crater trials', 72, 126);

    // 3 Headline Tiles
    const tileW = (W - 80 - 36) / 3;
    const tiles = [
      { lbl: 'Corridors (shadow on)', val: fmtPct(m.p1.pct_on), sub: 'Thouless T = ' + fmtDec2(m.p1.thouless_on), col: COLORS.on, bg: '#fff7ed', bd: '#fdba74' },
      { lbl: 'Overhead 180-deg flip', val: fmtPct(m.p2.camA_tb_flip_pct), sub: 'Upright angled flip: ' + fmtPct(m.p2.camB_flip_pct), col: COLORS.off, bg: '#eff6ff', bd: '#93c5fd' },
      { lbl: 'Attention checks passed', val: m.checks.total_passed + ' of ' + m.checks.total_checks, sub: 'easy check trials', col: COLORS.truth, bg: '#f0fdf4', bd: '#86efac' }
    ];
    tiles.forEach((t, i) => {
      const tx = 40 + i * (tileW + 18);
      roundRect(tx, 178, tileW, 134, 14, t.bg, t.bd);
      g.fillStyle = '#475569'; g.font = '600 16px system-ui, sans-serif'; g.fillText(t.lbl, tx + 22, 212);
      g.fillStyle = t.col; g.font = '800 40px system-ui, sans-serif'; g.fillText(t.val, tx + 22, 265);
      g.fillStyle = '#526071'; g.font = '500 15px system-ui, sans-serif'; g.fillText(t.sub, tx + 22, 294);
    });

    // Part 1 Card
    roundRect(40, 336, W - 80, 560, 16, '#ffffff', '#dbe3ee');
    g.fillStyle = COLORS.ink;
    g.font = '700 24px system-ui, sans-serif';
    g.fillText('Part 1: 4 Corridors (Shadow Off vs Shadow On, You vs 6 AI Models)', 70, 380);

    const ai1 = m.bench ? m.bench.part1.mean_6models : null;
    const cardRows = [{
      label: '4-Corridor Avg',
      off: m.p1.pct_off, on: m.p1.pct_on,
      thOff: m.p1.thouless_off, thOn: m.p1.thouless_on,
      aiOff: ai1 ? ai1.pct_of_truth_shadow_off : 0, aiOn: ai1 ? ai1.pct_of_truth_shadow_on : 0
    }].concat(m.p1.corridors.map(c => {
      const aic = (ai1 && ai1.by_corridor && ai1.by_corridor[c.id]) ? ai1.by_corridor[c.id] : { pct_of_truth_shadow_off: 0, pct_of_truth_shadow_on: 0 };
      return { label: c.label, off: c.pct_off, on: c.pct_on, thOff: c.thouless_off, thOn: c.thouless_on, aiOff: aic.pct_of_truth_shadow_off, aiOn: aic.pct_of_truth_shadow_on };
    }));

    const pxL = 320, pxR = 1105, pxW = pxR - pxL;
    const minX = -20, maxX = 125;
    const xOf = v => pxL + ((Math.max(minX, Math.min(maxX, v)) - minX) / (maxX - minX)) * pxW;
    const x0 = xOf(0);
    const topY = 428, rowH = 84;

    [0, 50, 100].forEach(tk => {
      const xt = xOf(tk);
      g.save();
      g.strokeStyle = tk === 100 ? COLORS.truth : (tk === 0 ? '#64748b' : '#e2e8f0');
      g.lineWidth = tk === 100 ? 2.5 : 1.5;
      if (tk === 100) g.setLineDash([7, 5]);
      g.beginPath(); g.moveTo(xt, topY - 8); g.lineTo(xt, topY + rowH * cardRows.length - 6); g.stroke();
      g.restore();
      g.fillStyle = tk === 100 ? COLORS.truth : '#64748b';
      g.font = '700 13px system-ui, sans-serif';
      g.textAlign = 'center';
      g.fillText(tk === 100 ? '100% truth' : (tk + '%'), xt, topY + rowH * cardRows.length + 14);
    });
    g.textAlign = 'left';

    cardRows.forEach((r, idx) => {
      const ry = topY + idx * rowH;
      g.fillStyle = COLORS.ink; g.font = '700 15.5px system-ui, sans-serif';
      g.fillText(r.label, 70, ry + 34);
      g.fillStyle = COLORS.muted; g.font = '400 12.5px system-ui, sans-serif';
      g.fillText('Thouless: ' + fmtDec2(r.thOff) + ' -> ' + fmtDec2(r.thOn), 70, ry + 54);
      const bars = [
        { v: r.off,   y: ry + 4,  h: 14, col: COLORS.off },
        { v: r.aiOff, y: ry + 20, h: 11, col: COLORS.aiLight },
        { v: r.on,    y: ry + 36, h: 14, col: COLORS.on },
        { v: r.aiOn,  y: ry + 52, h: 11, col: COLORS.aiDark }
      ];
      bars.forEach(b => {
        const val = Number.isFinite(b.v) ? b.v : 0;
        const xv = xOf(val);
        const bx = Math.min(x0, xv);
        const bw = Math.max(3, Math.abs(xv - x0));
        g.fillStyle = b.col; g.fillRect(bx, b.y, bw, b.h);
        g.fillStyle = b.col === COLORS.aiLight ? COLORS.aiDark : b.col;
        g.font = '700 12px system-ui, sans-serif';
        g.fillText(Math.round(val) + '%', Math.min(pxR + 6, bx + bw + 5), b.y + b.h - 1);
      });
    });

    // Part 2 Card
    roundRect(40, 922, W - 80, 460, 16, '#ffffff', '#dbe3ee');
    const ai2 = m.bench ? m.bench.part2.passing_mean : null;
    g.fillStyle = COLORS.ink; g.font = '700 24px system-ui, sans-serif';
    g.fillText('Part 2: Footprints & Craters (You vs ' + (ai2 ? (ai2.n_passing + ' of ' + ai2.n_total) : '13 of 18') + ' Passing Models)', 70, 966);

    function drawP2Group(gx, gy, gw, title, rows) {
      g.fillStyle = '#334155'; g.font = '700 18px system-ui, sans-serif'; g.fillText(title, gx, gy);
      let cy = gy + 28;
      rows.forEach(r => {
        g.fillStyle = COLORS.ink; g.font = '600 15.5px system-ui, sans-serif'; g.fillText(r.name, gx, cy);
        cy += 10;
        const barX = gx + 76, barW = gw - 144;
        g.fillStyle = '#526071'; g.font = '600 13.5px system-ui, sans-serif'; g.fillText('You', gx, cy + 15);
        roundRect(barX, cy + 3, barW, 16, 5, '#e2e8f0', null);
        roundRect(barX, cy + 3, Math.max(4, barW * Math.max(0, Math.min(100, r.you)) / 100), 16, 5, r.col, null);
        g.fillStyle = r.col; g.font = '700 14px system-ui, sans-serif'; g.fillText(Math.round(r.you) + '%', barX + barW + 10, cy + 16);
        cy += 24;
        g.fillStyle = '#526071'; g.font = '600 13.5px system-ui, sans-serif'; g.fillText('AI avg', gx, cy + 15);
        roundRect(barX, cy + 3, barW, 16, 5, '#e2e8f0', null);
        roundRect(barX, cy + 3, Math.max(4, barW * Math.max(0, Math.min(100, r.ai)) / 100), 16, 5, COLORS.aiDark, null);
        g.fillStyle = COLORS.aiDark; g.font = '700 14px system-ui, sans-serif'; g.fillText(Math.round(r.ai) + '%', barX + barW + 10, cy + 16);
        cy += 46;
      });
    }

    drawP2Group(70, 1016, 510, 'Overhead bump share by bright side', [
      { name: 'Top (0 deg)',    you: m.p2.bump_counts['0'].pct,   ai: ai2 ? ai2.bump_share_4dir['0'] * 100 : 0,   col: COLORS.on },
      { name: 'Right (90 deg)', you: m.p2.bump_counts['90'].pct,  ai: ai2 ? ai2.bump_share_4dir['90'] * 100 : 0,  col: '#64748b' },
      { name: 'Bottom (180 deg)', you: m.p2.bump_counts['180'].pct, ai: ai2 ? ai2.bump_share_4dir['180'] * 100 : 0, col: COLORS.off },
      { name: 'Left (270 deg)', you: m.p2.bump_counts['270'].pct, ai: ai2 ? ai2.bump_share_4dir['270'] * 100 : 0, col: '#64748b' }
    ]);
    drawP2Group(620, 1016, 510, 'Flip rates: overhead vs upright angled', [
      { name: 'Overhead top/bottom (6 pairs)',   you: m.p2.camA_tb_flip_pct,  ai: ai2 ? ai2.camA_topbot_flip * 100 : 0,  col: COLORS.on },
      { name: 'All overhead pairs (10 pairs)',   you: m.p2.camA_all_flip_pct, ai: ai2 ? ai2.camA_all_flip * 100 : 0,     col: '#d97706' },
      { name: 'Upright angled (6 pairs)',        you: m.p2.camB_flip_pct,     ai: ai2 ? ai2.camB_frontback_flip * 100 : 0, col: COLORS.off }
    ]);

    g.fillStyle = '#475569'; g.font = '600 15px system-ui, sans-serif';
    g.fillText('Your estimated preferred light direction: phi0 = ' + fmtDeg(m.p2.phi0_deg), 620, 1344);

    // Footer
    g.fillStyle = '#64748b'; g.font = '500 14.5px system-ui, sans-serif';
    g.fillText('SHADE, CV8508 Perceptual Cognition for Computer Vision, MBZUAI (Arina Kharlamova, Guoran Hu, Abhishek Basu).', 40, 1424);
    g.fillText('Personal summary card for study ID ' + m.participant_id + ' only (no name stored).', 40, 1450);

    return cv.toDataURL('image/png');
  }

  function downloadResultsCard(m) {
    const url = renderResultsCardDataUrl(m);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'SHADE_v5_results_' + m.participant_id + '.png';
    document.body.appendChild(a);
    a.click();
    a.remove();
    return url;
  }

  window.SHADE_DEBRIEF_V5 = {
    COLORS,
    computeMetrics,
    buildSyntheticDemoSession,
    buildPart1Insights,
    buildPart2Insights,
    buildComparisonInsights,
    renderDebrief,
    renderResultsCardDataUrl,
    downloadResultsCard
  };
})();
