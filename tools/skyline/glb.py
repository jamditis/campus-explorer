"""Write the skyline, or the plain before it, as one GLB: the walls in a single mesh, its triangles
in the order they are drawn, and the lamps as points.

The viewer reads three attributes of its own, four bytes each (viewer/skyline-math.js explains
them to the shader):

- _FACE: colour of the wall (square roots of the linear values), share of glass
- _LIFE: use (0 none, 64 home, 128 office, 192 hotel, 255 a mast), floor height (8 m is 255),
  share of windows lit, the tower's own number
- _GLOW: colour of the light on it at night (square roots), its share

A mast is a flat strip that turns to the camera: both its sides lie on its middle line, and the
last byte of _LIFE holds the half width to the left or right (128 is none, MAST steps a metre), its
second byte how much wider still it is (a crossbar: 0 not, else BAR steps a time).

A row of houses and trees (plain.py) is an upright sheet: _FACE holds the colour of its walls and
its kind (KIND steps), _LIFE the use 240, its height (64 m is 255), its length (512 m is 255) and
its number, _GLOW where on it the corner lies: 0 at the foot and 255 at the top, 0 at the left end
and 255 at the right.

A wall of the plain with no light on it holds the height of its ground (128 m is 255) in _GLOW.

The lamps are points with one attribute, _LAMP: colour (square roots), and lights.py's code.

The number of a wall or row of the plain, and the code of its lamps, is odd where the light file of
phones keeps it (tools/web-export/plain_lite.mjs); masts always stay.
Needs numpy.
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np
import prisms

NAMES = {  # by file: its walls, its lamps
    "skyline": ("BD_skyline_towers", "BD_skyline_lamps"),
    "plain": ("BD_plain_walls", "BD_plain_lamps"),
}
USE, MAST_USE, FLOOR, MAST = 64, 255, 8.0, 50.0
ROW_USE, TALLEST, LONGEST, KIND, GROUND, BAR = 240, 64.0, 512.0, 85, 128.0, 10.0
UP = 0.25  # metres: one step of height


def linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def byte(v: float) -> int:
    return min(255, max(0, round(v * 255)))


def _number(d: dict, seed: float) -> int:
    """A tower's or row's own number: odd in what the light file keeps, even in the rest."""
    n = byte(seed)
    return n if "lite" not in d else n | 1 if d["lite"] else n & ~1


def _codes(d: dict) -> tuple:
    if "row" in d:
        r = d["row"]
        face = [byte(linear(c) ** 0.5) for c in r["tint"]] + [r["kind"] * KIND]
        life = [
            ROW_USE,
            byte(r["tall"] / TALLEST),
            byte(r["long"] / LONGEST),
            _number(d, r["seed"]),
        ]
        return (*face, *life, 0, 0, 0, 0)
    face = [byte(linear(c) ** 0.5) for c in d["colour"]] + [byte(d["glass"])]
    use = MAST_USE if "mast" in d else d["use"] * USE
    life = [use, byte(d["floor"] / FLOOR), byte(d["lit"]), _number(d, d["seed"])]
    *colour, share = d["glow"]
    glow = [byte(linear(c) ** 0.5) for c in colour] + [byte(share)]
    return (*face, *life, *(glow if share else (byte(d.get("ground", 0.0) / GROUND), 0, 0, 0)))


def corners(chosen, low, scale):
    """Vertices (x, y, z in steps of the file's grid, and twelve bytes) and triangles, in the
    order of the faces."""
    seen: dict[tuple, int] = {}
    index: list[int] = []

    def put(p, codes):
        at = np.round((np.array([p[0], p[2], -p[1]]) - low) / scale).astype(int)
        return seen.setdefault((*at.tolist(), *codes), len(seen))

    def fill(*three):
        if len(set(three)) == 3:
            index.extend(three)

    for face, d, _ in chosen:
        codes = _codes(d)
        if "mast" in d:
            foot, top = face
            wide, thin = d["mast"]
            ring, more = [], math.ceil(max(0.0, wide * MAST / 127 - 1) * BAR)
            for p, half in ((foot, -wide), (foot, wide), (top, thin), (top, -thin)):
                side = min(255, max(0, round(128 + half * MAST / (1 + more / BAR))))
                ring.append(put(p, (*codes[:5], more, codes[6], side, *codes[8:])))
            fill(ring[0], ring[1], ring[2])
            fill(ring[0], ring[2], ring[3])
            continue
        if "row" in d:
            at = [(0, 0), (0, 255), (255, 255), (255, 0)]
            ring = [put(p, (*codes[:8], *a, 0, 0)) for p, a in zip(face, at, strict=True)]
        else:
            ring = [put(p, codes) for p in face]
        for t in prisms.triangles(face):
            fill(*(ring[i] for i in t))
    table = np.array(list(seen))
    return table[:, :3].astype(np.uint16), table[:, 3:].astype(np.uint8), np.array(index)


def grid(points) -> tuple[np.ndarray, np.ndarray]:
    """Where the file's grid starts and how far its steps are apart, in the viewer's frame."""
    y_up = np.column_stack([points[:, 0], points[:, 2], -points[:, 1]])
    low = y_up.min(axis=0)
    side = max(np.ptp(y_up[:, 0]), np.ptp(y_up[:, 2]), 1.0) / 65535
    return low, np.array([side, UP, side])


class Writer:
    """Collects the pieces of a GLB: views of one buffer, accessors, meshes, nodes."""

    def __init__(self):
        self.data = b""
        self.views: list[dict] = []
        self.accessors: list[dict] = []
        self.meshes: list[dict] = []
        self.nodes: list[dict] = []

    def view(self, raw: bytes, target: int, stride=None) -> int:
        self.data += b"\0" * (-len(self.data) % 4)
        view = {"buffer": 0, "byteOffset": len(self.data), "byteLength": len(raw)}
        self.views.append({**view, "target": target, **({"byteStride": stride} if stride else {})})
        self.data += raw
        return len(self.views) - 1

    def accessor(self, **fields) -> int:
        self.accessors.append(fields)
        return len(self.accessors) - 1

    def vertices(self, short: np.ndarray, codes: np.ndarray, names) -> dict:
        """The attributes of a mesh: places in steps of the grid, and four bytes for each name."""
        count = {"count": len(short)}
        at = self.view(np.column_stack([short, 0 * short[:, :1]]).tobytes(), 34962, 8)
        ends = {"min": short.min(axis=0).tolist(), "max": short.max(axis=0).tolist()}
        place = self.accessor(bufferView=at, componentType=5123, type="VEC3", **ends, **count)
        look = self.view(codes.tobytes(), 34962, codes.shape[1])
        four = {"bufferView": look, "componentType": 5121, "normalized": True, "type": "VEC4"}
        own = {n: self.accessor(**four, byteOffset=4 * i, **count) for i, n in enumerate(names)}
        return {"POSITION": place, **own}

    def mesh(self, name: str, primitive: dict, low, scale) -> None:
        self.meshes.append({"name": name, "primitives": [primitive]})
        place = {"translation": [round(float(v), 3) for v in low], "scale": scale.tolist()}
        self.nodes.append({"name": name, "mesh": len(self.meshes) - 1, **place})

    def save(self, path: Path) -> int:
        self.data += b"\0" * (-len(self.data) % 4)
        grey = {"baseColorFactor": [0.42, 0.47, 0.53, 1], "metallicFactor": 0, "roughnessFactor": 1}
        doc = {
            "asset": {"version": "2.0", "generator": "tools/skyline/build.py"},
            "extensionsUsed": ["KHR_mesh_quantization"],
            "extensionsRequired": ["KHR_mesh_quantization"],
            "scene": 0,
            "scenes": [{"nodes": list(range(len(self.nodes)))}],
            "nodes": self.nodes,
            "meshes": self.meshes,
            "materials": [{"name": self.meshes[0]["name"], "pbrMetallicRoughness": grey}],
            "buffers": [{"byteLength": len(self.data)}],
            "bufferViews": self.views,
            "accessors": self.accessors,
        }
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        size = 12 + 8 + len(text) + 8 + len(self.data)
        head = struct.pack("<4sII", b"glTF", 2, size) + struct.pack("<I4s", len(text), b"JSON")
        path.write_bytes(head + text + struct.pack("<I4s", len(self.data), b"BIN\0") + self.data)
        return size


def write(path: Path, chosen, lamps=(), name="skyline") -> dict:
    """The faces build.enough or plain.choose left, and the lamps of lights.py, into `path`."""
    out = Writer()
    low, scale = grid(np.array([p for face, _, _ in chosen for p in face]))
    short, codes, index = corners(chosen, low, scale)
    kind = np.uint32 if index.max() > 65534 else np.uint16
    primitive = {
        "attributes": out.vertices(short, codes, ("_FACE", "_LIFE", "_GLOW")),
        "indices": out.accessor(
            bufferView=out.view(index.astype(kind).tobytes(), 34963),
            componentType=5125 if kind is np.uint32 else 5123,
            type="SCALAR",
            count=len(index),
        ),
        "material": 0,
    }
    out.mesh(NAMES[name][0], primitive, low, scale)
    told = {"vertices": len(short), "triangles": len(index) // 3, "lamps": len(lamps)}
    if lamps:
        add_lamps(out, lamps, NAMES[name][1])
    return told | {"bytes": out.save(path)}


def add_lamps(out: Writer, lamps, name: str) -> None:
    """The lamps of lights.py as one mesh of points."""
    lamps = sorted(lamps, key=lambda p: (p[3], p[4]))  # by kind and brightness they pack best
    low, scale = grid(np.array([p[:3] for p in lamps]))
    at = np.array([(p[0], p[2], -p[1]) for p in lamps])
    short = np.round((at - low) / scale).astype(np.uint16)
    codes = [[*(byte(linear(c) ** 0.5) for c in p[3]), p[4]] for p in lamps]
    points = out.vertices(short, np.array(codes, np.uint8), ("_LAMP",))
    out.mesh(name, {"attributes": points, "mode": 0, "material": 0}, low, scale)


def write_lamps(path: Path, lamps, name: str) -> dict:
    """A file of lamps alone, for skyline_pack.mjs to put into another."""
    out = Writer()
    add_lamps(out, lamps, name)
    return {"lamps": len(lamps), "bytes": out.save(path)}
