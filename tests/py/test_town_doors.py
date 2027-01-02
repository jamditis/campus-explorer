"""Every front door of a town can be walked to: no post of a porch stands before it, and the steps
lie on its axis (tools/town/houses.py set_doors, porches.py)."""

import importlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

TOWN = Path(__file__).resolve().parents[2] / "tools/town"
NAMES = ("facade", "mesh", "looks", "sides", "porches", "fronts", "houses", "byhand")
sys.path.insert(0, str(TOWN))
try:
    facade, mesh, looks, sides, porches, fronts, houses, byhand = map(
        importlib.import_module, NAMES
    )
finally:
    sys.path.remove(str(TOWN))


def walked(row, known):
    """The house of a plan's row: its doors in the front wall, its posts, its steps, as built."""
    seen = {"posts": [], "steps": [], "doors": []}
    home = houses.House(mesh.Mesh(), row, looks.home_mats(row, known), lambda x, y: row["low"])
    post, steps, row_on = porches.post, porches.steps, houses.House.row_on

    def put_post(house, q, kind, z, top, *_):
        seen["posts"] += [q] if kind != "none" and z < 1 else []
        return post(house, q, kind, z, top)

    def put_steps(house, mid, out, *more):
        seen["steps"].append((mid, out))
        return steps(house, mid, out, *more)

    def put_row(self, p, s, name, floor, t0, length):
        out = row_on(self, p, s, name, floor, t0, length)
        if s == self.head and floor == 1:
            seen["doors"] += [t0 + t for t, kind, _ in out if kind in houses.DOORS]
        return out

    with (
        mock.patch.object(porches, "post", put_post),
        mock.patch.object(porches, "steps", put_steps),
        mock.patch.object(houses.House, "row_on", put_row),
    ):
        home.build(1)
    return home, seen


class DoorsTest(unittest.TestCase):
    def test_each_front_door_of_the_towns_is_free_and_has_its_steps(self):
        for place in ("bloomfield",):  # the town of houses
            folder = TOWN / place
            plan = json.loads((folder / "plan.json").read_text())
            years = folder / "years.json"
            years = json.loads(years.read_text()) if years.exists() else {}
            table, count, houses_ = looks.table(folder), 0, 0
            sys.path[:0] = [str(TOWN), str(folder)]
            try:
                own = set(byhand.owned(byhand.modules(folder)))  # built by a module
            finally:
                del sys.path[:2]
            for b in plan["buildings"]:
                if b["id"] in own:
                    continue
                known = table.get(b["id"])
                row = looks.shaped(b, known, years.get(b["id"]))
                if "parts" not in row:
                    continue
                home, seen = walked(row, known)
                houses_ += 1
                s = home.head
                sign, axis = home.sign(s), 0 if s in "sn" else 1
                posts = [sign * q[axis] for q in seen["posts"]
                         if home.before_front(q)]  # fmt: skip
                steps = [sign * mid[axis] for mid, out in seen["steps"] if out == s]
                with self.subTest(place=place, id=b["id"]):
                    room = home.on_a_wall(0.0, 0.6, home.extent[s]) is not None
                    if all(sides.row_of(home.look, k, 1) == []
                           for k in ("front", "right", "back", "left")):  # fmt: skip
                        continue  # a stack, a pier: nobody goes in
                    yard = [kind for k in ("right", "back", "left")
                            for _, kind, _ in sides.row_of(home.look, k, 1) or []
                            if kind == "glass" or kind in sides.DOORS]  # fmt: skip
                    self.assertTrue(seen["doors"] or yard or home.base < 0.3 or not room, "no door")
                    for t in seen["doors"]:
                        near = min((abs(t - p) for p in posts), default=9)
                        self.assertGreater(near, 0.6, "a post before the door")
                    named = [*home.look.get("porches", []), *home.look.get("decks", [])]
                    if any(type(q.get("steps")) in (int, float) for q in named):
                        continue  # somebody saw where the steps are: not always at the door
                    for t, half in home.groups:
                        if home.base > 0.3 and any(abs(t - d) < half for d in seen["doors"]):
                            count += 1
                            off = min((abs(t - k) for k in steps), default=9)
                            self.assertLess(off, 0.1, "the steps beside the door")
            # most houses of the kit have their door behind steps: the check above has met them
            self.assertGreater(count, 0.4 * houses_)


if __name__ == "__main__":
    unittest.main()
