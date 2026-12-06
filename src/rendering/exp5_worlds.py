"""Experiment 5. Evaluated CAMD factorial renderer, including both orientations and real motion.

The numerical sampler is external. Use the pinned stimuli for inference without that dependency.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from src.config import load_config
from src.rendering.factorial_design import layout_records, verify_geometry

W, H, NF = 512, 384, 16


def render_layout(svs, env: str, split: str, li: int, seed_base: int, out_root: Path,
                        lams: list[float], vs: list[float], samples: int = 28,
                        threads: int = 32, pilot: bool = False):
    import bpy
    from mathutils import Vector
    from src.rendering import factorial_worlds as worlds, pbr_library as CPL

    t0 = time.time()
    cam_svs = svs.camera(env)

    # Sample identical valid layout geometry as Exp 2
    lay = None
    for att in range(400):
        cand = svs.sample_layout(env, li, seed_base, att)
        if not svs.geometry_checks(cand, cam_svs, [-1.0, 0.0, 0.5, 1.0, 1.25, 1.5]):
            lay = cand
            break
    if lay is None:
        raise ValueError(f'No valid layout for {env} L{li}')
    verify_geometry(svs, lay, env, li)
    g = lay['g']

    ldir = out_root / 'stim' / env / f'L{li:02d}'
    cdir = out_root / 'clips' / env / f'L{li:02d}'
    ldir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)
    aux_dir = f'/tmp/cyc_e2b_{env}_{li}_{os.getpid()}'
    os.makedirs(aux_dir, exist_ok=True)

    scene = CPL.reset_scene(width=W, height=H, samples=samples, threads=threads)
    scene.cycles.seed = 42
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    worlds.build_environment(scene, env, lay, svs)
    worlds.setup_svs_camera(scene, env, svs)
    worlds.configure_linear_exr_compositor(scene, aux_dir)

    bcol = tuple(lay['ball_albedo']) + (1.0,)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=28, radius=1.0, location=(0, 3, 1))
    ball = bpy.context.active_object
    ball.name = 'ProbeBall'
    bpy.ops.object.shade_smooth()
    ball.pass_index = 1
    ball.data.materials.append(CPL.mat_sphere_pbr('FactorialBall', color=bcol, rough=0.34, metallic=0.04))

    # 1. Empty background plate + exact metric Z-depth
    ball.hide_render = True
    scene.cycles.samples = max(samples * 2, 64)
    plate_lin, _, depth_bg = worlds.render_linear_frame(scene, aux_dir, need_depth=True)
    plate_u8 = worlds.tonemap_linear_to_srgb_u8(plate_lin)
    Image.fromarray(plate_u8).save(ldir / 'plate.png')
    scene.cycles.samples = samples
    ball.hide_render = False

    fgrid = svs.FloorGrid(cam_svs, lay.get('room'))
    L_svs = np.array(g['L'], dtype=np.float64)
    cam_pos_svs = np.array([0.0, cam_svs.h, 0.0], dtype=np.float64)

    def analytic_shadow_mask(P_svs, r_svs):
        reach = svs.shadow_reach(P_svs, r_svs, L_svs)
        fr = fgrid.shadow(P_svs, r_svs, L_svs, reach)
        return fr.reshape(H, svs.SS_SH, W, svs.SS_SH).mean((1, 3))

    # 2. Render factorial clips: Cue A (shadow recedes, UP_ROLL) x Cue B (size grows, lambda)
    ball_cov_by_lam = {}
    shadow_by_lam = {}
    clip_records = []
    ball_diff_checks = []

    for lam in lams:
        bcov = np.zeros((NF, H, W), dtype=np.uint8)
        sh_st = np.zeros((NF, H, W), dtype=np.uint8)
        frames_by_v = {v: [] for v in vs}
        ranges_gt = []
        raw_v0_vs_v1_ball_diffs = []
        post_v0_vs_v1_ball_diffs = []

        for t in range(NF):
            P_svs, r_svs = svs.ball(g, 'UP', True, lam, t)
            ranges_gt.append(float(np.linalg.norm(np.asarray(P_svs) - cam_pos_svs)))
            ball.location = Vector(worlds.svs_to_blender(P_svs))
            ball.scale = Vector((float(r_svs), float(r_svs), float(r_svs)))

            # Render full physical shadow (v = 1.0)
            ball.visible_shadow = True
            sh_lin, oidx, _ = worlds.render_linear_frame(scene, aux_dir, need_depth=False)
            bm = oidx > 0.5
            bm_er = ndimage.binary_erosion(bm, iterations=2)
            bcov[t] = bm.astype(np.uint8) * 255

            # Render exact shadow-ray-OFF (v = 0.0)
            ball.visible_shadow = False
            nos_lin, _, _ = worlds.render_linear_frame(scene, aux_dir, need_depth=False)

            u8_sh_raw = worlds.tonemap_linear_to_srgb_u8(sh_lin)
            u8_nos_raw = worlds.tonemap_linear_to_srgb_u8(nos_lin)
            if bm_er.any():
                raw_v0_vs_v1_ball_diffs.append(int(np.abs(u8_sh_raw[bm_er].astype(int) - u8_nos_raw[bm_er].astype(int)).max()))

            sm_f = analytic_shadow_mask(P_svs, r_svs)
            sh_st[t] = np.round(np.clip(sm_f, 0.0, 1.0) * 255.0).astype(np.uint8)
            zone = ndimage.binary_dilation(bm | (sm_f > 0.002), iterations=4)
            sh_region = zone & (~bm)

            # v controls visibility at a fixed pose: linear HDR blend between shadow-ray-OFF (nos_lin) and full-shadow (sh_lin),
            # keeping ball interior pixels bit-identical to sh_lin[bm] and background outside zone bit-identical to plate!
            u8_by_v = {}
            for v in vs:
                lin_v = plate_lin.copy()
                lin_v[sh_region] = (1.0 - v) * nos_lin[sh_region] + v * sh_lin[sh_region]
                lin_v[bm] = sh_lin[bm]
                u8_v = worlds.tonemap_linear_to_srgb_u8(lin_v)
                u8_v[~zone] = plate_u8[~zone]
                u8_by_v[v] = u8_v
                frames_by_v[v].append(u8_v)

            if 0.0 in u8_by_v and 1.0 in u8_by_v and bm.any():
                post_v0_vs_v1_ball_diffs.append(int(np.abs(u8_by_v[1.0][bm].astype(int) - u8_by_v[0.0][bm].astype(int)).max()))

        ball_cov_by_lam[f'{lam:+.2f}'] = bcov
        shadow_by_lam[f'{lam:+.2f}'] = sh_st
        ball_diff_checks.append(dict(
            lam=lam,
            raw_max_ball_diff_v0_v1_u8=max(raw_v0_vs_v1_ball_diffs, default=0),
            post_max_ball_diff_v0_v1_u8=max(post_v0_vs_v1_ball_diffs, default=0),
        ))

        for v in vs:
            for mir in (False, True):
                cname = f'v{v:.1f}_lam{lam:+.1f}_{"mir" if mir else "orig"}'
                od = cdir / cname
                od.mkdir(parents=True, exist_ok=True)
                for t, im_u8 in enumerate(frames_by_v[v]):
                    a = np.ascontiguousarray(im_u8[:, ::-1]) if mir else im_u8
                    Image.fromarray(a).save(od / f'f{t:02d}.png', compress_level=1)
                clip_records.append(dict(
                    clip=f'{env}_L{li:02d}_{cname}', env=env, split=split, layout=li,
                    mirror=mir, kind='factorial', v=float(v), lam=float(lam),
                    rel_dir=f'{env}/L{li:02d}/{cname}',
                    gt_range_0=ranges_gt[0], gt_range_15=ranges_gt[-1],
                ))

    # 3. Dedicated real-motion calibration clip (CAL_REAL):
    # Physically rigid sphere (constant 3D radius r0) rolling away smoothly along the floor from
    # P_start to P_end with a distinct lateral offset (0.08 m toward center) so G is
    # 100% independent of the factorial clips!
    P_f0, r0_cal = svs.ball(g, 'UP', True, -1.0, 0)
    P_f15, _ = svs.ball(g, 'UP', True, -1.0, NF - 1)
    # Shift start & end gently along X toward center (0.08 m) to stay strictly inside room & FOV
    dx_shift = -0.08 if P_f0[0] > 0 else 0.08
    P_c0 = np.array([P_f0[0] + dx_shift, r0_cal, P_f0[2]], dtype=np.float64)
    P_c15 = np.array([P_f15[0] + dx_shift, r0_cal, P_f15[2]], dtype=np.float64)
    cal_bcov = np.zeros((NF, H, W), dtype=np.uint8)
    cal_sh = np.zeros((NF, H, W), dtype=np.uint8)
    cal_frames = []
    cal_ranges = []
    ball.visible_shadow = True
    for t in range(NF):
        frac = t / float(NF - 1)
        Pt = (1.0 - frac) * P_c0 + frac * P_c15
        cal_ranges.append(float(np.linalg.norm(Pt - cam_pos_svs)))
        ball.location = Vector(worlds.svs_to_blender(Pt))
        ball.scale = Vector((float(r0_cal), float(r0_cal), float(r0_cal)))
        sh_lin, oidx, _ = worlds.render_linear_frame(scene, aux_dir, need_depth=False)
        bm = oidx > 0.5
        cal_bcov[t] = bm.astype(np.uint8) * 255
        sm_f = analytic_shadow_mask(Pt, r0_cal)
        cal_sh[t] = np.round(np.clip(sm_f, 0.0, 1.0) * 255.0).astype(np.uint8)
        zone = ndimage.binary_dilation(bm | (sm_f > 0.002), iterations=4)
        u8 = worlds.tonemap_linear_to_srgb_u8(sh_lin)
        u8[~zone] = plate_u8[~zone]
        cal_frames.append(u8)

    for mir in (False, True):
        cname = f'cal_real_{"mir" if mir else "orig"}'
        od = cdir / cname
        od.mkdir(parents=True, exist_ok=True)
        for t, im_u8 in enumerate(cal_frames):
            a = np.ascontiguousarray(im_u8[:, ::-1]) if mir else im_u8
            Image.fromarray(a).save(od / f'f{t:02d}.png', compress_level=1)
        clip_records.append(dict(
            clip=f'{env}_L{li:02d}_{cname}', env=env, split=split, layout=li,
            mirror=mir, kind='cal_real', v=1.0, lam=-1.0,
            rel_dir=f'{env}/L{li:02d}/{cname}',
            gt_range_0=cal_ranges[0], gt_range_15=cal_ranges[-1],
            gt_delta_range=float(cal_ranges[-1] - cal_ranges[0]),
            gt_log_range_ratio=float(math.log(cal_ranges[-1] / cal_ranges[0])),
        ))

    try:
        os.rmdir(aux_dir)
    except OSError:
        pass

    ids_bg = np.where(np.isfinite(depth_bg) & (depth_bg > 0.05), 0, -1).astype(np.int16)
    arrs = dict(
        depth_bg=np.nan_to_num(depth_bg, nan=0.0).astype(np.float32),
        ids_bg=ids_bg,
        ball_cov_cal_real=cal_bcov,
        shadow_cal_real=cal_sh,
    )
    for k, st in ball_cov_by_lam.items():
        arrs[f'ball_cov_lam_{k}'] = st
    for k, st in shadow_by_lam.items():
        arrs[f'shadow_lam_{k}'] = st
    np.savez_compressed(ldir / 'masks.npz', **arrs)

    meta = dict(
        env=env, split=split, layout=li, pilot=pilot,
        camera=dict(h=cam_svs.h, pitch=cam_svs.pitch, W=W, H=H, hfov=cam_svs.hfov,
                    FX=cam_svs.FX, cx=cam_svs.cx, cy=cam_svs.cy),
        light=dict(L=g['L'], elev_azim=list(svs.elev_azim(L_svs))),
        lams=lams, vs=vs,
        cal_real=dict(r0_m=float(r0_cal), range_0_m=cal_ranges[0], range_15_m=cal_ranges[-1],
                      delta_range_m=float(cal_ranges[-1] - cal_ranges[0])),
        checks=dict(
            ball_pixel_identity=ball_diff_checks,
            all_ball_post_diff_zero=all(x['post_max_ball_diff_v0_v1_u8'] == 0 for x in ball_diff_checks),
        ),
        clips=clip_records,
        render=dict(engine='BLENDER_CYCLES_4.3_CPU', samples=samples, NF=NF, seconds=float(time.time() - t0)),
    )
    with open(ldir / 'meta.json', 'w') as f:
        json.dump(meta, f, indent=2)

    print(f'[Exp2b {env} L{li:02d}] DONE {len(clip_records)} clips in {time.time()-t0:.1f}s | '
          f'ball_diff_zero={meta["checks"]["all_ball_post_diff_zero"]} | '
          f'cal_real Δr={cal_ranges[-1]-cal_ranges[0]:+.3f}m ({cal_ranges[0]:.2f}->{cal_ranges[-1]:.2f}m)', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/exp5.yaml")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--seeds", type=Path, required=True,
                        help="JSON map of original layout keys (e.g. E1/L00) to seed_base integers")
    args = parser.parse_args()
    rc = load_config(args.config)["rendering"]
    seeds = json.loads(args.seeds.read_text())
    records = layout_records()
    if args.smoke:
        records = records[:1]
    missing = [r["id"] for r in records if type(seeds.get(r["id"])) is not int]
    if missing:
        parser.error(f"Missing layout seeds for {missing}")
    # The original sampler imports torch for unrelated model utilities.
    import sys, types
    if "torch" not in sys.modules:
        stub = types.ModuleType("torch")
        stub.float64 = np.float64
        sys.modules["torch"] = stub
    import svs
    for r in records:
        render_layout(svs, r["env"], r["split"], r["layout"], seeds[r["id"]], args.out,
                      rc["size_lambda_grid"], rc["visibility_grid"],
                      samples=rc["smoke_samples" if args.smoke else "samples"],
                      threads=args.threads, pilot=args.smoke)


if __name__ == "__main__":
    main()
