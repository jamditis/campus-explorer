"""Memorial Auditorium: the front entrance, from the photos (hlo-cefront, Dec. 20, 2026; #555).

Photos (refs, not in git): memorial-auditorium/montclarion-entrance-front-with-marquee-wider-view.jpg (proportions) and
montclarion-entrance-marquee-and-doors.jpg (colour, detail).
Where: the west side. 3DEP LiDAR (NJ_NW6Co_2017) has a low roof at 141.3 m there, in front of the 150.2 m auditorium, behind
the paved court that Esri World Imagery shows; the model had one brick block to 145.6 m.
- A tall plain brick wall; before it a low lobby: two white bands with a strip of windows and white panels between them.
- The lower band is the edge of a canopy with round lights; under it ten glass doors in pale grey frames, and fixed glass.
- The red sign with the curved top, over blank letter boards (the messages on them change).
UNVERIFIED: the court's outline (aerial), the lobby's north side. Needs fronts.py beside it. Tag FMEMF.
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.realpath(sys._getframe().f_code.co_filename))
BLENDER = os.path.normpath(os.path.join(HERE, "..", "..", ".."))  # the shared fronts.py
if BLENDER not in sys.path:
    sys.path.insert(0, BLENDER)
import fronts as fr  # noqa: E402

TAG = "FMEMF"
rect, Frame, Wall = fr.rect, fr.Frame, fr.Wall
if any(o.name.startswith("MEMF_") for o in bpy.data.objects):
    raise SystemExit(f"{TAG} already applied")

BRICK = "WS154_Freeman_cream_brick_endwall_plane_UNVERIFIED"
MATS = dict(
    wall=BRICK, trim=fr.plain("MEMF_white_paint_UNVERIFIED", (0.80, 0.80, 0.78), 0.7), sill="MEMF_white_paint_UNVERIFIED",
    frame=fr.plain("MEMF_frame_pale_grey_UNVERIFIED", (0.47, 0.47, 0.45), 0.55), sign=fr.plain("MEMF_sign_rust_UNVERIFIED", (0.31, 0.095, 0.055), 0.6),
    board=fr.plain("MEMF_letter_board_UNVERIFIED", (0.72, 0.73, 0.70), 0.6), glass=fr.plain("COLEG_glass_bluegrey_UNVERIFIED", (0.10, 0.13, 0.16), 0.15),
    shadow=fr.plain("COLEG_window_backing_bluegrey_UNVERIFIED", (0.035, 0.045, 0.06), 0.6), black=fr.plain("WS339_Lamp_black_UNVERIFIED", (0.02, 0.02, 0.02), 0.4),
    lit=fr.plain("WS339_Lamp_globe_opal_UNVERIFIED", (0.9, 0.9, 0.85), 0.25), roof=fr.plain("LIFEF_roof_membrane_grey_UNVERIFIED", (0.5, 0.49, 0.47), 0.95),
    slab=fr.plain("UE_Cole_step_concrete_UNVERIFIED", (0.55, 0.53, 0.48), 0.9), brick=fr.plain("MEMF_paver_dark_red_UNVERIFIED", (0.23, 0.075, 0.055), 0.9),
)
N_END, S_END = (36.23, 115.11), (32.95, 101.93)  # the lobby's west wall (map outline)
f0, LEN = fr.frame_ab(N_END, S_END)
F = f0.moved(u=LEN / 2)
H = LEN / 2
A, LA = fr.frame_ab((45.05, 113.86), (39.55, 91.22))  # the auditorium's west wall above the lobby
G, BASE, ROOF = 137.62, 136.5, 141.3
SOFFIT, BAND, TOP = 139.98, 140.38, 141.12


def west(c, pad=0.12):
    """In front of the auditorium's tall west wall: the lobby."""
    q = Vector((c.x - A.o.x, c.y - A.o.y, 0))
    return q.dot(A.n) > pad and c.y > 88 and c.y < 115.6


def remove_old():
    n = 0
    for s in ("Memorial Auditorium walls", "Memorial Auditorium roof", "OO_skirt_Memorial Auditorium walls", "OR_base_course_Memorial Auditorium",
              "el coping strips Memorial Auditorium"):
        n += fr.clip(fr.need(s, TAG), lambda c, _n: west(c), [(A.p(0, 0, 0.12), A.n)], lambda c: c.x < 52 and c.y > 86)
    for s in ("Roof_hvac", "Roof_vent", "Roof_parapet", "el roof exhaust fan hoods"):  # what stood on the old, higher roof
        n += fr.clip(fr.need(s, TAG), lambda c, _n: west(c, -0.5) and 31 < c.x < 46.5 and 144.0 < c.z < 149.5 and c.y > 90)
    return n


