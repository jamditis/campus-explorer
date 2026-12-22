"""CHAIN: the Kasser Theater's entrance: a glass vestibule with double doors in the arcade's second arch (#557).

Photos: collegetour-4059-facade-name-arcade (the vestibule, its light metal frame, the doors and pulls). The arch had a
window like the others. The vestibule's depth and the leaves' sizes are UNVERIFIED.
"""

import sys

import bpy

sys.path.insert(0, "/workspace/nj-scenes/montclair-state/scripts/ws440")
import fronts  # noqa: E402

KD_FRAME = "SPR_door_frame_silver"
KD_GLASS = "North_Feliciano_glass_dark"
KD_DARK = "VC_Freeman_glass_backplane_dark_UNVERIFIED"  # behind a pane: the viewer's glass is see-through
KD_PULL = "LA_push_bar_satin_aluminium"
KD_W, KD_H, KD_D, KD_DOOR = 3.4, 2.86, 1.0, 1.9  # width over the window, height, depth, both leaves

def kd_pane(F, u0, u1, v0, v1, d):
    kd_b.quad(F, u0, u1, v0, v1, d, KD_DARK)
    kd_b.quad(F, u0, u1, v0, v1, d + 0.01, KD_GLASS)


kd_b = fronts.Build("WS446_Kasser_entrance_vestibule_UNVERIFIED")
kd_wall = fronts.Frame((-186.63, -39.87, 131.8), (1.0, 0.025))  # u runs north along the wall behind the arcade
kd_b.box(kd_wall, 0, KD_W, 0, KD_H, 0, KD_D, KD_FRAME, "bd")
kd_side = (KD_W - KD_DOOR) / 2
for kd_i in range(2):  # the leaves, one pane each, and their pulls
    kd_a = kd_side + kd_i * KD_DOOR / 2
    kd_pane(kd_wall, kd_a + 0.09, kd_a + KD_DOOR / 2 - 0.09, 0.24, 2.06, KD_D + 0.015)
    kd_x = kd_a + (KD_DOOR / 2 - 0.07 if kd_i == 0 else 0.03)
    kd_b.box(kd_wall, kd_x, kd_x + 0.04, 0.85, 1.45, KD_D + 0.015, KD_D + 0.09, KD_PULL, "b")
for kd_a in (0.0, kd_side + KD_DOOR):  # side lights, floor to transom
    kd_pane(kd_wall, kd_a + 0.07, kd_a + kd_side - 0.07, 0.12, 2.06, KD_D + 0.015)
for kd_a, kd_e in ((0.07, kd_side - 0.07), (kd_side + 0.09, KD_W - kd_side - 0.09), (KD_W - kd_side + 0.07, KD_W - 0.07)):
    kd_pane(kd_wall, kd_a, kd_e, 2.2, KD_H - 0.08, KD_D + 0.015)
for kd_o, kd_n in (((0.0, 0.0), -1), ((KD_W, KD_D), 1)):  # the two glass ends; u runs to the reader's right
    kd_p = kd_wall.p(kd_o[0], 0, kd_o[1])
    kd_end = fronts.Frame(tuple(kd_p), tuple((kd_wall.r * kd_n)[:2]))
    for kd_v0, kd_v1 in ((0.12, 2.06), (2.2, KD_H - 0.08)):
        kd_pane(kd_end, 0.07, KD_D - 0.07, kd_v0, kd_v1, 0.015)
kd_b.finish(bpy.data.objects["Alexander Kasser Theater roof (LiDAR)"].users_collection[0])
print(f"FKASSER vestibule {kd_b.tris()} triangles")
