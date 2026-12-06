"""Experiment 3. Paired reliefs in four materials under directional light."""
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
from PIL import Image
from scipy import ndimage

from src.rendering import pbr_library as CPL
from src.config import load_config

from src.rendering.relief_design import SHAPES, build_scene_catalog

W = H = 512


def eval_relief_heightfield(X: np.ndarray, Y: np.ndarray, shape: str, sign: float,
                            depth_m: float, yaw_deg: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (height_m, shape_mask_bool, ring_mask_bool) on world-meter grid (X right, Y forward/up)."""
    ca, sa = math.cos(math.radians(-yaw_deg)), math.sin(math.radians(-yaw_deg))
    xr = ca * X - sa * Y
    yr = sa * X + ca * Y

    if shape.startswith('crater_'):
        R = {'crater_S': 0.065, 'crater_M': 0.105, 'crater_L': 0.150}[shape]
        r = np.hypot(xr, yr)
        u = np.clip(r / R, 0.0, 1.0)
        # Steep-walled bowl / dome (smoothstep wall + broad floor/top) for crisp chiaroscuro relief shading!
        t_wall = np.clip((1.0 - u) / 0.45, 0.0, 1.0)
        core = t_wall * t_wall * (3.0 - 2.0 * t_wall)
        h = sign * depth_m * core
        smask = r <= R * 0.85
        rmask = (r >= R * 1.25) & (r <= R * 1.75)
        return h, smask, rmask

    # Realistic sculpted footprint (length ~27 cm, width ~11 cm, centered at (0, 0))
    # For footprint_L, big toe is on +X (medial right side of left foot); footprint_R mirrors X -> -X.
    fx = xr if shape == 'footprint_L' else -xr
    fy = yr

    def lobe(cx, cy, sx, sy, amp, rot=0.0, power=2.0):
        c, s = math.cos(rot), math.sin(rot)
        dx, dy = fx - cx, fy - cy
        ux = (c * dx - s * dy) / sx
        uy = (s * dx + c * dy) / sy
        d2 = np.abs(ux) ** power + np.abs(uy) ** power
        return amp * np.exp(-1.55 * d2)

    # Sole components: heel, midfoot/lateral bridge, forefoot ball
    sole = (
        lobe(-0.004, -0.088, 0.036, 0.044, 0.95)          # heel
        + lobe(-0.015, -0.022, 0.028, 0.052, 0.62, rot=0.10)  # lateral arch/midfoot
        + lobe(+0.008, +0.036, 0.048, 0.042, 0.98, rot=-0.12) # forefoot ball
    )
    # 5 toes arranged along natural anatomical arc (big toe medial +X, pinky lateral -X)
    toes = (
        lobe(+0.034, +0.108, 0.018, 0.022, 0.85)   # big toe
        + lobe(+0.007, +0.114, 0.012, 0.017, 0.72) # 2nd toe
        + lobe(-0.015, +0.106, 0.011, 0.015, 0.66) # 3rd toe
        + lobe(-0.033, +0.094, 0.010, 0.014, 0.58) # 4th toe
        + lobe(-0.047, +0.077, 0.009, 0.012, 0.50) # little toe
    )
    prof = np.clip(np.maximum(sole, toes), 0.0, 1.15)
    # Soft threshold so outer ground stays strictly flat at z=0
    prof = np.where(prof > 0.04, (prof - 0.04) / 1.11, 0.0)
    prof = np.clip(prof, 0.0, 1.0)
    h = sign * depth_m * prof

    # Shape mask = interior of footprint; surround ring = clean flat band around footprint
    smask = prof > 0.25
    # Distance-based ring around the footprint bounding region (~18..28 cm away, outside footprint)
    foot_any = prof > 0.02
    r_ell = np.hypot(fx / 0.10, fy / 0.16)
    rmask = (~foot_any) & (r_ell >= 1.25) & (r_ell <= 1.85)
    return h, smask, rmask


def make_relief_material(mat_name: str, seed_shift: float = 0.0):
    """Build photorealistic PBR material for sand, plaster, mud, or snow."""
    mat, nt, bsdf, _ = CPL._new_pbr_mat(f'Relief_{mat_name}')
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Location'].default_value = (seed_shift * 1.7, seed_shift * 2.3, 0.0)
    nt.links.new(geom.outputs['Position'], mapping.inputs['Vector'])

    n_macro = nt.nodes.new('ShaderNodeTexNoise')
    n_fine = nt.nodes.new('ShaderNodeTexNoise')
    nt.links.new(mapping.outputs['Vector'], n_macro.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], n_fine.inputs['Vector'])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bump = nt.nodes.new('ShaderNodeBump')

    if mat_name == 'sand':
        n_macro.inputs['Scale'].default_value = 4.0; n_macro.inputs['Detail'].default_value = 6.0
        n_fine.inputs['Scale'].default_value = 180.0; n_fine.inputs['Detail'].default_value = 10.0
        ramp.color_ramp.elements[0].position = 0.22; ramp.color_ramp.elements[0].color = (0.56, 0.44, 0.27, 1)
        ramp.color_ramp.elements[1].position = 0.80; ramp.color_ramp.elements[1].color = (0.76, 0.64, 0.44, 1)
        bsdf.inputs['Roughness'].default_value = 0.88
        bump.inputs['Strength'].default_value = 0.24; bump.inputs['Distance'].default_value = 0.002
    elif mat_name == 'plaster':
        n_macro.inputs['Scale'].default_value = 3.5; n_macro.inputs['Detail'].default_value = 5.0
        n_fine.inputs['Scale'].default_value = 90.0; n_fine.inputs['Detail'].default_value = 8.0
        ramp.color_ramp.elements[0].position = 0.20; ramp.color_ramp.elements[0].color = (0.76, 0.74, 0.70, 1)
        ramp.color_ramp.elements[1].position = 0.82; ramp.color_ramp.elements[1].color = (0.87, 0.85, 0.82, 1)
        bsdf.inputs['Roughness'].default_value = 0.80
        bump.inputs['Strength'].default_value = 0.10; bump.inputs['Distance'].default_value = 0.0015
    elif mat_name == 'mud':
        n_macro.inputs['Scale'].default_value = 5.0; n_macro.inputs['Detail'].default_value = 8.0
        n_fine.inputs['Scale'].default_value = 110.0; n_fine.inputs['Detail'].default_value = 10.0
        ramp.color_ramp.elements[0].position = 0.20; ramp.color_ramp.elements[0].color = (0.15, 0.10, 0.06, 1)
        ramp.color_ramp.elements[1].position = 0.80; ramp.color_ramp.elements[1].color = (0.29, 0.20, 0.13, 1)
        bsdf.inputs['Roughness'].default_value = 0.68  # damp earth matte-satin without glare blowout
        bump.inputs['Strength'].default_value = 0.22; bump.inputs['Distance'].default_value = 0.0025
    elif mat_name == 'snow':
        n_macro.inputs['Scale'].default_value = 3.0; n_macro.inputs['Detail'].default_value = 6.0
        n_fine.inputs['Scale'].default_value = 210.0; n_fine.inputs['Detail'].default_value = 10.0
        ramp.color_ramp.elements[0].position = 0.20; ramp.color_ramp.elements[0].color = (0.82, 0.86, 0.92, 1)
        ramp.color_ramp.elements[1].position = 0.82; ramp.color_ramp.elements[1].color = (0.96, 0.97, 0.99, 1)
        bsdf.inputs['Roughness'].default_value = 0.64
        bump.inputs['Strength'].default_value = 0.16; bump.inputs['Distance'].default_value = 0.002
    else:
        raise ValueError(mat_name)

    nt.links.new(n_macro.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(n_fine.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def build_displaced_terrain(scene, spec: dict, mat, grid_n: int = 200, patch_half: float = 0.42):
    """Build real 3D displaced mesh for central relief patch + seamless flat outer apron + mask objects."""
    xs = np.linspace(-patch_half, patch_half, grid_n)
    ys = np.linspace(-patch_half, patch_half, grid_n)
    X, Y = np.meshgrid(xs, ys)
    Z, smask_g, rmask_g = eval_relief_heightfield(X, Y, spec['shape'], spec['sign'], spec['depth_m'], spec['yaw_deg'])
    # Subtle natural low-frequency surface undulation (1 mm) outside mask edge so surface feels organic
    rng = np.random.default_rng(spec['seed'])
    # Smooth taper at patch border to z=0 for seamless apron join
    edge = np.minimum(
        np.clip((patch_half - np.abs(X)) / 0.05, 0.0, 1.0),
        np.clip((patch_half - np.abs(Y)) / 0.05, 0.0, 1.0),
    )
    Z = Z * edge

    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).tolist()
    faces = []
    for r in range(grid_n - 1):
        row0 = r * grid_n
        row1 = (r + 1) * grid_n
        for c in range(grid_n - 1):
            faces.append((row0 + c, row0 + c + 1, row1 + c + 1, row1 + c))

    mesh = bpy.data.meshes.new('ReliefMesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new('ReliefPatch', mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.pass_index = 1

    # Seamless outer ground apron built as 4 non-overlapping slabs AROUND |x|>patch_half or |y|>patch_half
    # so NOTHING ever sits underneath the central displaced relief mesh (dents recess freely to -3 cm!)
    outer = 24.0
    p = patch_half
    for aname, loc, sc in [
        ('ApronN', (0.0, (p + outer) * 0.5, 0.0), (2 * outer, outer - p, 1.0)),
        ('ApronS', (0.0, -(p + outer) * 0.5, 0.0), (2 * outer, outer - p, 1.0)),
        ('ApronE', ((p + outer) * 0.5, 0.0, 0.0), (outer - p, 2 * p, 1.0)),
        ('ApronW', (-(p + outer) * 0.5, 0.0, 0.0), (outer - p, 2 * p, 1.0)),
    ]:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
        ap = bpy.context.active_object
        ap.name = aname
        ap.scale = sc
        ap.data.materials.append(mat)
        ap.pass_index = 0

    # Unmistakable gravity/horizon landmarks in the upper background of Camera B (never visible in Camera A nadir!)
    m_post = CPL.mat_wood_planks('PostWood', c1=(0.30, 0.20, 0.12, 1), c2=(0.22, 0.14, 0.08, 1), scale=2.0, rough=0.65)
    m_wall = CPL.mat_plaster_wall('BgWall', color=(0.76, 0.74, 0.70, 1), rough=0.80)
    m_trim = CPL.mat_plaster_wall('BgTrim', color=(0.50, 0.48, 0.45, 1), rough=0.72)
    if spec['material'] == 'plaster':
        for name, loc, sc, m_use in [
            ('BackWall', (0.0, 2.2, 1.1), (6.0, 0.15, 2.2), m_wall),
            ('Baseboard', (0.0, 2.11, 0.08), (6.0, 0.04, 0.16), m_trim),
            ('PillarL', (-1.0, 2.05, 1.1), (0.20, 0.20, 2.2), m_trim),
            ('PillarR', (+1.0, 2.05, 1.1), (0.20, 0.20, 2.2), m_trim),
            ('Cornice', (0.0, 2.08, 0.85), (6.0, 0.08, 0.08), m_trim),
        ]:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
            o = bpy.context.active_object; o.name = name; o.scale = sc
            o.data.materials.append(m_use); o.visible_shadow = False; o.pass_index = 0
    else:
        # Outdoor horizon landmarks: fence posts & horizontal rails + visible blue sky above horizon!
        for px in (-2.0, -1.0, 0.0, 1.0, 2.0):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.045, depth=0.65, location=(px, 3.2, 0.325))
            o = bpy.context.active_object; o.name = f'FencePost_{px}'
            o.data.materials.append(m_post); o.visible_shadow = False; o.pass_index = 0
        for rz in (0.22, 0.48):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.18, rz))
            o = bpy.context.active_object; o.name = f'FenceRail_{rz}'
            o.scale = (4.6, 0.04, 0.055)
            o.data.materials.append(m_post); o.visible_shadow = False; o.pass_index = 0

    return obj, dict(patch_half=patch_half, grid_n=grid_n, z_min=float(Z.min()), z_max=float(Z.max()))


def rasterize_world_masks(cb: dict, spec: dict, depth_map: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Back-project every pixel via exact depth_map onto world (X, Y) and evaluate exact shape/ring masks & true relief."""
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    dx = (xx - cb['cx']) / cb['f']
    dy = -(yy - cb['cy']) / cb['f']
    # Ray vector in world coords (non-unit along F=1, so P = C + z * (F + dx*R + dy*U)!)
    rx = cb['F'][0] + dx * cb['R'][0] + dy * cb['U'][0]
    ry = cb['F'][1] + dx * cb['R'][1] + dy * cb['U'][1]
    rz = cb['F'][2] + dx * cb['R'][2] + dy * cb['U'][2]
    valid = np.isfinite(depth_map) & (depth_map > 0.05) & (depth_map < 50.0)
    z = np.where(valid, depth_map, 0.0)
    wx = cb['C'][0] + z * rx
    wy = cb['C'][1] + z * ry
    wz = cb['C'][2] + z * rz
    h_true, smask, rmask = eval_relief_heightfield(wx, wy, spec['shape'], spec['sign'], spec['depth_m'], spec['yaw_deg'])
    # Keep only points on the relief patch plane (|wx|, |wy| < 0.40)
    on_patch = valid & (np.abs(wx) < 0.40) & (np.abs(wy) < 0.40)
    return (smask & on_patch), (rmask & on_patch), np.where(on_patch, wz, np.nan)


def sun_dir_from_elev_azim(elev_deg: float, azim_deg: float) -> tuple[float, float, float]:
    """azim_deg clockwise from +Y (image-up in Camera A / forward in Camera B): 0=+Y, 90=+X, 180=-Y, 270=-X."""
    el = math.radians(elev_deg)
    az = math.radians(azim_deg)
    return (math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))


