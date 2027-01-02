"""The low shops on Bloomfield Avenue with a double billboard on a steel frame on the roof (street
photographs of August 2018). The shops are the kit's, as their look says them (looks/-2_-1.json);
the scan gives the board's place and height. The posters stay blank: nobody read them. One red
sign of three boards runs over the right-hand openings (photographs of 2018; seen in the street,
October 2026), a dark, a steel-grey and a bright blue door stand between the windows (seen in the
street, October 2026). The rear part of the roof is black (seen from above in Google Earth, by eye,
December 2026).
UNVERIFIED: the frame's bars, the size and words of the three boards, the two scrolls under the
left end of the cornice."""

from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1238417712"
REAR = [(-208.6, -59.5), (-212.9, -52.3), (-216.6, -54.5), (-212.4, -61.7)]  # of the roof
SPLIT, FOOT, DEEP = 0.585, 1.35, 3.2  # the left poster's share; the boards over the roof; the frame


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    known = looks.table(Path(__file__).parents[1])[ID]
    b = all_[ID] | {"look": looks.of(all_[ID], known), "body": all_[ID]["body"][:1]}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    ring, top = all_[ID]["body"][1]
    roof = b["body"][0][1] - known.get("parapet", 0.6)
    a, c = ring[0], ring[3]  # its front edge, from the left end seen from the street
    mats = {"iron": looks.paint("#4b4e50", "metal"), "back": looks.paint("#8f9496", "metal"),
            "trim": looks.paint("#d8d8d2", "metal"), "left": looks.paint("#cfd0cb", "metal"),
            "right": looks.paint("#3f6f9c", "metal")}  # fmt: skip
    w = Wall(m, a, c, mats)
    z, cut = roof + FOOT, w.len * SPLIT
    for s0, s1, mat, ink in (
        (0.0, cut - 0.04, "left", "right"),
        (cut + 0.04, w.len, "right", "trim"),
    ):
        w.slab(s0, s1, z, top, 0.0, "back", under=True, back=-0.25)
        w.flat(s0, s1, z, top, "trim", 0.01)
        w.flat(s0 + 0.12, s1 - 0.12, z + 0.12, top - 0.12, mat, 0.02)
        w.mats["worn"] = looks.paint(looks.mixed(mats[mat][2], mats[ink][2], 0.12), "metal")
        letters.worn(w, s0 + 0.2, s1 - 0.2, z + 0.3, top - 0.3, 0.035)
    with m.inferred():
        w.slab(0, w.len, z - 0.35, z - 0.28, 0.55, "iron", under=True)  # the walk before the boards
        n = 6
        for k in range(n):
            s = 0.4 + (w.len - 0.8) * k / (n - 1)
            w.slab(s - 0.06, s + 0.06, roof, top - 0.3, -0.25, "iron", back=-0.37)
            line = [w.at(s, roof, -DEEP), w.at(s, roof + 0.14, -DEEP),
                    w.at(s, top - 0.5, -0.37), w.at(s, top - 0.64, -0.37)]  # fmt: skip
            m.poly(line, mats["iron"])
            m.poly(line[::-1], mats["iron"])
        for h in (z + 0.4, top - 0.8):
            w.slab(0, w.len, h, h + 0.1, -0.25, "iron", back=-0.33)
    m.poly([(*q, roof + 0.02) for q in REAR], looks.paint("#3a3b3c"))
    front(m, b["body"][0][0], b["low"], known)


def front(m, ring, low, known):
    """The rental shop's long sign, its two doors in colours of their own, and the
    scrolls at the left end of the cornice."""
    mats = {"back": looks.paint("#2b3350", "metal"), "red": looks.paint("#a63a38", "metal"),
            "ink": looks.paint("#f2f0ea", "metal"), "scroll": looks.paint("#b9b8b1")}  # fmt: skip
    w = Wall(m, ring[5], ring[0], mats)
    colours = iter(("#2e2c2b", "#9ba0a1", "#2368c4"))
    for at, kind, *more in known["windows"]["front"]["1"]:
        if kind == "door":
            w.mats["leaf"] = looks.paint(next(colours), "metal")
            foot = 0.95 if more else 2.1  # a door with glass keeps it over its foot
            for q in ((-0.49, 0.49, 0, foot), (-0.49, -0.34, foot, 2.1), (0.34, 0.49, foot, 2.1),
                      (-0.34, 0.34, 1.95, 2.1)):  # fmt: skip
                if q[3] > q[2]:
                    w.flat(w.len * at + q[0], w.len * at + q[1], low + q[2], low + q[3], "leaf",
                           -0.12)  # fmt: skip
    with m.inferred():
        end = w.len - 0.55 - 0.14  # clear of the pier at the corner
        z, cuts = low + 2.95, [w.len * 0.6 + (end - w.len * 0.6) * k for k in (0, 0.32, 0.67, 1)]
        w.slab(cuts[0] - 0.06, cuts[-1] + 0.06, z - 0.05, z + 0.75, 0.14, "back")
        for k, (a, c) in enumerate(zip(cuts, cuts[1:], strict=False)):
            more = 0.08 if k == 1 else 0.0  # the middle board is the larger one
            w.slab(a + 0.02, c - 0.02, z - more, z + 0.7 + more, 0.18 + more, "red")
        letters.write(w, "RENTAL", 0.32, (cuts[2] + cuts[3]) / 2, z + 0.19, "ink", 0.195)
        for s in (0.2, 0.55):
            for k, out in enumerate((0.36, 0.3, 0.2, 0.13, 0.17)):
                w.slab(s - 0.13, s + 0.13, low + 3.88 - 0.24 * (k + 1), low + 3.88 - 0.24 * k, out,
                       "scroll")  # fmt: skip
