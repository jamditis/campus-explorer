"""The street kit: every prop at three levels of detail in one raw GLB, with what the viewer needs
to know of each in the scene's extras. tools/web-export/kit_pack.mjs makes it small.

usage: python tools/kit/build.py OUT.glb
"""

import importlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from shape import MATS, PROPS, Shape

HERE = Path(__file__).parent
# names that the viewer already knows: lamp glass lit after dark, the leaves on a bush and a hedge
NAMES = {
    "lens": "lamp_lens",
    "globe": "lamp_globe",
    "leaf": "ShrubCore_kit",
    "hedge": "SW_foliage_hedge_kit",
}
ROUGH = {
    "paint": 0.7,
    "gloss": 0.3,
    "petal": 0.8,
    "glass": 0.08,
    "lens": 0.4,
    "globe": 0.4,
    "leaf": 0.9,
    "hedge": 0.9,
}


def material(m, own=""):
    pbr = {"metallicFactor": 0, "roughnessFactor": ROUGH[m]}
    return {"name": NAMES.get(m, f"kit_{m}") + own, "pbrMetallicRoughness": pbr}


def own_green(mat, c):
    """The colour of a bush or hedge for its material's name: the viewer draws the leaves of one
    material in one colour, which it reads there (viewer/cat.js ownGreen)."""
    if mat not in ("leaf", "hedge"):
        return ""
    assert np.ptp(c, axis=0).max() < 1e-6, f"{mat} in more than one colour"
    v = np.where(c[0] <= 0.0031308, c[0] * 12.92, 1.055 * c[0] ** (1 / 2.4) - 0.055)
    return "_own_" + bytes(np.round(v * 255).astype(np.uint8)).hex()


def load():
    """Every prop of the modules in kinds/, by its name."""
    sys.path.insert(0, str(HERE))
    for f in sorted((HERE / "kinds").glob("*.py")):
        made = importlib.import_module(f"kinds.{f.stem}")
        # (y, z) of each wire that a pole carries
        for name, wires in getattr(made, "WIRES", {}).items():
            PROPS[name]["wires"] = [list(w) for w in wires]
    return PROPS


def make(entry, lod):
    s = Shape()
    entry["make"](s, lod)
    if lod == 2:  # far off one draw is enough: glass and tyres in the material of the body
        into = "gloss" if "gloss" in s.tri else "paint"
        for mat in ("paint", "glass"):
            if mat != into and mat in s.tri:
                s.tri.setdefault(into, []).extend(s.tri.pop(mat))
                s.col.setdefault(into, []).extend(s.col.pop(mat))
    return s


def heads(q, faces):
    """The middle of a lamp's glass, x, y, z; of each half where no face joins the two."""
    k = int(np.ptp(q, axis=0).argmax())
    mid = (q[:, k].min() + q[:, k].max()) / 2
    low = q[:, k] < mid
    halves = [q[low], q[~low]]
    apart = all(len(set(low[np.asarray(t)].tolist())) == 1 for t in faces)
    return [
        round(float(v), 2) for p in (halves if apart else [q]) for v in (p.min(0) + p.max(0)) / 2
    ]


def write(props, path):
    blob, views, acc, meshes, nodes, kinds = bytearray(), [], [], [], [], {}
    mats = [(m, "") for m in MATS if m not in ("leaf", "hedge")]

    def put(a, kind, comp, target, norm=False, span=False):
        while len(blob) % 4:
            blob.append(0)
        views.append(
            {"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target}
        )
        blob.extend(a.tobytes())
        acc.append(
            {"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": kind}
            | ({"normalized": True} if norm else {})
            | ({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if span else {})
        )
        return len(acc) - 1

    for name, e in sorted(props.items()):
        tris, lamp, said = [], None, []
        for lod in range(3):
            s = make(e, lod)
            tris.append(s.count())
            said = said or s.said
            assert s.count() <= e["most"][lod], (
                f"{name} lod {lod}: {s.count()} triangles, most {e['most'][lod]}"
            )
            prims = []
            for mat, (p, n, c, f) in s.done().items():
                yup = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype("<f4")  # noqa: E731
                if lod == 0 and mat in ("lens", "globe"):
                    q = yup(p)
                    lamp = {"glass": mat, "at": heads(q, f)}
                key = (mat, own_green(mat, c))
                if key not in mats:
                    mats.append(key)
                col = np.hstack([np.round(c * 65535), np.full((len(c), 1), 65535)]).astype("<u2")
                prims.append(
                    {
                        "attributes": {
                            "POSITION": put(yup(p), "VEC3", 5126, 34962, span=True),
                            "NORMAL": put(yup(n), "VEC3", 5126, 34962),
                            "COLOR_0": put(col, "VEC4", 5123, 34962, True),
                        },
                        "indices": put(f.astype("<u4").ravel(), "SCALAR", 5125, 34963),
                        "material": mats.index(key),
                    }
                )
            meshes.append({"name": f"{name}_{lod}", "primitives": prims})
            nodes.append(
                {
                    "mesh": len(meshes) - 1,
                    "name": f"{name}_{lod}" + ("_UNVERIFIED" if e["unverified"] else ""),
                }
            )
        kinds[name] = (
            {"reach": e["reach"], "tris": tris}
            | ({"solid": list(e["solid"])} if e["solid"] else {})
            | ({"lamp": lamp} if lamp else {})
            | ({"wires": e["wires"]} if "wires" in e else {})
            | ({"words": said} if said else {})
        )
    gltf = {
        "asset": {"version": "2.0", "generator": "campus-explorer tools/kit"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes))), "extras": {"kinds": kinds}}],
        "nodes": nodes, "meshes": meshes, "accessors": acc, "bufferViews": views,
        "materials": [material(*m) for m in mats],
        "buffers": [{"byteLength": len(blob)}],
    }  # fmt: skip
    head = json.dumps(gltf, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(blob))
                           + struct.pack("<I4s", len(head), b"JSON") + head
                           + struct.pack("<I4s", len(blob), b"BIN\0") + blob)  # fmt: skip
    return kinds


if __name__ == "__main__":
    for name, k in write(load(), sys.argv[1]).items():
        print(f"{name}: {k['tris']}")
