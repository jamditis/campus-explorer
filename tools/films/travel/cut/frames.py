"""The filmed pictures of the model for finish.py: which file a film frame shows, and what the lens and the shutter of a tripod camera do to it."""

import functools
import json
import os
from pathlib import Path

import cv2
import look as K
import numpy as np

W, H = K.W, K.H


@functools.lru_cache(6)
def load(path):
    im = cv2.imread(path)[..., ::-1]
    if im.shape[1] != W:
        im = cv2.resize(
            im, (W, H), interpolation=cv2.INTER_LANCZOS4 if im.shape[1] < W else cv2.INTER_AREA
        )
    return im.astype(np.float32) / 255


def files(shot, raw):
    d = f"{raw}/{shot['name']}"
    return (
        sorted(int(x[:-4]) for x in os.listdir(d) if x.endswith(".jpg")) if os.path.isdir(d) else []
    )


_cams = None


def cams():
    global _cams
    if _cams is None:
        name = "cams_tall.json" if K.TALL else "cams.json"
        _cams = json.loads(Path(__file__).with_name(name).read_text())
    return _cams


@functools.lru_cache(3)
def plate(path):
    return cv2.imread(path)[..., ::-1].astype(np.float32) / 255


def cut(pos, c, pl, raw):
    im = plate(f"{raw}/plate{pl['i']}.jpg")
    M = homography(pos, (c["look"], c["fov"]), (pl["look"], pl["fov"]), im.shape[1], im.shape[0])
    return cv2.warpPerspective(
        im,
        M,
        (W, H),
        flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_REPLICATE,
    )


def from_plates(shot, p, raw):
    C = cams()[shot["name"]]
    o = 0
    n = len(C["shutter"])
    k = p - C["shutter"][0][0]["p"]
    P = [q for q in C["plates"] if os.path.exists(f"{raw}/{shot['name']}/plate{q['i']}.jpg")]
    P = sorted(P, key=lambda q: -q["fov"])  # wide to long
    for row in C["shutter"]:
        c = row[k]
        i = max([j for j, q in enumerate(P) if q["fov"] >= c["fov"] * 0.9995] or [0])
        im = cut(c["pos"], c, P[i], f"{raw}/{shot['name']}")
        if i and c["fov"] > P[i]["fov"] / 1.16:
            t = float(K.smooth(np.float32(np.log(P[i]["fov"] / c["fov"]) / np.log(1.16)), 0, 1))
            im = im * t + cut(c["pos"], c, P[i - 1], f"{raw}/{shot['name']}") * (1 - t)
        o = o + im / n
    return np.clip(o, 0, 1).astype(np.float32)


def model(shot, f, raw):
    p = K.picture(f)
    if shot.get("plates") and os.path.exists(f"{raw}/{shot['name']}/plate0.jpg"):
        return from_plates(shot, p, raw)
    ps = files(shot, raw)
    if (
        shot.get("between") and p not in ps and ps and ps[0] < p < ps[-1]
    ):  # a time lapse: the light half way between two pictures is their mean
        a, b = max(x for x in ps if x < p), min(x for x in ps if x > p)
        t = (p - a) / (b - a)
        return (
            load(f"{raw}/{shot['name']}/{a:05d}.jpg") * (1 - t)
            + load(f"{raw}/{shot['name']}/{b:05d}.jpg") * t
        )
    if not ps:
        return np.full((H, W, 3), 0.4, np.float32)
    n = min(ps, key=lambda x: abs(x - p))
    return load(f"{raw}/{shot['name']}/{n:05d}.jpg").copy()


# ---- one tripod, one point of view: a pan or a zoom needs no parallax, so it is cut out of a few larger pictures ----
def basis(pos, look):
    f = np.subtract(look, pos).astype(float)
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(r, f), f])  # right, up, ahead


def homography(pos, to, frm, w1, h1):
    """Pixels of the wanted picture (W x H, look and fov `to`) to pixels of a filmed one (w1 x h1, `frm`)."""
    k = lambda fov, w, h: np.array(
        [
            [h / 2 / np.tan(np.radians(fov / 2)), 0, w / 2],
            [0, -h / 2 / np.tan(np.radians(fov / 2)), h / 2],
            [0, 0, 1],
        ]
    )
    return (
        k(frm[1], w1, h1) @ basis(pos, frm[0]) @ basis(pos, to[0]).T @ np.linalg.inv(k(to[1], W, H))
    )
