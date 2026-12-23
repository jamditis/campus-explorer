"""The Red Hawk as Blender meshes, made from the pieces of hawk.py and set on its pad."""

import math

import kit
import numpy as np
from mathutils import Quaternion, Vector
from plants import _image
from redhawk import combed, hawk, picture

# how much of the patina shines like bare metal. With this and the colours in picture.py the
# viewer shows the tones of the two sunlit photographs, in the light and in the shade; as pure
# metal the hawk was two to four times too dark wherever no sun fell on it
SHEEN, ROUGH = 0.75, 0.25  # the hawk; the rock, whose grain scatters the light
GILT = 0.60  # beak and talons, which stay golden in the shade
# what the pieces are made of: material kind, name, colour (or the picture that holds it),
# roughness, metalness
LOOKS = {
    "plume": ("metal", "red_hawk_feathers", picture.feathers, 0.45, SHEEN),
    "locks": ("metal", "red_hawk_mane", combed.locks, 0.45, SHEEN),
    "bronze": ("metal", "red_hawk_bronze", picture.BRONZE, 0.45, SHEEN),
    "shade": ("metal", "red_hawk_shaded_bronze", "#3f3c3a", 0.50, SHEEN),  # under a neighbour
    "deep": ("metal", "red_hawk_dark_bronze", "#211f1e", 0.60, SHEEN),  # between the feathers
    "worn": ("metal", "red_hawk_worn_bronze", "#7d6243", 0.42, 1.0),
    "gold": ("metal", "red_hawk_golden_bronze", picture.feathers, 0.40, GILT),
    "rock": ("metal", "red_hawk_rock", picture.rock, 0.52, ROUGH),
    "cleft": ("metal", "red_hawk_rock_clefts", picture.clefts, 0.60, ROUGH),
    "stone": ("stone", "red_hawk_granite", picture.GRANITE, 0.85, 0.0),
    "split": ("stone", "red_hawk_split_granite", picture.split, 0.85, 0.0),
    "bed": ("stone", "red_hawk_bed", "#55534f", 0.90, 0.0),
}


def _material(look):
    kind, name, colour, rough, metal = LOOKS[look]
    drawn = colour if callable(colour) else None
    if drawn:
        colour = drawn().mean(axis=(0, 1))
    elif isinstance(colour, str):
        colour = kit.srgb(colour)
    out = kit.mat(kind, name, colour, rough, metal)
    out.use_backface_culling = True  # every part is closed, nobody sees one from within
    nodes = out.node_tree.nodes
    if drawn and not nodes.get("Image Texture"):
        tex = nodes.new("ShaderNodeTexImage")
        # the exporter lets through pictures with such a name
        path = f"authored_red_hawk_{drawn.__name__}_Color.png"
        tex.image = _image(path, picture.srgb(drawn()))
        base = nodes["Principled BSDF"].inputs["Base Color"]
        out.node_tree.links.new(tex.outputs["Color"], base)
    return out


def _mesh(label, pieces):
    """One object: all its pieces, each face with the normals of the shape it belongs to and its
    place in its material's picture."""
    builder, normals, spots = kit.Builder(label), [], []
    for piece in pieces:
        turned = hawk.normals(piece)
        kinds = np.broadcast_to(piece.kind, len(piece.faces))
        for look in np.unique(kinds):
            faces = piece.faces[kinds == look]
            used, index = np.unique(faces, return_inverse=True)
            corners = index.reshape(faces.shape)
            verts = piece.verts[used].tolist()
            builder.faces(verts, corners.tolist(), _material(str(look)), smooth=True)
            normals.append(turned[kinds == look].reshape(-1, 3))
            spot = np.zeros((len(faces), 3, 2)) if piece.spot is None else piece.spot[kinds == look]
            spots.append(spot.reshape(-1, 2))
    obj = builder.finish(weld=0, recalc=False)
    normals = np.concatenate(normals)
    if len(normals) != len(obj.data.loops):
        raise RuntimeError(f"{label}: faces were lost on the way")
    obj.data.normals_split_custom_set(normals.tolist())
    if any(piece.spot is not None for piece in pieces):
        layer = obj.data.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.concatenate(spots).ravel())
    return obj


def _stance(plan):
    """How the statue stands: turned to its heading, and square to the pad, which was the ground
    plane of all the measuring and rises a little (`slope`: per metre east and north)."""
    east, north = plan["slope"]
    turn = Quaternion((0, 0, 1), math.radians(plan["angle"]))
    return Vector((0, 0, 1)).rotation_difference(Vector((-east, -north, 1))) @ turn


def build(plan, name):
    """The statue as one object for each of its parts (hawk.PARTS), the frame's origin on the
    paving in the middle of the pad."""
    objects, stance = [], _stance(plan)
    for part, pieces in hawk.sculpt().items():
        ending = "_UNVERIFIED" if part in plan["inferred"] else ""
        obj = _mesh(f"{name.removesuffix('_UNVERIFIED')}_{part}{ending}", pieces)
        obj["tile"] = "redhawk"
        obj.location, obj.rotation_euler = plan["at"], stance.to_euler()
        objects.append(obj)
    return objects
