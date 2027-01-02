"""The rooms builder (tools/places/build_rooms.py): room labels and interior volumes for the viewer,
from the scripted interior plans, in the viewer frame (x east, y up, z = -model y)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_rooms  # noqa: E402
from indoors import xy  # noqa: E402

RING = [[0, 0], [20, 0], [20, 10], [0, 10]]


def floor(level, z, ceiling, rooms):
    return dict(
        name=f"T_F{level}",
        level=level,
        floor=z,
        ceiling=ceiling,
        unverified="positions from a sign",
        outline=RING,
        rooms=[dict(number=n, at=at) for n, at in rooms],
    )


PLAN = [
    floor(2, 104.0, 107.0, [("2001", [5, 5])]),
    floor(1, 100.0, 103.6, [("1001", [5, 5]), ("1002", [15, 2])]),
]
PLACES = [
    dict(name="Far Hall", kind="building", x=500, z=500),
    dict(name="Test Hall", kind="building", x=10, z=-5),
]
SHELL = [dict(name="T_main", ring=RING, top=110.5)]


class Build(unittest.TestCase):
    def setUp(self):
        self.out = build_rooms.area("t", PLAN, PLACES, SHELL, short={"Test Hall": "TH"})

    def test_the_volume_is_the_outline_in_the_viewer_frame_with_its_floor_levels(self):
        (vol,) = self.out["volumes"]
        self.assertEqual(vol["id"], "t")
        self.assertEqual(vol["building"], "Test Hall")
        self.assertEqual(vol["short"], "TH")
        self.assertEqual(vol["ring"], [[0, 0], [20, 0], [20, -10], [0, -10]])
        self.assertEqual(vol["levels"], [dict(floor=1, y=100.0), dict(floor=2, y=104.0)])
        self.assertEqual(vol["y0"], 100.0)
        self.assertEqual(vol["ceiling"], 107.0)  # the highest interior ceiling

    def test_closed_blocks_go_with_the_volume_in_the_viewer_frame(self):
        ring = [[2, 2], [5, 2], [5, 6], [2, 6]]
        core = dict(name="T_stair0", kind="stair", ring=ring, z0=100.0, z1=110.0)
        plan = [dict(PLAN[1], blocks=[core]), PLAN[0]]
        (vol,) = build_rooms.area("t", plan, PLACES, SHELL)["volumes"]
        view = [[2, -2], [5, -2], [5, -6], [2, -6]]
        self.assertEqual(vol["blocks"], [dict(ring=view, y0=100.0, y1=110.0)])
        self.assertEqual(self.out["volumes"][0]["blocks"], [])

    def test_a_stair_one_can_climb_is_no_closed_block(self):
        """The viewer puts nobody inside a closed block; sent there, a walker stood on the roof."""
        ring = [[2, 2], [5, 2], [5, 6], [2, 6]]
        core = dict(name="T_stair0", kind="stair", open=True, ring=ring, z0=100.0, z1=110.0)
        (vol,) = build_rooms.area("t", [dict(PLAN[1], blocks=[core])], PLACES, SHELL)["volumes"]
        self.assertEqual(vol["blocks"], [])

    def test_the_volume_reaches_the_top_of_the_shell_that_holds_it(self):
        self.assertEqual(self.out["volumes"][0]["y1"], 110.5)
        alone = build_rooms.area("t", PLAN, PLACES, [])
        # no shell: past the highest ceiling, for the viewer lights only what faces down in a
        # volume's top half metre, and the walls under the ceiling are lit too
        self.assertEqual(alone["volumes"][0]["y1"], 107.0 + build_rooms.LID)

    def test_the_volume_reaches_down_to_the_floor_of_a_hall_with_steps(self):
        hall = dict(kind="auditorium", at=[5, 5], face=0, half_width=3, depth=8)
        plan = [dict(PLAN[1], fitout=[hall]), PLAN[0]]
        (vol,) = build_rooms.area("t", plan, PLACES, SHELL)["volumes"]
        self.assertEqual(vol["y0"], 100.0 + build_rooms.auditorium.BOTTOM)
        self.assertEqual(vol["levels"][0]["y"], 100.0)

    def test_a_visitor_looks_the_long_way_into_their_room_not_through_its_door(self):
        # a room 3 m by 8 m in the corner of the floor, its door in the short wall at the west
        plan = [dict(floor(1, 100.0, 103.6, [("1001", [1.0, 1.5])]), walls=[
            dict(path=[[0, 3], [8, 3], [8, 0]]),
            dict(path=[[0, 0], [0, 3]], openings=[dict(at=[0, 1], to=[0, 2])]),
        ])]  # fmt: skip
        (room,) = build_rooms.area("t", plan, PLACES, SHELL)["rooms"]
        x, z = room["face"]
        self.assertGreater(x - room["x"], 2.5)  # east, the long way
        self.assertLess(abs(z - room["z"]), 1.0)

    def test_rooms_carry_their_floor_level_building_and_unverified_flag(self):
        rooms = {r["name"]: r for r in self.out["rooms"]}
        self.assertEqual(set(rooms), {"1001", "1002", "2001"})
        r = rooms["1002"]
        self.assertEqual((r["x"], r["z"], r["y"], r["floor"]), (15, -2, 100.0, 1))
        self.assertEqual(r["building"], "Test Hall")
        self.assertIs(r["unverified"], True)
        self.assertEqual(rooms["2001"]["y"], 104.0)

    def test_no_place_inside_the_outline_falls_back_to_the_area_name(self):
        out = build_rooms.area("t", PLAN, PLACES[:1], SHELL)
        self.assertEqual(out["volumes"][0]["building"], "t")
        self.assertEqual(out["volumes"][0]["short"], "")

    def test_a_partial_floor_keeps_the_building_name_when_its_marker_is_outside(self):
        plan = [dict(floor, building="Far Hall") for floor in PLAN]
        out = build_rooms.area("t", plan, PLACES[:1], SHELL)
        self.assertEqual(out["volumes"][0]["building"], "Far Hall")
        self.assertEqual({r["building"] for r in out["rooms"]}, {"Far Hall"})

    def test_a_part_of_a_building_has_its_name(self):
        out = build_rooms.area("t_east", PLAN, PLACES, SHELL, part_of="Far Hall")
        self.assertEqual(out["volumes"][0]["building"], "Far Hall")
        self.assertEqual({r["building"] for r in out["rooms"]}, {"Far Hall"})


class Built(unittest.TestCase):
    def test_the_built_file_holds_rooms_inside_their_volumes(self):
        data = build_rooms.build()
        vols = {}
        for v in data["volumes"]:  # a building can have parts with a plan of their own
            vols.setdefault(v["building"], []).append(v)
        self.assertTrue(data["rooms"])
        for r in data["rooms"]:
            around = [
                v for v in vols[r["building"]] if build_rooms.inside(v["ring"], r["x"], r["z"])
            ]
            self.assertTrue(around, r["name"])
            self.assertIn(r["floor"], [lv["floor"] for v in around for lv in v["levels"]])
            self.assertTrue(any(v["y0"] <= r["y"] < v["y1"] for v in around), r["name"])

    def test_no_floor_lies_in_the_dark_where_two_volumes_meet(self):
        """Along a walk from one volume of a building into the next, and up to the inner face of its
        shell, every point takes the interior light (interiorLit in viewer/rooms-math.js); the
        shell's outer face takes none."""
        volumes = build_rooms.build()["volumes"]

        def lit(u, v, z):
            x, y = xy(u, v)
            for o in volumes:
                if o["y0"] - 0.3 <= z <= o["y1"] - 0.5 and build_rooms.inside(o["ring"], x, -y):
                    gap = min(
                        build_rooms.wall([a, b], [(x, -y)])
                        for a, b in zip(o["ring"], o["ring"][1:] + o["ring"][:1], strict=True)
                    )
                    if gap >= (o.get("edge") or 0.2):
                        return True
            return False

        walks = [((-9.0, -19.6), (-7.0, -19.6), z) for z in (136.7, 141.0)]
        walks += [((-7.0, -19.6), (-5.0, -19.6), z) for z in (137.4, 141.7)]  # up the steps
        walks += [((8.5, 28.3), (11.0, 28.3), 137.6), ((21.2, 34.0), (21.2, 58.5), 137.6)]
        walks += [((u, 12.5), (u, 14.5), 137.6) for u in (11.0, 12.35, 17.85, 21.15, 28.7)]
        walks += [((33.0, v), (34.84, v), 139.0) for v in (20.0, 31.0, 34.8)]  # to the shell
        walks += [((30.0, 41.0), (39.74, 41.0), 139.0), ((15.0, 41.0), (4.92, 41.0), 139.0)]
        walks += [((30.0, 41.0), (39.74, 41.0), 142.6)]  # the studio's wall right under its ceiling
        walks += [((-16.0, 30.0), (-4.0, 30.0), 136.7)]  # the Presentation Hall's lowest floor
        for (u0, v0), (u1, v1), z in walks:
            n = round(max(abs(u1 - u0), abs(v1 - v0)) / 0.02)
            for k in range(n + 1):
                u, v = u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * k / n
                self.assertTrue(lit(u, v, z), (round(u, 2), round(v, 2), z))
        for u, v in ((34.99, 31.0), (39.9, 41.0), (4.75, 41.0), (30.0, 58.76), (33.8, 13.53)):
            self.assertFalse(lit(u, v, 139.0), (u, v))

    def test_a_closed_building_has_no_volume_or_rooms_and_its_door_is_outside(self):
        data = build_rooms.build()
        shut = {c["id"]: c for c in data["closed"]}
        self.assertEqual(set(shut), set(build_rooms.layout.closed()))
        names = {c["building"] for c in data["closed"]}
        self.assertFalse(names & {v["building"] for v in data["volumes"]})
        self.assertFalse(names & {r["building"] for r in data["rooms"]})
        for c in data["closed"]:
            x, _, z = c["door"]
            self.assertFalse(build_rooms.inside(c["ring"], x, z), c["id"])


class Exported(unittest.TestCase):
    """An interior plan reaches viewer/rooms.json only once its objects are in the tiles."""

    FLOORS = [dict(name="T_F1"), dict(name="T_F2")]

    def test_any_one_object_of_any_floor_is_enough(self):
        self.assertTrue(build_rooms.exported(self.FLOORS, {"SW_T_F2_slab_UNVERIFIED", "x"}))

    def test_a_plan_without_objects_in_the_tiles_is_left_out(self):
        self.assertFalse(build_rooms.exported(self.FLOORS, {"SW_T_F10_slab", "SW_CCOM_F1_piers"}))

    def test_no_tiles_no_volumes(self):
        import tempfile

        with tempfile.TemporaryDirectory() as empty:
            out = build_rooms.build(tiles=empty)
        # the small rooms have files of their own
        self.assertEqual([v for v in out["volumes"] if not v.get("small")], [])
        self.assertEqual([r for r in out["rooms"] if "map" not in r], [])


if __name__ == "__main__":
    unittest.main()
