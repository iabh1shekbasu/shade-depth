"""Experiment 2 Cycles renderer: calibrated 3D corridors with retinal-size-matched spheres."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import bpy
import numpy as np

from src.config import load_config, set_seed
from src.rendering import pbr_library as CPL


def render_experiment2(
    out_dir: Path,
    cfg: dict,
    smoke: bool = False,
    threads: int = 8,
) -> list[Path]:
    """Render calibrated PBR corridors containing near and far retinal-size-matched spheres."""
    set_seed(int(cfg["seed"]))
    rcfg = cfg["rendering"]
    width, height = rcfg["smoke_resolution"] if smoke else rcfg["resolution"]
    samples = int(rcfg["smoke_samples"] if smoke else rcfg["samples"])
    n_corridors = 1 if smoke else int(rcfg["n_corridors"])
    shadow_modes = [False, True]  # The paired score always requires both conditions.

    out_dir.mkdir(parents=True, exist_ok=True)
    aux_dir = out_dir / "_exr_tmp"
    rendered: list[Path] = []

    for c_idx in range(n_corridors):
        preset = CPL.SCENE_PRESETS[c_idx % len(CPL.SCENE_PRESETS)]
        scene = CPL.reset_scene(width=width, height=height, samples=samples, threads=threads)
        CPL.build_architectural_room(scene, preset, walls_cast_shadow=False)
        CPL.setup_world_sky(scene, sun_elev_deg=48.0, sun_azim_deg=18.0, outdoor=False, ambient_strength=0.45)
        CPL.add_directional_sun(scene, "CorridorSun", (0.20, -0.35, 0.90), energy=3.8, angle_deg=3.0)
        cam = CPL.make_camera(
            scene,
            loc=tuple(rcfg["camera_loc"]),
            look_at=tuple(rcfg["camera_look_at"]),
            fov_deg=float(rcfg["fov_deg"]),
        )
        cb = CPL.camera_basis(cam, width, height)

        # Two spheres at 2x depth ratio (3.0 m vs 6.0 m) with 2x physical radii -> matched retinal size.
        sphere_mat = CPL.mat_sphere_pbr("CorridorSphereMat", color=(0.78, 0.78, 0.80, 1.0), rough=0.35)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=0.22, location=(-0.55, 3.0, 0.22))
        near_obj = bpy.context.active_object
        near_obj.name = "NearSphere"
        near_obj.pass_index = 1
        near_obj.data.materials.append(sphere_mat)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=0.44, location=(0.95, 6.0, 0.44))
        far_obj = bpy.context.active_object
        far_obj.name = "FarSphere"
        far_obj.pass_index = 2
        far_obj.data.materials.append(sphere_mat)

        for cast_shadow in shadow_modes:
            # shadow_off matches Experiment 1 N2: identical room, lighting, and sphere placement with shadows off.
            near_obj.visible_shadow = cast_shadow
            far_obj.visible_shadow = cast_shadow
            tag = "shadow_on" if cast_shadow else "shadow_off"
            stem = f"corridor{c_idx:02d}_{tag}"
            png_path = out_dir / f"{stem}.png"
            depth, oidx = CPL.render_rgb_and_passes(scene, str(png_path), str(aux_dir), need_passes=True)
            near_mask = oidx == 1
            far_mask = oidx == 2
            np.save(out_dir / f"{stem}_gt_depth.npy", depth.astype(np.float32))
            np.savez_compressed(out_dir / f"{stem}_masks.npz", near=near_mask, far=far_mask)
            meta = {
                "experiment": "exp2",
                "corridor_idx": c_idx,
                "condition": tag,
                "contact_shadow": cast_shadow,
                "r_gt": float(rcfg["ground_truth_depth_ratio_corridors"]),
                "fx_px": float(cb["f"]),
            }
            (out_dir / f"{stem}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            rendered.append(png_path)
    return rendered


def main() -> None:
    """CLI entry point for Experiment 2 calibrated corridor rendering."""
    parser = argparse.ArgumentParser(description="Render Experiment 2 (calibrated corridors) in Cycles.")
    parser.add_argument("--config", default="configs/exp2.yaml")
    parser.add_argument("--out", required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    cfg = load_config(args.config)
    files = render_experiment2(Path(args.out), cfg, smoke=args.smoke, threads=args.threads)
    print(f"Exp 2 rendered {len(files)} image(s) -> {args.out}")


if __name__ == "__main__":
    main()
