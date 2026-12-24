"""The outdoor stair from the drive of Dinallo Heights down to the road: flights with landings
between them, a low curb at each side and black rails. Pure; s runs down the stair and u to its
left."""


def parts(plan):
    top, foot = tread_line(plan), plan["foot"]
    w0, w1 = plan["width"]
    concrete = slab([*top, (top[-1][0], foot), (top[0][0], foot)], w0, w1)
    c, line = plan["curb"], plan["curb_line"]
    for a, b in ((w0 - c["wide"], w0 + 0.02), (w1 - 0.02, w1 + c["wide"])):
        section = [*line, (line[-1][0], foot - 0.05), (line[0][0], foot - 0.05)]
        concrete += slab(section, a, b)
    return [("", [("step", concrete)], []), ("_rails", [], rails(plan))]


def tread_line(plan):
    """The profile from the top landing to the foot: each flight gives its first riser's place,
    the depth of its treads, the level above and below it and the count of risers."""
    out = [tuple(plan["start"])]
    for s, tread, high, low, risers in plan["flights"]:
        rise = (high - low) / risers
        for k in range(risers):
            at = s + k * tread
            out += [(at, high - k * rise), (at, high - (k + 1) * rise)]
    return [*out, tuple(plan["end"])]


def slab(section, u0, u1):
    """A closed body with a profile of (s, z), clockwise as seen from its right side."""
    right, left = ([(s, u, z) for s, z in section] for u in (u0, u1))
    n = len(section)
    faces = [right[::-1], left]
    return faces + [[left[i], right[i], right[(i + 1) % n], left[(i + 1) % n]] for i in range(n)]


def rails(plan):
    """At both sides of each flight: a hand rail, a lower rail and three posts."""
    n, out = plan["rail"], []
    for s, tread, high, low, risers in plan["flights"]:
        a, b = s - n["over"], s + (risers - 1) * tread + n["over"]
        for u in (plan["width"][0] - n["off"], plan["width"][1] + n["off"]):
            for h in n["heights"]:
                out.append(("iron", n["radius"], (a, u, high + h), (b, u, low + h)))
            for t in (0.0, 0.5, 1.0):
                z = high + t * (low - high)
                at = a + t * (b - a)
                out.append(("iron", n["radius"], (at, u, z - 0.05), (at, u, z + n["heights"][0])))
    return out
