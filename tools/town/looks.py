"""What a building of the plan looks like: by the table of known ones (looks.json), else a usual
look for its height and use, chosen by its number so that it is the same in every build
(UNVERIFIED). Pure."""

import functools
import json
import zlib
from pathlib import Path

import driveways
import plants
from sides import shade

ROOFS = ["#8d8a84", "#6f6d6a", "#a9a7a1", "#5b5a58", "#c9c8c4"]
SIGNS = ["#2f4f3a", "#7a2a26", "#26406b", "#3a3a3c", "#8a6a2c", "#5d2b4a"]
CAT = {"brick": "brick", "limestone": "square_block", "terracotta": "plaster",
       "glass": "metal", "brownstone": "stone", "concrete": "concrete", "metal": "metal",
       "stucco": "plaster", "siding": "siding", "shingles": "siding", "boards": "ribbed",
        "fieldstone": "rubble", "block": "concrete", "wood": "wood"}  # fmt: skip
KINDS = {
    "row": dict(style=dict(bay=2.4, win=(1.0, 1.75), storey=3.3, shop=False, base=3.6,
                           cornice=(0.6, 0.4), bands=False),
                walls=[("brick", "#8a4a3a"), ("brick", "#a4624a"), ("stucco", "#c9bda6"),
                       ("brownstone", "#7a5644")]),
    "shop": dict(style=dict(bay=2.7, win=(1.25, 1.9), storey=3.7, cornice=(0.8, 0.5)),
                 walls=[("brick", "#9a5140"), ("brick", "#b98d63"), ("limestone", "#cbbfa8"),
                        ("brick", "#7e3f35"), ("stucco", "#d6cdbb")]),
    "loft": dict(style=dict(bay=4.6, win=(1.45, 2.1), group=2, storey=4.0, pier=(0.7, 0.22),
                            cornice=(1.0, 0.6), bands=True),
                 walls=[("brick", "#a8765a"), ("limestone", "#cfc4ae"), ("brick", "#8c4c3c"),
                        ("terracotta", "#d8cfbd")]),
    "tower": dict(style=dict(bay=3.4, win=(1.2, 1.9), storey=3.8, pier=(0.6, 0.3),
                             cornice=(1.4, 0.7)),
                  walls=[("limestone", "#cdc3b0"), ("brick", "#b79a7a"), ("concrete", "#b9b4a8")]),
    "office": dict(style=dict(bay=3.0, win=(2.6, 1.9), storey=3.9, sill=0.95, glazing="pane",
                              cornice=None, shop=False),
                   walls=[("concrete", "#b4afa5"), ("brick", "#9c8468")]),
    "glass": dict(style=dict(bay=1.6, storey=3.9, curtain=True, cornice=None, shop=False,
                             parapet=1.2),
                  walls=[("glass", "#5d6b73")]),
    "garage": dict(style=dict(bay=8.5, win=(7.6, 1.5), storey=3.1, sill=1.15, glazing="pane",
                              cornice=None, shop=False, reveal=0.5, parapet=1.1),
                   walls=[("concrete", "#b7b2a7"), ("brick", "#a58a6d")]),
    "plain": dict(style=dict(bay=6.0, win=(1.6, 1.2), storey=4.2, sill=1.6, glazing="pane",
                             cornice=None, shop=False),
                  walls=[("brick", "#93705a"), ("concrete", "#aaa69c"), ("metal", "#9aa0a2")]),
    "church": dict(style=dict(bay=4.4, win=(1.5, 5.0), storey=9.0, sill=2.2, arch=True, base=9.0,
                              glazing="grid", cornice=None, shop=False, parapet=0.3),
                   walls=[("brownstone", "#6f4f42")]),
}  # fmt: skip
PLANT = dict(bay=50, shop=False, cornice=None, parapet=0.0, win=(0, 0))


def muted(colour, k=0.38):
    """A brick's colour as the viewer needs it: its light and its brick texture add red."""
    v = [int(colour[i : i + 2], 16) for i in (1, 3, 5)]
    y = 0.3 * v[0] + 0.59 * v[1] + 0.11 * v[2]
    return "#" + "".join(f"{min(255, round((c + (y - c) * k) * 1.04)):02x}" for c in v)


def material(kind, colour):
    colour = muted(colour) if kind in ("brick", "brownstone") else colour
    return (CAT[kind], f"wall_{kind}_{colour[1:]}", colour)