def render_scene(spec: dict, out_root: Path, elevations: list[int], azimuths: list[int],
                       samples: int = 40, threads: int = 32, pilot: bool = False):
    t0 = time.time()
    sid = spec['scene_id']
    sdir = out_root / sid
    sdir.mkdir(parents=True, exist_ok=True)
    aux_dir = f'/tmp/cyc_e4b_{sid}_{os.getpid()}'
    os.makedirs(aux_dir, exist_ok=True)

    scene = CPL.reset_scene(width=W, height=H, samples=samples, threads=threads)
    scene.cycles.seed = 42
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2

    outdoor = (spec['material'] != 'plaster')
    amb = 0.16 if spec['material'] != 'snow' else 0.18
    CPL.setup_world_sky(scene, outdoor=outdoor, ambient_strength=amb)

    mat = make_relief_material(spec['material'], seed_shift=float(spec['index']))
    _, geom_info = build_displaced_terrain(scene, spec, mat, grid_n=200, patch_half=0.42)

    sun_obj = CPL.add_directional_sun(scene, 'ReliefSun', dir_to_light=sun_dir_from_elev_azim(35, 0),
                                      energy=5.2 if spec['material'] != 'snow' else 3.8,
                                      angle_deg=1.8, color=(1.0, 0.97, 0.93))

    cameras = {
        'camA_nadir': dict(loc=(0.0, 0.0, 0.68), look_at=(0.0, 0.0, 0.0), fov=44.0, up_axis='Y'),
        'camB_oblique': dict(loc=(0.0, -0.72, 0.34), look_at=(0.0, 0.45, 0.14), fov=56.0, up_axis='Z'),
    }

    cam_meta = {}
    masks_out = {}
    checks = []
    n_rendered = 0

    for cname, ccfg in cameras.items():
        # Create/replace camera
        for o in list(bpy.data.objects):
            if o.type == 'CAMERA':
                bpy.data.objects.remove(o, do_unlink=True)
        cam_data = bpy.data.cameras.new(cname)
        cam_data.lens_unit = 'FOV'
        cam_data.angle = math.radians(ccfg['fov'])
        cam_data.clip_start = 0.02
        cam_data.clip_end = 100.0
        cam_obj = bpy.data.objects.new(cname, cam_data)
        scene.collection.objects.link(cam_obj)
        cam_obj.location = Vector(ccfg['loc'])
        if cname == 'camA_nadir':
            # Straight down (-Z), with image-up strictly along +Y and image-right along +X!
            cam_obj.rotation_euler = (0.0, 0.0, 0.0)
        else:
            direction = Vector(ccfg['look_at']) - Vector(ccfg['loc'])
            cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam_obj
        bpy.context.view_layer.update()
        cb = CPL.camera_basis(cam_obj, W, H)

        csub = sdir / cname
        csub.mkdir(parents=True, exist_ok=True)
        gt_z_cam = None

        for el in elevations:
            for az in azimuths:
                CPL.set_sun_direction(sun_obj, sun_dir_from_elev_azim(el, az))
                png_p = csub / f'el{el:02d}_az{az:03d}.png'
                need_p = (gt_z_cam is None)
                dz, _ = CPL.render_rgb_and_passes(scene, str(png_p), aux_dir=aux_dir, need_passes=need_p)
                if dz is not None:
                    gt_z_cam = dz
                n_rendered += 1

        # Compute exact shape mask, surround ring mask, and verify ground-truth relief sign & depth!
        smask, rmask, wz = rasterize_world_masks(cb, spec, gt_z_cam)
        z_in = float(np.nanmedian(gt_z_cam[smask]))
        z_ring = float(np.nanmedian(gt_z_cam[rmask]))
        # True relief sign in camera depth: bump is NEARER (z_in < z_ring), dent is FARTHER (z_in > z_ring)!
        # In world Z: bump has wz_in > wz_ring (+depth), dent has wz_in < wz_ring (-depth)
        wz_diff_cm = float((np.nanmedian(wz[smask]) - np.nanmedian(wz[rmask])) * 100.0)
        gt_sign_ok = bool((wz_diff_cm > 0.2) if spec['polarity'] == 'bump' else (wz_diff_cm < -0.2))

        masks_out[f'{cname}_gt_z'] = np.nan_to_num(gt_z_cam, nan=0.0).astype(np.float32)
        masks_out[f'{cname}_shape'] = smask.astype(np.uint8)
        masks_out[f'{cname}_ring'] = rmask.astype(np.uint8)
        cam_meta[cname] = dict(
            fov_deg=ccfg['fov'], fx_px=float(cb['f']),
            shape_px=int(smask.sum()), ring_px=int(rmask.sum()),
            gt_z_in_m=round(z_in, 5), gt_z_ring_m=round(z_ring, 5),
            gt_world_relief_cm=round(wz_diff_cm, 3), gt_sign_ok=gt_sign_ok,
        )
        checks.append(dict(camera=cname, gt_world_relief_cm=round(wz_diff_cm, 3),
                           expected_sign=spec['polarity'], gt_sign_ok=gt_sign_ok,
                           shape_px=int(smask.sum()), ring_px=int(rmask.sum())))

    try:
        os.rmdir(aux_dir)
    except OSError:
        pass

    np.savez_compressed(sdir / 'gt_and_masks.npz', **masks_out)
    meta = dict(
        **spec, pilot=pilot, elevations=elevations, azimuths=azimuths,
        samples=samples, n_rendered=n_rendered, seconds=float(time.time() - t0),
        geom=geom_info, cameras=cam_meta, checks=checks,
    )
    with open(sdir / 'meta.json', 'w') as f:
        json.dump(meta, f, indent=2)

    ok_all = all(c['gt_sign_ok'] and c['shape_px'] >= 400 for c in checks)
    print(f'[Exp4b {sid}] DONE {n_rendered} imgs in {time.time()-t0:.1f}s | ok={ok_all} | '
          + ' | '.join(f'{c["camera"]}: {c["gt_world_relief_cm"]:+.2f}cm ({c["shape_px"]}px)' for c in checks),
          flush=True)

