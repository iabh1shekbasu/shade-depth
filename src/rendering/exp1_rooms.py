"""Experiment 1 Cycles renderer: 12 architectural rooms x 10 lighting conditions (H1).

Ported directly from the evaluated stimulus generator (``exp1b_lighting/render_exp1b.py``) so
re-rendering produces the exact lighting, fixed-ray pose geometry, physical 16-panel N1 lightbox,
N2 pixel-matched ball compositing, and L bright floor patch control used for ``results/exp1_cast_shadow_lighting.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector
from PIL import Image
from scipy import ndimage

from src.config import load_config, set_seed
from src.rendering import pbr_library as CPL

BASE_W = BASE_H = 512
NE = 5
ND = 5
BASE_R_PX = 25.0
BASE_XB = 256.0
BASE_YBS = [242.0, 260.0, 278.0, 296.0, 314.0]
ALPHAS = [1.00, 0.90, 0.81, 0.72, 0.64]  # j=0 resting contact; j=1..4 floating

CORE_CONDS = ("S1", "N1", "N2", "S2a", "S2b", "S2c")
EXTRA_CONDS = ("S3_hard", "S3_med", "S3_soft", "L")
ALL_CONDS = CORE_CONDS + EXTRA_CONDS


def srgb_to_lin(u8: np.ndarray) -> np.ndarray:
    """Convert uint8 sRGB image array to linear reflectance in [0, 1]."""
    x = u8.astype(np.float64) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def luminance(u8: np.ndarray) -> np.ndarray:
    """Compute Rec.709 linear luminance from a uint8 RGB array."""
    lin = srgb_to_lin(u8)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def sun_vec_from_elev_azim(elev_deg: float, azim_deg: float, ly_scale: float = 0.25) -> np.ndarray:
    """Convert elevation and azimuth angles (degrees) into a unit vector toward the light."""
    el = math.radians(elev_deg)
    az = math.radians(azim_deg)
    lx = math.cos(el) * math.sin(az)
    ly = -math.cos(el) * math.cos(az) * ly_scale
    lz = math.sin(el)
    v = np.array([lx, ly, lz], dtype=np.float64)
    return v / np.linalg.norm(v)


def rasterize_floor_ellipse_mask(
    cb: dict,
    width: int,
    height: int,
    center_xy: tuple[float, float],
    r_minor: float,
    r_major: float,
    yaw_rad: float,
    z_floor: float = 0.0,
) -> np.ndarray:
    """Rasterize the projected 3D floor shadow ellipse into image space."""
    yy, xx = np.mgrid[0:height, 0:width] + 0.5
    dx = (xx - cb["cx"]) / cb["f"]
    dy = -(yy - cb["cy"]) / cb["f"]
    rx = cb["F"][0] + dx * cb["R"][0] + dy * cb["U"][0]
    ry = cb["F"][1] + dx * cb["R"][1] + dy * cb["U"][1]
    rz = cb["F"][2] + dx * cb["R"][2] + dy * cb["U"][2]
    valid = rz < -1e-6
    t = np.where(valid, (z_floor - cb["C"][2]) / np.where(valid, rz, -1.0), -1.0)
    px = cb["C"][0] + t * rx
    py = cb["C"][1] + t * ry
    ox = px - center_xy[0]
    oy = py - center_xy[1]
    ca, sa = math.cos(-yaw_rad), math.sin(-yaw_rad)
    lx = ca * ox - sa * oy
    ly = sa * ox + ca * oy
    inside = valid & (t > 0) & (((lx / max(r_major, 1e-4)) ** 2 + (ly / max(r_minor, 1e-4)) ** 2) <= 1.0)
    return inside.astype(np.float32)


def get_light_specs(preset: dict, cond: str) -> dict:
    """Return exact physical Cycles lighting parameters for each Experiment 1 condition.

    Multi-light S2a/S2b/S2c use asymmetric scaled sun energies and distinct directions
    so nearest shadow, darkest shadow, and mean shadow depth are decorrelated.
    """
    e0 = float(preset["sun_energy"])
    el0 = float(preset["sun_elev"])
    az0 = float(preset["sun_azim"])
    amb0 = float(preset["ambient"])

    if cond in ("S1", "N2", "L"):
        l0 = sun_vec_from_elev_azim(el0, az0, ly_scale=0.25)
        return dict(
            mode="suns",
            ambient=amb0,
            outdoor=preset["outdoor"],
            suns=[dict(vec=l0, energy=e0, angle_deg=3.4, color=(1.0, 0.97, 0.92))],
        )
    if cond == "S3_hard":
        l0 = sun_vec_from_elev_azim(el0, az0, ly_scale=0.25)
        return dict(
            mode="suns",
            ambient=amb0,
            outdoor=preset["outdoor"],
            suns=[dict(vec=l0, energy=e0, angle_deg=0.5, color=(1.0, 0.97, 0.92))],
        )
    if cond == "S3_med":
        l0 = sun_vec_from_elev_azim(el0, az0, ly_scale=0.25)
        return dict(
            mode="suns",
            ambient=amb0,
            outdoor=preset["outdoor"],
            suns=[dict(vec=l0, energy=e0, angle_deg=10.0, color=(1.0, 0.97, 0.92))],
        )
    if cond == "S3_soft":
        l0 = sun_vec_from_elev_azim(el0, az0, ly_scale=0.25)
        return dict(
            mode="suns",
            ambient=amb0,
            outdoor=preset["outdoor"],
            suns=[dict(vec=l0, energy=e0, angle_deg=28.0, color=(1.0, 0.97, 0.92))],
        )
    if cond == "S2a":
        v_dark = np.array([0.28, 0.34, 0.90], dtype=np.float64)
        v_dark /= np.linalg.norm(v_dark)
        v_near = np.array([-0.34, -0.32, 0.88], dtype=np.float64)
        v_near /= np.linalg.norm(v_near)
        return dict(
            mode="suns",
            ambient=amb0 * 0.75,
            outdoor=preset["outdoor"],
            suns=[
                dict(vec=v_dark, energy=e0 * 0.65, angle_deg=3.2, color=(1.0, 0.97, 0.92)),
                dict(vec=v_near, energy=e0 * 0.45, angle_deg=3.2, color=(0.95, 0.97, 1.0)),
            ],
        )
    if cond == "S2b":
        v0 = np.array([0.16, 0.38, 0.91], dtype=np.float64)
        v0 /= np.linalg.norm(v0)
        v1 = np.array([-0.46, 0.04, 0.89], dtype=np.float64)
        v1 /= np.linalg.norm(v1)
        v2 = np.array([0.36, -0.34, 0.87], dtype=np.float64)
        v2 /= np.linalg.norm(v2)
        return dict(
            mode="suns",
            ambient=amb0 * 0.60,
            outdoor=preset["outdoor"],
            suns=[
                dict(vec=v0, energy=e0 * 0.54, angle_deg=3.0, color=(1.0, 0.97, 0.92)),
                dict(vec=v1, energy=e0 * 0.34, angle_deg=3.0, color=(0.98, 0.98, 1.0)),
                dict(vec=v2, energy=e0 * 0.24, angle_deg=3.0, color=(0.96, 0.98, 1.0)),
            ],
        )
    if cond == "S2c":
        v0 = np.array([0.24, 0.44, 0.86], dtype=np.float64)
        v0 /= np.linalg.norm(v0)
        v1 = np.array([-0.48, 0.24, 0.84], dtype=np.float64)
        v1 /= np.linalg.norm(v1)
        v2 = np.array([0.48, -0.18, 0.86], dtype=np.float64)
        v2 /= np.linalg.norm(v2)
        v3 = np.array([-0.28, -0.44, 0.85], dtype=np.float64)
        v3 /= np.linalg.norm(v3)
        return dict(
            mode="suns",
            ambient=amb0 * 0.35,
            outdoor=preset["outdoor"],
            suns=[
                dict(vec=v0, energy=e0 * 0.42, angle_deg=2.4, color=(1.0, 0.97, 0.92)),
                dict(vec=v1, energy=e0 * 0.32, angle_deg=2.4, color=(0.98, 0.98, 1.0)),
                dict(vec=v2, energy=e0 * 0.25, angle_deg=2.4, color=(0.97, 0.98, 1.0)),
                dict(vec=v3, energy=e0 * 0.20, angle_deg=2.4, color=(0.96, 0.97, 1.0)),
            ],
        )
    if cond == "N1":
        return dict(mode="omnidirectional", ambient=0.65, outdoor=False, suns=[])
    raise ValueError(f"Unknown Experiment 1 lighting condition: {cond}")


def apply_lighting(scene: bpy.types.Scene, preset: dict, cond: str) -> dict:
    """Remove existing lights and build the exact Cycles lighting rig for ``cond``."""
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light, do_unlink=True)

    spec = get_light_specs(preset, cond)
    if spec["mode"] == "suns":
        CPL.setup_world_sky(
            scene,
            sun_elev_deg=preset["sun_elev"],
            sun_azim_deg=preset["sun_azim"],
            outdoor=spec["outdoor"],
            ambient_strength=spec["ambient"],
        )
        for idx, s in enumerate(spec["suns"]):
            CPL.add_directional_sun(
                scene,
                f"Sun_{cond}_{idx}",
                dir_to_light=tuple(s["vec"]),
                energy=s["energy"],
                angle_deg=s["angle_deg"],
                color=s["color"],
            )
    elif spec["mode"] == "omnidirectional":
        # Physical wrap-around no-shadow lightbox (ball.visible_shadow stays True):
        # 16 symmetric inward-facing perimeter softboxes across 2 tiers x 8 azimuths.
        CPL.setup_world_sky(
            scene,
            outdoor=False,
            ambient_strength=0.34,
            sky_tint=(0.98, 0.97, 0.95),
        )
        rw = float(preset["room_w"])
        rd = float(preset["room_d"])
        hw = rw * 0.5
        e0 = float(preset["sun_energy"])
        s1_vert = e0 * math.sin(math.radians(float(preset["sun_elev"])))
        area_scale = (rw * rd) / (5.8 * 10.5) * (s1_vert / 3.76)

        def add_wall_panel(name: str, loc, aim_vec, sx: float, sy: float, energy: float, spread_deg: float):
            ld = bpy.data.lights.new(name, type="AREA")
            ld.shape = "RECTANGLE"
            ld.size = sx
            ld.size_y = sy
            ld.energy = energy * area_scale
            ld.spread = math.radians(spread_deg)
            ld.color = (1.0, 0.98, 0.96)
            lo = bpy.data.objects.new(name, ld)
            scene.collection.objects.link(lo)
            lo.location = Vector(loc)
            lo.rotation_euler = Vector(aim_vec).to_track_quat("-Z", "Y").to_euler()
            lo.visible_camera = False
            lo.visible_glossy = False
            return lo

        for tier, zc, zh, dz_aim, p_side, p_end, p_diag, sp in [
            ("Low", 0.12, 0.16, -0.20, 48.0, 145.0, 145.0, 150.0),
            ("Mid", 1.12, 1.15, -0.80, 26.0, 62.0, 62.0, 120.0),
        ]:
            add_wall_panel(f"N1_{tier}_L", (-hw + 0.08, rd * 0.48, zc), (1, 0, dz_aim), rd + 0.8, zh, p_side, sp)
            add_wall_panel(f"N1_{tier}_R", (hw - 0.08, rd * 0.48, zc), (-1, 0, dz_aim), rd + 0.8, zh, p_side, sp)
            add_wall_panel(f"N1_{tier}_B", (0.0, rd - 0.08, zc), (0, -1, dz_aim), rw + 0.2, zh, p_end, sp)
            add_wall_panel(f"N1_{tier}_F", (0.0, -0.35, zc), (0, 1, dz_aim), rw + 0.2, zh, p_end * 0.72, sp)
            for cname, cx_c, cy_c, ax, ay in [
                ("FL", -hw + 0.15, -0.20, 1, 1),
                ("FR", hw - 0.15, -0.20, -1, 1),
                ("BL", -hw + 0.15, rd - 0.15, 1, -1),
                ("BR", hw - 0.15, rd - 0.15, -1, -1),
            ]:
                add_wall_panel(
                    f"N1_{tier}_{cname}",
                    (cx_c, cy_c, zc),
                    (ax * 0.707, ay * 0.707, dz_aim),
                    min(rw, rd) * 0.75,
                    zh,
                    p_diag,
                    sp,
                )
    return spec


def shadow_floor_masks_for_cond(
    cb: dict,
    width: int,
    height: int,
    p_ball: np.ndarray,
    radius: float,
    spec: dict,
) -> list[dict]:
    """Compute exact 3D floor shadow ellipses and pixel masks for every directional light in ``spec``."""
    out = []
    for idx, s in enumerate(spec["suns"]):
        lv = s["vec"]
        s_pt = p_ball - (p_ball[2] / lv[2]) * lv
        s_pt[2] = 0.0
        yaw_sh = math.atan2(lv[1], lv[0])
        stretch = 1.0 / max(lv[2], 0.25)
        uv, z_cam = CPL.project_point(cb, s_pt)
        mask = rasterize_floor_ellipse_mask(
            cb,
            width,
            height,
            (float(s_pt[0]), float(s_pt[1])),
            radius * 1.08,
            radius * stretch * 1.08,
            yaw_sh,
        )
        out.append(
            dict(
                idx=idx,
                energy=float(s["energy"]),
                S_xyz=s_pt.tolist(),
                uv=uv.tolist(),
                z_cam=float(z_cam),
                mask=mask,
                yaw=yaw_sh,
                stretch=stretch,
            )
        )
    return out


def render_room(
    preset: dict,
    out_root: Path,
    conds: tuple[str, ...],
    width: int = BASE_W,
    height: int = BASE_H,
    samples: int = 64,
    threads: int = 8,
    fov_deg: float = 50.0,
    camera_loc: tuple[float, float, float] = (0.0, 0.0, 1.45),
    camera_look_at: tuple[float, float, float] = (0.0, 4.8, 0.12),
    seed: int = 42,
    smoke: bool = False,
    pose_list: list[tuple[int, int]] | None = None,
) -> list[Path]:
    """Render one Experiment 1 room directory matching the evaluated ``exp1b_lighting`` layout."""
    t0 = time.time()
    sid = preset["id"]
    sdir = out_root / sid
    sdir.mkdir(parents=True, exist_ok=True)
    aux_dir = sdir / f"_exr_tmp_{os.getpid()}"
    aux_dir.mkdir(parents=True, exist_ok=True)

    scale_x = float(width) / float(BASE_W)
    scale_y = float(height) / float(BASE_H)
    xb = BASE_XB * scale_x
    ybs = [y * scale_y for y in BASE_YBS]
    r_px = BASE_R_PX * min(scale_x, scale_y)

    scene = CPL.reset_scene(width=width, height=height, samples=samples, threads=threads)
    scene.cycles.seed = seed
    CPL.build_architectural_room(scene, preset, walls_cast_shadow=False)
    if "Floor" in bpy.data.objects:
        bpy.data.objects["Floor"].pass_index = 2
    cam = CPL.make_camera(scene, loc=camera_loc, look_at=camera_look_at, fov_deg=fov_deg)
    cb = CPL.camera_basis(cam, width, height)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=(0, 5, 1))
    ball = bpy.context.active_object
    ball.name = "ProbeBall"
    bpy.ops.object.shade_smooth()
    ball.pass_index = 1
    ball.data.materials.append(CPL.mat_sphere_pbr("BallPBR", color=preset["ball_color"], rough=0.32, metallic=0.04))

    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 5, -10))
    patch_light = bpy.context.active_object
    patch_light.name = "WhiteBlobPatch"
    patch_light.pass_index = 0
    patch_light.visible_shadow = False
    patch_light.data.materials.append(CPL.mat_soft_floor_patch("WhiteBlobMat", is_light=True, strength=0.68))

    def hide_all() -> None:
        ball.hide_render = True
        patch_light.hide_render = True

    def place_ball(p_ball: np.ndarray, rad: float, cast_shadow: bool) -> None:
        ball.hide_render = False
        ball.location = Vector((float(p_ball[0]), float(p_ball[1]), float(p_ball[2])))
        ball.scale = Vector((rad, rad, rad))
        ball.visible_shadow = cast_shadow

    def place_patch(sx: float, sy: float, r_minor: float, r_major: float, yaw: float) -> None:
        patch_light.hide_render = False
        patch_light.location = Vector((float(sx), float(sy), 0.003))
        patch_light.rotation_euler = Euler((0.0, 0.0, float(yaw)), "XYZ")
        patch_light.scale = Vector((r_major * 1.35, r_minor * 1.35, 1.0))

    poses = {}
    gt_ball_z = np.zeros((NE, ND), dtype=np.float32)
    for i, yb in enumerate(ybs):
        d_ray = CPL.pixel_to_ray(cb, xb, yb)
        cos_f = float(np.dot(d_ray, cb["F"]))
        c_r = cos_f * (r_px / cb["f"])
        t_contact = float(cb["C"][2] / (-d_ray[2] + c_r))
        for j, alpha in enumerate(ALPHAS):
            t_j = alpha * t_contact
            p_j = cb["C"] + t_j * d_ray
            r_j = t_j * c_r
            poses[(i, j)] = (p_j, r_j)
            gt_ball_z[i, j] = float(np.dot(p_j - cb["C"], cb["F"]))

    # Smoke mode renders all 4 floating poses on middle ray e2 so fit_ws_slope gets >= 4 finite points.
    if pose_list is None:
        pose_list = [(2, 1), (2, 2), (2, 3), (2, 4)] if smoke else [(i, j) for i in range(NE) for j in range(ND)]

    bg_group = {
        "S1": "S1",
        "N2": "S1",
        "L": "S1",
        "S3_hard": "S1",
        "S3_med": "S1",
        "S3_soft": "S1",
        "N1": "N1",
        "S2a": "S2a",
        "S2b": "S2b",
        "S2c": "S2c",
    }
    bg_rendered: dict[str, bool] = {}
    bg_imgs: dict[str, np.ndarray] = {}
    gt_z = None
    floor_mask = None
    ball_masks = np.zeros((NE, height, width), dtype=np.float32)
    ball_mask_done: set[int] = set()
    rendered_paths: list[Path] = []

    ordered = sorted(conds, key=lambda c: (0 if c == "S1" else 1, ALL_CONDS.index(c)))
    s1_imgs: dict[tuple[int, int], np.ndarray] = {}
    checks: dict = dict(scene=sid, pilot=smoke, shadow_checks=[], n1_floating=[], n1_resting=[], n2_vs_s1=[], s2_shadows={})
    shadow_masks_save: dict[str, np.ndarray] = {}

    for cond in ordered:
        spec = apply_lighting(scene, preset, cond)
        bkey = bg_group[cond]
        bg_path = sdir / f"BG_{bkey}.png"
        if bkey not in bg_rendered:
            hide_all()
            need_p = gt_z is None
            dz, oidx_bg = CPL.render_rgb_and_passes(scene, str(bg_path), aux_dir=str(aux_dir), need_passes=need_p)
            if dz is not None:
                gt_z = dz
                floor_mask = np.abs(oidx_bg - 2.0) < 0.25
            bg_rendered[bkey] = True
            bg_imgs[bkey] = np.array(Image.open(bg_path).convert("RGB"))
            rendered_paths.append(bg_path)

        bg_lum = luminance(bg_imgs[bkey])

        for i, j in pose_list:
            p_ball, rad = poses[(i, j)]
            out_png = sdir / f"{cond}_e{i}_d{j}.png"
            hide_all()
            need_mask = i not in ball_mask_done

            if cond == "N2":
                place_ball(p_ball, rad, cast_shadow=False)
            elif cond == "L":
                place_ball(p_ball, rad, cast_shadow=False)
                s1_sh = shadow_floor_masks_for_cond(cb, width, height, p_ball, rad, get_light_specs(preset, "S1"))[0]
                place_patch(s1_sh["S_xyz"][0], s1_sh["S_xyz"][1], rad, rad * s1_sh["stretch"], s1_sh["yaw"])
            else:
                place_ball(p_ball, rad, cast_shadow=True)

            _, oidx = CPL.render_rgb_and_passes(scene, str(out_png), aux_dir=str(aux_dir), need_passes=need_mask)
            rendered_paths.append(out_png)
            if need_mask:
                ball_masks[i] = (np.abs(oidx - 1.0) < 0.25).astype(np.float32)
                ball_mask_done.add(i)

            im = np.array(Image.open(out_png).convert("RGB"))
            bm = ball_masks[i] > 0.5
            bm_er = ndimage.binary_erosion(bm, iterations=2)

            if cond == "S1":
                s1_imgs[(i, j)] = im

            if cond == "N2" and (i, j) in s1_imgs:
                s1_im = s1_imgs[(i, j)]
                raw_diff = int(np.abs(im[bm_er].astype(int) - s1_im[bm_er].astype(int)).max()) if bm_er.any() else 0
                composited = False
                if raw_diff > 1:
                    im_comp = im.copy()
                    im_comp[bm] = s1_im[bm]
                    Image.fromarray(im_comp).save(out_png)
                    im = im_comp
                    composited = True
                post_diff = int(np.abs(im[bm_er].astype(int) - s1_im[bm_er].astype(int)).max()) if bm_er.any() else 0
                checks["n2_vs_s1"].append(
                    dict(
                        pose=f"e{i}_d{j}",
                        placement="resting" if j == 0 else "floating",
                        raw_max_ball_diff_u8=raw_diff,
                        composited_s1_ball=composited,
                        post_max_ball_diff_u8=post_diff,
                    )
                )

            if cond in ("S1", "S2a", "S2b", "S2c", "S3_hard", "S3_med", "S3_soft"):
                sh_list = shadow_floor_masks_for_cond(cb, width, height, p_ball, rad, spec)
                im_lum = luminance(im)
                ball_lit_lum = float(np.percentile(im_lum[bm_er], 80)) if bm_er.any() else 0.0
                sh_records = []
                all_sh_union = np.zeros((height, width), dtype=bool)
                for _si in sh_list:
                    all_sh_union |= _si["mask"] > 0.5
                all_sh_excl = ndimage.binary_dilation(all_sh_union, iterations=4)
                for sinfo in sh_list:
                    sm = (sinfo["mask"] > 0.5) & (~ndimage.binary_dilation(bm, iterations=2))
                    if sm.sum() < 10:
                        continue
                    ring = ndimage.binary_dilation(sm, iterations=18) & (~all_sh_excl) & (~ndimage.binary_dilation(bm, iterations=3))
                    sh_core_lum = float(np.percentile(im_lum[sm], 25))
                    sh_med_lum = float(np.median(im_lum[sm]))
                    bg_at_sh = float(np.median(bg_lum[sm]))
                    surr_lum = float(np.median(im_lum[ring])) if ring.sum() > 20 else bg_at_sh
                    darken_pct = float((bg_at_sh - sh_core_lum) / max(bg_at_sh, 1e-6) * 100.0)
                    darker_than_floor = bool(sh_core_lum < surr_lum and sh_med_lum < surr_lum)
                    darker_than_ball_lit = bool(sh_core_lum < ball_lit_lum and sh_med_lum < ball_lit_lum)
                    sh_records.append(
                        dict(
                            light_idx=sinfo["idx"],
                            energy=sinfo["energy"],
                            z_cam=sinfo["z_cam"],
                            sh_core_lum=round(sh_core_lum, 4),
                            sh_med_lum=round(sh_med_lum, 4),
                            surr_floor_lum=round(surr_lum, 4),
                            ball_lit_lum=round(ball_lit_lum, 4),
                            darken_pct=round(darken_pct, 2),
                            darker_than_floor=darker_than_floor,
                            darker_than_ball_lit=darker_than_ball_lit,
                        )
                    )
                    if smoke or cond in ("S1", "S2a", "S2b", "S2c"):
                        shadow_masks_save[f"{cond}_e{i}_d{j}_L{sinfo['idx']}"] = sinfo["mask"].astype(np.uint8)
                checks["shadow_checks"].append(
                    dict(
                        cond=cond,
                        pose=f"e{i}_d{j}",
                        placement="resting" if j == 0 else "floating",
                        n_lights=len(sh_list),
                        shadows=sh_records,
                        all_pass=all(x["darker_than_floor"] and x["darker_than_ball_lit"] for x in sh_records),
                    )
                )

    for leftover in aux_dir.glob("*"):
        try:
            leftover.unlink()
        except OSError:
            pass
    try:
        aux_dir.rmdir()
    except OSError:
        pass

    masks_payload = {
        "ball": ball_masks,
        "floor": floor_mask.astype(np.uint8) if floor_mask is not None else np.zeros((height, width), dtype=np.uint8),
        "gt_z": np.nan_to_num(gt_z, nan=0.0).astype(np.float32) if gt_z is not None else np.zeros((height, width), dtype=np.float32),
        **shadow_masks_save,
    }
    np.savez_compressed(sdir / "masks.npz", **masks_payload)

    meta = dict(
        experiment="exp1",
        scene=sid,
        pilot=smoke,
        conds=list(ordered),
        W=int(width),
        H=int(height),
        R=float(r_px),
        xb=float(xb),
        yb=list(ybs),
        alphas=list(ALPHAS),
        fov_deg=float(fov_deg),
        fx_px=float(cb["f"]),
        samples=int(samples),
        gt_ball_z=gt_ball_z.tolist(),
        seconds=float(time.time() - t0),
        checks=checks,
    )
    (sdir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return rendered_paths


def render_experiment1(
    out_dir: Path,
    cfg: dict,
    smoke: bool = False,
    threads: int = 8,
) -> list[Path]:
    """Render Experiment 1 rooms and lighting conditions, returning written PNG paths."""
    seed = int(cfg["seed"])
    set_seed(seed)
    rcfg = cfg["rendering"]
    width, height = rcfg["smoke_resolution"] if smoke else rcfg["resolution"]
    samples = int(rcfg["smoke_samples"] if smoke else rcfg["samples"])
    n_rooms = 1 if smoke else int(rcfg["n_rooms"])
    conds = ("S1", "N2") if smoke else tuple(rcfg["conditions"])
    fov_deg = float(rcfg["fov_deg"])
    camera_loc = tuple(rcfg["camera_loc"])
    camera_look_at = tuple(rcfg["camera_look_at"])

    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []
    for room_idx in range(n_rooms):
        preset = CPL.SCENE_PRESETS[room_idx % len(CPL.SCENE_PRESETS)]
        rendered.extend(
            render_room(
                preset=preset,
                out_root=out_dir,
                conds=conds,
                width=int(width),
                height=int(height),
                samples=samples,
                threads=threads,
                fov_deg=fov_deg,
                camera_loc=camera_loc,
                camera_look_at=camera_look_at,
                seed=seed,
                smoke=smoke,
            )
        )
    return rendered


def main() -> None:
    """CLI entry point for Experiment 1 Cycles rendering."""
    parser = argparse.ArgumentParser(description="Render Experiment 1 (cast-shadow lighting) in Blender 4.3 Cycles.")
    parser.add_argument("--config", default="configs/exp1.yaml")
    parser.add_argument("--out", required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    cfg = load_config(args.config)
    files = render_experiment1(Path(args.out), cfg, smoke=args.smoke, threads=args.threads)
    print(f"Exp 1 rendered {len(files)} frame(s) -> {args.out}")


if __name__ == "__main__":
    main()
