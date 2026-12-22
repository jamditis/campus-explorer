"""CHAIN: Stone Hall's windows, roof edge and entrances. The model had blank tan brick boxes (#557).

Photos (refs stone-hall: msu-street-front-with-pergola-patio-1, msu-aerial-of-stone-hall-wing, commons-entrance-with-
stone-hall-lettering, montclarion-stone-hall-before-and-after-renovation-2): white painted brick, dark red window
ribbons on both floors at each end of the long wing, small windows between them, a dark red roof edge, the glazed main
entrance in the inner corner of the two one-storey blocks on the street, and the hall's name beside it. The walls are the
LiDAR and OSM ones and stay. Window places, sizes and heights are read from the photos and UNVERIFIED. Exterior only.
Windows are flat panels on the wall: about 18 triangles each.
"""

import math
import sys
from pathlib import Path

import bpy

ST_DIR = next(
    p
    for p in (
        Path("/workspace/nj-scenes/montclair-state/scripts/ws440"),
        Path(bpy.path.abspath("//scripts/ws440")),
    )
    if (p / "fronts.py").exists()
)
sys.path.insert(0, str(ST_DIR))
import fronts  # noqa: E402

ST_WALLS = ("TI_Stone_Hall_313028565_lower_UNVERIFIED", "TI_Stone_Hall_313028565_upper0_UNVERIFIED")
ST_RED = "CELS_maroon_frame_plain_UNVERIFIED"
ST_WHITE = "North_Feliciano_stucco_white"
ST_GLASS = "North_Feliciano_glass_dark"
for st_n in ST_WALLS:
    if st_n not in bpy.data.objects:
        raise SystemExit(f"FSTONE missing {st_n}")
    st_me = bpy.data.objects[st_n].data
    if st_me.materials[0].name != "TR_Stone_brick_detail_UNVERIFIED":
        raise SystemExit(f"FSTONE {st_n}: unexpected wall material")
    st_me.materials[0] = bpy.data.materials[ST_WHITE]

for st_n in ("TQ_Stone_fascia_lower_UNVERIFIED", "TQ_Stone_fascia_upper0_UNVERIFIED"):  # the roof edge
    bpy.data.objects[st_n].data.materials[0] = bpy.data.materials[ST_RED]
bpy.data.objects.remove(bpy.data.objects["TR_Stone_window_sills_UNVERIFIED"], do_unlink=True)

st_b = fronts.Build("WS446_Stone_Hall_windows_entrance_UNVERIFIED")


