"""Files a published tile names by URI: the shared images in models/main/tex/ (share_tex.mjs) and the shared
geometry packs in models/main/geo/ (share_geo.mjs).

And what the detail levels of each square say of themselves (level_squares).

Used by manifest.py (per-tile image lists and true download sizes) and tools/ci/check_viewer_refs.py.
"""

import json
import os
import posixpath
import struct


def gltf_json(path):
    """The JSON chunk of a GLB."""
    with open(path, "rb") as f:
        head = f.read(20)
        length, kind = struct.unpack("<II", head[12:20])
        if head[:4] != b"glTF" or kind != 0x4E4F534A:
            raise ValueError(f"{path}: not a GLB")
        return json.loads(f.read(length))


def image_files(base, tile):
    """Files the images of `tile` (a path relative to `base`) refer to, relative to `base`, in order."""
    return _uris(base, tile, ("images",))


def uri_files(base, tile):
    """Every file `tile` refers to (images, then buffers such as geometry packs), relative to `base`, in order."""
    return _uris(base, tile, ("images", "buffers"))


def _uris(base, tile, kinds):
    out = []
    gltf = gltf_json(os.path.join(base, tile))
    for item in (x for kind in kinds for x in gltf.get(kind, [])):
        uri = item.get("uri")
        if not uri or uri.startswith("data:"):
            continue
        path = posixpath.normpath(posixpath.join(posixpath.dirname(tile), uri))
        if path not in out:
            out.append(path)
    return out


def level_squares(base):
    """The manifest's entry for the detail levels in `base`/levels (levels.mjs), or None without any: the error of each
    level in metres, and for each square its place, the tiles that its levels stand for (with the late files of their
    shrubs' leaves), those that stay whole beside them, the files by level with their sizes, and the box
    [x0, y0, z0, x1, y1, z1] of each 80 m cell that has anything in it (q = qx + 2 qy)."""
    errors, squares = {}, {}
    folder = os.path.join(base, "levels")
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not f.endswith(".glb"):
            continue
        q = gltf_json(os.path.join(folder, f))["scenes"][0]["extras"]["square"]
        errors[q["level"]] = q["error"]
        late = [
            n for n in ("leaves_" + t for t in q["tiles"]) if os.path.exists(os.path.join(base, n))
        ]
        e = squares.setdefault(
            tuple(q["at"]),
            dict(at=q["at"], tiles=q["tiles"] + late, whole=q["whole"], files={}, bytes={}),
        )
        e["files"][q["level"]], e["bytes"][q["level"]] = (
            "levels/" + f,
            os.path.getsize(os.path.join(folder, f)),
        )
        e["cells"] = [dict(q=i, box=b) for i, b in enumerate(q["boxes"]) if b]
    for e in squares.values():
        for k in ("files", "bytes"):
            e[k] = [e[k][i] for i in sorted(errors)]
    return (
        dict(errors=[errors[i] for i in sorted(errors)], squares=list(squares.values()))
        if squares
        else None
    )


def shared_bytes(tiles, sizes):
    """Bytes of the files that `tiles` (manifest entries with a `tex` list) refer to, each file once."""
    return sum(sizes[f] for f in {f for t in tiles for f in t.get("tex", [])})


# normalized integer positions (meshopt quantisation): value / the type's largest magnitude
_NORM = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


def _matrix(node):
    """A node's local 4x4 matrix (column-major as glTF stores it) as rows."""
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = node.get("translation", (0, 0, 0))
    qx, qy, qz, qw = node.get("rotation", (0, 0, 0, 1))
    sx, sy, sz = node.get("scale", (1, 1, 1))
    rot = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    t = (tx, ty, tz)
    return [[rot[r][0] * sx, rot[r][1] * sy, rot[r][2] * sz, t[r]] for r in range(3)] + [
        [0, 0, 0, 1]
    ]


def _mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def ground_box(path):
    """[x0, z0, x1, z1] (viewer metres, three.js x and z) round the meshes of a GLB, from its accessors' min and max
    and the node transforms. A mesh drawn as copies (trees, shrubs, posts) is left out: it lies at the world's origin,
    the list of its places has no min and max, and the copies stand on the tile's own ground. None for a tile with no
    other mesh."""
    j = gltf_json(path)
    xs, zs = [], []

    def walk(i, parent):
        node = j["nodes"][i]
        m = _mul(parent, _matrix(node))
        if "mesh" in node and "EXT_mesh_gpu_instancing" not in node.get("extensions", {}):
            for prim in j["meshes"][node["mesh"]]["primitives"]:
                acc = j["accessors"][prim["attributes"]["POSITION"]]
                d = _NORM.get(acc["componentType"], 1.0) if acc.get("normalized") else 1.0
                lo, hi = [v / d for v in acc["min"]], [v / d for v in acc["max"]]
                for cx in (lo[0], hi[0]):
                    for cy in (lo[1], hi[1]):
                        for cz in (lo[2], hi[2]):
                            xs.append(m[0][0] * cx + m[0][1] * cy + m[0][2] * cz + m[0][3])
                            zs.append(m[2][0] * cx + m[2][1] * cy + m[2][2] * cz + m[2][3])
        for c in node.get("children", []):
            walk(c, m)

    eye = [[1.0 if r == c else 0.0 for c in range(4)] for r in range(4)]
    for scene in j.get("scenes", []):
        for i in scene.get("nodes", []):
            walk(i, eye)
    return [min(xs), min(zs), max(xs), max(zs)] if xs else None
