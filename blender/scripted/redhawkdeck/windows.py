"""Windows and doors in Red Hawk Deck's walls as boxes for facade/carved.py. A window has its places
along the wall `at`, its heights `z`, the middles of its `posts` and `rails` and the ranges of
height that are closed `panels`. Pure."""

from itertools import pairwise

BODY = 0.2  # m: how deep a window's own body reaches into the wall


def panes(w, g):
    """What lies between a window's bars: [(a, b, z0, z1, what)], places along the wall. The
    `panes` of a door are single ones, their heights counted from its foot; `pane` is what they are
    made of where it is not dark glass."""
    at, (z0, z1), bar = w["at"], w["z"], g["bar"]

    def lights(ends, stops):
        cuts = [ends[0] + bar / 2, *stops, ends[1] - bar / 2]
        return [(a + bar / 2, b - bar / 2) for a, b in pairwise(cuts)]

    def filled(z):
        return (
            "panel"
            if any(a < sum(z) / 2 < b for a, b in w.get("panels", []))
            else w.get("pane", "glass")
        )

    out = [(a, b, z0 + c, z0 + d, "glass") for a, b, c, d in w.get("panes", [])]
    if "panes" not in w or "sill" in w:
        rows = lights((w.get("sill", z0), z1), w.get("rails", []))
        out += [(*a, *z, filled(z)) for z in rows for a in lights(at, w.get("posts", []))]
    return out


def window(side, w, g):
    """The boxes of a window or a door: its hole, its frame, and in it the panes."""
    at, z, back = w["at"], w["z"], g["back"]
    out = [
        side.box(at, (0.0, back), z, None),
        side.box(at, (back, BODY), z, w.get("frame", "maroon")),
    ]
    for a, b, c, d, what in panes(w, g):
        out.append(side.box((a, b), (0.0, back + g["pane"]), (c, d), None))
        out.append(side.box((a, b), (back + g["pane"], BODY), (c, d), what))
    return out
