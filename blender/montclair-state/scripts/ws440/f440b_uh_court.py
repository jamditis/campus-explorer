# University Hall, front court (hlo-ceuh, Dec. 19, 2026): the ring walk round the oval lawn,
# the paved court at the
# corner entrance with its planted islands, and brick aprons at the three doors. Plan traced
# from the NJ 2020 ortho;
# brick and planting from public photos. Bed heights and the planting mix are UNVERIFIED.
# The paving lies 2 to 10 cm over the published ground (heights baked below, centimetres over
# 130 m), so it also
# covers the loose pieces of walk the scripted core area has there. Run after uh_exterior.py.
import math
import random

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt


def rows(text):
    return [[int(v) for v in line.split()] for line in text.strip().split("\n")]


COURT = (
    (-174, 162, 3),
    rows("""
763 770 780 793 799 807 814 819 826 835 845 855 864 869 875 880 886 885 872 865 868 883 900
783 801 829 853 858 865 874 877 882 888 892 894 899 899 889 883 881 877 870 866 870 884 902
819 843 874 882 882 891 894 894 899 902 902 900 903 901 889 890 886 871 871 870 872 887 903
842 860 868 867 870 878 884 888 892 894 894 891 888 885 887 913 903 878 878 876 876 890 904
853 863 867 866 868 876 884 891 896 896 895 891 884 880 886 919 907 882 885 881 880 892 907
856 861 864 866 872 882 890 897 901 902 902 897 888 881 879 886 885 886 889 886 884 898 913
862 863 862 869 880 890 898 904 908 912 916 910 898 889 883 885 888 892 896 891 889 908 927
867 866 866 875 889 900 909 915 918 922 926 923 913 902 895 893 895 900 904 897 894 912 934
867 867 869 882 899 910 918 924 928 932 934 934 928 917 909 905 904 907 909 901 897 909 930
870 870 874 889 907 919 928 933 936 940 941 942 940 932 923 919 915 914 915 907 901 911 933
873 874 878 893 912 925 934 939 941 946 948 948 945 939 933 931 927 923 921 912 905 911 932
875 877 881 895 916 928 936 941 945 950 951 949 948 945 940 940 937 930 926 916 908 914 935
874 878 885 896 913 927 934 941 946 951 953 952 950 949 947 948 952 941 929 919 911 916 934
875 882 891 900 911 922 930 937 944 950 954 954 954 954 954 962 984 958 933 922 914 917 932
874 884 896 904 912 921 930 937 946 952 956 957 960 960 961 968 988 964 938 925 915 919 930
872 884 896 904 914 923 931 940 948 955 960 964 967 968 967 968 973 961 941 927 918 921 937
875 887 897 905 914 924 933 941 948 956 962 968 973 975 976 982 987 981 960 935 923 924 940
891 905 913 914 921 931 939 946 952 960 967 974 982 986 987 998 1012 999 979 945 928 926 937
918 932 936 936 946 955 962 968 972 973 979 989 1003 1006 999 1009 1019 1015 999 957 933 \
927 931
962 969 963 974 989 998 1003 1003 1007 1001 1005 1009 1020 1017 1012 1013 1022 1016 1006 \
963 937 929 930
987 1000 1007 1005 1007 1005 1010 1006 1010 1012 1022 1018 1025 1023 1030 1030 1036 1025 \
1014 969 941 931 929
996 1006 1013 1007 1003 1002 1005 1003 1005 1007 1014 1017 1022 1027 1028 1027 1034 1039 \
1008 971 945 935 931
985 997 1007 1004 1003 1002 1004 1003 1004 1007 1013 1014 1017 1027 1024 1020 1024 1035 \
1005 968 947 937 933
"""),
)
EAST = (
    (-123, 270, 3),
    rows("""
957 956 955 951 949 954 966
969 969 970 965 958 960 966
1004 1004 1009 1002 980 970 971
988 992 1003 1014 990 979 978
979 983 1008 1021 992 986 984
987 990 1012 1021 998 989 987
998 1000 1018 1021 1006 997 992
1009 1019 1024 1024 1018 1006 998
1022 1032 1043 1031 1031 1017 1005
1024 1036 1049 1036 1035 1022 1009
"""),
)
NAME = "UH_front_court_ortho_UNVERIFIED"
ANG = math.radians(-3.6727309688)
MATS = {
    "concrete": ("UH_court_concrete_plain", (0.50, 0.46, 0.39), 0.85),
    "brick": ("UH_apron_paver_red", (0.27, 0.105, 0.07), 0.85),
    "curb": ("UH_trim_cream_render_smooth", (0.73, 0.65, 0.51), 0.85),
    "green": ("UH_island_leaves_plain", (0.075, 0.15, 0.03), 1.0),
    "bloom": ("UH_island_flowers_plain", (0.62, 0.17, 0.04), 1.0),
}
ROLE = list(MATS)
V, F, M = [], [], []


