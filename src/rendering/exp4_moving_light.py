"""Experiment 4. Evaluated orbiting sun, bare floor, poles and real motion."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image
from scipy import ndimage

from src.rendering import pbr_library as CPL
from src.config import load_config

W, H = 512, 384
T = 16
KEND_DOWN = 0.90  # 10% depth shift across 16 frames -> crisp, unmistakable ~20-35 px shadow motion
CLIPS = ('light_ref', 'light_noref', 'ball')


def sha_u8(arr: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def shadow_floor_pt(P: np.ndarray, L: np.ndarray) -> np.ndarray:
    S = P - (P[2] / L[2]) * L
    S[2] = 0.0
    return S


def elev_azim_deg(L: np.ndarray):
    L = L / np.linalg.norm(L)
    el = math.degrees(math.asin(max(-1.0, min(1.0, float(L[2])))))
    az = math.degrees(math.atan2(float(L[0]), float(-L[1])))
    return [float(el), float(az)]


def sample_layout_geometry(li: int, preset: dict, cb: dict):
    """Deterministically sample a physically clean ball + orbiting light + 3 pole layout."""
    rng = np.random.default_rng(70000 + li * 137)
    direction = 'down' if li % 2 == 0 else 'up'
    k_end = KEND_DOWN if direction == 'down' else (1.0 / KEND_DOWN)
    ks = [float(k_end ** (t / (T - 1))) for t in range(T)]

    rw = preset['room_w']
    rd = preset['room_d']
    hw = rw / 2.0

    for attempt in range(400):
        # Sample ball image center in central region
        ub = float(rng.uniform(0.40, 0.60) * W)
        vb = float(rng.uniform(0.36, 0.50) * H)
        d_ray = CPL.pixel_to_ray(cb, ub, vb)
        r = float(rng.uniform(0.14, 0.18))
        gap = float(rng.uniform(0.18, 0.30))
        zb = r + gap
        # Solve C_z + t0 * d_ray[2] = zb
        t0 = float((zb - cb['C'][2]) / d_ray[2])
        if t0 < 2.2 or t0 > 6.5:
            continue
        P0 = cb['C'] + t0 * d_ray
        if abs(P0[0]) > hw - 1.1 or P0[1] < 2.4 or P0[1] > rd - 2.6:
            continue

        # Base light direction L0 (elev 48-62 deg, side azimuth +/- 40-70 deg)
        side = 1.0 if rng.uniform() < 0.5 else -1.0
        el0 = math.radians(float(rng.uniform(48.0, 60.0)))
        az0 = math.radians(side * float(rng.uniform(35.0, 68.0)))
        L0 = np.array([math.cos(el0) * math.sin(az0), -math.cos(el0) * math.cos(az0), math.sin(el0)], dtype=np.float64)
        L0 /= np.linalg.norm(L0)

        # Compute orbiting light path L_t so ball shadow tracks line-of-sight motion k_t
        Ls = []
        s_light = []
        ok = True
        for k in ks:
            P1 = cb['C'] + k * t0 * d_ray
            if P1[2] - r < 0.04:
                ok = False
                break
            s1 = shadow_floor_pt(P1, L0)
            Lt = (P0 - s1) if abs(k - 1.0) > 1e-9 else L0.copy()
            Lt = Lt / np.linalg.norm(Lt)
            el_t = math.degrees(math.asin(max(-1.0, min(1.0, float(Lt[2])))))
            if el_t < 28.0 or el_t > 78.0:
                ok = False
                break
            uv_s, z_s = CPL.project_point(cb, s1)
            if not (45 < uv_s[0] < W - 45 and 35 < uv_s[1] < H - 30 and abs(s1[0]) < hw - 0.55 and 1.2 < s1[1] < rd - 0.6):
                ok = False
                break
            Ls.append(Lt)
            s_light.append(s1)
        if not ok:
            continue

        # Check shadow moves clearly in intended vertical direction
        uv0 = CPL.project_point(cb, s_light[0])[0]
        uv1 = CPL.project_point(cb, s_light[-1])[0]
        dv = float(uv1[1] - uv0[1])
        want = 1.0 if direction == 'down' else -1.0
        if math.hypot(float(uv1[0] - uv0[0]), dv) < 14.0 or want * dv < 8.0:
            continue

        # Real-motion ball trajectory at constant height zb matching depth ratio k_t
        zd0 = float(np.dot(P0 - cb['C'], cb['F']))
        Preal = []
        s_real = []
        for k in ks:
            # Move radially in XY from camera XY foot so z-depth = k * zd0 at constant height zb
            rel_z_part = (zb - cb['C'][2]) * cb['F'][2]
            xy_dot = (P0[0] - cb['C'][0]) * cb['F'][0] + (P0[1] - cb['C'][1]) * cb['F'][1]
            s_scale = (k * zd0 - rel_z_part) / xy_dot
            Pr = np.array([cb['C'][0] + s_scale * (P0[0] - cb['C'][0]),
                           cb['C'][1] + s_scale * (P0[1] - cb['C'][1]),
                           zb], dtype=np.float64)
            uv_b, _ = CPL.project_point(cb, Pr)
            sr = shadow_floor_pt(Pr, L0)
            uv_sr, _ = CPL.project_point(cb, sr)
            if not (55 < uv_b[0] < W - 55 and 40 < uv_b[1] < H - 40 and
                    45 < uv_sr[0] < W - 45 and 35 < uv_sr[1] < H - 30 and
                    abs(Pr[0]) < hw - 0.6 and 1.8 < Pr[1] < rd - 0.8 and
                    abs(sr[0]) < hw - 0.5 and 1.2 < sr[1] < rd - 0.6):
                ok = False
                break
            Preal.append(Pr)
            s_real.append(sr)
        if not ok:
            continue

        # Place 3 distinct realistic reference poles well clear of the ball & its shadows
        poles = []
        ball_xy = [np.array([P0[0], P0[1]])] + [np.array([p[0], p[1]]) for p in Preal] + \
                  [np.array([s[0], s[1]]) for s in s_light + s_real]
        for pi in range(3):
            placed = False
            for _ in range(300):
                up = float(rng.uniform(0.14, 0.86) * W)
                vp = float(rng.uniform(0.48, 0.82) * H)
                dr = CPL.pixel_to_ray(cb, up, vp)
                if dr[2] >= -1e-4:
                    continue
                tp = -cb['C'][2] / dr[2]
                X = cb['C'] + tp * dr
                px, py = float(X[0]), float(X[1])
                prad = float(rng.uniform(0.045, 0.065))
                ph = float(rng.uniform(0.45, 0.72))
                if abs(px) > hw - 0.65 or py < 2.1 or py > rd - 1.2:
                    continue
                # Check top of pole projects cleanly inside frame & clear of ball silhouette
                uv_top, _ = CPL.project_point(cb, np.array([px, py, ph]))
                uv_base, _ = CPL.project_point(cb, np.array([px, py, 0.0]))
                if not (35 < uv_top[0] < W - 35 and 25 < uv_top[1] < H - 25):
                    continue
                if abs(uv_base[0] - ub) < 75 and abs(uv_top[0] - ub) < 75:
                    continue
                # Check pole & its shadow tips stay inside room and clear of ball zone + other poles
                c2 = np.array([px, py])
                tips = [c2 - (ph / L[2]) * L[:2] for L in Ls]
                if any(abs(q[0]) > hw - 0.35 or q[1] < 1.0 or q[1] > rd - 0.4 for q in tips):
                    continue
                if any(np.linalg.norm(c2 - bxy) < 0.75 for bxy in ball_xy):
                    continue
                if any(np.linalg.norm(tpt - bxy) < 0.55 for tpt in tips for bxy in ball_xy):
                    continue
                if any(np.linalg.norm(c2 - np.array([q['cx'], q['cy']])) < 0.85 for q in poles):
                    continue
                poles.append(dict(cx=px, cy=py, rad=prad, h=ph))
                placed = True
                break
            if not placed:
                ok = False
                break
        if ok and len(poles) == 3:
            return dict(
                li=li, direction=direction, k_end=float(k_end), ks=ks,
                P0=P0, r=r, L0=L0, Ls=Ls, Preal=Preal, s_light=s_light, s_real=s_real,
                poles=poles, ball_uv=[ub, vb], preset_id=preset['id'],
            )
    raise RuntimeError(f'Failed to sample clean layout {li}')


def rasterize_shadow_union(cb: dict, lay: dict) -> np.ndarray:
    """Conservative binary mask covering every shadow cast by ball or poles across all frames."""
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    dx = (xx - cb['cx']) / cb['f']
    dy = -(yy - cb['cy']) / cb['f']
    rx = cb['F'][0] + dx * cb['R'][0] + dy * cb['U'][0]
    ry = cb['F'][1] + dx * cb['R'][1] + dy * cb['U'][1]
    rz = cb['F'][2] + dx * cb['R'][2] + dy * cb['U'][2]
    valid = rz < -1e-6
    t = np.where(valid, -cb['C'][2] / np.where(valid, rz, -1.0), -1.0)
    fx = cb['C'][0] + t * rx
    fy = cb['C'][1] + t * ry

    excl = np.zeros((H, W), dtype=bool)
    r_pad = lay['r'] * 2.2
    for s in lay['s_light'] + lay['s_real']:
        excl |= valid & (t > 0) & (((fx - s[0]) ** 2 + (fy - s[1]) ** 2) <= r_pad ** 2)

    # Exclude pole shadows (segment from pole base to tip for every light direction)
    for po in lay['poles']:
        c2 = np.array([po['cx'], po['cy']])
        for L in lay['Ls']:
            tip = c2 - (po['h'] / L[2]) * L[:2]
            vx, vy = tip[0] - c2[0], tip[1] - c2[1]
            v2 = vx * vx + vy * vy + 1e-8
            proj = np.clip(((fx - c2[0]) * vx + (fy - c2[1]) * vy) / v2, 0.0, 1.0)
            qx, qy = c2[0] + proj * vx, c2[1] + proj * vy
            dist2 = (fx - qx) ** 2 + (fy - qy) ** 2
            excl |= valid & (t > 0) & (dist2 <= (po['rad'] * 2.8) ** 2)
    return excl


def render_one_layout(li: int, out_root: Path, samples: int = 48, threads: int = 0, quick_test: bool = False):
    t0 = time.time()
    preset = CPL.SCENE_PRESETS[li % len(CPL.SCENE_PRESETS)]
    ldir = out_root / f'L{li:02d}'
    for c in CLIPS:
        (ldir / c).mkdir(parents=True, exist_ok=True)
    aux_dir = str(ldir / '_aux_exr')

    scene = CPL.reset_scene(width=W, height=H, samples=samples, threads=threads)
    CPL.setup_world_sky(
        scene,
        sun_elev_deg=preset['sun_elev'],
        sun_azim_deg=preset['sun_azim'],
        outdoor=preset['outdoor'],
        ambient_strength=preset['ambient'] * 0.9,
    )
    CPL.build_architectural_room(scene, preset)

    cam = CPL.make_camera(scene, loc=(0.0, 0.0, 1.40), look_at=(0.0, 4.4, 0.25), fov_deg=52.0)
    cb = CPL.camera_basis(cam, W, H)

    lay = sample_layout_geometry(li, preset, cb)
    sun = CPL.add_directional_sun(
        scene, 'OrbitSun',
        dir_to_light=tuple(lay['L0']),
        energy=preset['sun_energy'] * 1.1,
        angle_deg=2.8,
        color=(1.0, 0.97, 0.92),
    )

    # Create PBR probe sphere (pass_index = 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=lay['r'],
                                         location=tuple(lay['P0']))
    ball = bpy.context.active_object
    ball.name = 'ProbeBall'
    bpy.ops.object.shade_smooth()
    ball.pass_index = 1
    ball.data.materials.append(CPL.mat_sphere_pbr('BallPBR', color=preset['ball_color'], rough=0.35, metallic=0.04))

    # Create 3 realistic PBR reference poles (pass_index = 2, 3, 4)
    pole_mats = [
        CPL.mat_sphere_pbr('PoleSteel', color=(0.55, 0.56, 0.58, 1), rough=0.28, metallic=0.65),
        CPL.mat_wood_planks('PoleWalnut', c1=(0.24, 0.14, 0.08, 1), c2=(0.18, 0.10, 0.06, 1), scale=6.0, rough=0.42),
        CPL.mat_plaster_wall('PoleStone', color=(0.66, 0.64, 0.60, 1), rough=0.72, bump_str=0.08),
    ]
    pole_objs = []
    for j, po in enumerate(lay['poles']):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32, radius=po['rad'], depth=po['h'],
            location=(po['cx'], po['cy'], po['h'] / 2.0),
        )
        o = bpy.context.active_object
        o.name = f'RefPole_{j}'
        bpy.ops.object.shade_smooth()
        o.pass_index = j + 2
        o.data.materials.append(pole_mats[j])
        pole_objs.append(o)

    def set_poles_visible(vis: bool):
        for o in pole_objs:
            o.hide_render = not vis

    frames_to_render = [0, 5, 10, 15] if quick_test else list(range(T))

    imgs = {c: [None] * T for c in CLIPS}
    depth_base = None
    ball_cov_P0 = None
    ref_cov = np.zeros((3, H, W), dtype=np.uint8)
    ball_cov_ball = np.zeros((T, H, W), dtype=np.uint8)
    gt_ball_depth = [0.0] * T

    # 1. light_ref: 3 poles visible, ball stationary at P0, Sun orbits along Ls[t]
    set_poles_visible(True)
    ball.location = Vector(tuple(lay['P0']))
    for t in frames_to_render:
        CPL.set_sun_direction(sun, tuple(lay['Ls'][t]))
        out_png = str(ldir / 'light_ref' / f'f{t:02d}.png')
        d, oidx = CPL.render_rgb_and_passes(scene, out_png, aux_dir=aux_dir, need_passes=(t == 0))
        imgs['light_ref'][t] = np.array(Image.open(out_png).convert('RGB'))
        if t == 0:
            depth_base = d.copy()
            ball_cov_P0 = ((oidx > 0.5) & (oidx < 1.5)).astype(np.uint8) * 255
            for j in range(3):
                ref_cov[j] = ((oidx > (j + 1.5)) & (oidx < (j + 2.5))).astype(np.uint8) * 255
            ball_cov_ball[0] = ball_cov_P0.copy()
            bm0 = ndimage.binary_erosion(ball_cov_P0 >= 255, iterations=2)
            gt_ball_depth[0] = float(np.median(depth_base[bm0]))

    # 2. light_noref: poles hidden, ball stationary at P0, Sun orbits along Ls[t]
    set_poles_visible(False)
    ball.location = Vector(tuple(lay['P0']))
    for t in frames_to_render:
        CPL.set_sun_direction(sun, tuple(lay['Ls'][t]))
        out_png = str(ldir / 'light_noref' / f'f{t:02d}.png')
        CPL.render_rgb_and_passes(scene, out_png, need_passes=False)
        imgs['light_noref'][t] = np.array(Image.open(out_png).convert('RGB'))

    # 3. ball: 3 poles visible, Sun FIXED at L0, ball moves along Preal[t]
    set_poles_visible(True)
    CPL.set_sun_direction(sun, tuple(lay['L0']))
    for t in frames_to_render:
        out_png = str(ldir / 'ball' / f'f{t:02d}.png')
        if t == 0:
            # Frame 0 of ball is identical to frame 0 of light_ref!
            Image.fromarray(imgs['light_ref'][0]).save(out_png)
            imgs['ball'][0] = imgs['light_ref'][0].copy()
            continue
        ball.location = Vector(tuple(lay['Preal'][t]))
        d, oidx = CPL.render_rgb_and_passes(scene, out_png, aux_dir=aux_dir, need_passes=True)
        imgs['ball'][t] = np.array(Image.open(out_png).convert('RGB'))
        cov_t = ((oidx > 0.5) & (oidx < 1.5)).astype(np.uint8) * 255
        ball_cov_ball[t] = cov_t
        bm_t = ndimage.binary_erosion(cov_t >= 255, iterations=2)
        gt_ball_depth[t] = float(np.median(d[bm_t])) if bm_t.any() else float(np.dot(lay['Preal'][t] - cb['C'], cb['F']))

    if os.path.isdir(aux_dir):
        try:
            os.rmdir(aux_dir)
        except OSError:
            pass

    if quick_test:
        print(f'[L{li:02d}] QUICK TEST ({preset["id"]}, {lay["direction"]}) done in {time.time()-t0:.1f}s -> {ldir}', flush=True)
        return

    # Build clean alignment masks (unchanged background outside ball, poles, shadows + 8px dilation)
    obj_union = (ball_cov_P0 > 0) | (ball_cov_ball > 0).any(0) | (ref_cov > 0).any(0)
    sh_union = rasterize_shadow_union(cb, lay)
    excl = ndimage.binary_dilation(obj_union | sh_union, iterations=8)
    border = np.zeros((H, W), dtype=bool)
    border[:4] = border[-4:] = True
    border[:, :4] = border[:, -4:] = True
    align = (~excl) & (~border) & np.isfinite(depth_base) & (depth_base > 0)
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    ub, vb = lay['ball_uv']
    local = align & (np.abs(xx - ub) <= 120) & (np.abs(yy - vb) <= 120)

    np.savez_compressed(
        ldir / 'data.npz',
        depth_base=np.nan_to_num(depth_base, nan=0.0).astype(np.float32),
        ball_cov_P0=ball_cov_P0,
        ball_cov_ball=ball_cov_ball,
        ref_cov=ref_cov,
        align=align,
        local=local,
    )

    meta = dict(
        T=T,
        layout_id=li,
        preset=preset['id'],
        direction=lay['direction'],
        k_end=lay['k_end'],
        ks=lay['ks'],
        implied_log_change=[math.log(k) for k in lay['ks']],
        gt_ball_depth=gt_ball_depth,
        true_log_change_ball=[math.log(g / gt_ball_depth[0]) for g in gt_ball_depth],
        L0_elev_azim=elev_azim_deg(lay['L0']),
        L_elev_azim=[elev_azim_deg(L) for L in lay['Ls']],
        ball_uv=lay['ball_uv'],
        align_pixels=int(align.sum()),
        local_align_pixels=int(local.sum()),
        png_sha256={c: [sha_u8(imgs[c][t]) for t in range(T)] for c in CLIPS},
        render=dict(W=W, H=H, samples=samples, seconds=float(time.time() - t0)),
    )
    with open(ldir / 'meta.json', 'w') as f:
        json.dump(meta, f, indent=1)

    print(f'[L{li:02d}] COMPLETE ({preset["id"]}, {lay["direction"]}) 47 frames in {time.time()-t0:.1f}s | '
          f'align_px={int(align.sum())} | gt_ball_z: {gt_ball_depth[0]:.3f} -> {gt_ball_depth[-1]:.3f}m', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/exp4.yaml")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true", help="First scene/layout with fewer samples")
    parser.add_argument("--mode", choices=["orbiting_sun"], default="orbiting_sun")
    args = parser.parse_args()
    rc = load_config(args.config)["rendering"]
    samples = int(rc["smoke_samples" if args.smoke else "samples"])
    args.out.mkdir(parents=True, exist_ok=True)
    for layout in range(1 if args.smoke else rc["n_layouts"]):
        render_one_layout(layout, args.out, samples=samples, threads=args.threads)


if __name__ == "__main__":
    main()
