"""Land-cover colours round the campus for the viewer, from OpenStreetMap (ODbL, credited in the viewer). No imagery is used.

Writes OUT/landcover.webp: an RGB map over the 4 km skirt (x, y in [-2000, 2000] model metres). The houses and trees that
stand on it are town.py's.
env: OSM (folder of .osm map tiles, town_fetch.py), OUT
Run with a Python that has pyproj, shapely, numpy and Pillow.
"""

import os

import numpy as np
from osm_read import read_osm
from PIL import Image, ImageDraw
from shapely.geometry import Polygon

OSM = os.environ.get("OSM", "/workspace/nj-scenes/web/build/landcover")
OUT = os.environ.get("OUT", "models/main")
HALF, RES = 2000.0, 2048
ways, rels = read_osm(OSM)
print("osm ways", len(ways), "relations", len(rels))

PAL = {
    "base": (88, 104, 62),
    "wood": (44, 60, 34),
    "scrub": (70, 84, 48),
    "grass": (98, 122, 64),
    "park": (92, 118, 60),
    "golf": (104, 134, 70),
    "residential": (84, 98, 62),
    "commercial": (118, 116, 110),
    "industrial": (112, 110, 104),
    "parking": (104, 104, 104),
    "water": (58, 78, 92),
    "rail": (92, 84, 76),
    "road": (82, 82, 86),
    "cemetery": (90, 112, 64),
}


def classify(t):
    lu, na, le = t.get("landuse"), t.get("natural"), t.get("leisure")
    if na in ("wood",) or lu == "forest":
        return "wood"
    if na in ("scrub", "heath", "wetland"):
        return "scrub"
    if na == "water" or lu in ("reservoir", "basin") or t.get("water"):
        return "water"
    if le == "golf_course":
        return "golf"
    if le in (
        "park",
        "pitch",
        "playground",
        "garden",
        "recreation_ground",
        "nature_reserve",
    ) or lu in ("recreation_ground", "village_green"):
        return "park"
    if lu in ("grass", "meadow", "farmland"):
        return "grass"
    if lu == "cemetery":
        return "cemetery"
    if lu == "residential":
        return "residential"
    if lu in ("commercial", "retail"):
        return "commercial"
    if lu in ("industrial", "railway"):
        return "industrial"
    if t.get("amenity") == "parking":
        return "parking"
    return None


img = Image.new("RGB", (RES, RES), PAL["base"])
dr = ImageDraw.Draw(img)
px = lambda p: ((p[0] + HALF) / (2 * HALF) * RES, (HALF - p[1]) / (2 * HALF) * RES)
areas = []
for pts, t in ways.values():
    c = classify(t)
    if c and len(pts) > 3 and pts[0] == pts[-1]:
        areas.append((Polygon(pts).area, c, pts))
for mem, t in rels:
    c = classify(t)
    if not c:
        continue
    for ref, role in mem:
        if role == "outer" and ref in ways:
            pts = ways[ref][0]
            if len(pts) > 3:
                areas.append((Polygon(pts).area, c, pts))
# big areas first so smaller ones (parks inside residential) paint on top
ORDER = [
    "residential",
    "commercial",
    "industrial",
    "cemetery",
    "golf",
    "grass",
    "park",
    "scrub",
    "wood",
    "parking",
    "water",
]
for _, kind, pts in sorted(areas, key=lambda a: (-a[0], ORDER.index(a[1]) if a[1] in ORDER else 0)):
    dr.polygon([px(p) for p in pts], fill=PAL[kind])
ROADW = {
    "motorway": 14,
    "trunk": 12,
    "primary": 11,
    "secondary": 9,
    "tertiary": 8,
    "residential": 6.5,
    "unclassified": 6,
    "service": 4,
    "living_street": 5,
}
for pts, t in ways.values():
    h = t.get("highway")
    if len(pts) < 2:
        continue
    if h in ROADW:
        w = max(1, int(round(ROADW[h] / (2 * HALF / RES))))
        dr.line([px(p) for p in pts], fill=PAL["road"], width=w)
    elif t.get("railway") in ("rail", "light_rail"):
        dr.line([px(p) for p in pts], fill=PAL["rail"], width=max(1, int(6 / (2 * HALF / RES))))
# Buildings are not painted: each one stands on the map as a far house, and a footprint painted at 2 m a pixel blurs
# past the house's walls into a pale ring round its base.
# light per-pixel variation so flat fills don't read as paint
a = np.asarray(img).astype(np.float32)
noise = np.random.default_rng(3).normal(0, 1, (RES // 8, RES // 8)).astype(np.float32)
noise = np.asarray(Image.fromarray(noise).resize((RES, RES), Image.BICUBIC))
a *= (1 + 0.06 * noise)[..., None]
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(
    OUT + "/landcover.webp", quality=82, method=6
)
print("landcover.webp", os.path.getsize(OUT + "/landcover.webp"))