# the inside of a way into a garage: the viewer draws its floor, its walls and its lamps (look.js,
# by this name); the colour is for far off, where it is one dark place
OPENING = ("glass", "opening", "#26282a")


def paint(colour, cat=None):
    """A painted part: wood or stone (concrete) unless `cat` says another kind of surface."""
    return (cat or "concrete", "trim_" + colour[1:], colour)


# what `unverified` can name: the keys of a look, each also with a side or a floor ("windows.left")
KEYS = set(
    """awnings balconies bands bargeboard base base_high bay bays bodies brick casing chimney
chimneys cornices court decks door door_band dormer dormers down drive eaves edge entrance
entrances escapes fences flat floor floors flues form frame front front_part garage
gutters heads house house_beside kind lanterns levels material name panes parapet
parapets parts pent_ring pents pier pilasters plant plants porches pots quoins rail
rake recess returns roof roof_low roofing shops shut shutters side_front sill sills
skylights slope solar split stacks storeys strip style timbers top towers trim walk
wall wall_gables walls window windows wing wings year""".split()
)


EDGES = ("", "hedge", "fence_picket", "fence_iron", "fence_chain")  # at the walk (props.yard)


@functools.cache
def table(folder):
    """What is known of a place's buildings: looks.json and, for each square of the map, a file in
    looks/. A building stands in one of them only. Read once: nobody writes into it."""
    out, where = {}, {}
    folder = Path(folder)
    for path in [folder / "looks.json", *sorted((folder / "looks").glob("*.json"))]:
        for key, look in (json.loads(path.read_text()) if path.exists() else {}).items():
            if key in out:
                raise ValueError(f"{key} stands in {where[key]} and in {path.name}")
            told = look.get("unverified")
            for q in told if isinstance(told, list) else ():
                if q.split(".")[0] not in KEYS:  # a sentence goes into `guesses`
                    raise ValueError(
                        f"{path.name}, {key}: `unverified` names {q!r}, no key of a look"
                    )
            plants.check(f"{path.name}, {key}", look.get("plants", ()))
            if "drive" in look:
                driveways.check(f"{path.name}, {key}", look["drive"])
            if look.get("edge", "") not in EDGES:
                raise ValueError(f"{path.name}, {key}: no `edge` {look['edge']!r}")
            out[key], where[key] = look, path.name
    return out


def ink(board):
    """The colour of letters that can be read on a board of colour `board` (#rrggbb)."""
    r, g, b = (int(board[k : k + 2], 16) for k in (1, 3, 5))
    return "#26282b" if 0.3 * r + 0.59 * g + 0.11 * b > 135 else "#f2f0ea"


def mixed(colour, other, k):
    """`k` of the way from one colour to the other."""
    a, b = ([int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in (colour, other))
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(a, b, strict=True))


def mats(wall, colour, trim, sign, frame="#3a3d40", base=None):
    w = material(wall, colour)
    return {"wall": w, "base": material(*base) if base else w,
            "trim": ("concrete", "trim_" + trim[1:], trim),
            "frame": ("metal", "trim_" + frame[1:], frame),
            "sign": ("metal", "trim_" + sign[1:], sign), "ink": paint(ink(sign), "metal"),
            "worn": paint(mixed(sign, ink(sign), 0.08), "metal"),
            "sill": paint("#b9b3a6"),
            "head": material("brick", "#7a4436"), "door": paint("#4a3b32", "metal"),
            "garage": paint("#e4e2dc", "metal"), "iron": paint("#26282a", "metal"),
            "glass": ("glass", "window", "#2b3640")}  # fmt: skip


PLANT_MATS = mats("metal", "#8f9292", "#8f9292", "#8f9292")


def swaps(mats, zones):
    """For each house of one outline (`split` of a look) which of the outline's materials it has in
    another colour, {mat: mat}."""
    out = []
    for q in zones:
        own = recolored(mats, q | ({"shutter": q["shutters"]} if "shutters" in q else {}))
        out.append({mats[k]: own[k] for k in own if k in mats and own[k] != mats[k]})
    return out


