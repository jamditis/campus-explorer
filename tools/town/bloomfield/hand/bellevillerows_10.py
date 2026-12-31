"""Houses that the plan holds in one outline, at Belleville Avenue and State Street and in Hickory
Street: each is here a house of its own with its own roof, colours, door and porch. How many there
are, their places, which way they are turned, the forms and heights of their roofs come from the
2023 scan, the roofs' colours from the aerial of 2020. UNVERIFIED: walls, trims, windows, doors,
porches, dormer windows: what is usual for such houses of 1908 to 1924 in these streets, but for
the keys that a house names in `seen`: those come from the photographs of August 2018
https://www.mapillary.com/app/?pKey=512137553136511
https://www.mapillary.com/app/?pKey=303282174610648
https://www.mapillary.com/app/?pKey=314635453456218
https://www.mapillary.com/app/?pKey=262566422283661
https://www.mapillary.com/app/?pKey=2609141069392270
or were seen in the street, October 2026 (Hickory Street: views of 2018 and 2020).

Every house has its own frame: `at` a corner of its roof, `turn` the way of its x (houses.py)."""

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.affinity import affine_transform
from shapely.geometry import Point, box
from shapely.ops import unary_union

KNOWN = {"roof", "parts", "front"}  # what the aerial and the scan give
ROW = ("wall", "trim", "frame", "shutters", "dormers")  # what the photographs show of the row


def door(at, light=0.5):
    return [at, "door", {"light": light}]


def rows(low, up, attic=None, side=3, **more):
    """The windows of a house: its front, few at the sides, plain ones behind."""
    front = {"1": low, "2": up} | ({"attic": attic} if attic is not None else {})
    flank = {"1": side, "2": side}
    return {"front": front, "left": flank, "right": flank, "back": {"1": 2, "2": 2}} | more


def lamp(roof="gable", wide=2.6, windows=2, high=1.5, **more):
    return {"side": "front", "at": 0.5, "wide": wide, "high": high, "back": 1.0, "roof": roof,
            "windows": windows} | more  # fmt: skip


def porch(kind="open", **more):
    return [{"kind": kind, "deep": 2.4, "roof": "hip", "posts": "round"} | more]


HIGH = lamp("hip", wide=2.8, high=2.1, back=0.4)
BARE = {"1": [], "attic": []}


def garage(front):
    return {"windows": {"front": {"1": front, "attic": []}, "left": BARE, "right": BARE,
                        "back": BARE},
            "porches": [{"kind": "none"}], "dormers": []}  # fmt: skip


SHOP = {
    "wall": ["stucco", "#4d5560"], "door": "#4d5560", "trim": "#e6e5e0", "roof": "#dadad6",
    "pents": [{"side": "front", "from": 0, "to": 1, "z": 2.55, "deep": 0.3, "rise": 1.0,
               "colors": {"roof": "#2b2c2e"}}],
    "seen": ("wall", "door", "pents", "windows"),
}  # fmt: skip


def square(back, **more):
    """A foursquare under a steep hipped roof with a dormer to the street."""
    return {"front": "sw", "parts": [[0, 8.9, 0, 10.6, "hip", 7.0, 0.78], back], "storeys": 2,
            "dormers": [lamp()], "chimneys": [[4.9, 5.2, 11.6]], "trim": "#f0ede3",
            "base": ["fieldstone", "#8d877c"], "porches": porch(wide=8.4),
            "windows": rows([door(0.22), [0.68, "pair"]],
                            [[0.24, "sash"], [0.74, "pair"]])} | more  # fmt: skip


