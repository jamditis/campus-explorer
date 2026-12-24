"""The open entrance porch at the south-east: a flat roof on tall fins with a lattice of skylights,
and the glass front of the lobby behind it. Pure."""

from facade import blocks, ribbons


def roof(plan):
    ring = [tuple(p) for p in plan["ring"]]
    widths = [plan["rim"] if k in plan["sides"] else 0 for k in range(len(ring))]
    foot, top = plan["fascia"]
    made = blocks.shell(ring, foot, top, inset=widths, roof=plan["roof"])
    wall = [f for f in made["wall"] if not _under(f, foot)]
    under = [f for f in made["wall"] if _under(f, foot)]
    return [("wall", wall), ("soffit", under), ("white", made["dark"])]


def _under(ring, z):
    return all(abs(p[2] - z) < 1e-6 for p in ring)


def lattice(plan):
    """The skylights: square panes turned 45 degrees, `pitch` apart, each a body that shows on the
    roof and under it."""
    g, out = plan["lattice"], []
    (s0, u1), r, half = g["corner"], g["pitch"] / 2**0.5, g["pane"] / 2**0.5
    foot, top = plan["fascia"][0] - 0.03, plan["roof"] + g["high"]
    for i in range(g["count"]):
        for j in range(g["count"]):
            for e in (0, 1):
                s, u = s0 + (2 * i + e) * r, u1 - (2 * j + e) * r
                if s - u > g["reach"]:
                    continue
                ring = [(s + half, u), (s, u + half), (s - half, u), (s, u - half)]
                body = blocks.shell(ring, foot, top)
                out += [f for v in body.values() for f in v]
    return out


def fins(plan):
    g, out = plan["fins"], []
    for (s, u), way in g["at"]:
        line = ribbons.Line((s, u), way)
        w = g["wide"] / 2
        out += ribbons.bar(line, (-w, w), (0.012, g["deep"]), (g["foot"], plan["fascia"][0] + 0.02))
    return out


def lobby(plan):
    """The glass front of the lobby under the porch, with the frames of its doors."""
    g, n = plan["lobby"], plan["lobby"]["frame"]
    ring, z = [tuple(p) for p in g["ring"]], (g["floor"], plan["fascia"][0])
    glass = ribbons.core(ring, (g["floor"] - 0.3, z[1] + 0.02), n["back"])
    frames, (k, a0, a1, head) = [], g["doors"]
    for side in g["sides"]:
        line, long = ribbons.side(ring, side)
        for lo, hi in ((0.0, a0), (a1, long)) if side == k else ((0.0, long),):
            frames += ribbons.frames(ring, side, z, n, (lo, hi))
            for h in g["rails"]:
                frames += ribbons.bar(
                    line,
                    (lo + 0.05, hi - 0.05),
                    (n["back"] - n["deep"] - 0.02, n["back"] + 0.02),
                    (h - 0.035, h + 0.035),
                )
    line, _ = ribbons.side(ring, k)
    d = n["back"] - n["deep"] - 0.055, n["back"] + 0.03
    for a in (a0, a1):
        frames += ribbons.bar(line, (a - 0.05, a + 0.05), d, (z[0] - 0.02, z[1] + 0.02))
    frames += ribbons.bar(line, (a0, a1), (d[0] + 0.02, d[1]), (head, head + 0.12))
    frames += ribbons.bar(line, (a0, a1), (d[0] + 0.02, d[1]), (z[1] - n["head"], z[1] + 0.02))
    curb = blocks.shell(ring, g["floor"] - 0.4, g["floor"])
    frames += [f for v in curb.values() for f in v]
    return [("lobby", [f for v in glass.values() for f in v]), ("frame", frames)]


def terrace(plan):
    """The raised floor that the porch and the lobby stand on."""
    made = blocks.shell([tuple(p) for p in plan["terrace"]["ring"]], *plan["terrace"]["z"])
    return [("paving", [f for v in made.values() for f in v])]


def parts(plan):
    return [
        ("_roof", roof(plan), []),
        ("_skylights", [("skylight", lattice(plan))], []),
        ("_fins", [("wall", fins(plan))], []),
        ("_terrace", terrace(plan), []),
        ("_lobby_UNVERIFIED", lobby(plan), []),
    ]
