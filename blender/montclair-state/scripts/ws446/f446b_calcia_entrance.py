"""CHAIN: Calcia Hall's entrance, where four window slots stood in front of the wall as black boxes (#557).

The short wall at (-98.3, 217.9) faces the paved pad south of the hall. Its four slots were built on the wrong side of the
wall. They go, the wall is closed in the hall's brick, and the entrance of the photo montclarion-entrance-doors.jpg
stands there: white double doors with side lights between two red metal gates, folded open. The photo does not show which
door this is: the place follows the pad and the mapped path that end here, and it is UNVERIFIED.
"""

import sys
from pathlib import Path

import bmesh
import bpy

CA_DIR = next(
    p
    for p in (
        Path("/workspace/nj-scenes/montclair-state/scripts/ws440"),
        Path(bpy.path.abspath("//scripts/ws440")),
    )
    if (p / "fronts.py").exists()
)
sys.path.insert(0, str(CA_DIR))
import fronts  # noqa: E402

CA_BRICK = "QB_Calcia_brick_no_shader_windows_UNVERIFIED"
CA_WHITE = "Arcade_door_frame_white_ck"
CA_RED = "MSU_red_panel"
CA_BRONZE = "PE_Dickson_coping_dark_bronze_UNVERIFIED"
CA_GLASS = "North_Feliciano_glass_dark"
CA_DARK = "VC_Freeman_glass_backplane_dark_UNVERIFIED"  # behind a pane: the viewer's glass is see-through
ca_gone = []
for ca_n in (
    "PR_Calcia_slot_surrounds_UNVERIFIED",
    "PS_Calcia_slot_reveals_glass_UNVERIFIED",
    "PT_Calcia_slot_glazing_UNVERIFIED",
):
    ca_o = bpy.data.objects.get(ca_n)
    if ca_o is None:
        raise SystemExit(f"FCALCIA missing {ca_n}")
    ca_bm = bmesh.new()
    ca_bm.from_mesh(ca_o.data)
    ca_hit = []
    for ca_f in ca_bm.faces:
        ca_c = ca_o.matrix_world @ ca_f.calc_center_median()
        if -98.75 < ca_c.x < -97.2 and 216.7 < ca_c.y < 220.25:
            ca_hit.append(ca_f)
    if not ca_hit:
        raise SystemExit(f"FCALCIA {ca_n}: no faces at the pad")
    ca_gone.append(len(ca_hit))
    bmesh.ops.delete(ca_bm, geom=ca_hit, context="FACES")
    ca_bm.to_mesh(ca_o.data)
    ca_bm.free()

def ca_pane(F, u0, u1, v0, v1, d):
    ca_b.quad(F, u0, u1, v0, v1, d, CA_DARK)
    ca_b.quad(F, u0, u1, v0, v1, d + 0.01, CA_GLASS)


ca_b = fronts.Build("WS446_Calcia_entrance_UNVERIFIED")
ca_F = fronts.Frame((-98.42, 215.53, 139.30), (1.0, -0.06))  # u runs north along the wall, 4.78 m
ca_b.quad(ca_F, 0, 4.78, -0.7, 8.1, 0.02, CA_BRICK)
for ca_u in (0.9, 3.0):  # the upper windows, flat
    ca_b.quad(ca_F, ca_u - 0.07, ca_u + 0.97, 5.1, 8.0, 0.04, CA_BRONZE)
    for ca_v0, ca_v1 in ((5.17, 5.95), (6.02, 7.93)):
        ca_pane(ca_F, ca_u, ca_u + 0.9, ca_v0, ca_v1, 0.06)
# the doors: a white frame, two leaves with two panes each, side lights, a transom
CA_U0, CA_W, CA_S = 1.1, 1.9, 0.38
ca_b.box(ca_F, CA_U0, CA_U0 + CA_W + 2 * CA_S, 0, 2.75, 0.02, 0.12, CA_WHITE, "bd")
for ca_i in range(2):
    ca_a = CA_U0 + CA_S + ca_i * CA_W / 2
    for ca_v0, ca_v1 in ((0.25, 1.0), (1.15, 2.08)):
        ca_pane(ca_F, ca_a + 0.13, ca_a + CA_W / 2 - 0.13, ca_v0, ca_v1, 0.14)
    ca_x = ca_a + (CA_W / 2 - 0.10 if ca_i == 0 else 0.06)
    ca_b.box(ca_F, ca_x, ca_x + 0.04, 0.85, 1.35, 0.14, 0.20, "LA_push_bar_satin_aluminium", "b")
for ca_a in (CA_U0, CA_U0 + CA_S + CA_W):
    ca_pane(ca_F, ca_a + 0.07, ca_a + CA_S - 0.07, 0.25, 2.08, 0.14)
ca_pane(ca_F, CA_U0 + 0.08, CA_U0 + CA_W + 2 * CA_S - 0.08, 2.28, 2.67, 0.14)
for ca_a in (CA_U0 - 0.22, CA_U0 + CA_W + 2 * CA_S + 0.10):  # the folded gates and their posts
    ca_b.box(ca_F, ca_a, ca_a + 0.12, 0.06, 2.7, 0.02, 1.15, CA_RED, "b")
    ca_b.box(ca_F, ca_a - 0.03, ca_a + 0.15, 0, 2.8, 1.15, 1.30, "CELS_maroon_frame_plain_UNVERIFIED")
ca_ob = ca_b.finish(bpy.data.objects["PR_Calcia_slot_surrounds_UNVERIFIED"].users_collection[0])
ca_ob.data.uv_layers[0].name = "facade"  # the brick material reads this map
print(f"FCALCIA removed {ca_gone} faces, entrance {ca_b.tris()} triangles")