HOUSES = {
    "s-69_444": [
        square([0.3, 7.3, -4.1, 0, "shed_n", 3.8, 0.17], at=[-64.95, 447.41],
               turn=[-0.89129, 0.45342], wall=["siding", "#dfe1da"], frame="#33564c",
               shutters="#46564d", roof="#a3a6a4", door="#5a2a26", dormers=[HIGH],
               porches=porch(wide=8.4, posts="pier"), pier=["fieldstone", "#8d877c"],
               windows=rows([door(0.22), [0.68, "pair"]], [[0.25, "pair"], [0.75, "pair"]]),
               seen=ROW),
        square([2.3, 6.3, -4.6, 0, "shed_n", 3.2, 0.12], at=[-55.51, 442.56],
               turn=[-0.89521, 0.44562], wall=["siding", "#b4cddd"], roof="#9a9da0",
               door="#5a2a26", shutters="#6e2f36", trim="#f1f0ec", dormers=[HIGH],
               windows=rows([[0.3, "pair"], door(0.78)], [[0.25, "pair"], [0.75, "pair"]]),
               porches=porch(wide=8.4, flight=1.7, colors={"steps": ["wood", "#c3a27a"]}),
               seen=(*ROW, "porches")),
        square([2, 8.5, -1.7, 0, "flat", 3.6, 0], at=[-45.9, 437.55],
               turn=[-0.89521, 0.44562], wall=["siding", "#7c2a30"], roof="#50545a",
               door="#3b2d24", shutters="#f1f0ec", trim="#f4f3ef", dormers=[HIGH],
               porches=porch(wide=8.4, posts="square", flight=1.5),
               windows=rows([[0.25, "pair", {"shutters": False}], door(0.6),
                             [0.82, "sash", {"shutters": False}]],
                            [[0.25, "pair"], [0.75, "pair"]])
               | {"right": {"1": 2, "2": [[0.29, "sash", {"shutters": False}],
                                          [0.82, "sash", {"shutters": False}]]}},
               seen=(*ROW, "porches")),
        # a long plain building under a low hipped roof, which the plan's outline leaves out
        {"at": [-71.9, 456.69], "turn": [-0.88324, 0.46891], "front": "sw", "storeys": 2,
         "parts": [[0, 11.8, 0, 18, "hip", 6.5, 0.38]], "chimneys": [], "dormers": [],
         "wall": ["brick", "#a4553c"], "trim": "#e6e2d6", "door": "#4a2f26", "roof": "#59615f",
         "seen": ("wall",),
         "heads": "stone", "porches": [{"kind": "stoop", "at": 0.5, "wide": 2.4, "deep": 1.4,
                                       "hood": True}],
         "windows": rows([[0.2, "pair"], door(0.5), [0.8, "pair"]],
                         [[0.2, "pair"], [0.5, "sash"], [0.8, "pair"]], side=5)},
    ],
    "s-66_394": [
        {"at": [-63.39, 402.58], "turn": [-0.40774, -0.9131], "front": "ne", "storeys": 2,
         "parts": [[0, 13.1, 0, 9.2, "hip", 6.4, 0.75]], "chimneys": [[8.3, 4.6, 11.2]],
         "wall": ["siding", "#ecdfbd"], "roof": "#7f8d99", "door": "#5a2a26", "trim": "#f2ecd8",
         "frame": "#dfe3dc", "seen": ("wall", "trim", "frame", "dormers", "chimneys", "bays"),
         "dormers": [HIGH, HIGH | {"side": "left", "at": 0.48}, HIGH | {"side": "right"}],
         "bays": [{"side": "left", "at": 0.35, "wide": 3.4, "deep": 0.6, "floors": [2],
                   "shape": "square", "roof": "none"}],
         "windows": rows([door(0.22), [0.7, "pair"]], [[0.24, "sash"], [0.74, "pair"]], side=4)
         | {"left": {"1": [[0.24, "sash"], [0.4, "sash"], [0.7, "sash"], [0.88, "sash"]],
                     "2": [[0.07, "small"], [0.28, "sash"], [0.42, "sash"], [0.8, "sash"]]}},
         "porches": porch(wide=8.4, deep=2.1)},
        garage([[0.5, "wide_garage", {"w": 4.9}]]) | {
         "at": [-69.61, 389.01], "turn": [-0.23452, -0.97211], "front": "e",
         "parts": [[0, 8.9, 0, 7.3, "ridge_x", 2.45, 0.42]], "roof": "#8b918c",
         "wall": ["siding", "#ece4cc"], "walls": {"left": ["fieldstone", "#9d876b"]},
         "seen": ("walls", "windows")},
        # three low storeys behind a porch of two
        {"at": [-71.7, 405.67], "turn": [-0.3837, -0.92346], "front": "ne", "storeys": 3,
         "parts": [[0, 14.6, 0, 7.1, "ridge_y", 8.3, 0.31]], "chimneys": [[10.5, 1.2, 11.4]],
         "wall": ["siding", "#e8e7e1"], "roof": "#6d7a79", "door": "#e4e0d4", "trim": "#f1efe8",
         "dormers": [lamp("shed", wide=3.6, high=1.3)], "seen": ("wall", "dormers"),
         "porches": porch("two", wide=6.6, deep=2.0, height=6.3, roof="shed",
                                         posts="square"),
         "windows": {"front": {"1": [door(0.17), door(0.34), [0.72, "pair"]],
                               "2": [door(0.24), [0.72, "pair"]], "3": 2},
                     "left": 4, "right": 4, "back": 2}},
    ],
    "s-107_417": [
        {"at": [-106.66, 415.56], "turn": [0.89833, -0.43931], "front": "n",
         "parts": [[0, 8.3, 0, 7.6, "ridge_x", 5.8, 0.56], [0, 6, -2.2, 0, "flat", 3.4, 0]],
         "wall": ["shingles", "#a08d70"], "roof": "#8f8577", "door": "#2f4236", "dormers": [],
         "trim": "#efe9da", "eaves": "rafters", "panes": [3, 1, 1, 1], "chimneys": [[4, 3.4, 8.9]],
         "windows": rows([[0.19, "pair"], door(0.48), [0.81, "pair"]],
                         [[0.19, "sash"], [0.5, "small"], [0.81, "sash"]], side=2),
         "porches": porch(at=0.45, wide=5.2, deep=1.9, roof="gable", posts="box")},
        {"at": [-116.42, 412.39], "turn": [0.97413, -0.22597], "front": "n",
         "parts": [[0, 7.9, 0, 10.5, "ridge_x", 6.35, 0.53], [4, 7.9, -1.4, 0, "flat", 3.4, 0]],
         "wall": ["siding", "#e4e0d2"], "roof": "#93806d", "door": "#5e2a26", "trim": "#f1eee4",
         "returns": True, "dormers": [], "chimneys": [[3.8, 5.6, 10.1]],
         "windows": rows([door(0.24), [0.68, "triple"]], [[0.26, "sash"], [0.74, "sash"]]),
         "porches": porch(wide=7.3, roof="shed", posts="square")},
    ],
    "s-129_426": [
        {"at": [-114.95, 425.4], "turn": [-0.95186, 0.30652], "front": "n",
         "parts": [[0, 8.1, 0, 10.8, "ridge_x", 6.05, 0.49]], "wall": ["siding", "#cfc6ac"],
         "roof": "#787d7c", "door": "#3b2d24", "trim": "#f0ece0", "eaves": "rafters",
         "dormers": [], "chimneys": [[4.2, 5.2, 9.7]],
         "windows": rows([door(0.25), [0.7, "triple"]], [[0.25, "pair"], [0.75, "pair"]]),
         "porches": porch(wide=7.6, roof="shed", posts="pier", rail="wall")},
        {"at": [-122.95, 429.6], "turn": [-0.95956, 0.2815], "front": "n",
         "parts": [[0, 7.1, 0, 10.9, "ridge_x", 6.4, 0.42], [2.7, 6.7, 10.9, 14.6, "flat", 3.5, 0]],
         "wall": ["siding", "#e8e6de"], "roof": "#a3aaa5", "door": "#33404a", "trim": "#f3f1ea",
         "dormers": [], "chimneys": [[5.6, 9.6, 10.0]],
         "windows": rows([door(0.24), [0.68, "pair"]], [[0.27, "sash"], [0.73, "sash"]]),
         "porches": porch("enclosed", wide=6.4, deep=1.7, roof="shed",
                          wall=["siding", "#e8e6de"])},
        # a bungalow: its roof comes down to the first floor, a gable stands over the porch
        {"at": [-130.37, 431.84], "turn": [-0.94915, 0.31481], "front": "n", "year": 1920,
         "parts": [[0, 9.8, 0, 14.4, "ridge_x", 4.2, 0.53]], "wall": ["stucco", "#cdbfa2"],
         "roof": "#74767a", "door": "#4a2f26", "trim": "#e9e2d0", "eaves": "rafters",
         "dormers": [], "panes": [3, 1, 1, 1], "chimneys": [[7.6, 5.4, 8.8]],
         "windows": rows([[0.2, "pair"], door(0.45), [0.74, "triple"]], [], side=4)
         | {k: {"1": 4, "attic": [[0.5, "pair"]]} for k in ("left", "right")},
         "porches": porch(at=0.48, wide=7.0, deep=3.0, height=3.7, roof="gable", posts="pier",
                          rail="wall")},
    ],
    "s-14_458": [
        {"at": [-7.55, 462.75], "turn": [0.19611, 0.98058], "front": "w", "storeys": 2,
         "parts": [[0, 8.4, 0, 11, "ridge_x", 6.35, 0.78], [3, 8, -1.4, 0, "flat", 3.6, 0]],
         "wall": ["siding", "#ece3bd"], "roof": "#7c7672", "door": "#e4e0d4",
         "trim": "#ece7da", "frame": "#4b7096", "shutters": "#4b7096", "eaves": "rafters",
         "panes": [3, 1, 1, 1], "seen": ("wall", "frame", "shutters", "porches", "dormers"),
         "dormers": [lamp("shed", 3.6, 3, 1.7)], "chimneys": [[4.6, 5, 12]],
         "windows": rows([door(0.24), [0.68, "triple"]], [[0.24, "pair"], [0.76, "pair"]]),
         "porches": [{"kind": "stoop", "at": 0.24, "wide": 1.7},
                     *porch("enclosed", at=0.7, wide=4.4, roof="shed", steps=False,
                            wall=["siding", "#ece3bd"])]},
        {"at": [-9.74, 452.61], "turn": [0.21319, 0.97701], "front": "w", "storeys": 2,
         "parts": [[0, 8.4, 0, 10.4, "ridge_x", 6.45, 0.8], [0.3, 8, -2.6, 0, "flat", 3.7, 0]],
         "wall": ["siding", "#e2e3e0"], "walls": {"1": ["shingles", "#9da0a1"]},
         "roof": "#a2aaa4", "door": "#d08f35",
         "seen": ("wall", "walls", "door", "windows", "porches", "dormers", "fences"),
         "fences": [{"kind": "picket", "side": "front", "out": 3.0, "high": 1.0, "gate": 0.26,
                     "color": "#f2f1ec"}],
         "trim": "#f1eee6", "dormers": [lamp("shed", 4.2, 3, 1.8)], "chimneys": [[4.8, 2.6, 11.2]],
         "windows": rows([door(0.26), [0.68, "pair"]], [[0.27, "sash"], [0.73, "sash"]]),
         "porches": [{"kind": "stoop", "at": 0.26, "wide": 1.8, "flight": 1.3,
                      "colors": {"steps": ["concrete", "#9a9a96"]}}]},
        {"at": [-12.22, 443.44], "turn": [0.20466, 0.97883], "front": "w", "storeys": 1,
         "parts": [[0, 8, 0, 9.7, "ridge_x", 4.0, 0.78], [0.2, 5.8, -2.6, 0, "flat", 3.8, 0]],
         "wall": ["siding", "#e4e5e2"], "roof": "#54585c", "door": "#96302c",
         "trim": "#efeadc", "chimneys": [[4.4, 4.6, 9.3]],
         "seen": ("wall", "roof", "door", "dormers", "porches"),
         "dormers": [lamp("shed", 5.6, 4, 1.6, back=0.6,
                          colors={"wall": ["shingles", "#b3c7d3"]})],
         "windows": rows([[0.32, "pair"], door(0.8)], []),
         "porches": porch("enclosed", wide=7.4, deep=1.9, roof="shed", steps=0.8,
                          door={"color": "#96302c"}, wall=["siding", "#e4e5e2"],
                          colors={"steps": ["brick", "#8a4535"]})},
    ],
    "s-51_476": [
        {"at": [-44.16, 474.05], "turn": [0.24433, 0.96969], "front": "e", "storeys": 2,
         "parts": [[0, 10, 0, 8.4, "gambrel_x", 5.0, 1.1], [-4.4, 0, 0, 8, "flat", 3.7, 0],
                   [4.4, 9.2, 8.4, 11.8, "flat", 3.7, 0]],
         "wall": ["siding", "#d3e0e6"], "roof": "#8d9ba6", "door": "#33404a", "trim": "#f1efe7",
         "shutters": "#26282a", "seen": ("wall", "shutters", "dormers", "porches"),
         "dormers": [lamp(at=0.64, wide=6.4, windows=4, back=0.4, high=1.6, roof="shed")],
         "chimneys": [[0.8, 4, 10.6]],
         "windows": rows([[0.14, "triple", {"shutters": False}], [0.45, "sash"], door(0.64),
                          [0.85, "sash"]], [], side=2),
         "porches": [{"kind": "stoop", "at": 0.64, "hood": True, "roof": "gable", "wide": 2.0,
                      "deep": 1.3}]},
        garage([[0.27, "garage"], [0.73, "garage"]]) | {
         "at": [-53.14, 467.78], "turn": [0.25278, 0.96752], "front": "e",
         "parts": [[0, 6.4, 0, 8.7, "ridge_y", 2.55, 0.4]], "roof": "#a3a7a2",
         "wall": ["siding", "#eceeec"], "seen": ("wall",)},
        garage([[0.5, "garage"]]) | {
         "at": [-57.75, 464.62], "turn": [0.15889, 0.98729], "front": "e",
         "parts": [[0, 4.4, 0, 6.2, "ridge_y", 2.25, 0.42]], "roof": "#767d7a",
         "wall": ["siding", "#dedbd0"]},
    ],
    "s529_-178": [  # the first three: street, views of 2018 and 2020
        {"at": [529.56, -203.88], "turn": [-0.13121, 0.99135], "front": "w",
         "parts": [[5.0, 11.3, 0, 7.8, "ridge_x", 3.7, 0.65],
                   [0, 5.0, 0, 8.0, "ridge_y", 5.0, 0.6]],
         "wall": ["siding", "#e6e9ea"], "roof": "#a17c5c", "door": "#e9e6dd", "trim": "#efece2",
         "sill": "#7c3a34", "base": ["concrete", "#c9ab9c"], "wings": True, "rail": "#eceae4",
         "dormers": [{"side": "front", "at": 0.28, "wide": 2.2, "high": 1.4, "back": 0.6,
                      "roof": "gable", "windows": 2}],
         "chimneys": [[5.6, 5.2, 7.2]],
         "seen": ("wall", "sill", "base", "dormers", "porches", "windows"),
         "windows": rows([door(0.07), [0.24, "sash"], [0.42, "sash"], [0.67, "sash"],
                          [0.88, "sash"]], [[0.67, "sash"], [0.88, "sash"]], side=2),
         "porches": porch(at=0.27, wide=5.6, deep=2.2, roof="shed", posts="square", rail="wall",
                          steps=0.12, height=2.7)},
        # two open balconies of wood, one over the other
        {"at": [538.41, -189.76], "turn": [-0.10521, 0.99445], "front": "w", "storeys": 2,
         "parts": [[0, 9.4, 0, 19.4, "flat", 7.5, 0]], "wall": ["siding", "#cdd0cd"],
         "roof": "#596267", "trim": "#e9e7e0", "frame": "#e9e7e0", "door": "#59493d",
         "dormers": [], "chimneys": [], "seen": ("wall", "porches", "pents"),
         "pents": [{"side": "front", "from": 0, "to": 1, "z": 6.45, "deep": 0.45, "rise": 1.0,
                    "colors": {"roof": "#4b4a4c"}}],
         "porches": porch("two", wide=8.6, deep=1.8, height=6.3, roof="flat", posts="square",
                          colors={"trim": "#8a705a", "steps": ["wood", "#8a705a"]}),
         "windows": {"front": {"1": [[0.24, "pair"], door(0.5), [0.76, "pair"]],
                               "2": [[0.24, "pair"], door(0.5), [0.76, "pair"]]},
                     "left": {"1": 3, "2": 5}, "right": {"1": 3, "2": 5}, "back": 2}},
        # a steep roof over a glazed balcony (`balcony`), an open porch below it
        {"at": [537.18, -178.03], "turn": [-0.12255, 0.99246], "front": "w", "storeys": 2,
         "parts": [[0, 9.5, 0, 20.3, "flat", 7.7, 0]], "wall": ["stucco", "#cbb692"],
         "walls": {"1": ["brick", "#b0906d"]}, "roof": "#dcdcd8", "trim": "#e9e6dd",
         "door": "#26272a", "dormers": [], "chimneys": [], "balcony": 1.7,
         "seen": ("wall", "walls", "door", "porches"),
         "porches": porch(wide=9.3, deep=1.8, height=3.35, roof="flat", posts="square",
                          colors={"trim": "#26272a"}),
         "windows": {"front": {"1": [[0.2, "pair"], [0.5, "double"], [0.8, "pair"]], "2": []},
                     "left": {"1": 3, "2": 5}, "right": {"1": 3, "2": 5}, "back": 2}},
        # the low shop behind its yard, no windows to the street, a steep black strip over the wall
        garage([]) | SHOP | {
         "at": [544.65, -166.38], "turn": [-0.11389, 0.99349], "front": "w",
         "parts": [[0, 7.5, 0, 17.5, "flat", 3.6, 0]]},
        garage([[0.8, "door", {"light": 0, "panels": 0}]]) | SHOP
        | {"at": [542.7, -160.91], "turn": [-0.15711, 0.98758], "front": "w",
           "parts": [[0, 12.7, 0, 7.8, "flat", 4.25, 0]]},
    ],
}  # fmt: skip
IDS = set(HOUSES)


