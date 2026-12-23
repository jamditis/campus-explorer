"""The Red Hawk put together: every object of the statue as closed triangle meshes.

numpy only, so the tests can hold it against the photographs' measurements without Blender. All
in the hawk's own frame (see body.py); model.py sets it on its pad.
"""

from typing import NamedTuple

import numpy as np
from redhawk import coat, face, fans, feet, head, mane, mesh, picture, plumage, rock, tail, wings

# how far the shading of a feather's rim leans outward: scales, coverts, strands, the arms' plates
PLUMP, SOFT, FLAT, SMOOTH = 0.55, 0.42, 0.18, 0.05
STEEP = 0.25  # the cosine of the widest angle between a triangle and the normals at its corners
ROCK = 180  # degrees: no edge is sharp on the worn boulders


class Piece(NamedTuple):
    """Part of an object, in one material."""

    kind: str | np.ndarray  # what it is made of (model.LOOKS), one name or one for each triangle
    verts: np.ndarray
    faces: np.ndarray
    crease: float  # folds sharper than this many degrees stay sharp in the shading
    core: bool  # a solid part that carries others
    lean: np.ndarray | None  # a vector for each triangle corner by which its normal leans
    spot: np.ndarray | None  # where each triangle corner lies in the material's picture (u, v)


def _piece(kind, shape, crease, core=False, lean=None, spot=None):
    return Piece(kind, shape[0], shape[1], crease, core, lean, spot)


def normals(piece):
    """A normal for every corner of a piece's triangles. It leans as the piece says, so that a
    plate of a few triangles shines like the plump petal or the round strand it stands for, but
    never so far that the triangle would be lit from behind."""
    out = mesh.corner_normals(piece.verts, piece.faces, piece.crease)
    if piece.lean is not None:
        out = fans.unit(out + piece.lean)
        a, b, c = piece.verts[piece.faces].transpose(1, 0, 2)
        flat = fans.unit(np.cross(b - a, c - a))[:, None]
        short = STEEP - (out * flat).sum(axis=2, keepdims=True)
        out = fans.unit(out + np.maximum(short, 0) * flat)
    return out


ALL = slice(None)


def _plump(shape, count, lean, middle=ALL):
    """For small feathers of `count` vertices each: the shading leans away from their middle, the
    mean of the vertices `middle`."""
    verts, faces = shape
    each = verts.reshape(-1, count, 3)
    away = (each - each[:, middle].mean(axis=1, keepdims=True)).reshape(-1, 3)
    away *= lean / np.maximum(np.linalg.norm(away, axis=1), 0.02)[:, None]
    return away[faces]


def _laid(shape, pattern, cell, crease, lean, middle=ALL):
    """Small feathers laid from one pattern, each with one of the cells of its kind."""
    points = pattern[0]
    count = len(shape[0]) // len(points)
    which = np.random.default_rng(count).integers(0, 1000, count)[:, None]
    spot = picture.place(cell, which, 2 * points[:, 1], points[:, 0]).reshape(-1, 2)
    lean = _plump(shape, len(points), lean, middle)
    return _piece("plume", shape, crease, lean=lean, spot=spot[shape[1]])


def _calm(piece, field, much):
    """The same feathers shaded more like the surface they lie on, so that light runs over them all
    and does not flash from single ones."""
    _, out = mesh.probe(field, piece.verts, 0.02)
    return piece._replace(lean=piece.lean + much * out[piece.faces])


def _scales(shape):
    return _calm(_laid(shape, plumage.SCALE, "scale", 75, PLUMP), coat.bird, 0.7)


def _blades(sheet, make):
    """All long feathers of a sheet."""
    each = range(sheet.count)
    parts = [make(i) for i in each]
    lean = np.concatenate([sheet.rounded(shape) for shape in parts])
    spot = np.concatenate([sheet.spots(i) for i in each])
    return _piece("plume", mesh.gather(parts), 35, lean=lean, spot=spot)


def _rows(sheet, upper, lower):
    """The coverts of a sheet on its back and its underside."""
    shape = mesh.gather(
        sheet.coverts(row, face) for face, rows in ((1, upper), (-1, lower)) for row in rows
    )
    return _laid(shape, fans.COVERT, "covert", 60, SOFT, [fans.SHAFT])


def _body():
    return [_piece("shade", coat.core(), 60, core=True), _scales(coat.scales())]


def _legs():
    stems, folds, lean, spot, slivers = coat.stems()
    return [
        _scales(coat.thighs()),
        _laid(coat.tufts(), plumage.STRAND, "ragged", 38, FLAT),
        _piece(np.where(folds, "shade", "plume"), stems, 78, core=True, lean=lean, spot=spot),
        _piece("worn", slivers, 60),
    ]


def _head():
    skin = head.skin()
    eye, dark = face.shadow(*skin)
    near = np.select([eye, dark], ["deep", "shade"], "locks")
    rings, holes, lights = face.eyes()
    (beak, horn), ((folds, edge), lips, slit) = face.beak(), face.lips()
    pelt, strands, spot = mane.pelt()
    tufts, locks, swept, place = mane.tufts()
    return [
        _piece(near, skin, 50, core=True, spot=face.strokes(*skin)),
        _piece(strands, pelt, 70, core=True, spot=spot),
        _piece(locks, tufts, 50, lean=swept, spot=place),
        _laid(mane.bristles(), plumage.BRISTLE, "hair", 75, FLAT),
        _piece("gold", mesh.gather([beak, folds]), 55, True, spot=np.concatenate([horn, edge])),
        _piece("bronze", mesh.gather([lips, face.jaw(), rings]), 60),
        _piece("deep", mesh.gather([slit, holes, face.nostrils()]), 60),
        _piece("worn", lights, 70),
    ]


def _wing(side):
    wing = wings.Wing(side)
    fist, strands = wing.fist()
    return [
        _piece("shade", wing.base(), 60, core=True),
        _piece("bronze", wing.bone(), 60, core=True),
        _blades(wing, wing.flight),
        _rows(wing, *wing.rows()),
        _piece("plume", fist, 60, core=True, spot=strands),
        _laid(wing.hand(), plumage.BROAD, "covert", 60, SOFT, slice(-4, None)),
        _calm(_laid(wing.sleeve(), plumage.PLATE, "scale", 75, SOFT), wing.skin, 1.5),
    ]


def _tail():
    fan = tail.Tail()
    return [
        _piece("shade", fan.base(), 60, core=True),
        _blades(fan, fan.feather),
        _rows(fan, tail.COVERTS, ()),
    ]


def _feet():
    (limbs, rings), (talons, horn) = feet.limbs(), feet.talons()
    return [
        _piece("plume", limbs, 50, core=True, spot=rings),
        _piece("gold", talons, 180, spot=horn),
    ]


def _rock():
    heap, clefts, lean, spot = rock.rock()
    kind = np.where(clefts, "cleft", "rock")
    return [_piece(kind, heap, ROCK, core=True, lean=lean, spot=spot)]


def _block():
    stone, kind, spot = rock.block()
    return [_piece(kind, stone, 50, core=True, spot=spot)]


PARTS = {
    "body": _body,
    "legs": _legs,
    "head": _head,
    "wing_left": lambda: _wing("left"),
    "wing_right": lambda: _wing("right"),
    "tail": _tail,
    "feet": _feet,
    "rock": _rock,
    "block": _block,
}


def sculpt():
    """The whole statue: the pieces of every object by its name."""
    return {name: make() for name, make in PARTS.items()}