def local(u, v):
    c, s = math.cos(ANG), math.sin(ANG)
    return (-124.1 + u * c - v * s, 222.6 + u * s + v * c)


def height(g, x, y):
    (x0, y0, st), rows = g
    i = min(max((x - x0) / st, 0), len(rows[0]) - 1.001)
    j = min(max((y - y0) / st, 0), len(rows) - 1.001)
    a, b, i, j = i % 1, j % 1, int(i), int(j)
    z = (rows[j][i] * (1 - a) + rows[j][i + 1] * a) * (1 - b) + (
        rows[j + 1][i] * (1 - a) + rows[j + 1][i + 1] * a
    ) * b
    return 130 + z / 100


def add(mat, pts, up=True):
    i = len(V)
    q = [Vector(p) for p in pts]
    if up and (q[1] - q[0]).cross(q[2] - q[0]).z < 0:
        pts = pts[::-1]
    V.extend(pts)
    F.append(tuple(range(i, i + len(pts))))
    M.append(ROLE.index(mat))


def inside(x, y, loop):
    c = False
    for i in range(len(loop)):
        (x0, y0), (x1, y1) = loop[i - 1], loop[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def smooth(pts, n=4):
    """Closed curve through the traced points."""
    out = []
    for i in range(len(pts)):
        p = [Vector(pts[(i + k) % len(pts)]) for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p[1]
                        + (p[2] - p[0]) * t
                        + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t
                        + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t**3
                    )
                )
            )
    return out


