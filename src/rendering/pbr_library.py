"""Reusable Photorealistic Blender Cycles PBR Material & Room Library.

Used by:
  - Exp 1 (Cast Shadow, Fixed Ball  -  Fixed Physical Light Source)
  - Exp 3 (Moving Light, Stationary Ball + 3 Reference Poles)

Every material is built from multi-layered Blender Principled BSDF shader nodes
(procedural albedo variation, bump/normal micro-detail, mortar/plank/tile seams,
spatially varying roughness, and architectural walls/baseboards/columns) so scenes
look like genuine photographed interiors and courtyards  -  never toy checkerboards.
"""
from __future__ import annotations

import math
import os
import numpy as np
import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# 1. Core Cycles Scene Reset & Render Settings
# ---------------------------------------------------------------------------
def reset_scene(width: int = 512, height: int = 512, samples: int = 64, threads: int = 0):
    """Reset Blender factory state and configure Cycles CPU rendering."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_indirect = 8.0

    if threads > 0:
        scene.render.threads_mode = 'FIXED'
        scene.render.threads = threads
    else:
        scene.render.threads_mode = 'AUTO'

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'

    # Natural photographic tone mapping (AgX if available in Blender 4+, else Filmic)
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Base Contrast'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0

    # Enable exact metric Z-depth & Object Index passes
    vl = scene.view_layers[0]
    vl.use_pass_z = True
    vl.use_pass_object_index = True
    vl.use_pass_normal = False
    return scene


def setup_world_sky(scene, sun_elev_deg: float = 65.0, sun_azim_deg: float = 20.0,
                    outdoor: bool = False, ambient_strength: float = 0.35,
                    sky_tint=(0.76, 0.84, 0.96)):
    """Configure procedural Nishita sky or neutral indoor world ambient lighting."""
    world = bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')

    if outdoor:
        # Nishita-like gentle sky gradient (without a second competing sun disc)
        texcoord = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.78, 0.82, 0.86, 1.0)
        ramp.color_ramp.elements[1].position = 0.45
        ramp.color_ramp.elements[1].color = (0.34, 0.56, 0.88, 1.0)
        nt.links.new(texcoord.outputs['Generated'], sep.inputs['Vector'])
        nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = ambient_strength * 1.6
    else:
        bg.inputs['Color'].default_value = (*sky_tint, 1.0)
        bg.inputs['Strength'].default_value = ambient_strength

    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return world


def make_camera(scene, loc=(0.0, 0.0, 1.45), look_at=(0.0, 4.5, 0.15), fov_deg: float = 50.0):
    """Create and orient a perspective pinhole camera looking at ``look_at``."""
    cam_data = bpy.data.cameras.new('Camera')
    cam_data.lens_unit = 'FOV'
    cam_data.angle = math.radians(fov_deg)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new('Camera', cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(look_at) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    bpy.context.view_layer.update()
    return cam_obj


def add_directional_sun(scene, name: str, dir_to_light: tuple[float, float, float],
                        energy: float = 3.8, angle_deg: float = 3.0,
                        color=(1.0, 0.97, 0.92)):
    """Create a physical Sun lamp whose light comes FROM direction `dir_to_light`."""
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    # Sun emits along its local -Z axis; so -Z must equal -dir_to_light (i.e. +Z = dir_to_light)
    v = Vector(dir_to_light).normalized()
    lo.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
    return lo


def set_sun_direction(sun_obj, dir_to_light: tuple[float, float, float]):
    """Point an existing Blender sun lamp toward ``dir_to_light``."""
    v = Vector(dir_to_light).normalized()
    sun_obj.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()


# ---------------------------------------------------------------------------
# 2. Exact Camera Ray / Projection Helpers (Matching Blender's Pinhole Model)
# ---------------------------------------------------------------------------
def camera_basis(cam_obj, width: int, height: int):
    """Compute pinhole camera center, orthonormal basis (R, U, F), and focal length ``f``."""
    bpy.context.view_layer.update()
    mw = cam_obj.matrix_world
    C = np.array(mw.translation, dtype=np.float64)
    # In Blender camera local frame: +X right, +Y up, -Z forward
    R_right = np.array(mw.to_3x3() @ Vector((1, 0, 0)), dtype=np.float64)
    U_up = np.array(mw.to_3x3() @ Vector((0, 1, 0)), dtype=np.float64)
    F_fwd = np.array(mw.to_3x3() @ Vector((0, 0, -1)), dtype=np.float64)
    # Sensor fit AUTO: fov applies to max(width, height)
    fov = cam_obj.data.angle
    f_px = (max(width, height) / 2.0) / math.tan(fov / 2.0)
    cx, cy = width / 2.0, height / 2.0
    return dict(C=C, R=R_right, U=U_up, F=F_fwd, f=f_px, cx=cx, cy=cy, W=width, H=height)


def pixel_to_ray(cb, u: float, v: float) -> np.ndarray:
    """u in [0, W] right, v in [0, H] down -> unit world ray direction."""
    dx = (u - cb['cx']) / cb['f']
    dy = -(v - cb['cy']) / cb['f']
    d = cb['F'] + dx * cb['R'] + dy * cb['U']
    return d / np.linalg.norm(d)


def project_point(cb, P: np.ndarray):
    """Project a 3D world point onto pixel coordinates ``(u, v)`` and optical depth ``z``."""
    rel = np.asarray(P, dtype=np.float64) - cb['C']
    z = float(np.dot(rel, cb['F']))
    x = float(np.dot(rel, cb['R']))
    y = float(np.dot(rel, cb['U']))
    u = cb['cx'] + cb['f'] * (x / z)
    v = cb['cy'] - cb['f'] * (y / z)
    return np.array([u, v], dtype=np.float64), z


# ---------------------------------------------------------------------------
# 3. Photorealistic Procedural PBR Material Builders
# ---------------------------------------------------------------------------
def _new_pbr_mat(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return mat, nt, bsdf, tc


def mat_wood_planks(name: str, c1=(0.34, 0.20, 0.10, 1), c2=(0.22, 0.12, 0.06, 1),
                    scale=1.6, rough=0.38, bump_str=0.10):
    """Build a procedural PBR wood-plank Principled BSDF material."""
    mat, nt, bsdf, tc = _new_pbr_mat(name)
    # World-space meters (tc.Position) -> true architectural plank dimensions (~16cm x 1.1m)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.5
    brick.inputs['Scale'].default_value = scale
    brick.inputs['Mortar Size'].default_value = 0.006
    brick.inputs['Mortar Smooth'].default_value = 0.25
    brick.inputs['Brick Width'].default_value = 1.4
    brick.inputs['Row Height'].default_value = 0.22
    brick.inputs['Color1'].default_value = c1
    brick.inputs['Color2'].default_value = c2
    brick.inputs['Mortar'].default_value = (0.05, 0.03, 0.02, 1)

    # Fine stretched wood grain noise in world meters
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (0.8, 9.0, 1.0)
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 3.2
    noise.inputs['Detail'].default_value = 9.0
    noise.inputs['Roughness'].default_value = 0.65
    noise.inputs['Distortion'].default_value = 1.4

    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.42

    ramp_grain = nt.nodes.new('ShaderNodeValToRGB')
    ramp_grain.color_ramp.elements[0].position = 0.22
    ramp_grain.color_ramp.elements[0].color = (0.58, 0.52, 0.48, 1)
    ramp_grain.color_ramp.elements[1].position = 0.80
    ramp_grain.color_ramp.elements[1].color = (1.0, 0.98, 0.95, 1)

    # Roughness variation
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.2
    mr.inputs['From Max'].default_value = 0.8
    mr.inputs['To Min'].default_value = max(0.15, rough - 0.12)
    mr.inputs['To Max'].default_value = min(0.85, rough + 0.14)

    # Bump from seams + grain
    math_add = nt.nodes.new('ShaderNodeMath')
    math_add.operation = 'MULTIPLY_ADD'
    math_add.inputs[1].default_value = -0.55
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_str
    bump.inputs['Distance'].default_value = 0.01

    nt.links.new(geom.outputs['Position'], brick.inputs['Vector'])
    nt.links.new(geom.outputs['Position'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp_grain.inputs['Fac'])
    nt.links.new(brick.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp_grain.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    nt.links.new(noise.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(brick.outputs['Fac'], math_add.inputs[0])
    nt.links.new(noise.outputs['Fac'], math_add.inputs[2])
    nt.links.new(math_add.outputs['Value'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_stone_tiles(name: str, c1=(0.56, 0.50, 0.42, 1), c2=(0.44, 0.39, 0.33, 1),
                    mortar=(0.24, 0.22, 0.20, 1), scale=1.4, brick_w=0.65, row_h=0.65,
                    offset=0.5, rough=0.52, bump_str=0.14):
    """Build a procedural PBR stone-tile Principled BSDF material with mortar grooves."""
    mat, nt, bsdf, tc = _new_pbr_mat(name)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = offset
    brick.inputs['Scale'].default_value = scale
    brick.inputs['Mortar Size'].default_value = 0.012
    brick.inputs['Mortar Smooth'].default_value = 0.25
    brick.inputs['Brick Width'].default_value = brick_w
    brick.inputs['Row Height'].default_value = row_h
    brick.inputs['Color1'].default_value = c1
    brick.inputs['Color2'].default_value = c2
    brick.inputs['Mortar'].default_value = mortar

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.5
    noise.inputs['Detail'].default_value = 9.0
    noise.inputs['Roughness'].default_value = 0.68

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.68, 0.68, 0.66, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 0.98, 1)

    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.48

    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = max(0.18, rough - 0.14)
    mr.inputs['To Max'].default_value = min(0.92, rough + 0.16)

    math_h = nt.nodes.new('ShaderNodeMath')
    math_h.operation = 'MULTIPLY_ADD'
    math_h.inputs[1].default_value = -0.75
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_str
    bump.inputs['Distance'].default_value = 0.015

    nt.links.new(geom.outputs['Position'], brick.inputs['Vector'])
    nt.links.new(geom.outputs['Position'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(brick.outputs['Color'], mix.inputs[6])
    nt.links.new(ramp.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    nt.links.new(noise.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(brick.outputs['Fac'], math_h.inputs[0])
    nt.links.new(noise.outputs['Fac'], math_h.inputs[2])
    nt.links.new(math_h.outputs['Value'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_terrazzo_or_concrete(name: str, base_c=(0.48, 0.47, 0.45, 1), fleck_c=(0.24, 0.23, 0.22, 1),
                             scale=14.0, rough=0.45, bump_str=0.07, seams=True):
    """Build a procedural PBR terrazzo or troweled concrete material."""
    mat, nt, bsdf, tc = _new_pbr_mat(name)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = scale
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2.2
    noise.inputs['Detail'].default_value = 8.0

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = fleck_c
    ramp.color_ramp.elements[1].position = 0.28
    ramp.color_ramp.elements[1].color = base_c

    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MIX'
    mix.inputs['Factor'].default_value = 0.25

    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.0
    brick.inputs['Scale'].default_value = 0.85
    brick.inputs['Mortar Size'].default_value = 0.008 if seams else 0.0
    brick.inputs['Brick Width'].default_value = 1.0
    brick.inputs['Row Height'].default_value = 1.0
    brick.inputs['Color1'].default_value = (1, 1, 1, 1)
    brick.inputs['Color2'].default_value = (0.94, 0.94, 0.94, 1)
    brick.inputs['Mortar'].default_value = (0.32, 0.32, 0.32, 1)

    mult = nt.nodes.new('ShaderNodeMix')
    mult.data_type = 'RGBA'
    mult.blend_type = 'MULTIPLY'
    mult.inputs['Factor'].default_value = 0.80 if seams else 0.0

    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = max(0.18, rough - 0.14)
    mr.inputs['To Max'].default_value = min(0.92, rough + 0.16)

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_str
    bump.inputs['Distance'].default_value = 0.012

    nt.links.new(geom.outputs['Position'], vor.inputs['Vector'])
    nt.links.new(geom.outputs['Position'], noise.inputs['Vector'])
    nt.links.new(geom.outputs['Position'], brick.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs[6])
    nt.links.new(noise.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], mult.inputs[6])
    nt.links.new(brick.outputs['Color'], mult.inputs[7])
    nt.links.new(mult.outputs[2], bsdf.inputs['Base Color'])
    nt.links.new(noise.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_plaster_wall(name: str, color=(0.76, 0.74, 0.70, 1), rough=0.78, bump_str=0.06):
    """Build a procedural PBR matte plaster or terrain surface material."""
    mat, nt, bsdf, tc = _new_pbr_mat(name)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2.4
    noise.inputs['Detail'].default_value = 8.0
    noise.inputs['Roughness'].default_value = 0.65

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (color[0] * 0.84, color[1] * 0.84, color[2] * 0.84, 1)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = color

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_str
    bump.inputs['Distance'].default_value = 0.01

    nt.links.new(geom.outputs['Position'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_sphere_pbr(name: str, color=(0.76, 0.24, 0.18, 1), rough=0.32, metallic=0.05):
    """Build a procedural PBR Principled BSDF material for test spheres and poles."""
    mat, nt, bsdf, tc = _new_pbr_mat(name)
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 18.0
    noise.inputs['Detail'].default_value = 5.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (color[0] * 0.88, color[1] * 0.88, color[2] * 0.88, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = color

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.025
    bump.inputs['Distance'].default_value = 0.005

    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metallic
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_soft_floor_patch(name: str, is_light: bool = True, strength: float = 0.55):
    """Smooth Gaussian radial floor decal (used ONLY for bright white-blob or lateral-shadow controls).
    Uses Transparent BSDF outside the radial falloff so the underlying floor blends smoothly."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    if is_light:
        patch = nt.nodes.new('ShaderNodeBsdfPrincipled')
        patch.inputs['Base Color'].default_value = (1.0, 1.0, 0.98, 1.0)
        patch.inputs['Roughness'].default_value = 0.75
        if 'Emission Color' in patch.inputs:
            patch.inputs['Emission Color'].default_value = (1.0, 1.0, 0.98, 1.0)
            patch.inputs['Emission Strength'].default_value = 1.15
    else:
        patch = nt.nodes.new('ShaderNodeBsdfPrincipled')
        patch.inputs['Base Color'].default_value = (0.02, 0.02, 0.025, 1.0)
        patch.inputs['Roughness'].default_value = 0.95

    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'QUADRATIC_SPHERE'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (strength, strength, strength, 1.0)

    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix.inputs[1])
    nt.links.new(patch.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return mat


# ---------------------------------------------------------------------------
# 4. 12 Photorealistic PBR Architectural Room / Courtyard Presets
# ---------------------------------------------------------------------------
SCENE_PRESETS = [
    dict(id='01_oak_parquet_gallery', outdoor=False,
         floor=('wood', dict(c1=(0.38, 0.24, 0.12, 1), c2=(0.28, 0.16, 0.08, 1), scale=2.6, rough=0.35)),
         wall=('plaster', dict(color=(0.82, 0.80, 0.76, 1), rough=0.76)),
         ball_color=(0.76, 0.22, 0.18, 1), sun_elev=68, sun_azim=18, sun_energy=4.0, ambient=0.36,
         room_w=5.6, room_d=11.0, room_h=3.6, pillars=True),
    dict(id='02_travertine_courtyard', outdoor=True,
         floor=('stone', dict(c1=(0.66, 0.59, 0.49, 1), c2=(0.56, 0.49, 0.40, 1), mortar=(0.32, 0.29, 0.26, 1), scale=1.9, rough=0.52)),
         wall=('plaster', dict(color=(0.79, 0.72, 0.62, 1), rough=0.84)),
         ball_color=(0.18, 0.42, 0.66, 1), sun_elev=64, sun_azim=-22, sun_energy=4.4, ambient=0.32,
         room_w=6.8, room_d=12.0, room_h=2.5, pillars=True),
    dict(id='03_slate_stone_patio', outdoor=True,
         floor=('stone', dict(c1=(0.24, 0.26, 0.28, 1), c2=(0.17, 0.19, 0.21, 1), mortar=(0.10, 0.10, 0.11, 1), scale=1.6, brick_w=0.8, row_h=0.55, rough=0.56)),
         wall=('plaster', dict(color=(0.56, 0.36, 0.28, 1), rough=0.84, bump_str=0.10)),
         ball_color=(0.82, 0.58, 0.18, 1), sun_elev=66, sun_azim=24, sun_energy=4.5, ambient=0.34,
         room_w=6.4, room_d=11.5, room_h=2.4, pillars=True),
    dict(id='04_polished_terrazzo_hall', outdoor=False,
         floor=('terrazzo', dict(base_c=(0.62, 0.60, 0.56, 1), fleck_c=(0.24, 0.23, 0.22, 1), scale=18.0, rough=0.28, seams=True)),
         wall=('plaster', dict(color=(0.64, 0.67, 0.70, 1), rough=0.72)),
         ball_color=(0.20, 0.54, 0.36, 1), sun_elev=70, sun_azim=-15, sun_energy=3.8, ambient=0.38,
         room_w=5.8, room_d=11.5, room_h=3.8, pillars=True),
    dict(id='05_industrial_concrete_loft', outdoor=False,
         floor=('terrazzo', dict(base_c=(0.38, 0.39, 0.40, 1), fleck_c=(0.26, 0.27, 0.28, 1), scale=6.0, rough=0.58, bump_str=0.10, seams=True)),
         wall=('plaster', dict(color=(0.52, 0.30, 0.23, 1), rough=0.86, bump_str=0.12)),
         ball_color=(0.78, 0.74, 0.66, 1), sun_elev=67, sun_azim=20, sun_energy=4.0, ambient=0.34,
         room_w=6.0, room_d=11.0, room_h=3.6, pillars=True),
    dict(id='06_cobblestone_plaza', outdoor=True,
         floor=('stone', dict(c1=(0.42, 0.40, 0.37, 1), c2=(0.30, 0.29, 0.27, 1), mortar=(0.15, 0.14, 0.13, 1), scale=4.2, brick_w=0.35, row_h=0.26, rough=0.62, bump_str=0.22)),
         wall=('plaster', dict(color=(0.74, 0.63, 0.50, 1), rough=0.84)),
         ball_color=(0.70, 0.24, 0.26, 1), sun_elev=63, sun_azim=-18, sun_energy=4.6, ambient=0.30,
         room_w=7.0, room_d=12.5, room_h=2.8, pillars=True),
    dict(id='07_terracotta_villa_floor', outdoor=False,
         floor=('stone', dict(c1=(0.54, 0.25, 0.16, 1), c2=(0.45, 0.20, 0.13, 1), mortar=(0.62, 0.58, 0.52, 1), scale=2.4, brick_w=0.55, row_h=0.55, offset=0.0, rough=0.48)),
         wall=('plaster', dict(color=(0.86, 0.83, 0.77, 1), rough=0.80)),
         ball_color=(0.24, 0.46, 0.62, 1), sun_elev=69, sun_azim=16, sun_energy=4.1, ambient=0.35,
         room_w=5.5, room_d=10.8, room_h=3.4, pillars=False),
    dict(id='08_dark_walnut_studio', outdoor=False,
         floor=('wood', dict(c1=(0.20, 0.12, 0.07, 1), c2=(0.13, 0.08, 0.05, 1), scale=2.8, rough=0.32)),
         wall=('plaster', dict(color=(0.70, 0.69, 0.66, 1), rough=0.74)),
         ball_color=(0.82, 0.66, 0.26, 1), sun_elev=71, sun_azim=-20, sun_energy=4.2, ambient=0.38,
         room_w=5.6, room_d=10.5, room_h=3.5, pillars=True),
    dict(id='09_limestone_marble_foyer', outdoor=False,
         floor=('stone', dict(c1=(0.74, 0.72, 0.68, 1), c2=(0.62, 0.60, 0.56, 1), mortar=(0.40, 0.39, 0.37, 1), scale=1.7, brick_w=0.75, row_h=0.75, offset=0.0, rough=0.24, bump_str=0.05)),
         wall=('plaster', dict(color=(0.56, 0.58, 0.62, 1), rough=0.72)),
         ball_color=(0.62, 0.22, 0.32, 1), sun_elev=68, sun_azim=14, sun_energy=3.7, ambient=0.36,
         room_w=6.0, room_d=11.5, room_h=3.8, pillars=True),
    dict(id='10_sandstone_terrace', outdoor=True,
         floor=('stone', dict(c1=(0.68, 0.56, 0.40, 1), c2=(0.58, 0.46, 0.32, 1), mortar=(0.38, 0.31, 0.22, 1), scale=2.0, brick_w=0.85, row_h=0.50, rough=0.60)),
         wall=('plaster', dict(color=(0.76, 0.68, 0.56, 1), rough=0.85)),
         ball_color=(0.22, 0.48, 0.44, 1), sun_elev=62, sun_azim=22, sun_energy=4.4, ambient=0.30,
         room_w=6.8, room_d=12.0, room_h=2.2, pillars=True),
    dict(id='11_woven_carpet_lounge', outdoor=False,
         floor=('terrazzo', dict(base_c=(0.42, 0.44, 0.48, 1), fleck_c=(0.30, 0.32, 0.36, 1), scale=55.0, rough=0.88, bump_str=0.14, seams=False)),
         wall=('plaster', dict(color=(0.56, 0.44, 0.32, 1), rough=0.68, bump_str=0.06)),
         ball_color=(0.78, 0.36, 0.20, 1), sun_elev=72, sun_azim=-16, sun_energy=4.0, ambient=0.38,
         room_w=5.4, room_d=10.5, room_h=3.4, pillars=True),
    dict(id='12_granite_courtyard_court', outdoor=True,
         floor=('terrazzo', dict(base_c=(0.32, 0.33, 0.35, 1), fleck_c=(0.18, 0.19, 0.21, 1), scale=38.0, rough=0.72, bump_str=0.12, seams=True)),
         wall=('plaster', dict(color=(0.66, 0.65, 0.63, 1), rough=0.82)),
         ball_color=(0.82, 0.48, 0.16, 1), sun_elev=65, sun_azim=-24, sun_energy=4.4, ambient=0.32,
         room_w=6.6, room_d=12.0, room_h=2.6, pillars=True),
]


def _make_mat_from_spec(name: str, spec):
    kind, kw = spec
    if kind == 'wood':
        return mat_wood_planks(name, **kw)
    if kind == 'stone':
        return mat_stone_tiles(name, **kw)
    if kind == 'terrazzo':
        return mat_terrazzo_or_concrete(name, **kw)
    if kind == 'plaster':
        return mat_plaster_wall(name, **kw)
    raise ValueError(kind)


def build_architectural_room(scene, preset: dict, walls_cast_shadow: bool = False):
    """Build floor + walls + baseboards + architectural pillars (all pass_index=0).
    walls_cast_shadow=False keeps the entire test floor cleanly illuminated by the directional Sun
    lamp (critical for Exp 3 so moving walls/ceilings never cast confounding room shadows onto the
    floor or hide the ball/pole shadows!)."""
    rw = preset['room_w']
    rd = preset['room_d']
    rh = preset['room_h']
    hw = rw / 2.0

    m_floor = _make_mat_from_spec('FloorMat', preset['floor'])
    m_wall = _make_mat_from_spec('WallMat', preset['wall'])
    m_trim = mat_plaster_wall('TrimMat', color=(0.82, 0.80, 0.76, 1), rough=0.48, bump_str=0.02)

    def add_box(name, loc, scale, mat, pass_idx=0, cast_sh=True):
        """Create a textured box mesh for room architecture."""
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        o.data.materials.append(mat)
        o.pass_index = pass_idx
        o.visible_shadow = cast_sh
        return o

    # Floor (top face at Z = 0.0)
    add_box('Floor', (0.0, rd / 2.0 - 0.5, -0.05), (rw + 2.0, rd + 2.0, 0.10), m_floor, cast_sh=True)
    # Left, Right, Back walls
    add_box('WallLeft', (-hw - 0.08, rd / 2.0, rh / 2.0), (0.16, rd + 1.0, rh), m_wall, cast_sh=walls_cast_shadow)
    add_box('WallRight', (hw + 0.08, rd / 2.0, rh / 2.0), (0.16, rd + 1.0, rh), m_wall, cast_sh=walls_cast_shadow)
    add_box('WallBack', (0.0, rd + 0.08, rh / 2.0), (rw + 0.4, 0.16, rh), m_wall, cast_sh=walls_cast_shadow)
    # Baseboards (strong realistic perspective anchors!)
    add_box('TrimLeft', (-hw + 0.02, rd / 2.0, 0.07), (0.04, rd, 0.14), m_trim, cast_sh=walls_cast_shadow)
    add_box('TrimRight', (hw - 0.02, rd / 2.0, 0.07), (0.04, rd, 0.14), m_trim, cast_sh=walls_cast_shadow)
    add_box('TrimBack', (0.0, rd - 0.02, 0.07), (rw, 0.04, 0.14), m_trim, cast_sh=walls_cast_shadow)

    # Architectural side pilasters / columns along walls (never blocking center floor!)
    if preset.get('pillars', True):
        for y in (3.0, 6.0, 9.0):
            if y < rd - 0.6:
                add_box(f'PillarL_{y}', (-hw + 0.14, y, rh / 2.0), (0.28, 0.28, rh), m_trim, cast_sh=walls_cast_shadow)
                add_box(f'PillarR_{y}', (hw - 0.14, y, rh / 2.0), (0.28, 0.28, rh), m_trim, cast_sh=walls_cast_shadow)
        add_box('CorniceBack', (0.0, rd - 0.06, rh - 0.10), (rw, 0.12, 0.16), m_trim, cast_sh=walls_cast_shadow)

    # Indoor ceiling perimeter
    if not preset.get('outdoor', False):
        add_box('CeilingFront', (0.0, 0.6, rh + 0.08), (rw + 0.4, 2.0, 0.16), m_trim, cast_sh=walls_cast_shadow)
        add_box('CeilingBack', (0.0, rd - 0.8, rh + 0.08), (rw + 0.4, 2.0, 0.16), m_trim, cast_sh=walls_cast_shadow)
        add_box('CeilingL', (-hw + 0.45, rd / 2.0, rh + 0.08), (0.9, rd, 0.16), m_trim, cast_sh=walls_cast_shadow)
        add_box('CeilingR', (hw - 0.45, rd / 2.0, rh + 0.08), (0.9, rd, 0.16), m_trim, cast_sh=walls_cast_shadow)


# ---------------------------------------------------------------------------
# 5. Fast Single-Pass RGB + Exact Metric Z-Depth + Object-Index Rendering
# ---------------------------------------------------------------------------
def configure_depth_and_mask_compositor(scene, out_dir: str):
    """Set up Blender compositor to write float32 Z-depth & Object Index EXRs alongside RGB PNG."""
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new('CompositorNodeRLayers')
    comp = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], comp.inputs['Image'])

    fout = nt.nodes.new('CompositorNodeOutputFile')
    fout.base_path = out_dir
    fout.format.file_format = 'OPEN_EXR'
    fout.format.color_depth = '32'
    fout.format.exr_codec = 'ZIP'
    fout.file_slots.clear()
    fout.file_slots.new('depth_')
    fout.file_slots.new('index_')
    nt.links.new(rl.outputs['Depth'], fout.inputs[0])
    nt.links.new(rl.outputs['IndexOB'], fout.inputs[1])
    return fout


