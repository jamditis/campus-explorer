"""What hangs on the Energy Plant's walls and stands at their foot: lamps, alarm, hose connection,
the bollards, the pipes along the east end, the boxes behind the north wall.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from collections import defaultdict

from facade import blocks, lowroof
from facade.lines import Line


def drum(out, key, at, profile, sides=12):
    """A round upright solid, smooth round its side."""
    skin, ends = blocks.turned(at, profile, sides)
    out["round " + key] += skin
    out[key] += ends


def pipe(out, p, sides=10):
    """A round pipe through its points, with bends where it has them."""
    points = lowroof.rounded(p["points"], p["bend"]) if "bend" in p else p["points"]
    skin, ends = lowroof.pipe(points, p["radius"], sides)
    out["round " + p["key"]] += skin
    out[p["key"]] += ends


def wedge(out, wall, a, z, wide, deep):
    """A dark wall lamp: a box with a sloped front and the light under it."""
    low, high = z - 0.13, z + 0.13
    section = [
        (-0.03, low),
        (deep * 0.6, low),
        (deep, low + 0.1),
        (deep * 0.75, high),
        (-0.03, high),
    ]
    ends = [[(*wall.at(x, -o), v) for o, v in section] for x in (a - wide / 2, a + wide / 2)]
    n = len(section)
    out["black"] += [ends[0], ends[1][::-1]]
    out["black"] += [
        [ends[0][(i + 1) % n], ends[0][i], ends[1][i], ends[1][(i + 1) % n]] for i in range(n)
    ]
    s, u = wall.at(a, -deep * 0.32)
    out["lens"] += blocks.box((s - 0.07, s + 0.07), (u - 0.07, u + 0.07), (low - 0.03, low + 0.02))


def bollards(out, p):
    b, r = p["bollard"], p["bollard"]["radius"]
    profile = [(r, p["ground"] - 0.3)]
    for z in b["grooves"]:
        profile += [(r, z - 0.012), (r - 0.018, z - 0.01), (r - 0.018, z + 0.01), (r, z + 0.012)]
    profile += [(r, b["top"] - 0.05), (r - 0.06, b["top"])]
    for at in p["bollards"]:
        drum(out, "yellow", at, profile)


def parts(p):
    out, e, n = defaultdict(list), p["east"], p["north"]
    east, north = Line((e, 0), 90), Line((e, n), 180)
    wedge(out, east, p["lamp"]["u"], p["lamp"]["z"], 0.46, 0.34)
    for s, z in p["north_lamps"]:
        wedge(out, north, e - s, z, 0.44, 0.34)
    f = p["flood"]
    out["white"] += blocks.box(
        (e - 0.03, e + 0.05), (f["u"] - 0.06, f["u"] + 0.06), (f["z"] - 0.06, f["z"] + 0.06)
    )
    for k in (-1, 1):
        pipe(
            out,
            {
                "key": "white",
                "radius": 0.075,
                "points": [
                    [e + 0.03, f["u"] + 0.06 * k, f["z"]],
                    [e + 0.2, f["u"] + 0.17 * k, f["z"] - 0.07],
                ],
            },
        )
    a = p["alarm"]
    out["alarm"] += blocks.box(
        (e - 0.03, e + 0.09), (a["u"] - 0.08, a["u"] + 0.08), (a["z"] - 0.09, a["z"] + 0.09)
    )
    for u in p["hose"]["u"]:
        z = p["hose"]["z"]
        pipe(out, {"key": "rust", "radius": 0.055, "points": [[e, u, z], [e + 0.24, u, z - 0.05]]})
    for u, z in p["plates"]:
        out["black"] += blocks.box((e - 0.03, e + 0.03), (u - 0.045, u + 0.045), (z - 0.1, z + 0.1))
    b = p["wall_box"]
    out["steel"] += blocks.box((e, e + 0.36), b["u"], b["z"])
    for z in p["notices"]["z"]:  # two sheets of paper on the door
        out["sign"] += blocks.box((e - 0.15, e - 0.025), p["notices"]["u"], z)
    c = p["camera"]
    pipe(
        out,
        {
            "key": "white",
            "radius": 0.03,
            "points": [[e, c["u"], c["z"] + 0.1], [e + 0.25, c["u"], c["z"] + 0.1]],
        },
        6,
    )
    drum(
        out,
        "white",
        (e + 0.27, c["u"]),
        [(0.05, c["z"] - 0.14), (0.09, c["z"] - 0.06), (0.09, c["z"] + 0.16)],
        10,
    )
    bollards(out, p)
    for q in p["pipes"]:
        pipe(out, q)
    for u in p["brackets"]:
        out["steel"] += blocks.box((e - 0.03, e + 0.62), (u - 0.05, u + 0.05), (127.78, 127.86))
        out["steel"] += blocks.box((e - 0.03, e + 0.08), (u - 0.12, u + 0.12), (127.7, 128.15))
    for b in p["north_boxes"]:
        out[b["key"]] += blocks.box(b["s"], (n + 0.15, n + 0.8), b["z"])
    c = p["camera_post"]
    pipe(
        out,
        {
            "key": "white",
            "radius": 0.06,
            "points": [[c["s"], n + 0.12, c["z"][0]], [c["s"], n + 0.12, c["z"][1]]],
        },
        8,
    )
    for z in (134.3, 137.0, 138.3):
        out["steel"] += blocks.box(
            (c["s"] - 0.09, c["s"] + 0.09), (n - 0.03, n + 0.16), (z - 0.04, z + 0.04)
        )
    s, u = p["gooseneck"]
    pipe(
        out,
        {
            "key": "white",
            "radius": 0.045,
            "bend": 0.14,
            "points": [
                [s, u, 138.9],
                [s, u, 139.62],
                [s + 0.16, u - 0.3, 139.62],
                [s + 0.16, u - 0.3, 139.3],
            ],
        },
        8,
    )
    drum(out, "white", (s + 0.16, u - 0.3), [(0.05, 139.2), (0.12, 139.26), (0.12, 139.33)], 10)
    return [("", list(out.items()), [])]
