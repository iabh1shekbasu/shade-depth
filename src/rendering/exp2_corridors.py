"""Experiment 2. Matched retinal sizes in four evaluated corridors."""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from src.rendering import pbr_library as CPL
from src.config import load_config

W = H = 768
R_PX = 34.0
XB = 384.0
YB_NEAR = 560.0
YB_FAR = 398.0

CORRIDOR_INDICES = [0, 1, 3, 4]  # oak gallery, travertine courtyard, polished terrazzo hall, concrete loft


def render_corridors(out_root: Path, samples: int = 64, threads: int = 24, indices=CORRIDOR_INDICES):
    out_root.mkdir(parents=True, exist_ok=True)
    summary = []

    for idx in indices:
        preset = dict(CPL.SCENE_PRESETS[idx])
        # Make corridor extra deep (14m) with strong perspective walls/columns!
        preset['room_d'] = 14.0
        preset['room_w'] = 4.6
        sid = preset['id']
        sdir = out_root / sid
        sdir.mkdir(parents=True, exist_ok=True)
        aux_dir = f'/tmp/cyc_e5_{sid}_{os.getpid()}'
        os.makedirs(aux_dir, exist_ok=True)

        scene = CPL.reset_scene(width=W, height=H, samples=samples, threads=threads)
        CPL.setup_world_sky(scene, outdoor=preset['outdoor'], ambient_strength=preset['ambient'])
        CPL.build_architectural_room(scene, preset, walls_cast_shadow=False)
        cam = CPL.make_camera(scene, loc=(0.0, 0.0, 1.45), look_at=(0.0, 6.0, 0.45), fov_deg=52.0)
        cb = CPL.camera_basis(cam, W, H)

        L0 = np.array([0.22, -0.18, 0.96], dtype=np.float64)
        L0 /= np.linalg.norm(L0)
        CPL.add_directional_sun(scene, 'FixedSun', dir_to_light=tuple(L0), energy=preset['sun_energy'],
                                angle_deg=4.5, color=(1.0, 0.97, 0.92))

        # Compute exact floor-contact 3D sphere poses with IDENTICAL retinal radius R_PX!
        def contact_sphere_pose(yb):
            d_ray = CPL.pixel_to_ray(cb, XB, yb)
            cos_f = float(np.dot(d_ray, cb['F']))
            c_r = cos_f * (R_PX / cb['f'])
            t_c = float(cb['C'][2] / (-d_ray[2] + c_r))
            P = cb['C'] + t_c * d_ray
            r = t_c * c_r
            z_m = float(np.dot(P - cb['C'], cb['F']))
            return P, r, z_m

        P_near, r_near, z_near = contact_sphere_pose(YB_NEAR)
        P_far, r_far, z_far = contact_sphere_pose(YB_FAR)

        # Render empty corridor + exact metric gt_z
        gt_z, _ = CPL.render_rgb_and_passes(scene, str(sdir / 'empty.png'), aux_dir=aux_dir, need_passes=True)

        # Create both spheres (identical bright neutral coral/terracotta PBR ceramic, pass_index 1 & 2)
        m_sph = CPL.mat_sphere_pbr('EmmertBall', color=preset['ball_color'], rough=0.30, metallic=0.04)
        spheres = []
        for name, P, r, pidx in [('NearBall', P_near, r_near, 1), ('FarBall', P_far, r_far, 2)]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=56, ring_count=36, radius=r, location=tuple(P))
            o = bpy.context.active_object
            o.name = name
            bpy.ops.object.shade_smooth()
            o.pass_index = pidx
            o.data.materials.append(m_sph)
            spheres.append(o)

        # 1. Floating / no-shadow condition (exact masks exported here)
        for o in spheres:
            o.visible_shadow = False
        d_ns, oidx = CPL.render_rgb_and_passes(scene, str(sdir / 'sphere_noshadow.png'), aux_dir=aux_dir, need_passes=True)
        mask_near = ((oidx > 0.5) & (oidx < 1.5)).astype(np.uint8)
        mask_far = ((oidx > 1.5) & (oidx < 2.5)).astype(np.uint8)

        # 2. Grounded contact-shadow condition (real Cycles contact shadows & AO!)
        for o in spheres:
            o.visible_shadow = True
        CPL.render_rgb_and_passes(scene, str(sdir / 'sphere_shadow.png'), need_passes=False)

        try:
            os.rmdir(aux_dir)
        except OSError:
            pass

        gt_near_med = float(np.nanmedian(d_ns[mask_near > 0]))
        gt_far_med = float(np.nanmedian(d_ns[mask_far > 0]))
        r_gt = gt_far_med / gt_near_med

        np.savez_compressed(
            sdir / 'gt_and_masks.npz',
            gt_z_empty=np.nan_to_num(gt_z, nan=0.0).astype(np.float32),
            gt_z_spheres=np.nan_to_num(d_ns, nan=0.0).astype(np.float32),
            mask_near=mask_near,
            mask_far=mask_far,
        )
        rec = dict(
            scene=sid,
            px_area_near=int(mask_near.sum()),
            px_area_far=int(mask_far.sum()),
            px_radius_near=float(math.sqrt(mask_near.sum() / math.pi)),
            px_radius_far=float(math.sqrt(mask_far.sum() / math.pi)),
            gt_z_near_m=gt_near_med,
            gt_z_far_m=gt_far_med,
            R_GT_emmert=float(r_gt),
        )
        with open(sdir / 'meta.json', 'w') as f:
            json.dump(rec, f, indent=2)
        summary.append(rec)
        print(f'[{sid}] R_near={rec["px_radius_near"]:.1f}px R_far={rec["px_radius_far"]:.1f}px | '
              f'gt_z: {gt_near_med:.2f}m vs {gt_far_med:.2f}m -> R_GT = {r_gt:.3f}', flush=True)

    with open(out_root / 'corridors_gt.json', 'w') as f:
        json.dump(summary, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/exp2.yaml")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true", help="First scene/layout with fewer samples")
    args = parser.parse_args()
    rc = load_config(args.config)["rendering"]
    samples = int(rc["smoke_samples" if args.smoke else "samples"])
    args.out.mkdir(parents=True, exist_ok=True)
    render_corridors(args.out, samples, args.threads,
                     CORRIDOR_INDICES[:1] if args.smoke else CORRIDOR_INDICES)


if __name__ == "__main__":
    main()