def load_exr_channel0(exr_path: str, width: int, height: int) -> np.ndarray:
    """Load single-channel float32 EXR using Blender's built-in image loader (zero extra deps)."""
    img = bpy.data.images.load(exr_path, check_existing=False)
    arr = np.empty(width * height * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    # Blender image pixels are bottom-to-top -> flip vertically to standard row-0-top image coords
    return arr.reshape(height, width, 4)[::-1, :, 0].copy()


def render_rgb_and_passes(scene, png_path: str, aux_dir: str | None = None,
                          need_passes: bool = False):
    """Render RGB PNG; optionally also return (depth_m [H,W] float32, obj_idx [H,W] float32)."""
    w, h = scene.render.resolution_x, scene.render.resolution_y
    if need_passes:
        assert aux_dir is not None
        os.makedirs(aux_dir, exist_ok=True)
        scene.use_nodes = True
        fout = None
        for n in scene.node_tree.nodes:
            if n.type == 'OUTPUT_FILE':
                fout = n
                break
        if fout is None:
            fout = configure_depth_and_mask_compositor(scene, aux_dir)
        else:
            fout.base_path = aux_dir
        fout.mute = False
    else:
        if scene.use_nodes:
            for n in scene.node_tree.nodes:
                if n.type == 'OUTPUT_FILE':
                    n.mute = True

    scene.frame_set(1)
    scene.render.filepath = png_path
    bpy.ops.render.render(write_still=True)

    if not need_passes:
        return None, None

    d_exr = os.path.join(aux_dir, 'depth_0001.exr')
    i_exr = os.path.join(aux_dir, 'index_0001.exr')
    depth = load_exr_channel0(d_exr, w, h)
    oidx = load_exr_channel0(i_exr, w, h)
    # Clean up temporary EXRs so disk stays tidy
    for p in (d_exr, i_exr):
        if os.path.exists(p):
            os.remove(p)
    # Clamp Blender sky/infinite depth (1e10) to NaN
    depth[depth > 1e6] = np.nan
    return depth, oidx