def recolored(mats, colors):
    """The materials with colours of their own: walls, base, pier and steps as [kind, colour]."""
    out = dict(mats)
    for k, c in colors.items():
        if k in ("wall", "base", "pier", "steps"):
            out[k] = material(*c)
        elif k in mats or k in ("casing", "rail", "step_rail"):
            cat, name, _ = mats.get(k, mats["trim"])
            out[k] = (cat, name.rsplit("_", 1)[0] + "_" + c[1:], c)
        if k == "door" and "panel" in mats:
            out["panel"] = shade(out["door"])
    if "sign" in colors and "ink" in mats:
        out["ink"] = paint(ink(colors["sign"]), "metal")
    return out


DOORS = ["#5a2a26", "#26323f", "#e8e6df", "#2f4236", "#3b2d24"]


FRESH = {  # how houses of a time were built where nothing else is known: its walls, their colours
    "old": [("siding", "#e4e2da"), ("siding", "#d9d2bf"), ("siding", "#aeb6b8"),
            ("siding", "#c8bd9d"), ("shingles", "#8d8574"), ("siding", "#8d9a94")],
    "between": [("siding", "#e4e2da"), ("brick", "#8c4f3f"), ("stucco", "#d8cfbb"),
                ("siding", "#c8bd9d"), ("brick", "#9d6a52"), ("shingles", "#8a7b66")],
    "late": [("siding", "#e4e2da"), ("siding", "#d9d2bf"), ("brick", "#9d6a52"),
             ("siding", "#aeb6b8"), ("siding", "#7d8b99")],
}  # fmt: skip


def usual(b, year):
    """The look of a house of its year and width, for what no source tells (UNVERIFIED)."""
    main = max(b["parts"], key=lambda r: (r[1] - r[0]) * (r[3] - r[2]) * r[5])
    wide, area = min(main[1] - main[0], main[3] - main[2]), sum(
        (r[1] - r[0]) * (r[3] - r[2]) for r in b["parts"])  # fmt: skip
    h = zlib.crc32(b["id"].encode())
    age = "old" if year < 1920 else "between" if year < 1942 else "late"
    look = {"wall": FRESH[age][h % len(FRESH[age])], "panes": [1, 1, 1, 1], "window": "sash"}
    if area < 62 and main[5] < 3.6 and b.get("use") not in ("apartments", "church"):
        n = 1 if wide < 5 else 2  # a garage behind a house
        doors = [[(k + 0.5) / n, "garage"] for k in range(n)]
        bare = {"1": [], "attic": []}
        return look | {"windows": {"front": {"1": doors, "attic": []}, "left": bare, "right": bare,
                                   "back": {"1": 1, "attic": []}},
                       "porches": [{"kind": "none"}]}  # fmt: skip
    if year < 1900:
        return look | {"window": "tall", "panes": [2, 1, 2, 1],
                       "porches": [{"kind": "open", "posts": "turned"}]}  # fmt: skip
    if year < 1920:
        low = [[0.24, "door", {"light": 0.5}], [0.66, "pair"]]
        return look | {"porches": [{"kind": "open", "posts": "square"}],
                       "windows": {"front": {"1": low} if main[5] < 9 else {}}}  # fmt: skip
    if year < 1942:
        look["panes"] = [3, 2, 1, 1]
        if wide > 7.6:
            row = [[0.18, "pair"], [0.5, "door"], [0.82, "pair"]]
            hood = {"kind": "stoop", "hood": True, "roof": "gable"}
            return look | {"windows": {"front": {"1": row, "2": 3}}, "porches": [hood]}
        return look | {"windows": {"front": {"1": [[0.25, "door"], [0.66, "triple"]]}},
                       "porches": [{"kind": "stoop", "hood": True, "at": 0.25}]}  # fmt: skip
    row = [[0.3, "picture"], [0.62, "door"], [0.84, "sash"]]
    return look | {"windows": {"front": {"1": row}}, "porches": [{"kind": "stoop", "at": 0.62}]}


def unsure(known, every):
    """The keys of a look that rest on no source: `unverified` names them, or is true for all."""
    told = (known or {}).get("unverified")
    if told is True:
        return set(every if every is not None else ("wall", "trim", "door", "base", "shutter"))
    return set(told or ())


