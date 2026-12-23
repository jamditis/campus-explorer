"""What each tower looks like: its colour, how much of its face is glass, its use and its lamps.

The open map's own colours and materials come first. Where it has none, the tower's year and use
choose a family of materials the city built with then, and its id picks one of the family's
colours, so a tower keeps its colour from build to build. Such a colour is right for the time and
the use, not for the building: UNVERIFIED. The best known towers are set in towers.json.
Pure logic; no dependency.
"""

from __future__ import annotations

import colorsys
import zlib

NONE, HOME, OFFICE, HOTEL = 0, 1, 2, 3  # what the windows belong to

FAMILY = {  # name: share of glass, colours
    "stone": (0.26, "#CDC4B1 #C2B59E #D4CDBE #B8AA92 #BEB5A4"),
    "buff": (0.24, "#B69E80 #A88D6E #C0AA8C #B3A088"),
    "red": (0.22, "#8D5D4A #7E5141 #9A6E59 #85604F"),
    "brown": (0.22, "#6F5848 #7E6652 #665044"),
    "white": (0.30, "#D0CCC2 #C6C2B8 #D9D6CE"),
    "concrete": (0.40, "#A7A298 #99958B #B4AFA5 #8D8A84"),
    "granite": (0.45, "#A89D95 #9B8F88 #B2ABA2 #8F8580"),
    "dark": (0.78, "#33363B #3D3834 #2B2F35 #454B52"),
    "bronze": (0.74, "#5B493A #4D3F34 #665443"),
    "silver": (0.76, "#A3ADB3 #B3BBC0 #959FA6"),
    "blue": (0.92, "#6E8898 #7D97A5 #5D7586 #8AA1AC #688089"),
    "green": (0.90, "#7A918B #6B827E #8AA09A"),
    "shed": (0.05, "#D9D6CE #CFCBC2 #C6CACC #DAD2C2 #BDBAB2 #E0DED8 #ABA79E #B9AD97"),
}
ERAS = [  # built before, then the families of offices and of homes, repeated by how common they are
    (1946, "stone stone stone buff buff", "buff buff buff red red brown stone stone"),
    (1961, "stone white silver concrete", "red red buff white white"),
    (1982, "dark dark bronze concrete stone silver", "white white red red buff buff brown"),
    (2000, "granite granite blue dark green silver", "red brown buff granite concrete bronze"),
    (9999, "blue blue blue blue silver green dark", "blue blue blue silver concrete buff dark"),
]
UNKNOWN = ("concrete stone blue granite", "buff red white concrete blue brown")
PLAIN = ("red buff concrete white silver", "red red red buff buff white concrete brown")
MATERIAL = {
    "glass": "blue",
    "metal": "silver",
    "concrete": "concrete",
    "cement_block": "concrete",
    "brick": "red",
    "stone": "stone",
    "sandstone": "brown",
    "marble": "white",
    "plaster": "white",
}
CLASS = {"D": HOME, "R": HOME, "S": HOME, "C": HOME, "H": HOTEL}  # New York's building classes
WORK = {"RB", "RK", "R5", "R8", "RA"}  # condominiums of offices and shops
USES = {
    "apartments": HOME,
    "residential": HOME,
    "dormitory": HOME,
    "house": HOME,
    "hotel": HOTEL,
    "bridge_structure": NONE,
    "mast": NONE,
    "stadium": NONE,
    "parking": NONE,
    "roof": NONE,
    "church": NONE,
    "religious": NONE,
    "synagogue": NONE,
    "cathedral": NONE,
}
SHEDS = set("warehouse industrial factory manufacture storage_tank hangar garage garages".split())
SHOPS = set("retail supermarket commercial".split())
SCHOOLS = set("school college university education library civic government post_office".split())
# the share of its windows lit in the evening, from and to
SHARE = {NONE: (0, 0), HOME: (0.16, 0.34), OFFICE: (0.28, 0.75), HOTEL: (0.18, 0.34)}
DIM = (0.03, 0.16)  # of a school's
FLOOR = {NONE: 4.0, HOME: 3.1, OFFICE: 3.9, HOTEL: 3.3}  # metres


