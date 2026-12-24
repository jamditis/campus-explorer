"""The wide concrete stair from the gate down to the concourse, in two flights with a landing.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the gate's front, u down the stair.
"""

from facade.mass import extruded


def profile(p):
    """The stair's section from the top edge down, [(u, z, what the face to the next point is
    made of), ...], and the slope under it."""
    u, z = p["head"]
    tread, rise, out = p["tread"], p["rise"], [(u, z, "step")]
    for flight, risers in enumerate(p["risers"]):
        for i in range(risers):
            z -= rise
            out.append((u, z, "step"))
            last = i == risers - 1
            if last and flight == len(p["risers"]) - 1:
                break
            if last:  # the landing, with a light edge before the next riser
                out.append((u + p["landing"] - p["nosing"], z, "nosing"))
                u += p["landing"]
            else:
                u += tread
            out.append((u, z, "step"))
    return out


def body(p):
    top = profile(p)
    foot = p["foot"]
    first, last = top[0], top[-1]
    under = [(last[0] + p["toe"], last[1] - 0.0, "step"), (last[0] + p["toe"], foot, "step"),
             (last[0] - 1.0, foot, "step"), (first[0] - p["back"], first[1] - 0.5, "step"),
             (first[0] - p["back"], first[1], "step")]  # fmt: skip
    ring = [*top, *under][::-1]
    kinds = [ring[(i + 1) % len(ring)][2] for i in range(len(ring))]
    sides, ends = extruded([(u, z) for u, z, _ in ring], tuple(p["s"]))
    made = {"step": list(ends), "nosing": []}
    for face, kind in zip(sides, kinds, strict=True):
        made[kind].append(face)
    return made


def rails(p):
    """Each rail follows its flight's slope and ends in a level hoop at the top."""
    rods, r = [], p["rail"]
    n = r["count"]
    for k in range(n):
        s = r["s"][0] + (r["s"][1] - r["s"][0]) * k / (n - 1)
        for u0, z0, u1, z1 in r["flights"]:
            top, slope = r["top"], (z1 - z0) / (u1 - u0)

            def on(u, h=0.0, u0=u0, z0=z0, slope=slope, s=s):
                return s, u, z0 + (u - u0) * slope + h

            a, b = on(u0, top), on(u1, top)
            back = u0 - r["hoop"]
            path = [(s, u0, a[2] - 0.32), (s, back + 0.05, a[2] - 0.32), (s, back, a[2] - 0.27),
                    (s, back, a[2] - 0.05), (s, back + 0.05, a[2]), a, b]  # fmt: skip
            rods += [("black", r["r"], p0, p1) for p0, p1 in zip(path, path[1:], strict=False)]
            for u in (u0, (u0 + u1) / 2, u1 - 0.02):
                rods.append(("post", r["r"], on(u, -0.25), on(u, top)))
    return rods


def curbs(p):
    """A low curb along each side, from the head to past the foot: it holds the beds, which lie a
    little lower than the steps, and closes the ground's opening."""
    c, (s0, s1), out = p["curb"], p["s"], []
    section = [tuple(q) for q in [*c["top"], *c["foot"]]][::-1]
    for s in ((s0 - c["wide"], s0 + 0.02), (s1 - 0.02, s1 + c["wide"])):
        sides, ends = extruded(section, s)
        out += [*sides, *ends]
    return out


def parts(p):
    made = body(p)
    return [
        ("", [("step", made["step"]), ("nosing", made["nosing"])], rails(p)),
        ("_curbs_UNVERIFIED", [("curb", curbs(p))], []),
    ]
