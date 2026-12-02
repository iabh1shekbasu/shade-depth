"""Experiment 2 Cycles renderer: 4 worlds x 4x5 factorial grid with empty-plate compositing (H3)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from src.config import load_config, set_seed
from src.rendering import pbr_library as CPL

_WORLD_PRESET_IDX = {
    "E1_kersten_room": 0,
    "E2_open_lawn": 2,
    "E3_open_wood_plank": 4,
    "E4_granite_cobblestone": 6,
}


def render_experiment2(
    out_dir: Path,
    cfg: dict,
    smoke: bool = False,
    threads: int = 8,
) -> list[Path]:
    """Render Experiment 2 factorial clips using empty-plate compositing for shadow-absent clips."""
    set_seed(int(cfg["seed"]))
    rcfg = cfg["rendering"]
    width, height = rcfg["smoke_resolution"] if smoke else rcfg["resolution"]
    samples = int(rcfg["smoke_samples"] if smoke else rcfg["samples"])
    n_frames = int(rcfg["smoke_frames"] if smoke else rcfg["n_frames"])
    worlds = [rcfg["worlds"][0]] if smoke else list(rcfg["worlds"])
    v_grid = [0.0, 1.0] if smoke else list(rcfg["velocity_grid"])
    lam_grid = [0.0, 1.0] if smoke else list(rcfg["size_lambda_grid"])

    out_dir.mkdir(parents=True, exist_ok=True)
    aux_dir = out_dir / "_exr_tmp"
    rendered: list[Path] = []

    for world_name in worlds:
        preset = CPL.SCENE_PRESETS[_WORLD_PRESET_IDX.get(world_name, 0) % len(CPL.SCENE_PRESETS)]
        scene = CPL.reset_scene(width=width, height=height, samples=samples, threads=threads)
        CPL.build_architectural_room(scene, preset, walls_cast_shadow=False)
        CPL.setup_world_sky(scene, sun_elev_deg=42.0, sun_azim_deg=25.0, outdoor=(world_name != "E1_kersten_room"), ambient_strength=0.45)
        sun = CPL.add_directional_sun(scene, "WorldSun", (0.25, -0.55, 0.78), energy=4.0, angle_deg=2.0)
        cam = CPL.make_camera(scene, loc=(0.0, 0.0, 1.42), look_at=(0.0, 4.6, 0.30), fov_deg=50.0)
        cb = CPL.camera_basis(cam, width, height)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0, location=(0.0, 3.8, 0.90))
        ball = bpy.context.active_object
        ball.name = "MovingBall"
        ball.pass_index = 1
        ball.data.materials.append(CPL.mat_sphere_pbr("Exp2BallMat", color=(0.20, 0.44, 0.78, 1.0), rough=0.28))

        for v_val in v_grid:
            for lam_val in lam_grid:
                clip_dir = out_dir / f"{world_name}_v{v_val:.2f}_lam{lam_val:+.2f}"
                clip_dir.mkdir(parents=True, exist_ok=True)
                ball.visible_shadow = float(v_val) > 0.0
                for fi in range(n_frames):
                    frac = fi / max(n_frames - 1, 1)
                    # Positive size_lambda grows the apparent ball radius (approaching cue, opposing receding shadow).
                    radius = 0.24 * (1.0 + 0.30 * float(lam_val) * frac)
                    ball.location = Vector((0.0, 3.8, 0.90))
                    ball.scale = Vector((radius, radius, radius))
                    # Sweep light direction so the cast shadow glides smoothly away along +Y.
                    sun_y = -0.35 - 0.45 * float(v_val) * frac
                    CPL.set_sun_direction(sun, (0.18, sun_y, 0.80))
                    png_path = clip_dir / f"frame_{fi:03d}.png"
                    depth, oidx = CPL.render_rgb_and_passes(scene, str(png_path), str(aux_dir), need_passes=True)
                    ball_mask = oidx == 1
                    bg_mask = (~ball_mask) & np.isfinite(depth)
                    np.save(clip_dir / f"frame_{fi:03d}_gt_depth.npy", depth.astype(np.float32))
                    np.savez_compressed(clip_dir / f"frame_{fi:03d}_masks.npz", ball=ball_mask, bg=bg_mask)
                    rendered.append(png_path)
                meta = {
                    "experiment": "exp2",
                    "world": world_name,
                    "shadow_v": float(v_val),
                    "size_lam": float(lam_val),
                    "n_frames": n_frames,
                    "fx_px": float(cb["f"]),
                }
                (clip_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return rendered


def main() -> None:
    """CLI entry point for Experiment 2 Cycles rendering."""
    parser = argparse.ArgumentParser(description="Render Experiment 2 (shadow vs. size factorial) in Cycles.")
    parser.add_argument("--config", default="configs/exp2.yaml")
    parser.add_argument("--out", required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    cfg = load_config(args.config)
    files = render_experiment2(Path(args.out), cfg, smoke=args.smoke, threads=args.threads)
    print(f"Exp 2 rendered {len(files)} frame(s) -> {args.out}")


if __name__ == "__main__":
    main()
