"""The seven figures of Street Crossing as Blender meshes, made from the shapes in figures.py."""

import math

import bpy
import kit
import numpy as np
from streetcrossing import figures, skin

FINE = 0.007  # grid of the full surface, metres
BOLD = 3.0  # relief of the surface that is thinned, so that the edges left lie along the folds


def _thinned(verts, faces, free, count):
    """The mesh with about `count` triangles: only edges between `free` vertices give way."""
    mesh = bpy.data.meshes.new("full")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    obj = bpy.data.objects.new("full", mesh)
    bpy.context.scene.collection.objects.link(obj)
    group = obj.vertex_groups.new(name="held")
    group.add(np.nonzero(free)[0].tolist(), 0.0, "REPLACE")
    group.add(np.nonzero(~free)[0].tolist(), 1.0, "REPLACE")
    change = obj.modifiers.new("thinned", "DECIMATE")
    change.ratio = count / len(faces)
    change.use_collapse_triangulate = True
    change.vertex_group, change.vertex_group_factor = group.name, 1
    change.invert_vertex_group = True
    seen = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    thin = bpy.data.meshes.new_from_object(seen)
    at, corners = np.empty(3 * len(thin.vertices)), np.empty(3 * len(thin.polygons), int)
    thin.vertices.foreach_get("co", at)
    thin.polygons.foreach_get("vertices", corners)
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    bpy.data.meshes.remove(thin)
    return at.reshape(-1, 3), corners.reshape(-1, 3)


def reduced(parts, step=FINE):
    """A figure as `skin.TRIANGLES` triangles: vertices, triangles and vertex normals."""
    verts, quads = figures.mesh(parts, step, BOLD)
    faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    body = len(skin.SHARE)
    rough = 1.2 * (skin.TRIANGLES - sum(skin.SHARE.values()))
    # twice each: triangles on the border become a region's own while it thins
    shares = [(body, rough), *(s for s in enumerate(skin.SHARE.values()) for _ in range(2))]
    for region, share in [*shares, (body, None)]:
        place = skin.regions(parts, verts, BOLD)
        now = (place[faces] == region).all(axis=1).sum()
        share = skin.TRIANGLES - (len(faces) - now) if share is None else share
        if now > share:
            verts, faces = _thinned(verts, faces, place == region, len(faces) - now + share)
    verts, faces = skin.without_flaps(verts, faces)
    verts = skin.settled(parts, verts, faces)
    return verts, *skin.shaded(parts, verts, faces)


def _sculpt(label, figure, material):
    """One figure: a single closed surface, shaded with the normals of the full shape."""
    verts, faces, normals = reduced(figures.load(figure["pose"])["parts"])
    builder = kit.Builder(label)
    builder.faces(verts.tolist(), faces.tolist(), material, smooth=True)
    obj = builder.finish(weld=0, recalc=False)
    obj.data.normals_split_custom_set_from_vertices(normals.tolist())
    obj.location = figure["at"]
    obj.rotation_euler.z = math.radians(figure["angle"])
    obj.scale = (figure["height"] / verts[:, 2].max(),) * 3
    return obj


def build(plan, name):
    """Create the installation as separate, raycastable objects in the Street Crossing area."""
    material = kit.mat("paint", "street_crossing_white_bronze", kit.srgb("#e6e3db"), 0.91)
    objects = []
    for figure in plan["figures"]:
        label = f"{name.removesuffix('_UNVERIFIED')}_{figure['pose']}_UNVERIFIED"
        obj = _sculpt(label, figure, material)
        obj["tile"] = "streetcrossing"
        objects.append(obj)
    return objects