def lobby(b):
    deep = 1.5
    # canopy edge, strip of windows and panels, top band
    b.box(F, -H - 0.1, H + 0.1, SOFFIT, BAND, 0, 0.35, "trim", "b")
    w = Wall(b, F, rect(-H, BAND, 2 * H, TOP - BAND), "trim")
    k = 2 * H / 6
    for i in (0, 2, 3, 5):
        fr.backed(w, rect(-H + i * k + 0.08, BAND + 0.06, k - 0.16, TOP - BAND - 0.1), 0.06, cols=1, rows=1, border=0.05)
    w.build()
    b.box(F, -H - 0.1, H + 0.1, TOP, 141.46, -0.3, 0.3, "trim", "")
    P = F.p
    b.face([P(-H, SOFFIT, -deep), P(H, SOFFIT, -deep), P(H, SOFFIT, 0.35), P(-H, SOFFIT, 0.35)], "trim")
    for u in (-4.6, -1.55, 1.55, 4.6):
        ring = [P(u + x, SOFFIT - 0.03, -0.6 + y) for x, y in fr.disc(0, 0, 0.2, 8)]
        b.face(ring if (ring[1] - ring[0]).cross(ring[2] - ring[1]).z < 0 else ring[::-1], "lit")
    # ten doors in five pairs, fixed glass each side, all with the same mid rail
    D = F.moved(d=-deep)
    b.quad(D, -H, H, BASE, SOFFIT, 0, "frame")
    door, top = 0.965, SOFFIT - 0.1
    xs = [(-4.825 + i * door, -4.825 + (i + 1) * door, 0.1) for i in range(10)]
    xs += [(-H, -4.9, 0.05), (4.9, H, 0.05)]
    for a, c, s in xs:
        for v0, v1 in ((G + 0.12, G + 0.98), (G + 1.1, top)):
            b.quad(D, a + s, c - s, v0, v1, 0.015, "glass")
    for i in range(10):
        a, c, _s = xs[i]
        x = c - 0.12 if i % 2 == 0 else a + 0.12  # pulls meet in the middle of each pair
        b.box(D, x - 0.05, x + 0.05, G + 0.95, G + 1.3, 0.02, 0.1, "black", "b")
        if i % 2 == 0:
            b.box(D, a - 0.04, a + 0.04, G, SOFFIT, 0, 0.06, "frame", "btd")
    b.box(D, 4.785, 4.865, G, SOFFIT, 0, 0.06, "frame", "btd")
    for s in (-1, 1):
        b.quad(Frame(P(s * H, 0, 0), F.r * -s), *((-deep, 0) if s > 0 else (0, deep)), BASE, SOFFIT, 0, "wall")
        b.box(F, *sorted((s * H, s * (H - 0.35))), BASE, SOFFIT, -0.35, 0, "wall", "td")
    b.face([P(-H, G + 0.13, -deep), P(-H, G + 0.13, 0.05), P(H, G + 0.13, 0.05), P(H, G + 0.13, -deep)], "slab")


def sign(b):
    S = F.moved(d=0.36)
    z = BAND
    n, r, half = 12, 5.2, 2.42
    import math
    a = math.asin(half / r)
    top = [(r * math.sin(t), z + 1.72 - r + r * math.cos(t)) for t in (a - 2 * a * i / n for i in range(n + 1))]
    out = [(-4.0, z), (4.0, z), (4.0, z + 1.1), (half, z + 1.1), *top, (-half, z + 1.1), (-4.0, z + 1.1)]
    b.poly(S, [out], "sign", 0.12)
    b.edge(S, out, 0, 0.12, "sign")
    back = Frame(S.p(0, 0, 0), -S.n)
    b.poly(back, [[(-u, v) for u, v in out][::-1]], "sign")
    for u0, u1, v0, v1 in ((-2.15, 2.15, 0.18, 0.74), (-3.88, -2.55, 0.14, 0.98), (2.55, 3.88, 0.14, 0.98)):
        b.quad(S, u0, u1, z + v0, z + v1, 0.135, "board")
        for k in range(1, 4):  # the rails that hold the letters
            v = v0 + (v1 - v0) * k / 4
            b.quad(S, u0, u1, z + v - 0.008, z + v + 0.008, 0.14, "frame")
    fr.letters(b, S, "MEMORIAL AUDITORIUM", 0, z + 1.3, 0.29, 0.14, "lit", arc=r - 0.42)


