"""Experiment 4 Cycles renderer: moving light, stationary ball + 3 reference poles."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import bpy
import numpy as np

from src.config import load_config, set_seed
from src.rendering import pbr_library as CPL


def render_experiment4(
    out_dir: Path,
    cfg: dict,
    mode: str = "pure_moving_shadow",
    smoke: bool = False,
    threads: int = 8,
) -> list[Path]:
    """Render Experiment 4 static-ball clips under pure moving shadows or orbiting sun."""
    set_seed(int(cfg["seed"]))
    rcfg = cfg["rendering"]
    width, height = rcfg["smoke_resolution"] if smoke else rcfg["resolution"]
    samples = int(rcfg["smoke_samples"] if smoke else rcfg["samples"])
    n_frames = int(rcfg["smoke_frames"] if smoke else rcfg["n_frames"])
    n_layouts = 1 if smoke else int(rcfg["n_layouts"])

    out_dir.mkdir(parents=True, exist_ok=True)
    aux_dir = out_dir / "_exr_tmp"
    rendered: list[Path] = []

    for li in range(n_layouts):
        preset = CPL.SCENE_PRESETS[li % len(CPL.SCENE_PRESETS)]
        scene = CPL.reset_scene(width=width, height=height, samples=samples, threads=threads)
        CPL.build_architectural_room(scene, preset, walls_cast_shadow=False)
        CPL.setup_world_sky(scene, sun_elev_deg=45.0, sun_azim_deg=15.0, outdoor=False, ambient_strength=0.4)
        sun = CPL.add_directional_sun(scene, "SweepSun", (0.0, -0.5, 0.85), energy=4.2, angle_deg=2.0)
        cam = CPL.make_camera(
            scene,
            loc=tuple(rcfg["camera_loc"]),
            look_at=tuple(rcfg["camera_look_at"]),
            fov_deg=float(rcfg["fov_deg"]),
        )
        cb = CPL.camera_basis(cam, width, height)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=22, radius=0.22, location=(0.0, 3.9, 0.92))
        ball = bpy.context.active_object
        ball.name = "StationaryBall"
        ball.pass_index = 1
        ball.data.materials.append(CPL.mat_sphere_pbr("Exp4BallMat", color=(0.82, 0.42, 0.16, 1.0), rough=0.30))

        # Three fixed cylindrical reference poles anchor the static 3D room metric.
        pole_mat = CPL.mat_sphere_pbr("PoleMat", color=(0.30, 0.34, 0.38, 1.0), rough=0.55)
        for pidx, (px, py) in enumerate([(-1.35, 3.0), (1.35, 4.2), (-1.10, 5.2)]):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=1.50, location=(px, py, 0.75))
            pole = bpy.context.active_object
            pole.name = f"RefPole_{pidx}"
            pole.pass_index = 2
            pole.data.materials.append(pole_mat)

        clip_dir = out_dir / f"layout_{li:02d}_{mode}"
        clip_dir.mkdir(parents=True, exist_ok=True)
        for fi in range(n_frames):
            frac = fi / max(n_frames - 1, 1)
            if mode == "pure_moving_shadow":
                dir_vec = (0.12, -0.60 + 0.95 * frac, 0.78)
            else:
                az = math.radians(-50.0 + 100.0 * frac)
                dir_vec = (math.sin(az) * 0.65, -math.cos(az) * 0.65, 0.76)
            CPL.set_sun_direction(sun, dir_vec)
            png_path = clip_dir / f"frame_{fi:03d}.png"
            depth, oidx = CPL.render_rgb_and_passes(scene, str(png_path), str(aux_dir), need_passes=True)
            ball_mask = oidx == 1
            bg_mask = (~ball_mask) & np.isfinite(depth)
            np.save(clip_dir / f"frame_{fi:03d}_gt_depth.npy", depth.astype(np.float32))
            np.savez_compressed(clip_dir / f"frame_{fi:03d}_masks.npz", ball=ball_mask, bg=bg_mask)
            rendered.append(png_path)

        meta = {
            "experiment": "exp4",
            "layout_idx": li,
            "mode": mode,
            "n_frames": n_frames,
            "fx_px": float(cb["f"]),
        }
        (clip_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return rendered


def main() -> None:
    """CLI entry point for Experiment 4 Cycles rendering."""
    parser = argparse.ArgumentParser(description="Render Experiment 4 (moving light, stationary ball) in Cycles.")
    parser.add_argument("--config", default="configs/exp4.yaml")
    parser.add_argument("--out", required=True)
    parser.add_argument("--mode", default="pure_moving_shadow", choices=["pure_moving_shadow", "orbiting_sun"])
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    cfg = load_config(args.config)
    files = render_experiment4(Path(args.out), cfg, mode=args.mode, smoke=args.smoke, threads=args.threads)
    print(f"Exp 4 rendered {len(files)} frame(s) -> {args.out}")


if __name__ == "__main__":
    main()