def crop_view(scene, dest, box):
    """Apply the same horizon-free window to the upright image and measurement masks."""
    dest.mkdir(parents=True, exist_ok=True)
    left, top, right, bottom = box
    with np.load(scene / "gt_and_masks.npz") as masks:
        np.savez_compressed(dest / "gt_and_masks_crop.npz", **{
            k: masks["camB_oblique_" + k][top:bottom, left:right]
            for k in ("gt_z", "shape", "ring")})
    for az in (0, 180):
        stem = f"el35_az{az:03d}"
        with Image.open(scene / "camB_oblique" / (stem + ".png")) as im:
            im.crop(tuple(box)).save(dest / (stem + "_rot000.png"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/exp3.yaml")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--smoke", action="store_true", help="First scene/layout with fewer samples")
    parser.add_argument("--mode", choices=["core", "full"], default="core")
    args = parser.parse_args()
    rc = load_config(args.config)["rendering"]
    samples = int(rc["smoke_samples" if args.smoke else "samples"])
    args.out.mkdir(parents=True, exist_ok=True)
    catalog = build_scene_catalog()
    if len(catalog) != rc["n_scenes"] or tuple(rc["shapes"]) != SHAPES:
        raise ValueError("Configuration does not match the paired relief catalog")
    full = args.mode == "full"
    root = args.out if full else args.out / "core_stim"
    root.mkdir(parents=True, exist_ok=True)
    selected = catalog[:1] if args.smoke else catalog
    (root / "scene_catalog.json").write_text(json.dumps(selected, indent=2))
    prefix = "full_sweep_" if full else ""
    for spec in selected:
        render_scene(spec, root, rc[prefix + "elevations_deg"], rc[prefix + "azimuths_deg"],
                     samples=samples, threads=args.threads, pilot=args.smoke)
        if not full:
            sid = spec["scene_id"]
            crop_view(root / sid, args.out / "camB_cropped_stim" / sid,
                      rc["camB_horizon_free_crop_xyxy"])


if __name__ == "__main__":
    main()
