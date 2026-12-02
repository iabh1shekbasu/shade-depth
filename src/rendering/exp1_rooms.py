"""Experiment 1 Cycles renderer: 12 architectural rooms x 10 lighting conditions (H1)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from src.config import load_config, set_seed
from src.rendering import pbr_library as CPL


def sun_vec_from_elev_azim(elev_deg: float, azim_deg: float) -> tuple[float, float, float]:
    """Convert elevation and azimuth angles (degrees) into a unit vector toward the light."""
    el = math.radians(elev_deg)
    az = math.radians(azim_deg)
    return (math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))


def _place_ball_along_ray(
    cb: dict,
    height_z: float,
    radius: float,
    ball_obj: bpy.types.Object,
) -> tuple[float, float, float]:
    """Position the sphere along the camera's central visual ray at floor height ``height_z``."""
    cam_pos = np.asarray(cb["C"], dtype=np.float64)
    ray = CPL.pixel_to_ray(cb, cb["W"] * 0.5, cb["H"] * 0.48)
    t = (height_z - cam_pos[2]) / ray[2] if abs(ray[2]) > 1e-6 else 4.0
    t = float(np.clip(t, 2.2, 6.0))
    pos = cam_pos + t * ray
    ball_obj.location = Vector((float(pos[0]), float(pos[1]), float(pos[2])))
    ball_obj.scale = Vector((radius, radius, radius))
    return (float(pos[0]), float(pos[1]), float(pos[2]))


def _apply_condition_lighting(
    scene: bpy.types.Scene,
    ball_obj: bpy.types.Object,
    ball_pos: tuple[float, float, float],
    shadow_offset_y: float,
    cond: str,
) -> None:
    """Configure directional light and shadow visibility for an Experiment 1 condition."""
    for obj in list(scene.objects):
        if obj.type == "LIGHT" or obj.name.startswith("BrightPatch"):
            bpy.data.objects.remove(obj, do_unlink=True)

    bx, by, bz = ball_pos
    target_y = by + shadow_offset_y
    vec = np.array([0.08, by - target_y, max(bz, 0.35)], dtype=np.float64)
    vec /= max(float(np.linalg.norm(vec)), 1e-6)
    dir_light = (float(vec[0]), float(vec[1]), float(vec[2]))

    ball_obj.visible_shadow = cond not in ("N1", "N2", "L")
    if cond == "N1":
        CPL.setup_world_sky(scene, sun_elev_deg=70.0, sun_azim_deg=0.0, outdoor=False, ambient_strength=1.2)
    else:
        CPL.setup_world_sky(scene, sun_elev_deg=45.0, sun_azim_deg=20.0, outdoor=False, ambient_strength=0.35)
        angle_map = {"S3_hard": 0.5, "S3_med": 6.0, "S3_soft": 18.0}
        angle_deg = angle_map.get(cond, 2.0)
        CPL.add_directional_sun(scene, "KeySun", dir_light, energy=3.8, angle_deg=angle_deg)
        if cond in ("S2a", "S2b", "S2c"):
            extra_angles = {"S2a": [(40.0, -55.0)], "S2b": [(40.0, -55.0), (42.0, 55.0)], "S2c": [(38.0, -60.0), (38.0, 60.0), (50.0, 180.0)]}
            for idx, (el, az) in enumerate(extra_angles[cond]):
                CPL.add_directional_sun(scene, f"FillSun_{idx}", sun_vec_from_elev_azim(el, az), energy=1.6, angle_deg=8.0)
        if cond == "L":
            bpy.ops.mesh.primitive_plane_add(size=0.75, location=(bx, target_y, 0.004))
            patch = bpy.context.active_object
            patch.name = "BrightPatch"
            patch.visible_shadow = False
            patch.data.materials.append(CPL.mat_soft_floor_patch("BrightPatchMat", is_light=True, strength=0.75))


def render_experiment1(
    out_dir: Path,
    cfg: dict,
    smoke: bool = False,
    threads: int = 8,
) -> list[Path]:
    """Render Experiment 1 rooms and lighting conditions, returning written PNG paths."""
    set_seed(int(cfg["seed"]))
    rcfg = cfg["rendering"]
    width, height = rcfg["smoke_resolution"] if smoke else rcfg["resolution"]
    samples = int(rcfg["smoke_samples"] if smoke else rcfg["samples"])
    n_rooms = 1 if smoke else int(rcfg["n_rooms"])
    conds = ["S1", "N2"] if smoke else list(rcfg["conditions"])
    heights = [rcfg["ball_heights"][2]] if smoke else list(rcfg["ball_heights"])
    offsets = [rcfg["shadow_offsets"][2]] if smoke else list(rcfg["shadow_offsets"])

    out_dir.mkdir(parents=True, exist_ok=True)
    aux_dir = out_dir / "_exr_tmp"
    rendered: list[Path] = []

    for room_idx in range(n_rooms):
        preset = CPL.SCENE_PRESETS[room_idx % len(CPL.SCENE_PRESETS)]
        scene = CPL.reset_scene(width=width, height=height, samples=samples, threads=threads)
        CPL.build_architectural_room(scene, preset, walls_cast_shadow=False)
        cam = CPL.make_camera(
            scene,
            loc=tuple(rcfg["camera_loc"]),
            look_at=tuple(rcfg["camera_look_at"]),
            fov_deg=float(rcfg["fov_deg"]),
        )
        cb = CPL.camera_basis(cam, width, height)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(0.0, 4.0, 1.0))
        ball = bpy.context.active_object
        ball.name = "TargetBall"
        ball.pass_index = 1
        ball.data.materials.append(CPL.mat_sphere_pbr("BallMat", color=(0.76, 0.24, 0.18, 1.0), rough=0.32))

        for cond in conds:
            for hi, h_val in enumerate(heights):
                for si, s_off in enumerate(offsets):
                    ball_pos = _place_ball_along_ray(cb, float(h_val), radius=0.22, ball_obj=ball)
                    _apply_condition_lighting(scene, ball, ball_pos, float(s_off), cond)
                    stem = f"room{room_idx:02d}_{cond}_h{hi}_s{si}"
                    png_path = out_dir / f"{stem}.png"
                    depth, oidx = CPL.render_rgb_and_passes(scene, str(png_path), str(aux_dir), need_passes=True)
                    ball_mask = oidx == 1
                    bg_mask = (~ball_mask) & np.isfinite(depth)
                    np.save(out_dir / f"{stem}_gt_depth.npy", depth.astype(np.float32))
                    np.savez_compressed(out_dir / f"{stem}_masks.npz", ball=ball_mask, bg=bg_mask)
                    meta = {
                        "experiment": "exp1",
                        "room_idx": room_idx,
                        "condition": cond,
                        "height_m": float(h_val),
                        "shadow_offset_m": float(s_off),
                        "fx_px": float(cb["f"]),
                        "width": int(width),
                        "height": int(height),
                    }
                    (out_dir / f"{stem}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
                    rendered.append(png_path)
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