def pick(seed: str, choices):
    return choices[zlib.crc32(seed.encode()) % len(choices)]


def number(seed: str) -> float:
    """A fixed number between 0 and 1 for a name."""
    return (zlib.crc32(seed.encode()) >> 8 & 0xFFFF) / 0xFFFF


def rgb(code: str) -> tuple[float, float, float]:
    code = code.strip().lstrip("#")
    if len(code) == 3:
        code = "".join(c + c for c in code)
    return tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))


def tame(colour: tuple) -> tuple:
    """A map colour as a building can have it: the map also holds pure black, white and cyan."""
    h, light, s = colorsys.rgb_to_hls(*colour)
    warm = h < 0.17 or h > 0.95
    s = min(s, 0.42 if warm else 0.22)
    return colorsys.hls_to_rgb(h, min(max(light, 0.17), 0.84), s)


def shed(t: dict) -> bool:
    """A low wide building of the plain that no record calls a home or a school: a warehouse, a
    works or a shop, by its size (`plain`: square metres on the ground)."""
    if t.get("use") in SHEDS:
        return True
    low = t["height"] < (9 if t.get("use") in SHOPS else 16)
    return low and t.get("plain", 0) > 1200 and (not t.get("use") or t["use"] in SHOPS)


def use_of(t: dict) -> int:
    lot = t.get("lot")
    if t.get("plain") and shed(t):
        return NONE
    if t.get("use") in USES:
        return USES[t["use"]]
    if lot:
        return OFFICE if lot in WORK else CLASS.get(lot[0], OFFICE)
    if t.get("use"):
        return OFFICE
    return HOME if t["height"] < 100 else pick("use" + t["id"], (HOME, OFFICE))


def family(t: dict, use: int) -> str:
    material = MATERIAL.get(t.get("material") or "")
    if material:
        return material
    office = use == OFFICE
    if t.get("plain"):
        return "shed" if shed(t) else pick("family" + t["id"], PLAIN[0 if office else 1].split())
    names = UNKNOWN[0 if office else 1]
    if t.get("year"):
        names = next(e for e in ERAS if t["year"] < e[0])[1 if office else 2]
    return pick("family" + t["id"], names.split())


def look(t: dict) -> dict:
    """The tower's own look: colour (sRGB, 0 to 1), glass, use, lit share, floor height."""
    use = use_of(t)
    name = "silver" if t.get("mast") else family(t, use)
    glass, colours = FAMILY[name]
    colour = tame(rgb(t["colour"])) if t.get("colour") else rgb(pick(t["id"], colours.split()))
    if t.get("colour") and not t.get("material") and _greyish(colour) and (t["year"] or 0) > 1960:
        glass = max(glass, 0.7)
    low, high = DIM if t.get("plain") and t.get("use") in SCHOOLS else SHARE[use]
    old = use == OFFICE and (t.get("year") or 1970) < 1950
    lit = low + (high - low) * number("lit" + t["id"]) * (0.6 if old else 1.0)
    return {
        "colour": colour,
        "glass": 0.0 if use == NONE else glass,
        "use": use,
        "lit": lit,
        "floor": FLOOR[use],
        "seed": number("seed" + t["id"]),
        **(t.get("look") or {}),
    }


def _greyish(colour) -> bool:
    return max(colour) - min(colour) < 0.09 or colour[2] > colour[0]


def part_look(t: dict, base: dict, p: dict) -> dict:
    """A part's look: the tower's, with the part's own colour and material over it."""
    out = dict(base)
    if t.get("look") and "colour" in t["look"] and not p.get("made"):
        return out
    if p.get("material") in MATERIAL:
        glass, colours = FAMILY[MATERIAL[p["material"]]]
        out["glass"] = glass if base["use"] != NONE else 0.0
        if not p.get("colour") and p["material"] != (t.get("material") or p["material"]):
            out["colour"] = rgb(pick(t["id"], colours.split()))
    if p.get("colour"):
        out["colour"] = tame(rgb(p["colour"]))
    return out
