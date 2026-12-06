"""Deterministic paired scene catalogue used by the CAMD relief renderer."""
import numpy as np

MATERIALS = ('sand', 'plaster', 'mud', 'snow')
SHAPES = ('footprint_L', 'footprint_R', 'crater_S', 'crater_M', 'crater_L')
POLARITIES = ('dent', 'bump')  # dent = -1 (recessed), bump = +1 (raised)

# Build deterministic 40-scene catalog (depths strictly in 0.5..3.0 cm = 0.005..0.030 m!)
def build_scene_catalog() -> list[dict]:
    rng = np.random.default_rng(20261201)
    scenes = []
    idx = 0
    for mat in MATERIALS:
        for shape in SHAPES:
            # Shared paired depth for dent vs bump of the same (mat, shape) so dent/bump are exact twins!
            depth_cm = float(np.round(rng.uniform(1.4, 2.8), 2))  # crisp physical relief in [0.5, 3.0] cm
            if shape == 'crater_S':
                depth_cm = float(np.round(rng.uniform(1.2, 2.0), 2))
            elif shape == 'crater_L':
                depth_cm = float(np.round(rng.uniform(1.8, 2.9), 2))
            yaw_deg = float(np.round(rng.uniform(-12.0, 12.0), 1))
            for pol in POLARITIES:
                scenes.append(dict(
                    scene_id=f'S{idx:02d}_{mat}_{shape}_{pol}',
                    index=idx,
                    material=mat,
                    shape=shape,
                    polarity=pol,
                    sign=-1.0 if pol == 'dent' else +1.0,
                    depth_cm=depth_cm,
                    depth_m=depth_cm / 100.0,
                    yaw_deg=yaw_deg,
                    seed=40000 + idx * 97,
                ))
                idx += 1
    return scenes