def framed(b):
    """A frame for a house of which the plan has only the outline: x along its longest wall, and one
    flat roof over all of it."""
    ring, top = b["body"][0]
    pairs = list(zip(ring, [*ring[1:], ring[0]], strict=True))
    p, q = max(pairs, key=lambda e: (e[1][0] - e[0][0]) ** 2 + (e[1][1] - e[0][1]) ** 2)
    d = ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    xs = [e[0] * u[0] + e[1] * u[1] for e in ring]
    ys = [e[1] * u[0] - e[0] * u[1] for e in ring]
    x, y = min(xs), min(ys)
    at = [round(x * u[0] - y * u[1], 3), round(x * u[1] + y * u[0], 3)]
    high = round((top or b["low"] + 7) - b["low"], 2)
    row = [0.0, round(max(xs) - x, 2), 0.0, round(max(ys) - y, 2), "flat", high, 0.0]
    return {"at": at, "turn": [round(k, 5) for k in u], "parts": [row]}


def formed(parts, form):
    """The large roofs of a house in another form than the scan's fit: 'gambrel', 'mansard', 'hip',
    'gable' or 'jerkin'; their places and heights stay."""
    size = lambda r: (r[1] - r[0]) * (r[3] - r[2])  # noqa: E731
    most, out = max(map(size, parts)), []
    slope = {"flat": 0.0, "hip": 0.5, "ridge_x": 0.5, "ridge_y": 0.5}
    for r in parts:
        x0, x1, y0, y1, kind, low, rise = r
        w, h = x1 - x0, y1 - y0
        if size(r) < 0.45 * most or kind not in slope or low < 4.2:
            out.append(r)
            continue
        half = min(w, h) / 2 if kind in ("hip", "flat") else (h if kind == "ridge_x" else w) / 2
        top = low + rise * half
        x = kind == "ridge_x" or (kind != "ridge_y" and w > h)
        half = h / 2 if x else w / 2
        if form == "mansard":
            out.append([x0, x1, y0, y1, "mansard", round(top - 2.3, 2), 2.3])
            continue
        low = low if kind != "flat" else top - min(0.9 * half, 3.4)
        kind = {"gambrel": "gambrel_", "gable": "ridge_", "jerkin": "jerkin_"}.get(form)
        kind = kind + ("x" if x else "y") if kind else "hip"
        half = min(w, h) / 2 if kind == "hip" else half
        out.append([x0, x1, y0, y1, kind, round(low, 2), round((top - low) / half, 3)])
    return out


def shaped(b, known, year=None):
    """A house's plan row with its look: what the table knows, over what is usual for its year
    (`says`; `usual`: the names of what is only that; `given`: of what the table has), and the
    roofs, dormers, chimneys, bays and storeys that the table knows better than the fit to the
    scan (plan.py)."""
    known = known or {}
    better = ("parts", "chimneys", "bay", "storeys")
    b = b | {k: known[k] for k in better if k in known}
    if known.get("dormers") and isinstance(known["dormers"][0], list):  # rows as the scan has them
        b = b | {"dormers": known["dormers"]}
        known = {k: v for k, v in known.items() if k != "dormers"}
    if known.get("flat"):  # the scan's roofs are wrong: a flat one over the whole outline
        b = {k: v for k, v in b.items() if k not in ("parts", "dormers", "chimneys")}
    if "parts" not in b and known.get("house"):
        b = b | framed(b) | {k: known[k] for k in ("parts",) if k in known}
    if "parts" not in b:
        return b
    if known.get("form"):
        b = b | {"parts": formed(b["parts"], known["form"])}
    guess = usual(b, known.get("year") or year or YEAR)
    if "wall" in known or "walls" in known:
        guess.pop("wall")
    keys = set(guess) - set(known) | unsure(known, set(guess) | set(known))
    says = {"says": guess | known, "usual": frozenset(keys), "given": frozenset(known)}
    return b | says


def sometimes(known):
    """The materials that a building has only where its look names them."""
    shut, casing = known.get("shutters"), known.get("casing")
    return ({"shutter": ("wood", "trim_" + shut[1:], shut)} if shut else {}) | (
        {"casing": paint(casing)} if casing else {})  # fmt: skip


YEAR = 1912  # when most of these streets were built, for a house of which no record tells


