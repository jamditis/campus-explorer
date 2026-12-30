"""OpenStreetMap extracts (.osm) in model metres, for landcover.py and town.py. Needs numpy and pyproj."""

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from pyproj import Transformer

E0, N0, FT = 575880.0, 738340.0, 1200 / 3937  # model origin (EPSG:6527 ftUS) and ftUS -> m
_to_sp = Transformer.from_crs("EPSG:4326", "EPSG:6527", always_xy=True)


def to_model(lon, lat):
    """Longitudes and latitudes as model metres (x east, y north): two lists."""
    e, n = _to_sp.transform(np.asarray(lon, float), np.asarray(lat, float))
    return ((e - E0) * FT).tolist(), ((n - N0) * FT).tolist()


def read_osm(folder):
    """({way id: ([(x, y)], tags)}, [([(way id, role)], tags)]) of every extract in the folder."""
    nodes, ways, rels = {}, {}, []
    for f in sorted(Path(folder).glob("*.osm")):
        for el in ET.parse(f).getroot():
            tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
            if el.tag == "node":
                nodes[el.get("id")] = (float(el.get("lon")), float(el.get("lat")))
            elif el.tag == "way":
                ways[el.get("id")] = ([n.get("ref") for n in el.findall("nd")], tags)
            elif el.tag == "relation":
                rels.append(
                    (
                        [
                            (m.get("ref"), m.get("role"))
                            for m in el.findall("member")
                            if m.get("type") == "way"
                        ],
                        tags,
                    )
                )
    x, y = to_model(*np.array([*nodes.values()]).T)
    at = dict(zip(nodes, zip(x, y, strict=True), strict=True))
    return {k: ([at[r] for r in refs if r in at], t) for k, (refs, t) in ways.items()}, rels