def st_wall(a, b, z):
    """The wall from a to b, left to right as seen from outside: its frame and length."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    return fronts.Frame((*a, z), (dy, -dx)), math.hypot(dx, dy)


def st_window(F, u, v, w, h, cols, rows=(0.36,)):
    st_b.quad(F, u - 0.08, u + w + 0.08, v - 0.08, v + h + 0.08, 0.09, ST_RED)
    cuts = [0, *rows, 1]
    for i in range(cols):
        for lo, hi in zip(cuts, cuts[1:], strict=False):
            st_b.quad(F, u + i * w / cols + 0.04, u + (i + 1) * w / cols - 0.04, v + lo * h + 0.04, v + hi * h - 0.04, 0.12, ST_GLASS)


def st_doors(F, u, w, h, leaves, transom, side):
    """Glazed doors on the wall: a red frame 12 cm proud, tall panes, a transom and one side light."""
    total, top = w + side, h + transom
    st_b.box(F, u, u + total, 0, top, 0, 0.10, ST_RED, "bd")
    n = leaves
    for i in range(n):
        a, c = u + i * w / n, u + (i + 1) * w / n
        for lo, hi in ((0.28, 0.98), (1.10, h - 0.12)):
            st_b.quad(F, a + 0.12, c - 0.12, lo, hi, 0.12, ST_GLASS)
        x = c - 0.10 if i % 2 == 0 else a + 0.06
        st_b.box(F, x, x + 0.04, 0.9, 1.35, 0.12, 0.18, "LA_push_bar_satin_aluminium", "b")
    if side:
        st_b.quad(F, u + w + 0.07, u + total - 0.07, 0.28, h - 0.12, 0.12, ST_GLASS)
    for i in range(3):
        st_b.quad(F, u + 0.07 + i * (total - 0.07) / 3, u + (i + 1) * (total - 0.07) / 3, h + 0.04, top - 0.08, 0.12, ST_GLASS)


# the outside walls: the lower blocks and the upper floor
ST_LOW = [
    ((167.4, 302.5), (151.8, 266.8)), ((178.2, 297.8), (167.4, 302.5)), ((162.3, 261.5), (178.2, 297.8)),
    ((151.0, 285.8), (143.2, 289.1)), ((143.2, 289.1), (137.2, 275.4)), ((137.2, 275.4), (140.6, 274.0)),
    ((140.6, 274.0), (135.6, 262.5)), ((135.6, 262.5), (144.2, 258.8)), ((144.2, 258.8), (139.9, 248.8)),
    ((139.9, 248.8), (143.4, 247.2)), ((143.4, 247.2), (130.1, 216.7)), ((130.1, 216.7), (141.3, 211.9)),
    ((141.3, 211.9), (157.9, 250.0)), ((144.2, 270.1), (151.0, 285.8)),
]
ST_UP = [
    ((165.7, 297.7), (152.1, 266.7)), ((151.2, 266.6), (143.1, 247.8)), ((143.8, 247.1), (131.6, 219.1)),
    ((163.4, 265.0), (177.2, 296.6)), ((142.2, 215.0), (153.7, 241.4)), ((173.3, 299.5), (169.3, 301.3)),
    ((135.1, 215.0), (142.2, 215.0)),
]
# the long wing, street side: two ribbons at each end, small windows between
for st_z, st_segs in ((137.55, ST_LOW), (141.1, ST_UP)):
    st_up = st_segs is ST_UP
    st_F, st_L = st_wall(*(st_segs[0]), st_z)
    for st_u in (1.0, 10.6):
        st_window(st_F, st_u, 0, 8.4, 1.35, 4)
    for st_u in (21.5, 25.5) if st_up else (21.5, 25.5, 29.5, 33.5):
        st_window(st_F, st_u, 0.2, 1.7, 1.1, 1)
    st_F, st_L = st_wall(*(ST_UP[2] if st_up else ST_LOW[10]), st_z)
    st_window(st_F, st_L - 9.4, 0, 8.4, 1.35, 4)
    for st_u in (3.0, 7.5, 12.0, 16.5):
        st_window(st_F, st_u, 0.2, 1.7, 1.1, 1)
st_F, st_L = st_wall(*ST_UP[1], 141.1)
st_window(st_F, 1.0, 0, st_L - 2.0, 1.35, 8)
# the end walls: one small window a floor
st_F, st_L = st_wall(*ST_LOW[1], 137.55)
st_window(st_F, st_L - 2.6, 0.1, 1.0, 1.25, 1)
st_F, st_L = st_wall(*ST_LOW[11], 137.55)
st_window(st_F, 1.6, 0.1, 1.0, 1.25, 1)

# the street blocks
st_F, st_L = st_wall(*ST_LOW[4], 137.5)
for st_u in (1.2, 4.6, 8.0, 11.4):
    st_window(st_F, st_u, 0, 1.9, 1.4, 1)
st_F, st_L = st_wall(*ST_LOW[3], 137.5)
for st_u in (1.2, 4.4):
    st_window(st_F, st_u, 0, 1.4, 1.35, 1)
st_F, st_L = st_wall(*ST_LOW[5], 138.1)
st_window(st_F, 0.3, 0, st_L - 0.6, 1.5, 3)
st_F, st_L = st_wall(*ST_LOW[8], 137.6)
st_window(st_F, 1.5, 0, st_L - 3.0, 1.4, 4)
st_F, st_L = st_wall(*ST_LOW[6], 136.28)
st_doors(st_F, 0.15, 1.95, 2.25, 2, 0.95, 0.95)  # the main entrance
st_window(st_F, st_L - 3.4, 1.0, 2.5, 1.8, 2)
st_F, st_L = st_wall(*ST_LOW[7], 136.28)
st_doors(st_F, 1.2, 1.0, 2.2, 1, 0.35, 0)  # the south door
# a flat roof over the corner, from the north block to the door wall
st_F, st_L = st_wall(*ST_LOW[6], 0)
st_b.box(st_F, 0, 3.4, 139.75, 140.12, 0, 3.5, ST_WHITE, "bl")

st_col = bpy.data.objects[ST_WALLS[0]].users_collection[0]
st_ob = st_b.finish(st_col)


def st_letters(name, F, u, v, size):
    text = bpy.data.curves.new(name, "FONT")
    text.body, text.size, text.resolution_u, text.align_x = "STONE HALL", size, 3, "LEFT"
    ob = bpy.data.objects.new(name, text)
    st_col.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob, do_unlink=True)
    for vert in me.vertices:
        vert.co = F.p(u + vert.co.x, v + vert.co.y, 0.08)
    me.materials.clear()
    me.materials.append(bpy.data.materials["OI_Schmitt_lettering_dark_bronze"])
    me.name = name
    st_col.objects.link(bpy.data.objects.new(name, me))
    return len(me.polygons)


st_F, st_L = st_wall(*ST_LOW[6], 136.28)
st_k = st_letters("WS446_Stone_Hall_name_street_UNVERIFIED", st_F, 4.4, 2.55, 0.62)
st_F, st_L = st_wall(*ST_LOW[3], 136.4)
st_k += st_letters("WS446_Stone_Hall_name_north_UNVERIFIED", st_F, 2.0, 3.0, 0.5)
print(f"FSTONE windows and doors {st_b.tris()} triangles, letters {st_k} faces")