def home_mats(b, known):
    """The materials of a house with a sloping roof: its roof's colour is the aerial's, its walls a
    usual kind (UNVERIFIED) unless the table knows them."""
    known, h = known or {}, zlib.crc32(b["id"].encode())
    usual_wall = b["says"].get("wall") if "says" in b else None
    if b.get("use") in ("church", "apartments") and b.get("floors", "") not in ("1", "2"):
        usual_wall = ("brick", ("#8c4f3f", "#9d6a52")[h % 2])
    kind, colour = known.get("wall") or usual_wall or ("siding", "#e4e2da")
    trim, door = known.get("trim", "#e9e7e0"), known.get("door", DOORS[h // 5 % len(DOORS)])
    roof = known.get("roof") or b.get("tone") or "#5b5a58"
    out = mats(kind, colour, trim, "#3a3a3c", known.get("frame", trim),
               known.get("base") or ("concrete", "#9b978e"))  # fmt: skip
    cat = known.get("roofing", "shingle")
    return out | sometimes(known) | {"roof": (cat, "roof_" + roof[1:], roof),
                  "door": ("metal", "trim_" + door[1:], door),
                  "panel": shade(("metal", "trim_" + door[1:], door)),
                  "floor": paint(known.get("floor", "#a9a59b")),
                  "pier": material(*known.get("pier", ("brick", "#8c4f3f"))),
                  "garage": paint(known.get("garage", "#e4e2dc"), "metal"),
                  **({"rail": paint(known["rail"], "metal")} if "rail" in known else {}),
                  **({"sill": paint(known["sill"])} if "sill" in known else {}),
                  **({"slope": (cat, "roof_" + known["slope"][1:], known["slope"])}
                     if "slope" in known else {}),
                  "chimney": material(*known.get("chimney", ("brick", "#7f4a3c")))}  # fmt: skip


def guessed(b, known):
    """Which of a house's materials are only usual ones, not known from a source."""
    known = known or {}
    given = {k for k in {"wall", "trim", "door", "base"} - unsure(known, None)
                                                   if known.get(k)} | {"shutter"}  # fmt: skip
    if known.get("roof") or b.get("tone"):
        given.add("roof")
    if "door" in given:
        given.add("panel")
    if "slope" not in unsure(known, None):
        given.add("slope")
    table = home_mats(b, known)
    walls = known.get("walls", {}).values() if "walls" in unsure(known, ["walls"]) else ()
    usual_ = {v for k, v in table.items() if k not in given}
    return {material(*w) for w in walls} | usual_ - {table[k] for k in given if k in table}


def kind_of(high, area, use):
    """The usual kind for a height in metres, an outline in square metres and a use."""
    if use in ("parking", "garage"):
        return "garage"
    if use in ("house", "terrace", "detached", "semidetached_house") and high < 16:
        return "row"
    if use in ("industrial", "warehouse", "service", "garages", "shed"):
        return "plain"
    if high < 6 and area < 700:
        return "shop"
    if high < 13:
        return "shop" if area < 900 else "plain"
    if high < 34:
        return "loft" if area < 6000 else "office"
    return "tower"


def of(b, known):
    """The look of one building: {kind, style, mats, roof, floors, top}."""
    ring = b["body"][0][0]
    area = abs(sum(p[0] * q[1] - q[0] * p[1]
                   for p, q in zip(ring, [*ring[1:], ring[0]], strict=True))) / 2  # fmt: skip
    top = max((t for _, t in b["body"] if t is not None), default=b["low"] + 7)
    h = zlib.crc32(b["id"].encode())
    known = known or {}
    kind = known.get("kind") or kind_of(top - b["low"], area, b.get("use", "yes"))
    k = KINDS[kind]
    wall, colour = known.get("wall") or k["walls"][h % len(k["walls"])]
    out = dict(kind=kind, style=k["style"] | known.get("style", {}),
               mats=mats(wall, colour, known.get("trim", "#bdb5a4"),
                         known.get("sign", SIGNS[h // 7 % len(SIGNS)]),
                         known.get("frame", "#3a3d40"), known.get("base")) | sometimes(known),
               roof=("concrete", "roof_" + (r := known.get("roof", ROOFS[h // 3 % len(ROOFS)]))[1:],
                     r))  # fmt: skip
    if b.get("floors", "").isdigit():
        out["floors"] = int(b["floors"])
    if known.get("floors"):
        out["floors"] = known["floors"]
    if known.get("by_hand"):  # sides longer than this the place builds itself
        out["by_hand"] = known["by_hand"]
        out["open"] = known.get("open")  # without a flat wall behind what it builds
    if known.get("top"):
        out["top"] = known["top"]
    return out
