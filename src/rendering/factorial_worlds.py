"""Four Cycles environments, camera and linear EXR passes used in Experiment 5."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from src.rendering import pbr_library as CPL

W, H = 512, 384


def svs_to_blender(p) -> tuple[float, float, float]:
    """svs coords (x right, y up, z away) -> Blender coords (X right, Y away, Z up)."""
    return (float(p[0]), float(p[2]), float(p[1]))


def tonemap_linear_to_srgb_u8(lin: np.ndarray, exposure: float = 1.0) -> np.ndarray:
    """Crisp photographic ACES-fitted filmic tone mapping + sRGB gamma (matches Blender Filmic/AgX look)."""
    x = np.clip(lin * exposure, 0.0, None)
    # Narkowicz ACES filmic approximation (smooth shoulder, rich shadows, natural highlights)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    mapped = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.where(mapped <= 0.0031308, mapped * 12.92, 1.055 * np.power(np.maximum(mapped, 1e-8), 1.0 / 2.4) - 0.055)
    return np.round(np.clip(srgb, 0.0, 1.0) * 255.0).astype(np.uint8)


def mat_grass_meadow(name: str, seed_shift: float = 0.0):
    """Photorealistic multi-scale procedural grassy lawn & earth PBR material (world meters)."""
    mat, nt, bsdf, _ = CPL._new_pbr_mat(name)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Location'].default_value = (seed_shift * 3.7, seed_shift * 2.1, 0.0)

    n_macro = nt.nodes.new('ShaderNodeTexNoise')
    n_macro.inputs['Scale'].default_value = 1.8
    n_macro.inputs['Detail'].default_value = 8.0
    n_macro.inputs['Roughness'].default_value = 0.72

    n_blades = nt.nodes.new('ShaderNodeTexNoise')
    n_blades.inputs['Scale'].default_value = 42.0
    n_blades.inputs['Detail'].default_value = 12.0
    n_blades.inputs['Roughness'].default_value = 0.85

    ramp_macro = nt.nodes.new('ShaderNodeValToRGB')
    ramp_macro.color_ramp.elements[0].position = 0.25
    ramp_macro.color_ramp.elements[0].color = (0.09, 0.16, 0.05, 1.0)  # earthy dark grass
    e_mid = ramp_macro.color_ramp.elements.new(0.55)
    e_mid.color = (0.15, 0.27, 0.07, 1.0)  # natural lawn green
    ramp_macro.color_ramp.elements[2].position = 0.85
    ramp_macro.color_ramp.elements[2].color = (0.24, 0.32, 0.10, 1.0)  # sunlit dry clover/grass

    ramp_fine = nt.nodes.new('ShaderNodeValToRGB')
    ramp_fine.color_ramp.elements[0].position = 0.2
    ramp_fine.color_ramp.elements[0].color = (0.55, 0.58, 0.50, 1.0)
    ramp_fine.color_ramp.elements[1].position = 0.85
    ramp_fine.color_ramp.elements[1].color = (1.0, 1.0, 0.96, 1.0)

    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.55

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.025

    nt.links.new(geom.outputs['Position'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], n_macro.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], n_blades.inputs['Vector'])
    nt.links.new(n_macro.outputs['Fac'], ramp_macro.inputs['Fac'])
    nt.links.new(n_blades.outputs['Fac'], ramp_fine.inputs['Fac'])
    nt.links.new(ramp_macro.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp_fine.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.88
    nt.links.new(n_blades.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_cobblestone_yard(name: str, seed_shift: float = 0.0):
    """Photorealistic Voronoi cobblestone plaza with mortar joints & granite micro-bump."""
    mat, nt, bsdf, _ = CPL._new_pbr_mat(name)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Location'].default_value = (seed_shift * 2.3, seed_shift * 1.9, 0.0)

    vor_edge = nt.nodes.new('ShaderNodeTexVoronoi')
    vor_edge.feature = 'DISTANCE_TO_EDGE'
    vor_edge.inputs['Scale'].default_value = 5.2
    vor_edge.inputs['Randomness'].default_value = 0.72

    vor_col = nt.nodes.new('ShaderNodeTexVoronoi')
    vor_col.feature = 'F1'
    vor_col.inputs['Scale'].default_value = 5.2
    vor_col.inputs['Randomness'].default_value = 0.72

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 18.0
    noise.inputs['Detail'].default_value = 9.0

    # Mortar mask (0 in cracks, 1 on stones)
    ramp_mortar = nt.nodes.new('ShaderNodeValToRGB')
    ramp_mortar.color_ramp.elements[0].position = 0.03
    ramp_mortar.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_mortar.color_ramp.elements[1].position = 0.11
    ramp_mortar.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    # Per-cobble natural granite tone variation
    ramp_stone = nt.nodes.new('ShaderNodeValToRGB')
    ramp_stone.color_ramp.elements[0].position = 0.0
    ramp_stone.color_ramp.elements[0].color = (0.28, 0.27, 0.25, 1.0)
    ramp_stone.color_ramp.elements[1].position = 1.0
    ramp_stone.color_ramp.elements[1].color = (0.50, 0.47, 0.43, 1.0)

    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.inputs[6].default_value = (0.18, 0.17, 0.15, 1.0)  # mortar color

    math_b = nt.nodes.new('ShaderNodeMath')
    math_b.operation = 'MULTIPLY_ADD'
    math_b.inputs[1].default_value = 0.7
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.28
    bump.inputs['Distance'].default_value = 0.02

    nt.links.new(geom.outputs['Position'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], vor_edge.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], vor_col.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    nt.links.new(vor_edge.outputs['Distance'], ramp_mortar.inputs['Fac'])
    nt.links.new(vor_col.outputs['Color'], ramp_stone.inputs['Fac'])
    nt.links.new(ramp_mortar.outputs['Color'], mix_col.inputs['Factor'])
    nt.links.new(ramp_stone.outputs['Color'], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.68
    nt.links.new(ramp_mortar.outputs['Color'], math_b.inputs[0])
    nt.links.new(noise.outputs['Fac'], math_b.inputs[2])
    nt.links.new(math_b.outputs['Value'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def build_environment(scene, env: str, lay: dict, svs):
    """Build the photorealistic Cycles PBR environment matching E1/E2/E3/E4 exact geometry!"""
    g = lay['g']
    li = lay['index']
    room = lay.get('room')

    if env == 'E1':
        # Photorealistic gallery/studio indoor room matching exact room['W'], room['D'], room['H']!
        # Vary across 3 rich architectural PBR floor styles (oak, limestone tile, concrete terrazzo)
        style = li % 3
        if style == 0:
            m_floor = CPL.mat_wood_planks('E1_Oak', c1=(0.40, 0.26, 0.14, 1), c2=(0.28, 0.17, 0.09, 1), scale=1.7, rough=0.38)
            m_wall = CPL.mat_plaster_wall('E1_Wall', color=(0.78, 0.76, 0.72, 1), rough=0.78)
        elif style == 1:
            m_floor = CPL.mat_stone_tiles('E1_Stone', c1=(0.56, 0.52, 0.46, 1), c2=(0.44, 0.40, 0.35, 1),
                                          mortar=(0.22, 0.21, 0.19, 1), scale=1.5, brick_w=0.6, row_h=0.6, rough=0.48)
            m_wall = CPL.mat_plaster_wall('E1_Wall', color=(0.72, 0.73, 0.75, 1), rough=0.75)
        else:
            m_floor = CPL.mat_terrazzo_or_concrete('E1_Terrazzo', base_c=(0.54, 0.53, 0.50, 1),
                                                   fleck_c=(0.24, 0.23, 0.22, 1), scale=16.0, rough=0.36, seams=True)
            m_wall = CPL.mat_plaster_wall('E1_Wall', color=(0.74, 0.70, 0.65, 1), rough=0.80)
        m_trim = CPL.mat_plaster_wall('E1_Trim', color=(0.86, 0.85, 0.82, 1), rough=0.45, bump_str=0.02)

        hw = float(room['W'])
        rd = float(room['D'])
        rh = float(room['H'])

        def add_box(name, loc, scale, mat, cast_sh=False):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
            o = bpy.context.active_object
            o.name = name
            o.scale = scale
            o.data.materials.append(mat)
            o.pass_index = 0
            o.visible_shadow = cast_sh
            return o

        add_box('Floor', (0.0, rd / 2.0, -0.05), (2 * hw + 2.0, rd + 4.0, 0.10), m_floor, cast_sh=True)
        add_box('WallL', (-hw - 0.08, rd / 2.0, rh / 2.0), (0.16, rd + 2.0, rh), m_wall, cast_sh=False)
        add_box('WallR', (hw + 0.08, rd / 2.0, rh / 2.0), (0.16, rd + 2.0, rh), m_wall, cast_sh=False)
        add_box('WallB', (0.0, rd + 0.08, rh / 2.0), (2 * hw + 0.4, 0.16, rh), m_wall, cast_sh=False)
        add_box('TrimL', (-hw + 0.02, rd / 2.0, 0.06), (0.04, rd, 0.12), m_trim, cast_sh=False)
        add_box('TrimR', (hw - 0.02, rd / 2.0, 0.06), (0.04, rd, 0.12), m_trim, cast_sh=False)
        add_box('TrimB', (0.0, rd - 0.02, 0.06), (2 * hw, 0.04, 0.12), m_trim, cast_sh=False)
        outdoor = False
    else:
        # Open outdoor environments (E2 grassy lawn, E3 open wooden terrace, E4 cobblestone plaza)
        if env == 'E2':
            m_floor = mat_grass_meadow('E2_Grass', seed_shift=float(li))
        elif env == 'E3':
            m_floor = CPL.mat_wood_planks('E3_Deck', c1=(0.46, 0.30, 0.16, 1), c2=(0.35, 0.22, 0.11, 1),
                                          scale=1.9, rough=0.42, bump_str=0.14)
        elif env == 'E4':
            m_floor = mat_cobblestone_yard('E4_Cobbles', seed_shift=float(li))
        else:
            raise ValueError(env)

        bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 25.0, 0.0))
        fl = bpy.context.active_object
        fl.name = 'OpenFloor'
        fl.pass_index = 0
        fl.data.materials.append(m_floor)
        outdoor = True

    # World ambient scaled to match each environment's natural sky/ambient ratio
    amb_scale = float(lay['A']) * 1.45
    CPL.setup_world_sky(scene, outdoor=outdoor, ambient_strength=amb_scale)

    # Physical Sun lamp at exact svs light direction L (converted to Blender coords!)
    L_bl = svs_to_blender(g['L'])
    sun_energy = 4.2 if env in ('E1', 'E3') else (3.6 if env == 'E2' else 3.2)
    CPL.add_directional_sun(scene, 'FixedSun', dir_to_light=L_bl, energy=sun_energy,
                            angle_deg=svs.SUN_RAD * 2.0, color=(1.0, 0.97, 0.92))


def setup_svs_camera(scene, env: str, svs):
    e = svs.ENVS[env]
    cam_h = float(e['cam_h'])
    pitch = math.radians(float(e['pitch']))
    cam_data = bpy.data.cameras.new('Camera')
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.lens_unit = 'FOV'
    cam_data.angle = math.radians(svs.HFOV)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 150.0
    cam_obj = bpy.data.objects.new('Camera', cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.0, 0.0, cam_h))
    look_at = Vector((0.0, math.cos(pitch), cam_h - math.sin(pitch)))
    cam_obj.rotation_euler = (look_at - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    bpy.context.view_layer.update()
    return cam_obj


def configure_linear_exr_compositor(scene, aux_dir: str):
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers')
    comp = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], comp.inputs['Image'])

    fout = nt.nodes.new('CompositorNodeOutputFile')
    fout.base_path = aux_dir
    fout.format.file_format = 'OPEN_EXR'
    fout.format.color_depth = '32'
    fout.format.exr_codec = 'NONE'  # fastest write/read on local /tmp or fast NFS
    fout.file_slots.clear()
    fout.file_slots.new('rgb_')
    fout.file_slots.new('depth_')
    fout.file_slots.new('index_')
    nt.links.new(rl.outputs['Image'], fout.inputs[0])
    nt.links.new(rl.outputs['Depth'], fout.inputs[1])
    nt.links.new(rl.outputs['IndexOB'], fout.inputs[2])
    return fout


def load_exr_rgb(exr_path: str) -> np.ndarray:
    img = bpy.data.images.load(exr_path, check_existing=False)
    arr = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape(H, W, 4)[::-1, :, :3].copy()


def render_linear_frame(scene, aux_dir: str, need_depth: bool = False):
    """Render one Cycles linear HDR RGB frame + exact object-index mask (and optional depth)."""
    scene.frame_set(1)
    # Write dummy tiny png to /tmp so Blender completes render_still cleanly
    scene.render.filepath = os.path.join(aux_dir, '_dummy.png')
    bpy.ops.render.render(write_still=False)

    rgb_p = os.path.join(aux_dir, 'rgb_0001.exr')
    idx_p = os.path.join(aux_dir, 'index_0001.exr')
    dep_p = os.path.join(aux_dir, 'depth_0001.exr')

    rgb = load_exr_rgb(rgb_p)
    oidx = CPL.load_exr_channel0(idx_p, W, H)
    dep = CPL.load_exr_channel0(dep_p, W, H) if need_depth else None
    if dep is not None:
        dep[dep > 1e6] = np.nan
    for p in (rgb_p, idx_p, dep_p):
        if os.path.exists(p):
            os.remove(p)
    return rgb, oidx, dep
