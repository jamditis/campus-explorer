"""The press box behind home plate: a strip of windows under a grey band with the stadium's name,
four grey banners, a roof in four dark ribbed steps, and the three steel posts of the net.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks, relief
from facade.patchwork import around
from facade.relief import Patch
from kassertheater.letters import plate

from .hawk import head
from .houses import KINDS, lamp
from .letters import SHAPES
from .shapes import LOW, slab


def front(p):
    """The patches of the field side: the band, the window strip and the panes."""
    w = p["strip"]
    out = [Patch(*w["a"], *w["z"], w["out"], "white")]
    for a0, a1 in p["panels"]:
        out.append(Patch(a0, a1, *w["pane"], w["out"] + 0.02, "band"))
    for a0, a1 in p["lites"]:
        out.append(Patch(a0, a1, *w["pane"], w["out"] + 0.06, "glass"))
    b = p["band"]
    out.append(Patch(*b["a"], *b["z"], b["out"], "band"))
    return out


def body(p):
    ring, z = [tuple(q) for q in p["ring"]], (p["foot"], p["top"])
    line, long = blocks.side(ring, 2)
    patches = [Patch(0.01, long - 0.01, p["foot"] + 0.01, p["base"], -0.05, "base"), *front(p)]
    skins = {2: relief.skin(line, (0.0, long), z, patches, face="cream")}
    back, wide = blocks.side(ring, 0)
    far = p["back"]["band"]["a"][1]  # no photograph shows the wall before this place
    patches = [Patch(0.0, far, *z, 0.0, "far")]
    for o in p["back"]["openings"]:
        patches += KINDS[o["kind"]](o)
    skins[0] = relief.skin(back, (0.0, wide), z, patches, face="cream")
    made = blocks.shell(ring, *z, skins)
    made["cream"] += made.pop("far") + made.pop("wall")
    made["roof"] = made.pop("dark")
    return made


def roof(p):
    """Four steps that rise to the back, each a slab with a white drip edge under a dark fascia; the
    lowest two lie over the ones behind."""
    dark, white = [], []
    ring = [tuple(q) for q in p["ring"]]
    (s0, u0), (s1, _), (s2, u1), (s3, _) = ring

    def edge(u):
        t = (u - u0) / (u1 - u0)
        return s0 + (s3 - s0) * t, s1 + (s2 - s1) * t

    r = p["roof"]
    for (u, z), thick in zip(r["steps"], r["thick"], strict=True):
        low, high = z - thick, z
        a, b = edge(u + r["over"]), edge(u0 - r["over"])
        k = r["side"]
        ring = [
            (b[0] - k, u0 - r["over"]),
            (b[1] + k, u0 - r["over"]),
            (a[1] + k, u + r["over"]),
            (a[0] - k, u + r["over"]),
        ]
        made = blocks.shell(ring, low, high)
        dark += made["wall"] + made["dark"]
        inner = [(x, y) for x, y in ring]
        white += blocks.loop(
            inner,
            [(-0.05, low - 0.05), (0.02, low - 0.05), (0.02, low + 0.04), (-0.05, low + 0.04)],
        )
    for a in range(1, r["ribs"]):  # the ribs of the roof's sheet, from the back to each edge
        for (u, z), (v, _) in zip(r["steps"], [*r["steps"][1:], (u0, 0)], strict=True):
            left, right = edge(v)
            s = left + (right - left) * a / r["ribs"]
            if u - v > 0.1:
                dark += blocks.box(
                    (s - 0.02, s + 0.02),
                    (v + r["over"] - LOW, u + r["over"] - 0.01),
                    (z - LOW, z + 0.045),
                )
    return dark, white


def words(line, w):
    """The name in slab capitals, each red letter on a white one a little larger."""
    red, white, tall = [], [], w["z"][1] - w["z"][0]
    for text, a0, a1 in w["words"]:
        wide = [max(x for x, _ in SHAPES[c][0]) for c in text]
        k = ((a1 - a0) / tall - w["gap"] * (len(text) - 1)) / sum(wide)
        a = a0
        for c, b in zip(text, wide, strict=True):
            outline, *holes = SHAPES[c]
            rings = [[(k * x, y) for x, y in ring] for ring in around(outline, holes)]
            red += plate(line, a, w["z"], rings, (0.044, 0.066))
            e, m = w["edge"], [(k * x, y) for x, y in outline]
            x0, x1 = min(x for x, _ in m), max(x for x, _ in m)
            grow = [
                (
                    (x - x0) * (1 + 2 * e / (x1 - x0) / tall) - e / tall,
                    y * (1 + 2 * e / tall) - e / tall,
                )
                for x, y in m
            ]
            white += plate(line, a - e, (w["z"][0], w["z"][1]), [grow], (-LOW, 0.048))
            a += (k * b + w["gap"]) * tall
    return red, white


def banners(line, p, hawk):
    out = {"banner": [], "white": [], "sign_dark": [], "hawk_red": [], "hawk_light": []}
    b = p["banners"]
    for a0, a1 in b["a"]:
        out["banner"] += slab(line, (a0, a1), b["z"], (-0.03, LOW))
        out["white"] += slab(line, (a0, a1), (b["z"][0] - 0.03, b["z"][0]), (-0.045, LOW))
    for key, faces in head(line, hawk, tuple(b["hawk"]["at"]), b["hawk"]["wide"]).items():
        out[key] += faces
    return out


def masts(p):
    out = []
    for s, u in p["at"]:
        h = p["wide"] / 2
        out += blocks.box((s - h, s + h), (u - h, u + h), (p["foot"], p["top"]))
        for z in p["collars"]:
            out += blocks.box(
                (s - h - 0.07, s + h + 0.07), (u - h - 0.07, u + h + 0.07), (z, z + 0.14)
            )
    return out


def parts(p):
    ring = [tuple(q) for q in p["ring"]]
    line, _ = blocks.side(ring, 2)
    made = body(p)
    dark, white = roof(p)
    made["roof"] = made.get("roof", []) + dark
    red, pale = words(line, p["words"])
    signs = banners(line, p, p["hawkhead"])
    hoods, lenses = [], []
    for k, a, z in p["lamps"]:
        hood, lens = lamp(blocks.side(ring, k)[0], a, z)
        hoods, lenses = hoods + hood, lenses + lens
    ledge = slab(line, p["ledge"]["a"], p["ledge"]["z"], (-0.12, LOW))
    speakers = []
    for s, u, z in p["speakers"]:
        speakers += blocks.box((s - 0.13, s + 0.13), (u - 0.13, u + 0.13), (z - 0.28, z + 0.28))
    b = p["back"]
    behind = blocks.side(ring, 0)[0]
    a0, a1, a2 = b["band"]["a"]  # in two lengths without a face between them
    bands = slab(behind, (a0, a1), b["band"]["z"], (-0.03, LOW))
    bands += slab(behind, (a1, a2), b["band"]["z"], (-0.03, LOW))
    joint = behind.at(a1, 0.0)[0]
    boards = {
        "green": [f for f in bands if any(abs(s - joint) > 1e-6 for s, _, _ in f)],
        "banner": [],
        "black": [],
    }
    for a0, a1 in b["boards"]["a"]:
        z0, z1 = b["boards"]["z"]
        boards["black"] += slab(behind, (a0, a1), (z0, z1), (-0.07, LOW))
        boards["banner"] += slab(
            behind, (a0 + 0.09, a1 - 0.09), (z0 + 0.09, z1 - 0.09), (-0.09, -0.05)
        )
    pieces = [*made.items(), ("white", white + ledge), ("letter", red), ("letter_edge", pale),
              ("lens", lenses), ("black", hoods + speakers + boards["black"]), 
              ("green", boards["green"]), ("banner", boards["banner"])]  # fmt: skip
    return [
        ("", [(k, f) for k, f in pieces if f], []),
        ("_banners", [(k, f) for k, f in signs.items() if f], []),
        ("_net_posts", [("steel", masts(p["masts"]))], []),
    ]