def footprint():
    """The ground under the walls, which stand in from the eaves: grass between the houses."""
    out = []
    for h in (h for row in HOUSES.values() for h in row):
        (x, y), (c, s) = h["at"], h["turn"]
        for x0, x1, y0, y1, *_ in h["parts"]:
            ring = box(x0 + 0.4, y0 + 0.4, x1 - 0.4, y1 - 0.4)
            out.append(affine_transform(ring, [c, -s, s, c, x, y]))
    return unary_union(out)


def balcony(h, deep):
    """A glazed balcony on the upper floor, `deep` metres before the front, its ten windows, and the
    steep shingled roof from its eaves up to the flat one."""
    a, b = h.main.side(h.head)
    brown = ("shingle", "roof_55453a", "#55453a")
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"roof": brown})
    z0, z1 = h.low + 3.33, h.low + 5.7
    line = [(0, 0), (0, deep), (w.len, deep), (w.len, 0)]
    for (s, o), (t, q) in zip(line, line[1:], strict=False):
        f = Wall(h.m, w.at(s, 0, o)[:2], w.at(t, 0, q)[:2], h.mats)
        n = 10 if f.len > deep + 1 else 1
        row = [(f.len * (k + 0.5) / n, "sash", {"w": 0.66, "h": 1.4, "sill": 0.72})
               for k in range(n)]  # fmt: skip
        sides.strip(f, z0, z1, row, h.look, 1)
    fore.house_roof(w, -0.1, w.len + 0.1, deep + 0.15, z1 + 0.06, "shed", h.low + 7.7 - z1)


def build(m, p):
    road = p.shape("road")
    for b in p.d["buildings"]:
        for h in HOUSES.get(b["id"], ()):
            says = {
                k: v for k, v in h.items() if k not in ("at", "turn", "chimneys", "seen", "balcony")
            }
            says["unverified"] = [k for k in says if k not in KNOWN and k not in h.get("seen", ())]
            row = {k: b[k] for k in ("id", "low", "use")}
            row |= {k: h[k] for k in ("at", "turn", "parts", "chimneys") if k in h}
            row = looks.shaped(row, says, h.get("year", 1912))
            home = houses.House(m, row, looks.home_mats(row, says), p.z,
                                lambda x, y: road.distance(Point(x, y)))  # fmt: skip
            with m.inferred(looks.guessed(row, says).__contains__):
                home.build(1)
                if "balcony" in h:
                    balcony(home, h["balcony"])
            if home.doorway:  # the walk to its door, as for the kit's houses
                p.homes.append((b["id"], *home.doorway))
            p.fronts += home.fronts