def shell(b):
    """The lobby's other sides and roof, and the tall wall behind it brought down to that roof."""
    b.quad(A, -0.02, LA + 0.02, 140.9, 145.7, 0.0, "wall")
    f, ln = fr.frame_ab((45.05, 113.86), N_END)
    b.quad(f, 0, ln, BASE, 141.4, 0, "wall")
    f, ln = fr.frame_ab(S_END, (34.0, 101.7))
    b.quad(f, 0, ln, BASE, 141.4, 0, "wall")
    f, ln = fr.frame_ab((34.0, 101.7), (33.63, 97.92))
    b.quad(f, 0, ln, BASE, 141.4, 0, "wall")
    fr.flat_roof(b, [N_END, S_END, (34.0, 101.7), (33.63, 97.92), (41.0, 89.5), (41.0, 91.2), (45.05, 113.86)], ROOF, "roof")


def court(b):
    """The paved court before the doors, laid on the ground, with two dark brick bands."""
    t = fr.need("Terrain_LiDAR_DTM_1m", TAG)
    near = [c for c in (t.matrix_world @ v.co for v in t.data.vertices) if 8 < c.x < 42 and 92 < c.y < 128]
    if len(near) < 200:
        raise SystemExit(f"{TAG}: only {len(near)} ground points at the court")

    def lay(x, y, up):
        """Over the nearest ground points (a 1 m grid): over the highest by the doors, over their mean by the path."""
        q = sorted(((c.x - x) ** 2 + (c.y - y) ** 2, c.z) for c in near)[:4]
        far = min(max(((Vector((x, y, 0)) - F.o).dot(F.n) - 6) / 6, 0), 1)
        zs = [z for _d, z in q]
        return Vector((x, y, max(zs) * (1 - far) + sum(zs[:3]) / 3 * far + up))

    def strip(d0, d1, up, mat, nu, nd, far=(0.0, 0.0)):
        def at(i, j):
            d = d0 + (d1 - d0) * j / nd
            s = j / nd
            u0, u1 = -H - 0.4 + far[0] * s, H + 0.2 + far[1] * s
            q = F.p(u0 + (u1 - u0) * i / nu, 0, d)
            z = lay(q.x, q.y, up)
            z.z = max(z.z, G - 0.01 - 0.02 * d + up - 0.11) if d < 4 else z.z
            return z
        for j in range(nd):
            for i_ in range(nu):
                b.face([at(i_, j), at(i_, j + 1), at(i_ + 1, j + 1), at(i_ + 1, j)], mat)
        if nd > 1:  # its edge, down into the lawn
            rim = [at(0, j) for j in range(nd + 1)] + [at(i, nd) for i in range(1, nu + 1)] + [at(nu, j) for j in range(nd - 1, -1, -1)]
            for p, q in zip(rim, rim[1:]):
                b.face([p, p - Vector((0, 0, 0.3)), q - Vector((0, 0, 0.3)), q], mat)
    strip(0.0, 17.5, 0.11, "slab", 8, 10, (-2.5, -4.0))
    strip(1.3, 1.75, 0.125, "brick", 8, 1)
    strip(2.5, 2.95, 0.125, "brick", 8, 1)


def main():
    coll = fr.need("Memorial Auditorium walls", TAG).users_collection[0]
    gone, tris = remove_old(), 0
    for name, fn in (("MEMF_lobby_front_UNVERIFIED", lobby), ("MEMF_sign_UNVERIFIED", sign), ("MEMF_lobby_shell_UNVERIFIED", shell),
                     ("MEMF_court_paving_concrete_UNVERIFIED", court)):
        b = fr.Build(name, MATS)
        fn(b)
        b.finish(coll)["evidence"] = "montclarion entrance photos; 3DEP LiDAR 2017; Esri World Imagery"
        tris += b.tris()
    print(f"{TAG} front entrance: -{gone} faces, +{tris} triangles", flush=True)


main()
