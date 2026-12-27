"""Small flat patches on the ground: a visitor must be able to tell what each one is for.

Scans and air photos show many pale squares that nobody could name, and drawn as bare slabs they
look like stray tiles. So a patch of unknown use stays out of the plans, and a slab that carries
something is drawn together with it. This rule is the agent's own choice (UNVERIFIED)."""

import glob
import json
import math
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLANS = os.path.join(HERE, "..", "..", "blender", "scripted", "*", "*.json")
UNKNOWN = re.compile(
    r"^(what (it|they) (is|are|covers|closes)\b(?! (paved|made))|its use\b|a pale pad|perhaps\b"
    r"|that it is a concrete slab|flat pale)"
)
PAVED = {"concrete", "concrete_worn", "pavers", "brick_pavers", "asphalt", "flagstone"}


def area(ring):
    n = len(ring)
    return (
        abs(
            sum(
                ring[i][0] * ring[(i + 1) % n][1] - ring[(i + 1) % n][0] * ring[i][1]
                for i in range(n)
            )
        )
        / 2
    )


def middle(ring):
    return tuple(sum(p[i] for p in ring) / len(ring) for i in (0, 1))


def plans():
    for f in sorted(glob.glob(PLANS)):
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and os.path.basename(f) != "interior.json":
            yield os.path.relpath(f, os.path.join(HERE, "..", "..", "blender", "scripted")), data


class GroundPatches(unittest.TestCase):
    def test_no_bare_slab_of_unknown_use_is_drawn(self):
        """Small means under 5 m2: larger ones are yards and floors whose paving is in doubt."""
        found = []
        for f, data in plans():
            things = [p["at"] for p in data.get("points") or [] if p.get("at")]
            for s in data.get("surfaces") or []:
                why = s.get("unverified")
                small = isinstance(s.get("ring"), list) and area(s["ring"]) < 5
                if not (
                    small and s["kind"] in PAVED and isinstance(why, str) and UNKNOWN.match(why)
                ):
                    continue
                bare = min((math.dist(middle(s["ring"]), t) for t in things), default=99) > 1
                if bare and "level" not in s:  # a level of its own: the floor of a pit in walls
                    found.append((f, s["name"], why))
        self.assertEqual(found, [])

    def test_no_pale_cover_of_unknown_use_is_drawn(self):
        found = []
        for f, data in plans():
            for p in data.get("points") or []:
                why, tone = p.get("unverified"), (p.get("colour") or "#000000").lstrip("#")
                pale = sum(int(tone[i : i + 2], 16) for i in (0, 2, 4)) / 3 > 150
                if (
                    p.get("kind") == "cover"
                    and pale
                    and isinstance(why, str)
                    and UNKNOWN.match(why)
                ):
                    found.append((f, p["name"], why))
        self.assertEqual(found, [])

    def test_every_slab_of_a_game_table_has_its_table(self):
        with open(
            PLANS.replace("*", "quads", 1).replace("*.json", "calcia_quad.json"), encoding="utf-8"
        ) as fh:
            data = json.load(fh)
        tables = [p["at"] for p in data["points"] if p["kind"] == "game_table"]
        slabs = [s for s in data["surfaces"] if s["name"].startswith("ca slab of game table")]
        self.assertEqual((len(slabs), len(tables)), (5, 5))
        for s in slabs:
            self.assertLess(min(math.dist(middle(s["ring"]), t) for t in tables), 0.2, s["name"])


if __name__ == "__main__":
    unittest.main()