def ellipse(cx, cy, rx, ry, n):
    return [
        (cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def drape(mat, g, loops, keep, lift=0.0, st=3.0):
    """Every triangle whose middle passes keep(), with the height grid's own lines as edges."""
    pts, edges = [], []
    for loop in loops:
        i = len(pts)
        pts += [Vector(p) for p in loop]
        edges += [(i + k, i + (k + 1) % len(loop)) for k in range(len(loop))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    (x0, y0, _), _ = g
    for i in range(math.ceil((min(xs) - x0) / st), math.floor((max(xs) - x0) / st) + 1):
        for j in range(math.ceil((min(ys) - y0) / st), math.floor((max(ys) - y0) / st) + 1):
            x, y = x0 + i * st, y0 + j * st
            if keep(x, y):
                pts.append(Vector((x, y)))
    vs, _, fs, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-4)
    used = {}
    for f in fs:
        x, y = sum(vs[i].x for i in f) / len(f), sum(vs[i].y for i in f) / len(f)
        if keep(x, y):
            add(mat, [(vs[i].x, vs[i].y, height(g, vs[i].x, vs[i].y) + lift) for i in f])
            for k in range(len(f)):
                e = (f[k], f[(k + 1) % len(f)])
                used[tuple(sorted(e))] = used.get(tuple(sorted(e)), 0) + 1
    for (a, b), n in used.items():  # a short skirt closes the open edges
        if n == 1:
            q = [(vs[i].x, vs[i].y, height(g, vs[i].x, vs[i].y) + lift) for i in (a, b)]
            add(mat, [q[0], q[1], (*q[1][:2], q[1][2] - 0.25), (*q[0][:2], q[0][2] - 0.25)], False)


CURB = 0.24


def tuft(x, y, z, r, h, turn, flower):
    """Clump of nine arching leaves, seen from both sides."""
    q = [turn + math.pi / 4.5 * i for i in range(9)]
    for i, a in enumerate(q):
        s, t = math.cos(a), math.sin(a)
        k, w = (1, 0.82, 1.12)[i % 3], 0.075

        def p(d, e, up):
            return (x + s * d - t * e, y + t * d + s * e, z + up)  # noqa: B023

        leaf = [
            p(0.04, -0.03, -0.08),
            p(0.45 * r, -w, h * k),
            p(r * 1.15, 0, h * 0.55 * k),
            p(0.45 * r, w, h * k),
            p(0.04, 0.03, -0.08),
        ]
        add("green", leaf, False)
        add("green", leaf[::-1], False)
    if flower:
        for i in (0, 2, 4):
            a = q[i]
            s, zz = r * 0.75, z + h * 1.12
            px, py = x + s * math.cos(a), y + s * math.sin(a)
            add(
                "bloom",
                [
                    (px - 0.07, py - 0.06, zz),
                    (px + 0.08, py - 0.05, zz - 0.03),
                    (px, py + 0.09, zz + 0.02),
                ],
            )
            add(
                "bloom",
                [(px - 0.08, py, zz - 0.09), (px + 0.08, py, zz - 0.09), (px, py, zz + 0.04)],
                False,
            )
            add(
                "bloom",
                [(px + 0.08, py, zz - 0.09), (px - 0.08, py, zz - 0.09), (px, py, zz + 0.04)],
                False,
            )


def island(g, loop, rise=0.16):
    """Planted island: cream curb, a low mound and tufts of daylily leaves with some flowers."""
    cx, cy = sum(p[0] for p in loop) / len(loop), sum(p[1] for p in loop) / len(loop)

    def inset(d):
        out = []
        for i in range(len(loop)):
            a, b, c = Vector(loop[i - 1]), Vector(loop[i]), Vector(loop[(i + 1) % len(loop)])
            t = (c - a).normalized()
            n = Vector((-t.y, t.x))
            if n.dot(Vector((cx, cy)) - b) < 0:
                n = -n
            out.append(tuple(b + n * d))
        return out

    a, b, c = loop, inset(0.22), inset(0.75)
    top = [height(g, *p) + CURB for p in a]
    for i in range(len(a)):
        j = (i + 1) % len(a)
        add(
            "curb",
            [(*a[i], top[i] - 0.4), (*a[j], top[j] - 0.4), (*a[j], top[j]), (*a[i], top[i])],
            False,
        )
        add("curb", [(*a[i], top[i]), (*a[j], top[j]), (*b[j], top[j]), (*b[i], top[i])])
        add(
            "green",
            [
                (*b[i], top[i] - 0.03),
                (*b[j], top[j] - 0.03),
                (*c[j], top[j] + rise),
                (*c[i], top[i] + rise),
            ],
        )
    vs, _, fs, *_ = delaunay_2d_cdt(
        [Vector(p) for p in c], [(i, (i + 1) % len(c)) for i in range(len(c))], [], 1, 1e-4
    )
    for f in fs:
        add("green", [(vs[i].x, vs[i].y, height(g, vs[i].x, vs[i].y) + CURB + rise) for i in f])
    rnd = random.Random(12)
    inner, seen = inset(0.6), []
    xs, ys = [p[0] for p in loop], [p[1] for p in loop]
    for _ in range(2500):
        x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        if inside(x, y, inner) and all((x - p) ** 2 + (y - q) ** 2 > 0.68**2 for p, q in seen):
            seen.append((x, y))
            z = height(g, x, y) + CURB + rise * 0.8
            tuft(
                x,
                y,
                z,
                rnd.uniform(0.5, 0.72),
                rnd.uniform(0.3, 0.5),
                rnd.uniform(0, 1),
                rnd.random() < 0.22,
            )


oval = ellipse(-147.0, 188.4, 20.5, 18.5, 64)
ring = ellipse(-147.0, 188.4, 23.7, 21.7, 64)
court = [
    (-139.5, 208.0),
    (-136.8, 209.3),
    (-135.2, 210.6),
    (-134.3, 212.6),
    (-134.1, 216),
    (-133.7, 219.2),
    local(-11.0, -2.6),
    local(1.6, -2.6),
    local(5.2, -0.5),
    (-113.5, 220.9),
    (-114.35, 209.5),
    (-114.7, 204.6),
    (-117.4, 204.4),
    (-119.2, 203.0),
    (-120.5, 200.8),
    (-120.1, 197.5),
    (-121.4, 195.0),
    (-121.8, 186.0),
    (-122.6, 182.5),
    (-122.8, 175.0),
    (-121.2, 169.0),
    (-120.8, 165.8),
    (-128.8, 165.8),
    (-131.5, 168.3),
    (-134.6, 170.6),
]
inner = [(-137.0, 187.0)]  # closes the court's outline inside the oval, which is cut out
bed_a = smooth(
    [
        (-128.6, 219.0),
        (-129.0, 215.0),
        (-127.8, 211.4),
        (-125.2, 209.2),
        (-122.7, 208.7),
        (-120.3, 209.8),
        (-118.6, 212.4),
        (-118.0, 216.0),
        (-118.2, 219.4),
        (-120.6, 220.4),
        (-124.5, 219.9),
    ],
    3,
)
bed_b = smooth(
    [
        (-125.2, 198.1),
        (-123.7, 201.2),
        (-123.4, 203.4),
        (-124.6, 205.2),
        (-126.4, 205.4),
        (-128.2, 204.3),
        (-128.6, 202.4),
        (-127.6, 200.2),
    ],
    3,
)
bed_c = smooth(
    [
        (-126.8, 176.2),
        (-125.9, 173.6),
        (-125.8, 170.8),
        (-127.2, 169.2),
        (-129.2, 169.0),
        (-130.6, 170.4),
        (-130.6, 172.4),
        (-129.0, 174.5),
    ],
    3,
)
beds = (bed_a, bed_b, bed_c)
outline = court + inner


def paved(x, y):
    return (
        (inside(x, y, ring) or inside(x, y, outline))
        and not inside(x, y, oval)
        and not any(inside(x, y, b) for b in beds)
    )


drape("concrete", COURT, [oval, ring, outline, *beds], paved)
for b in beds:
    island(COURT, b)
# brick aprons, up to the walls (the paving runs in under the plinths)
front = [
    local(*p)
    for p in (
        (-12.6, -2.6),
        (-12.6, 0.8),
        (-2.0, 0.8),
        (-0.8, 2.0),
        (-0.8, 12.6),
        (2.2, 12.6),
        (5.4, 8.6),
        (5.2, -0.5),
        (1.6, -2.6),
    )
]
drape("brick", COURT, [front], lambda x, y: inside(x, y, front), 0.012)
walk = [local(5.4, 8.6), local(5.2, -0.5), (-113.5, 220.9), (-112.8, 230.0)]
drape("concrete", COURT, [walk], lambda x, y: inside(x, y, walk))
side = [
    local(*p)
    for p in ((2.5, 53.2), (2.5, 67.2), (6.5, 67.2), (9.4, 65.0), (9.4, 56.0), (6.5, 53.2))
]
drape("brick", EAST, [side], lambda x, y: inside(x, y, side), 0.012)

if bpy.data.objects.get(NAME):
    raise SystemExit("FUH3 already applied: " + NAME)
me = bpy.data.meshes.new(NAME)
centre = Vector((-135.0, 195.0, 139.0))
me.from_pydata([Vector(p) - centre for p in V], [], F)
for name, rgb, rough in MATS.values():
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
    me.materials.append(m)
me.polygons.foreach_set("material_index", M)
me.validate()
ob = bpy.data.objects.new(NAME, me)
ob.matrix_world = Matrix.Translation(centre)
bpy.context.scene.collection.objects.link(ob)
me.calc_loop_triangles()
print(
    "FUH3 University Hall front court:",
    len(me.loop_triangles),
    "triangles,",
    len(me.materials),
    "materials",
)
