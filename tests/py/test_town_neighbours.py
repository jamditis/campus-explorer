"""The houses round the campus (tools/town/neighbours.py) and where the plan gets them from."""

import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[2]
TOWN = ROOT / "tools/town"


def load():
    """The kit's modules, which import one another by name; blender/scripted has names like them."""
    kit = {p.stem for p in TOWN.glob("*.py")} | {"own"}
    old = {n: sys.modules.pop(n) for n in kit & set(sys.modules)}
    sys.path[:0] = [str(TOWN), str(TOWN / "valleyroad")]
    try:
        return [importlib.import_module(n) for n in ("neighbours", "plan", "own")]
    finally:
        del sys.path[:2]
        for n in kit & set(sys.modules):
            del sys.modules[n]
        sys.modules.update(old)


neighbours, plan, own = load()


def house(name, x, y, **more):
    ring = [[x, y], [x + 10, y], [x + 10, y + 10], [x, y + 10]]
    return dict(id=name, body=[[ring, 5.0]], **more)


class Neighbours(unittest.TestCase):
    def test_kept(self):
        place = SimpleNamespace(OWN={"ours"}, REACH=50.0, ROUTE=[(0, 0), (0, 100)])
        rows = [house("near", 20, 0), house("far", 80, 0), house("ours", 20, 20),
                house("roof", 20, 40, use="roof"), house("campus", 20, 60)]  # fmt: skip
        kept = neighbours.kept(rows, box(15, 55, 40, 80), place)
        self.assertEqual([b["id"] for b in kept], ["near"])

    def test_a_house_is_whole_in_one_tile(self):
        got = neighbours.tiles([house("a", 155, -30), house("b", 148, 5)], 160)
        self.assertEqual({k: [b["id"] for b in v] for k, v in got.items()},
                         {(1, -1): ["a"], (0, 0): ["b"]})  # fmt: skip

    def test_valley_road(self):
        """Each house of the plan has its tile, and no tile is left over from an older plan."""
        place = json.loads((TOWN / "valleyroad/place.json").read_text())
        rows = json.loads((TOWN / "valleyroad/plan.json").read_text())["buildings"]
        rows = neighbours.kept(rows, neighbours.built(), own)
        self.assertGreater(len(rows), 120)
        names = {f"sw_valleyroad_t_{i}_{j}" for i, j in neighbours.tiles(rows, place["square"])}
        main = ROOT / "models/main"
        self.assertEqual(names, {p.stem for p in main.glob("sw_valleyroad_t_*.glb")})
        self.assertEqual(names, {p.stem for p in main.glob("labels/sw_valleyroad_t_*.json")})
        shapes = [Polygon(b["body"][0][0]) for b in rows]
        for i, a in enumerate(shapes):
            for b in shapes[i + 1 :]:
                self.assertLess(a.intersection(b).area, 0.2 * min(a.area, b.area))

    def test_outlines_give_roofs(self):
        """A point of a whole pulse in an outline and over the ground is a roof, and no other."""
        grid = [(x, y) for x in range(0, 40, 2) for y in range(0, 40, 2)]
        soil = [(x, y, 10.0, 2, 1, 1, 0) for x, y in grid]
        more = [(20, 20, 16.0, 1, 1, 1, 0), (20, 21, 30.0, 1, 1, 1, 0), (21, 20, 16.0, 1, 1, 3, 0),
                (21, 21, 11.0, 1, 1, 1, 0), (35, 35, 16.0, 1, 1, 1, 0)]  # fmt: skip
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "st"
            path.mkdir()
            ring = [[15, 15], [25, 15], [25, 25], [15, 25], [15, 15]]
            (path / "structures.json").write_text(json.dumps({"1": {"ring": ring, "use": []}}))
            got = plan.outlined(Path(d), (0, 0), np.array(soil + more, float))
        self.assertEqual(list(got[len(soil) :]), [6, 1, 1, 1, 1])


if __name__ == "__main__":
    unittest.main()
