"""Experiment 4 Cycles renderer: 40 procedural footprints & craters across 4 materials (H2)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

from src.config import load_config, set_seed
from src.rendering import pbr_library as CPL

_MATERIAL_COLORS: dict[str, tuple[float, float, float, float]] = {
    "sand": (0.68, 0.56, 0.39, 1.0),
    "snow": (0.86, 0.89, 0.93, 1.0),
    "mud": (0.28, 0.21, 0.16, 1.0),
    "plaster": (0.76, 0.74, 0.70, 1.0),
}


def eval_relief_heightfield(
    x: np.ndarray,
    y: np.ndarray,
    shape: str,
    polarity: str,
    depth_m: float = 0.032,
) -> np.ndarray:
    """Evaluate smooth analytical footprint or crater height displacement (metres)."""
    sign = -1.0 if polarity == "dent" else 1.0
    if shape == "crater":
        r = np.hypot(x, y)
        bowl = np.exp(-0.5 * (r / 0.11) ** 2)
        rim = 0.28 * np.exp(-0.5 * ((r - 0.145) / 0.025) ** 2)
        return sign * depth_m * (bowl - rim)
    # Two-lobe ergonomic footprint (heel + forefoot) with soft raised lip.
    heel = np.exp(-((x / 0.065) ** 2 + ((y + 0.09) / 0.075) ** 2))
    fore = np.exp(-((x / 0.085) ** 2 + ((y - 0.06) / 0.095) ** 2))
    lobe = np.clip(heel + fore, 0.0, 1.15)
    return sign * depth_m * lobe


def _build_displaced_patch(
    scene: bpy.types.Scene,
    shape: str,
    polarity: str,
    material_name: str,
    grid_n: int = 96,
    patch_half: float = 0.42,
) -> bpy.types.Object:
    """Construct a displaced terrain mesh centered at the origin."""
    xs = np.linspace(-patch_half, patch_half, grid_n)
    ys = np.linspace(-patch_half, patch_half, grid_n)
    xx, yy = np.meshgrid(xs, ys, indexing="xy")
    zz = eval_relief_heightfield(xx, yy, shape=shape, polarity=polarity)

    verts = [(float(xx[j, i]), float(yy[j, i]), float(zz[j, i])) for j in range(grid_n) for i in range(grid_n)]
    faces = []
    for j in range(grid_n - 1):
        row = j * grid_n
        for i in range(grid_n - 1):
            faces.append((row + i, row + i + 1, row + grid_n + i + 1, row + grid_n + i))

    mesh = bpy.data.meshes.new("ReliefMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("ReliefTerrain", mesh)
    scene.collection.objects.link(obj)
    obj.pass_index = 1
    base_col = _MATERIAL_COLORS.get(material_name, _MATERIAL_COLORS["sand"])
    obj.data.materials.append(CPL.mat_plaster_wall(f"Relief_{material_name}", color=base_col, rough=0.82, bump_str=0.18))
    return obj


def _project_relief_masks(cb: dict, height: int, width: int) -> tuple[np.ndarray, np.ndarray]:
    """Compute binary interior and surrounding reference-ring masks on the z=0 plane."""
    yy, xx = np.mgrid[0:height, 0:width]
    c = np.asarray(cb["C"], dtype=np.float64)
    f = float(cb["f"])
    r_vec = np.asarray(cb["R"], dtype=np.float64)
    u_vec = np.asarray(cb["U"], dtype=np.float64)
    fwd = np.asarray(cb["F"], dtype=np.float64)
    dx = (xx + 0.5 - width * 0.5) / f
    dy = (height * 0.5 - (yy + 0.5)) / f
    rays = (
        dx[..., None] * r_vec[None, None, :]
        + dy[..., None] * u_vec[None, None, :]
        + fwd[None, None, :]
    )
    t = -c[2] / np.where(np.abs(rays[..., 2]) > 1e-6, rays[..., 2], np.nan)
    wx = c[0] + t * rays[..., 0]
    wy = c[1] + t * rays[..., 1]
    rad = np.hypot(wx, wy)
    valid = np.isfinite(rad) & (t > 0.0)
    inner = valid & (rad <= 0.14)
    ring = valid & (rad >= 0.21) & (rad <= 0.34)
    return inner, ring


def render_experiment4_footprints(
    out_dir: Path,
    cfg: dict,
    smoke: bool = False,
    threads: int = 8,
) -> list[Path]:
    """Render Experiment 4 procedural footprint/crater scenes in Cam A, Cam B, and horizon-free crop."""
    set_seed(int(cfg["seed"]))
    rcfg = cfg["rendering"]
    width, height = rcfg["smoke_resolution"] if smoke else rcfg["resolution"]
    samples = int(rcfg["smoke_samples"] if smoke else rcfg["samples"])
    materials = [rcfg["materials"][0]] if smoke else list(rcfg["materials"])
    shapes = [rcfg["shapes"][0]] if smoke else list(rcfg["shapes"])
    polarities = [rcfg["polarities"][0]] if smoke else list(rcfg["polarities"])
    azimuths = [rcfg["azimuths_deg"][0]] if smoke else list(rcfg["azimuths_deg"])

    out_dir.mkdir(parents=True, exist_ok=True)
    aux_dir = out_dir / "_exr_tmp"
    rendered: list[Path] = []
    elev_rad = math.radians(float(rcfg["elevations_deg"][0]))

    for mat in materials:
        for shape in shapes:
            for polarity in polarities:
                scene = CPL.reset_scene(width=width, height=height, samples=samples, threads=threads)
                CPL.setup_world_sky(scene, sun_elev_deg=35.0, sun_azim_deg=0.0, outdoor=True, ambient_strength=0.25)
                _build_displaced_patch(scene, shape=shape, polarity=polarity, material_name=mat, grid_n=64 if smoke else 160)
                sun = CPL.add_directional_sun(scene, "ReliefSun", (0.0, 0.8, 0.57), energy=5.0, angle_deg=1.5)

                for cam_name, cam_spec in rcfg["cameras"].items():
                    cam = CPL.make_camera(
                        scene,
                        loc=tuple(cam_spec["loc"]),
                        look_at=tuple(cam_spec["look_at"]),
                        fov_deg=float(cam_spec["fov_deg"]),
                    )
                    cb = CPL.camera_basis(cam, width, height)
                    inner_mask, ring_mask = _project_relief_masks(cb, height, width)

                    for az in azimuths:
                        az_rad = math.radians(float(az))
                        CPL.set_sun_direction(
                            sun,
                            (math.cos(elev_rad) * math.sin(az_rad), math.cos(elev_rad) * math.cos(az_rad), math.sin(elev_rad)),
                        )
                        stem = f"{mat}_{shape}_{polarity}_{cam_name}_az{int(az):03d}"
                        png_path = out_dir / f"{stem}.png"
                        depth, _ = CPL.render_rgb_and_passes(scene, str(png_path), str(aux_dir), need_passes=True)
                        np.save(out_dir / f"{stem}_gt_depth.npy", depth.astype(np.float32))
                        np.savez_compressed(out_dir / f"{stem}_masks.npz", inner=inner_mask, ring=ring_mask)
                        rendered.append(png_path)

                        # Export horizon-free crop for oblique Cam B.
                        if cam_name == "camB_oblique":
                            x0, y0, x1, y1 = rcfg["camB_horizon_free_crop_xyxy"]
                            sx, sy = width / 512.0, height / 512.0
                            box = (int(round(x0 * sx)), int(round(y0 * sy)), int(round(x1 * sx)), int(round(y1 * sy)))
                            crop_path = out_dir / f"{stem}_crop.png"
                            Image.open(png_path).crop(box).save(crop_path)
                            rendered.append(crop_path)

                        meta = {
                            "experiment": "exp4_footprints",
                            "material": mat,
                            "shape": shape,
                            "polarity": polarity,
                            "camera": cam_name,
                            "azimuth_deg": int(az),
                            "fx_px": float(cb["f"]),
                        }
                        (out_dir / f"{stem}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return rendered


def main() -> None:
    """CLI entry point for Experiment 4 footprint/crater Cycles rendering."""
    parser = argparse.ArgumentParser(description="Render Experiment 4 (3D footprints & craters) in Cycles.")
    parser.add_argument("--config", default="configs/exp4.yaml")
    parser.add_argument("--out", required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    cfg = load_config(args.config)
    files = render_experiment4_footprints(Path(args.out), cfg, smoke=args.smoke, threads=args.threads)
    print(f"Exp 4 footprints rendered {len(files)} image(s) -> {args.out}")


if __name__ == "__main__":
    main()
