"""Compose the lot-marking paint layers for the viewer.

The Blender asphalt materials paint stall lines, accessible bays and crosswalk bars from
world-XY image tiles (data/<prefix>_mask_tiles.json: [file, x0, x1, y0, y1]; red = white paint,
green = accessible blue). A tile list can also be an object (ws274): {"white": [[file, x0, x1, y0, y1, replaces]],
"yellow": [[file, x0, x1, y0, y1]]}; white tiles use the same channels as above, yellow tiles paint their red channel
yellow. A white tile whose sixth item names a file of another prefix's list replaces that file, and its whole list joins
that prefix's layer (one layer for one lot: the viewer draws at most 8). The browser cannot run those node trees, so each prefix used by the
exported materials becomes one RGBA image (RGB = paint colour, A = coverage) at 2.5 cm/px,
written as <out>/paint_<prefix>.webp and listed in paint.json with its world bounds.
These images are our own authored line work, not imagery.
env: WORK (raw *.paint.json), OUT (models/<scene>), DATA (mask tile folder)
"""

import glob
import json
import os

import numpy as np
from PIL import Image

WORK = os.environ.get("WORK", "/workspace/nj-scenes/web/build/main")
OUT = os.environ.get("OUT", "/workspace/nj-scenes/web/campus/models/main")
DATA = os.environ.get("DATA", "/workspace/nj-scenes/montclair-state/data")
RES = 0.025
WHITE = (0.75, 0.75, 0.72)
BLUE = (0.02, 0.12, 0.45)
YELLOW = (0.50, 0.40, 0.09)  # the ws274 hatch colour in the Blender asphalt material

prefixes = set()
# only sidecars of chunks in the current plan (pruned chunks may leave stale ones behind)
for chunk in json.load(open(WORK + "/chunks.json")):
    f = f"{WORK}/raw/{chunk}.glb.paint.json"
    if os.path.exists(f):
        prefixes.update(json.load(open(f)))


def tile_list(pre):
    # [(file, x0, x1, y0, y1, kind, replaces)]: kind "wb" (red = white, green = blue) or "y" (red = yellow)
    tiles = json.load(open(f"{DATA}/{pre}_mask_tiles.json"))
    if isinstance(tiles, list):
        return [(t[0], t[1], t[2], t[3], t[4], "wb", None) for t in tiles]
    out = []
    for key, rows in tiles.items():
        kind = {"white": "wb", "yellow": "y"}.get(key)
        if kind is None:
            print("paint: unknown colour", key, "in", pre)
            continue
        out += [(t[0], t[1], t[2], t[3], t[4], kind, t[5] if len(t) > 5 else None) for t in rows]
    return out


sets = {}
for pre in sorted(prefixes):
    if not os.path.exists(f"{DATA}/{pre}_mask_tiles.json"):
        print("paint: no tile list for", pre)
        continue
    sets[pre] = tile_list(pre)
for pre in sorted(sets):
    rep = {t[6] for t in sets[pre] if t[6]}
    owner = next((q for q in sorted(sets) if q != pre and rep & {t[0] for t in sets[q]}), None)
    if owner:
        sets[owner] = [t for t in sets[owner] if t[0] not in rep] + sets.pop(pre)
        print("paint:", pre, "joins", owner)
layers = []
for old in glob.glob(OUT + "/paint_*.webp"):
    os.remove(old)
for pre in sorted(sets):
    tiles = sets[pre]
    x0 = min(t[1] for t in tiles)
    x1 = max(t[2] for t in tiles)
    y0 = min(t[3] for t in tiles)
    y1 = max(t[4] for t in tiles)
    w = int(np.ceil((x1 - x0) / RES))
    h = int(np.ceil((y1 - y0) / RES))
    r = np.zeros((h, w), np.float32)
    g = np.zeros((h, w), np.float32)
    y = np.zeros((h, w), np.float32)
    for name, tx0, tx1, ty0, ty1, kind, _ in tiles:
        im = Image.open(f"{DATA}/{name}").convert("RGB")
        pw = max(1, round((tx1 - tx0) / RES))
        ph = max(1, round((ty1 - ty0) / RES))
        a = np.asarray(im.resize((pw, ph), Image.BILINEAR), np.float32) / 255.0
        a = a[::-1]  # image row 0 is the tile's max-Y edge in Blender's UV convention
        c0 = int(round((tx0 - x0) / RES))
        r0 = int(round((ty0 - y0) / RES))
        sl = (slice(r0, r0 + ph), slice(c0, c0 + pw))
        hh, ww = r[sl].shape
        if kind == "y":
            y[sl] = np.maximum(y[sl], a[:hh, :ww, 0])
            continue
        r[sl] = np.maximum(r[sl], a[:hh, :ww, 0])
        g[sl] = np.maximum(g[sl], a[:hh, :ww, 1])
    fw = np.clip((r - 0.3) / 0.4, 0, 1) * 0.92
    fb = np.clip((g - 0.3) / 0.4, 0, 1) * 0.9
    fy = np.clip((y - 0.3) / 0.4, 0, 1) * 0.85
    alpha = np.maximum(np.maximum(fw, fb), fy)
    rgb = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        rgb[..., i] = np.where(fw >= fb, WHITE[i], BLUE[i])
    # yellow goes on last, as in the material (its mix follows the white one): weighted by its share of the coverage,
    # so a crossing reads yellow and a soft yellow edge over white stays mostly white; no yellow, no change
    t = fy / np.maximum(alpha, 1e-6)
    for i in range(3):
        rgb[..., i] = rgb[..., i] * (1 - t) + YELLOW[i] * t
    srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    img = np.dstack([srgb, alpha]) * 255
    img = img[::-1]  # row 0 = max-Y (north) so the viewer maps v = (y - y0) / (y1 - y0) with flipY
    fn = f"paint_{pre}.webp"
    Image.fromarray(img.astype(np.uint8), "RGBA").save(f"{OUT}/{fn}", lossless=True)
    layers.append(dict(file=fn, x0=x0, x1=x1, y0=y0, y1=y1))
    print("paint", fn, w, h, os.path.getsize(f"{OUT}/{fn}"))
if len(layers) > 8:
    print(
        "paint: WARNING", len(layers), "layers; the viewer draws the first 8 (PAINT_MAX in look.js)"
    )
json.dump(layers, open(OUT + "/paint.json", "w"), indent=1)
