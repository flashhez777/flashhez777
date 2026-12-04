#!/usr/bin/env python3
"""Build a fully procedural, original 3D Tenno Orbiter bridge and render it at native 4K.

Run with:
  blender --background --factory-startup --python scripts/render_orbiter_scene.py -- --output assets/flash-fallen-orbiter-4k.png

The scene is original fan-inspired artwork. It does not import or redistribute game assets.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SEED = 41027
random.seed(SEED)


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.materials, bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def material(name: str, color: tuple[float, float, float, float], metallic: float = 0.0,
             roughness: float = 0.4, emission: tuple[float, float, float, float] | None = None,
             emission_strength: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        emission_input = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if emission and emission_input:
            emission_input.default_value = emission
        strength = bsdf.inputs.get("Emission Strength")
        if strength:
            strength.default_value = emission_strength
    return mat


def assign(obj: bpy.types.Object, mat: bpy.types.Material) -> bpy.types.Object:
    if obj.data and hasattr(obj.data, "materials"):
        obj.data.materials.append(mat)
    return obj


def bevel(obj: bpy.types.Object, width: float = 0.08, segments: int = 3) -> bpy.types.Object:
    if width > 0:
        mod = obj.modifiers.new("Machined edge radii", "BEVEL")
        mod.width = width
        mod.segments = segments
        mod.limit_method = "ANGLE"
        normal = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return obj


def box(name: str, location: tuple[float, float, float], scale: tuple[float, float, float],
        mat: bpy.types.Material, edge: float = 0.06, rotation: tuple[float, float, float] = (0, 0, 0)) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1, location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    return bevel(obj, edge)


def uv_sphere(name: str, location: tuple[float, float, float], scale: tuple[float, float, float],
              mat: bpy.types.Material, segments: int = 48, rings: int = 24) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def cylinder(name: str, location: tuple[float, float, float], radius: float, depth: float,
             mat: bpy.types.Material, rotation: tuple[float, float, float] = (0, 0, 0),
             vertices: int = 48, edge: float = 0.025) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                        location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = len(polygon.vertices) <= 4
    return bevel(obj, edge, 2)


def torus(name: str, location: tuple[float, float, float], major: float, minor: float,
          mat: bpy.types.Material, rotation: tuple[float, float, float] = (0, 0, 0)) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=16,
                                     location=location, major_radius=major, minor_radius=minor,
                                     rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def beam(name: str, start: tuple[float, float, float], end: tuple[float, float, float],
         radius: float, mat: bpy.types.Material, vertices: int = 16) -> bpy.types.Object:
    a, b = Vector(start), Vector(end)
    delta = b - a
    obj = cylinder(name, tuple((a + b) * 0.5), radius, delta.length, mat, vertices=vertices, edge=0.012)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = delta.to_track_quat("Z", "Y")
    return obj


def curve_line(name: str, points: list[tuple[float, float, float]], mat: bpy.types.Material,
               radius: float = 0.04, cyclic: bool = False) -> bpy.types.Object:
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (*co, 1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    assign(obj, mat)
    return obj


def area_light(name: str, location: tuple[float, float, float], target: tuple[float, float, float],
               power: float, color: tuple[float, float, float], size: float) -> None:
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_starfield(mats: list[bpy.types.Material]) -> None:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    material_ids: list[int] = []
    for _ in range(520):
        x = random.uniform(-34, 34)
        y = random.uniform(33, 54)
        z = random.uniform(1, 28)
        radius = random.uniform(0.018, 0.075)
        base = len(verts)
        verts.extend([
            (x, y, z + radius), (x + radius, y, z), (x, y + radius, z),
            (x - radius, y, z), (x, y - radius, z), (x, y, z - radius),
        ])
        faces.extend([
            (base, base + 1, base + 2), (base, base + 2, base + 3),
            (base, base + 3, base + 4), (base, base + 4, base + 1),
            (base + 5, base + 2, base + 1), (base + 5, base + 3, base + 2),
            (base + 5, base + 4, base + 3), (base + 5, base + 1, base + 4),
        ])
        material_ids.extend([random.randrange(len(mats))] * 8)
    mesh = bpy.data.meshes.new("Deep space starfield mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.clear()
    for mat in mats:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new("Hundreds of distant stars", mesh)
    bpy.context.collection.objects.link(obj)
    for poly, mat_id in zip(mesh.polygons, material_ids):
        poly.material_index = mat_id


def add_planet(planet_mat: bpy.types.Material, cloud_mat: bpy.types.Material) -> None:
    planet = uv_sphere("Vast clouded blue planet beyond the canopy", (-4.2, 34, 12.5),
                       (9.0, 9.0, 9.0), planet_mat, 128, 64)
    planet.rotation_euler[1] = math.radians(-18)
    clouds = uv_sphere("Planetary upper atmosphere", (-4.2, 34, 12.5),
                       (9.18, 9.18, 9.18), cloud_mat, 128, 64)
    clouds.rotation_euler[1] = math.radians(-18)
    clouds.visible_shadow = False


def add_orbital_cathedral(metal: bpy.types.Material, bright: bpy.types.Material,
                          energy: bpy.types.Material) -> None:
    x, y = 8.0, 35.0
    cylinder("Cathedral central spire", (x, y, 13), 0.36, 16, bright)
    cylinder("Cathedral lower bastion", (x, y, 6), 1.3, 5, metal)
    cylinder("Cathedral upper needle", (x, y, 22), 0.13, 10, bright)
    for z, radius in ((9, 2.2), (14, 3.2), (18, 2.1)):
        torus("Orokin orbital halo", (x, y, z), radius, 0.075, energy, (math.radians(90), 0, 0))
    for index in range(8):
        angle = index * math.tau / 8
        px = x + math.cos(angle) * 2.0
        py = y + math.sin(angle) * 1.3
        beam("Cathedral buttress", (px, py, 5.2), (x, y, 21), 0.09, metal, 12)
        cylinder("Cathedral floating pod", (px * 1.15 - x * 0.15, py + 1.0, 10 + math.sin(angle) * 2),
                 0.28, 2.4, bright, (0, math.radians(12), angle), 20)


def add_ship(name: str, location: tuple[float, float, float], scale: float,
             hull: bpy.types.Material, energy: bpy.types.Material) -> None:
    x, y, z = location
    parts: list[bpy.types.Object] = []
    body = uv_sphere(name + " angular hull", (x, y, z), (1.7 * scale, 0.42 * scale, 0.34 * scale), hull, 32, 16)
    body.rotation_euler[2] = math.radians(random.uniform(-12, 12))
    parts.append(body)
    for side in (-1, 1):
        wing = box(name + " swept wing", (x + side * 0.92 * scale, y, z - 0.04 * scale),
                   (1.75 * scale, 0.14 * scale, 0.12 * scale), hull, 0.05 * scale,
                   (0, math.radians(8), side * math.radians(9)))
        engine = uv_sphere(name + " ion engine", (x + side * 1.35 * scale, y - 0.36 * scale, z),
                           (0.18 * scale, 0.08 * scale, 0.13 * scale), energy, 16, 8)
        parts.extend((wing, engine))
    dorsal = beam(name + " dorsal spine", (x - 0.4 * scale, y, z + 0.25 * scale),
                  (x + 0.9 * scale, y + 0.03 * scale, z + 0.14 * scale), 0.08 * scale, energy, 12)
    parts.append(dorsal)
    root = bpy.data.objects.new(name + " formation root", None)
    bpy.context.collection.objects.link(root)
    root.location = location
    for part in parts:
        world_matrix = part.matrix_world.copy()
        part.parent = root
        part.matrix_world = world_matrix


def add_pilot(armor: bpy.types.Material, edge: bpy.types.Material,
              energy: bpy.types.Material, gold: bpy.types.Material) -> None:
    """An original armored Tenno-like operator seen from behind and in profile."""
    x, y = -4.7, -2.0
    box("Operator chair back", (x, y - 0.1, 2.0), (1.8, 0.7, 3.1), armor, 0.42)
    box("Operator chair headrest", (x, y - 0.18, 3.7), (0.95, 0.42, 0.65), edge, 0.18)
    uv_sphere("Operator armored torso", (x, y + 0.16, 2.05), (0.92, 0.65, 1.42), armor)
    box("Operator back plate", (x, y - 0.42, 2.2), (1.22, 0.20, 1.62), edge, 0.24)
    uv_sphere("Operator helmet", (x + 0.18, y + 0.05, 3.75), (0.72, 0.70, 0.95), armor)
    uv_sphere("Helmet crown armor", (x + 0.13, y - 0.02, 4.37), (0.48, 0.52, 0.42), edge)
    # Forward-facing visor plane and luminous vertical seam.
    beam("Gilded helmet visor", (x + 0.68, y + 0.62, 3.55),
         (x + 0.68, y + 0.62, 4.05), 0.075, gold, 20)
    uv_sphere("Visor energy pin", (x + 0.70, y + 0.64, 3.84), (0.11, 0.08, 0.42), energy, 20, 12)
    # Asymmetric shoulder shells and arm plates.
    for side in (-1, 1):
        sx = x + side * 0.93
        uv_sphere("Operator shoulder shell", (sx, y + 0.08, 2.9),
                  (0.55, 0.62, 0.58), edge if side < 0 else armor)
        uv_sphere("Operator upper arm", (sx + side * 0.16, y + 0.33, 2.15),
                  (0.34, 0.42, 0.78), armor)
        uv_sphere("Operator forearm gauntlet", (sx + side * 0.24, y + 0.86, 1.48),
                  (0.36, 0.45, 0.69), edge)
        beam("Arm energy seam", (sx + side * 0.15, y + 0.70, 1.35),
             (sx + side * 0.20, y + 0.89, 2.45), 0.035, energy, 10)
    for z in (2.55, 2.0, 1.4):
        beam("Operator dorsal armor seam", (x - 0.48, y - 0.55, z),
             (x + 0.50, y - 0.55, z + 0.06), 0.035, gold, 10)
    # A small shoulder-mounted sensor.
    uv_sphere("Operator shoulder sensor", (x - 1.1, y + 0.05, 3.2),
              (0.18, 0.22, 0.18), energy, 16, 8)


def add_cockpit_frame(frame: bpy.types.Material, trim: bpy.types.Material,
                      energy: bpy.types.Material) -> None:
    # Broad structural frame around the multi-pane front viewport.
    beam("Canopy lower rail", (-10.0, 8.2, 2.45), (10.0, 8.2, 2.45), 0.30, frame, 24)
    beam("Canopy crown rail", (-9.3, 8.45, 9.1), (9.3, 8.45, 9.1), 0.34, frame, 24)
    beam("Canopy left upright", (-10.0, 8.2, 2.45), (-9.3, 8.45, 9.1), 0.30, frame, 24)
    beam("Canopy right upright", (10.0, 8.2, 2.45), (9.3, 8.45, 9.1), 0.30, frame, 24)
    beam("Canopy middle mullion", (0.0, 8.12, 2.55), (0.0, 8.4, 9.05), 0.16, frame, 20)
    for x in (-5.8, -2.9, 2.9, 5.8):
        beam("Canopy segmented glass rib", (x, 8.14, 2.55), (x * 0.92, 8.35, 9.0), 0.095, trim, 16)
    beam("Canopy horizon crossbar", (-9.7, 8.12, 5.5), (9.7, 8.12, 5.5), 0.10, trim, 16)
    beam("Cyan pressure seal", (-9.5, 8.0, 2.38), (9.5, 8.0, 2.38), 0.045, energy, 12)


def add_floor_and_panels(floor: bpy.types.Material, deck: bpy.types.Material,
                         trim: bpy.types.Material, energy: bpy.types.Material) -> None:
    box("Orbiter main armored deck", (0, -0.5, -0.18), (21, 29, 0.38), floor, 0.16)
    # Individual radial floor plates establish perspective towards the canopy.
    for side in (-1, 1):
        for row, y in enumerate((-8, -4.8, -1.6, 1.6, 4.8)):
            x = side * (1.8 + row * 0.72)
            box("Machined deck plate", (x, y, 0.035),
                (2.2 + row * 0.24, 2.8, 0.10), deck, 0.045,
                (0, 0, side * math.radians(8)))
    for x in (-9.2, -7.5, -5.8, -3.8, 3.8, 5.8, 7.5, 9.2):
        box("Floor ion inlay", (x, -0.4, 0.055), (0.045, 16.0, 0.025), energy, 0.01)
    # Long gilded guidance rails.
    for side in (-1, 1):
        curve_line("Orokin deck guide", [(side * 8.7, -12, 0.07), (side * 6.7, -2, 0.07),
                                        (side * 4.8, 6.5, 0.07)], trim, 0.055)


def add_central_navigation_altar(metal: bpy.types.Material, bright: bpy.types.Material,
                                gold: bpy.types.Material, energy: bpy.types.Material) -> None:
    x, y = 0.0, 2.3
    cylinder("Helm base lower plinth", (x, y, 0.40), 2.45, 0.48, metal, vertices=96)
    cylinder("Helm base gold ring", (x, y, 0.66), 2.28, 0.12, gold, vertices=96)
    torus("Navigation altar outer rim", (x, y, 0.82), 2.22, 0.10, bright)
    torus("Navigation altar cyan circuit", (x, y, 0.89), 1.84, 0.035, energy)
    cylinder("Navigation altar surface", (x, y, 0.84), 1.78, 0.16, bright, vertices=96)
    cylinder("Hologram emitter pedestal", (x, y, 1.03), 0.82, 0.30, metal, vertices=64)
    torus("Hologram emitter rim", (x, y, 1.20), 0.82, 0.055, energy)
    uv_sphere("Floating navigation globe", (x, y, 2.12), (0.58, 0.58, 0.58), energy, 64, 32)
    torus("Holographic longitude ring", (x, y, 2.12), 0.92, 0.024, energy, (math.radians(70), 0, 0))
    torus("Holographic latitude ring", (x, y, 2.12), 0.74, 0.022, bright)
    torus("Holographic tilted ring", (x, y, 2.12), 1.06, 0.018, energy, (math.radians(22), math.radians(56), 0))
    # Small machined control stones around the circular table.
    for index in range(24):
        angle = index * math.tau / 24.0
        px = x + math.cos(angle) * 1.94
        py = y + math.sin(angle) * 1.94
        box("Helm tactile control", (px, py, 1.00), (0.15, 0.30, 0.055), energy if index % 3 == 0 else gold,
            0.025, (0, 0, angle))




def text_panel(name: str, body: str, location: tuple[float, float, float],
               size: float, mat: bpy.types.Material, align: str = "CENTER") -> bpy.types.Object:
    data = bpy.data.curves.new(name, "FONT")
    data.body = body
    data.size = size
    data.extrude = 0.003
    data.bevel_depth = 0.001
    data.align_x = align
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (math.radians(90), 0, 0)
    assign(obj, mat)
    return obj


def add_starboard_console(metal: bpy.types.Material, frame: bpy.types.Material,
                          screen: bpy.types.Material, energy: bpy.types.Material,
                          node_green: bpy.types.Material) -> None:
    x, y = 7.4, 0.5
    box("Starboard systems pedestal", (x, y, 1.8), (2.5, 2.4, 3.2), metal, 0.26,
        (0, math.radians(-3), math.radians(-7)))
    box("Starboard vertical frame", (x, y - 1.0, 3.05), (2.2, 0.18, 2.65), frame, 0.20)
    box("Starboard dark display", (x, y - 1.12, 3.05), (1.55, 0.05, 2.05), screen, 0.10)
    for z in (2.28, 2.72, 3.16, 3.60, 3.98):
        box("Starboard holographic status strip", (x, y - 1.17, z), (1.1, 0.025, 0.035), energy, 0.012)
    for dx in (-0.78, 0.78):
        cylinder("Starboard power column", (x + dx, y - 1.0, 3.05), 0.105, 2.0, energy,
                 (math.radians(90), 0, 0), 24, 0.01)
    for dx in (-0.72, 0, 0.72):
        uv_sphere("Starboard upper indicator", (x + dx, y - 1.22, 4.28), (0.12, 0.07, 0.12), energy, 20, 10)
    box("Starboard lower tactile console", (x, y - 1.1, 0.95), (2.8, 0.95, 0.36), frame, 0.10)
    for dx in (-0.95, -0.55, -0.15, 0.25, 0.65, 1.05):
        cylinder("Console key", (x + dx, y - 1.58, 1.12), 0.09, 0.035, energy, vertices=20, edge=0.01)
    # Node.js is integrated into the starboard system display as a readable 3D label.
    text_panel("Node.js bridge heading", "NODE.JS", (x, y - 1.17, 3.62), 0.30, node_green)
    text_panel("Node.js bridge subheading", "LOCAL SYSTEMS", (x, y - 1.17, 3.26), 0.13, node_green)
    text_panel("Node.js bridge toolchain", "BUILD  /  TEST  /  VALIDATE", (x, y - 1.17, 2.96), 0.095, node_green)


def add_port_console(metal: bpy.types.Material, frame: bpy.types.Material,
                     energy: bpy.types.Material) -> None:
    x, y = -7.7, 1.2
    box("Port-side auxiliary station", (x, y, 1.55), (2.2, 2.0, 2.5), metal, 0.20)
    box("Port-side display frame", (x, y - 0.9, 2.3), (1.7, 0.13, 1.35), frame, 0.13)
    for i in range(6):
        box("Port-side energy readout", (x - 0.5 + i * 0.2, y - 0.99, 2.3),
            (0.06, 0.018, 0.75 - i * 0.055), energy, 0.014)
    for z in (1.2, 1.5, 1.8):
        beam("Port-side mechanical rib", (x - 0.7, y - 0.7, z), (x + 0.7, y - 0.7, z + 0.06),
             0.025, frame, 10)


def add_ceiling_arch(frame: bpy.types.Material, trim: bpy.types.Material,
                     energy: bpy.types.Material) -> None:
    box("Overhead armored roof", (0, -1.5, 9.25), (21, 22, 0.72), frame, 0.25)
    for x in (-9.0, -6.0, -3.2, 0, 3.2, 6.0, 9.0):
        beam("Overhead canopy support", (x, -9.0, 8.9), (x * 0.88, 8.0, 8.9), 0.19, trim, 20)
    for side in (-1, 1):
        box("Upper side arch", (side * 9.5, -0.5, 6.6), (0.42, 18.0, 4.6), frame, 0.18)
        for y in (-7.5, -3.0, 1.5, 6.0):
            box("Side arch cyan tracer", (side * 9.23, y, 6.4), (0.055, 1.35, 0.055), energy, 0.02)
    # A central dorsal control housing visible at the top of frame.
    box("Dorsal systems housing", (0, -4.0, 8.88), (3.4, 3.0, 0.65), frame, 0.2)
    for x in (-0.9, 0, 0.9):
        box("Dorsal cyan status slot", (x, -4.2, 8.53), (0.22, 1.5, 0.035), energy, 0.02)


def add_engine_detail(frame: bpy.types.Material, trim: bpy.types.Material,
                      energy: bpy.types.Material) -> None:
    # Sidewall pipes and modular machinery establish a continuous interior, not a cropped cockpit prop.
    for side in (-1, 1):
        for index in range(6):
            y = -9.0 + index * 3.1
            beam("Sidewall service conduit", (side * 9.1, y, 2.0), (side * 9.1, y + 1.5, 7.8),
                 0.055 if index % 2 else 0.085, trim, 12)
            cylinder("Conduit coupler", (side * 9.1, y + 1.5, 5.0), 0.16, 0.38, frame,
                     (math.radians(90), 0, 0), 24)
        for y in (-8.0, -3.0, 2.0, 7.0):
            uv_sphere("Sidewall blue ion lamp", (side * 8.95, y, 4.2), (0.08, 0.18, 0.28), energy, 20, 10)




def add_canopy_glass(mat: bpy.types.Material) -> None:
    """Subtle tinted glass across the framed panoramic window."""
    edges = (-9.15, -5.8, -2.9, 0.0, 2.9, 5.8, 9.15)
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for left, right in zip(edges, edges[1:]):
        base = len(verts)
        verts.extend([
            (left, 8.19, 2.70), (right, 8.19, 2.70),
            (right * 0.93, 8.37, 8.92), (left * 0.93, 8.37, 8.92),
        ])
        faces.append((base, base + 1, base + 2, base + 3))
    mesh = bpy.data.meshes.new("Segmented panoramic pressure glass")
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new("Tinted panoramic canopy glass", mesh)
    bpy.context.collection.objects.link(obj)
    assign(obj, mat)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    elif hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    obj.visible_shadow = False


def animate_loop() -> None:
    """Create a six-second seamless loop with slow orbital, hologram and camera motion."""
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 144
    scene.render.fps = 24
    scene.render.fps_base = 1.0

    def add_cycles(action_owner: bpy.types.ID, data_path: str, indices: tuple[int, ...]) -> None:
        animation_data = getattr(action_owner, "animation_data", None)
        action = animation_data.action if animation_data else None
        if not action:
            return
        for fcurve in action.fcurves:
            if fcurve.data_path == data_path and fcurve.array_index in indices:
                for key in fcurve.keyframe_points:
                    key.interpolation = "LINEAR"
                fcurve.modifiers.new("CYCLES")

    def animate_rotation(object_name: str, axis: int = 2, revolutions: float = 0.15) -> None:
        obj = bpy.data.objects.get(object_name)
        if obj is None:
            return
        base_angle = obj.rotation_euler[axis]
        obj.keyframe_insert(data_path="rotation_euler", frame=1, index=axis)
        obj.rotation_euler[axis] = base_angle + math.tau * revolutions
        obj.keyframe_insert(data_path="rotation_euler", frame=145, index=axis)
        add_cycles(obj, "rotation_euler", (axis,))

    # Measured motion keeps the hologram legible and the deck calm rather than spinning rapidly.
    animate_rotation("Navigation altar outer rim", 2, 0.12)
    animate_rotation("Holographic longitude ring", 1, 0.20)
    animate_rotation("Holographic tilted ring", 2, -0.15)
    animate_rotation("Floating navigation globe", 2, 0.075)
    animate_rotation("Vast clouded blue planet beyond the canopy", 2, 0.006)

    # Gentle vertical hologram hover.
    globe = bpy.data.objects.get("Floating navigation globe")
    if globe is not None:
        base_z = globe.location.z
        for frame, offset in ((1, 0.0), (37, 0.10), (73, 0.0), (109, -0.10), (145, 0.0)):
            globe.location.z = base_z + offset
            globe.keyframe_insert(data_path="location", frame=frame, index=2)
        add_cycles(globe, "location", (2,))
        if globe.animation_data and globe.animation_data.action:
            for fcurve in globe.animation_data.action.fcurves:
                if fcurve.data_path == "location" and fcurve.array_index == 2:
                    for key in fcurve.keyframe_points:
                        key.interpolation = "BEZIER"
                        key.handle_left_type = "AUTO"
                        key.handle_right_type = "AUTO"

    # Three distant craft drift through a small, loop-safe formation.
    for name in ("Void skiff A formation root", "Void skiff B formation root", "Void skiff C formation root"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        base_x = obj.location.x
        for frame, offset in ((1, 0.0), (37, 0.28), (73, 0.0), (109, -0.28), (145, 0.0)):
            obj.location.x = base_x + offset
            obj.keyframe_insert(data_path="location", frame=frame, index=0)
        add_cycles(obj, "location", (0,))
        if obj.animation_data and obj.animation_data.action:
            for fcurve in obj.animation_data.action.fcurves:
                if fcurve.data_path == "location" and fcurve.array_index == 0:
                    for key in fcurve.keyframe_points:
                        key.interpolation = "BEZIER"
                        key.handle_left_type = "AUTO"
                        key.handle_right_type = "AUTO"

    # A very small camera float creates parallax without changing the composition.
    camera = bpy.data.objects.get("Orbiter bridge cinematic camera")
    if camera is not None:
        base_location = camera.location.copy()
        for frame, dx, dz in (
            (1, 0.0, 0.0), (37, 0.045, 0.025), (73, 0.0, 0.0),
            (109, -0.045, -0.025), (145, 0.0, 0.0)
        ):
            camera.location = base_location + Vector((dx, 0.0, dz))
            camera.keyframe_insert(data_path="location", frame=frame)
        add_cycles(camera, "location", (0, 1, 2))
        if camera.animation_data and camera.animation_data.action:
            for fcurve in camera.animation_data.action.fcurves:
                if fcurve.data_path == "location":
                    for key in fcurve.keyframe_points:
                        key.interpolation = "BEZIER"
                        key.handle_left_type = "AUTO"
                        key.handle_right_type = "AUTO"

    # The starboard cyan bounce breathes subtly with the navigation globe.
    light = bpy.data.objects.get("Starboard cyan bounce")
    if light is not None and light.type == "LIGHT":
        base_energy = light.data.energy
        for frame, multiplier in ((1, 1.0), (37, 1.12), (73, 1.0), (109, 0.92), (145, 1.0)):
            light.data.energy = base_energy * multiplier
            light.data.keyframe_insert(data_path="energy", frame=frame)
        add_cycles(light.data, "energy", (0,))
        if light.data.animation_data and light.data.animation_data.action:
            for fcurve in light.data.animation_data.action.fcurves:
                if fcurve.data_path == "energy":
                    for key in fcurve.keyframe_points:
                        key.interpolation = "BEZIER"
                        key.handle_left_type = "AUTO"
                        key.handle_right_type = "AUTO"

    scene.frame_set(1)

def configure_scene(output: Path) -> None:
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    scene.render.resolution_x = 3840
    scene.render.resolution_y = 2160
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.frame_start = 1
    scene.frame_end = 144
    scene.render.fps = 24
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.image_settings.compression = 12
    scene.render.filepath = str(output)
    scene.render.use_file_extension = True
    if hasattr(scene.render, "threads_mode"):
        scene.render.threads_mode = "FIXED"
    scene.render.threads = max(1, min(8, os.cpu_count() or 4))

    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 128
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = True
        scene.eevee.gtao_distance = 3.0
        scene.eevee.gtao_factor = 1.35
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "use_soft_shadows"):
        scene.eevee.use_soft_shadows = True

    scene.render.resolution_percentage = 100
    view_transforms = scene.view_settings.bl_rna.properties["view_transform"].enum_items.keys()
    scene.view_settings.view_transform = (
        "AgX" if "AgX" in view_transforms else
        "Filmic" if "Filmic" in view_transforms else "Standard"
    )
    looks = scene.view_settings.bl_rna.properties["look"].enum_items.keys()
    preferred_look = "AgX - Medium High Contrast"
    if preferred_look in looks:
        scene.view_settings.look = preferred_look
    elif "Medium High Contrast" in looks:
        scene.view_settings.look = "Medium High Contrast"
    scene.world = bpy.data.worlds.new("Origin System deep-space environment") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world.use_nodes = True
    world_bg = scene.world.node_tree.nodes.get("Background")
    if world_bg:
        world_bg.inputs["Color"].default_value = (0.004, 0.012, 0.035, 1)
        world_bg.inputs["Strength"].default_value = 0.30

    # Material library: graphite biomechanical alloys, ivory ceramics, Orokin gold and ion light.
    void = material("Void graphite alloy", (0.018, 0.029, 0.045, 1), 0.88, 0.24)
    frame = material("Dark gunmetal structure", (0.075, 0.105, 0.125, 1), 0.82, 0.28)
    ivory = material("Orokin ivory ceramic", (0.48, 0.43, 0.32, 1), 0.68, 0.24)
    deck = material("Brushed titanium deck", (0.20, 0.23, 0.25, 1), 0.78, 0.34)
    gold = material("Aged Orokin gold", (0.62, 0.43, 0.19, 1), 0.84, 0.22)
    bright = material("Polished silver alloy", (0.56, 0.66, 0.72, 1), 0.76, 0.20)
    energy = material("Ion cyan emissive", (0.015, 0.28, 0.62, 1), 0.38, 0.18, (0.02, 0.48, 1, 1), 4.2)
    node_green = material("Node.js runtime bridge green", (0.12, 0.55, 0.16, 1), 0.18, 0.24,
                          (0.18, 0.95, 0.24, 1), 2.2)
    blue = material("Holographic blue", (0.015, 0.16, 0.42, 1), 0.22, 0.16, (0.01, 0.25, 1, 1), 2.4)
    soft_blue = material("Cold blue reflected light", (0.04, 0.20, 0.34, 1), 0.30, 0.27, (0.04, 0.23, 0.42, 1), 0.8)
    dark_glass = material("Canopy anti-reflective frame", (0.008, 0.023, 0.039, 1), 0.58, 0.12)
    operator_armor = material("Operator black ceramic armor", (0.012, 0.021, 0.034, 1), 0.78, 0.20)
    operator_edge = material("Operator obsidian edge plating", (0.11, 0.15, 0.18, 1), 0.88, 0.18)
    screen = material("Deep navy console glass", (0.004, 0.018, 0.033, 1), 0.44, 0.10, (0.005, 0.025, 0.06, 1), 0.35)
    star_mats = [
        material("Starlight blue", (0.5, 0.75, 1, 1), 0.0, 0.3, (0.4, 0.7, 1, 1), 3.0),
        material("Starlight pearl", (0.8, 0.86, 1, 1), 0.0, 0.3, (0.7, 0.8, 1, 1), 2.3),
    ]

    # Planet shading: a subtle procedural cloud field breaks up the sphere's surface.
    planet = material("Oceanic blue planet", (0.035, 0.16, 0.28, 1), 0.08, 0.58)
    bsdf = planet.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        noise = planet.node_tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.8
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = 0.72
        ramp = planet.node_tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.30
        ramp.color_ramp.elements[0].color = (0.008, 0.045, 0.095, 1)
        ramp.color_ramp.elements[1].position = 0.68
        ramp.color_ramp.elements[1].color = (0.32, 0.55, 0.65, 1)
        planet.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        planet.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bump = planet.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.12
        bump.inputs["Distance"].default_value = 0.16
        planet.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        planet.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    cloud_mat = material("Atmospheric blue cloud rim", (0.11, 0.27, 0.44, 1), 0.04, 0.68,
                         (0.08, 0.26, 0.55, 1), 0.12)
    canopy_glass = material("Polarized panoramic canopy glass", (0.015, 0.055, 0.085, 1), 0.12, 0.10)
    glass_bsdf = canopy_glass.node_tree.nodes.get("Principled BSDF")
    if glass_bsdf:
        alpha_input = glass_bsdf.inputs.get("Alpha")
        if alpha_input:
            alpha_input.default_value = 0.075
        transmission_input = glass_bsdf.inputs.get("Transmission Weight") or glass_bsdf.inputs.get("Transmission")
        if transmission_input:
            transmission_input.default_value = 0.22
    cloud_bsdf = cloud_mat.node_tree.nodes.get("Principled BSDF")
    if cloud_bsdf:
        cloud_noise = cloud_mat.node_tree.nodes.new("ShaderNodeTexNoise")
        cloud_noise.inputs["Scale"].default_value = 5.0
        cloud_noise.inputs["Detail"].default_value = 4.0
        cloud_ramp = cloud_mat.node_tree.nodes.new("ShaderNodeValToRGB")
        cloud_ramp.color_ramp.elements[0].position = 0.54
        cloud_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1)
        cloud_ramp.color_ramp.elements[1].position = 0.67
        cloud_ramp.color_ramp.elements[1].color = (0.3, 0.55, 0.7, 1)
        cloud_mat.node_tree.links.new(cloud_noise.outputs["Fac"], cloud_ramp.inputs["Fac"])
        cloud_mat.node_tree.links.new(cloud_ramp.outputs["Color"], cloud_bsdf.inputs["Base Color"])
        cloud_bsdf.inputs["Roughness"].default_value = 0.9

    # Full ship interior: floor, side architecture, canopy, overhead machinery and consoles.
    add_floor_and_panels(void, deck, gold, energy)
    add_ceiling_arch(frame, ivory, energy)
    add_engine_detail(frame, gold, energy)
    add_cockpit_frame(frame, ivory, energy)
    add_canopy_glass(canopy_glass)
    add_port_console(void, ivory, energy)
    add_starboard_console(void, ivory, screen, energy, node_green)
    add_pilot(operator_armor, operator_edge, energy, gold)
    add_central_navigation_altar(void, bright, gold, energy)

    # Exterior stars, planet, distant Orokin station and traffic, seen through the canopy.
    add_starfield(star_mats)
    add_planet(planet, cloud_mat)
    add_orbital_cathedral(frame, bright, energy)
    add_ship("Void skiff A", (-12, 29, 16), 0.85, frame, energy)
    add_ship("Void skiff B", (10, 31, 8.0), 0.64, frame, energy)
    add_ship("Void skiff C", (2.5, 40, 19.0), 0.42, ivory, energy)

    # An additional illuminated trim ring frames the room's upper architecture.
    curve_line("Dorsal golden arc", [(-9.4, -8.0, 8.3), (-7.0, -11.0, 8.7),
                                    (0, -12.0, 8.95), (7.0, -11.0, 8.7),
                                    (9.4, -8.0, 8.3)], gold, 0.08)

    # Cinematic lights: warm planetary sunlight, cold canopy fill and blue console bounce.
    area_light("Warm planetary key", (-7, 5, 12), (0, 0, 2), 3000, (1.0, 0.79, 0.53), 9)
    area_light("Canopy cool fill", (2, 7, 9), (0, -2, 2), 2400, (0.32, 0.63, 1.0), 8)
    area_light("Rear ivory bounce", (0, -10, 8), (0, 2, 2), 1450, (0.60, 0.75, 1.0), 7)
    area_light("Starboard cyan bounce", (8, -1, 5), (0, 1, 2), 700, (0.10, 0.42, 1.0), 4)
    area_light("Port warm bounce", (-8, -2, 4), (-2, 2, 2), 850, (1.0, 0.63, 0.30), 4)
    area_light("Operator rim light", (-5, -1, 7), (-5, -3, 2), 900, (0.20, 0.52, 1.0), 3)

    # Camera: wide, cinematic, seated-pilot height, showing the entire bridge volume.
    camera_data = bpy.data.cameras.new("Orbiter bridge cinematic camera")
    camera = bpy.data.objects.new("Orbiter bridge cinematic camera", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = (0.0, -21.2, 5.3)
    target = Vector((0.0, 7.5, 4.6))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.lens = 38.0
    camera_data.sensor_width = 36.0
    camera_data.sensor_fit = "HORIZONTAL"
    scene.camera = camera

    # Filmic highlight roll-off and restrained fog glow.
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    render_layers = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.8
    glare.size = 7
    composite = tree.nodes.new("CompositorNodeComposite")
    tree.links.new(render_layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], composite.inputs["Image"])

    # Use a deterministic frame and output for reproducible CI renders.
    scene.frame_set(1)
    scene.render.filepath = str(output.resolve())
    scene.render.resolution_percentage = 100


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the FLASH original 3D Orbiter interior and looped 4K video.")
    parser.add_argument("--video", type=Path, default=Path("assets/flash-fallen-orbiter-4k.mp4"))
    parser.add_argument("--poster", type=Path, default=Path("assets/flash-fallen-orbiter-poster.png"))
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    args.video.parent.mkdir(parents=True, exist_ok=True)
    args.poster.parent.mkdir(parents=True, exist_ok=True)
    configure_scene(args.video)
    animate_loop()
    scene = bpy.context.scene

    # Render a true native-resolution poster first; the looping video is rendered
    # separately so the website still has a crisp static fallback for reduced motion.
    scene.frame_set(1)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(args.poster.resolve())
    bpy.ops.render.render(write_still=True)
    poster = bpy.data.images.get("Render Result")
    if poster is None or tuple(poster.size) != (3840, 2160):
        raise RuntimeError("Blender poster render is not exactly 3840x2160.")

    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    ffmpeg_settings = scene.render.ffmpeg
    rate_factors = ffmpeg_settings.bl_rna.properties["constant_rate_factor"].enum_items.keys()
    if "HIGH" in rate_factors:
        ffmpeg_settings.constant_rate_factor = "HIGH"
    elif "MEDIUM" in rate_factors:
        ffmpeg_settings.constant_rate_factor = "MEDIUM"
    presets = ffmpeg_settings.bl_rna.properties["ffmpeg_preset"].enum_items.keys()
    if "BEST" in presets:
        ffmpeg_settings.ffmpeg_preset = "BEST"
    elif "GOOD" in presets:
        ffmpeg_settings.ffmpeg_preset = "GOOD"
    if hasattr(ffmpeg_settings, "video_bitrate"):
        ffmpeg_settings.video_bitrate = 32000
    if hasattr(ffmpeg_settings, "maxrate"):
        ffmpeg_settings.maxrate = 48000
    if hasattr(ffmpeg_settings, "buffersize"):
        ffmpeg_settings.buffersize = 64000
    if hasattr(ffmpeg_settings, "gopsize"):
        ffmpeg_settings.gopsize = 48
    scene.render.filepath = str(args.video.resolve())
    scene.frame_set(1)
    bpy.ops.render.render(animation=True)

    if not args.video.is_file() or args.video.stat().st_size < 100_000:
        raise RuntimeError("Blender did not produce a valid 4K Orbiter video.")
    print(
        f"Rendered a native 3840x2160 Orbiter poster and a {scene.frame_end}-frame "
        f"{scene.render.fps} FPS animated loop to {args.video}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
