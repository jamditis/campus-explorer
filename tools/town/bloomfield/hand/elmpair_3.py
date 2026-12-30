"""Two houses that the plan holds in one outline, on Elm Street at the corner of Church Street
East: the
brick one from its look (looks/1_1.json) and, north of it, the lower one with the gambrel roof that
the
nomination of 1977 names, from the look below. Seen in the street in October 2026: the white wall,
the dark roof and the one dormer of the lower house, the garage between the two. UNVERIFIED: the
rest of the lower house, as its look says."""

from pathlib import Path

import houses
import looks

ID = "s243_216"
SECOND = {
    "front": "w", "wall": ["siding", "#eceae3"], "trim": "#f1efe6", "shutters": "#3c4a55", "door": "#3c4a55",  # noqa: E501
    "garage": "#e8e5db", "roof": "#3f4144", "panes": [3, 2, 1, 1], "returns": True,
    "parts": [[23, 33, 5.5, 14, "gambrel_x", 3.0, 1.0], [18, 23, 5.8, 13, "ridge_x", 2.6, 0.35],
              [24.5, 33, 2, 5.5, "shed_n", 2.6, 0.12]],
    "chimneys": [[32.5, 9.75, 8.3]],
    "windows": {"front": {"1": [[0.1, "pair"], [0.335, "door", {"light": 0.4}], [0.57, "pair"],
                                [0.83, "garage", {"w": 2.6}]]},
                "left": {"1": [[0.4, "sash"], [0.75, "sash"]], "attic": [[0.545,
                "sash"], [0.78, "sash"]]},
                "right": {"1": [], "attic": [[0.55, "small", {"sill": 0.9}]]}, "back": {"1": 4}},
    "dormers": [{"side": "front", "at": 0.335, "wide": 1.5, "high": 1.45, "back": 0.8,
                 "windows": 1}],
    "porches": [{"kind": "stoop", "at": 0.335, "hood": True, "roof": "gable", "wide": 2.1,
    "deep": 1.3}],
    "src": ["seen in the street, October 2026"],
    "unverified": ["trim", "shutters", "door", "garage", "panes", "returns", "chimneys", "windows", "porches"],  # noqa: E501
}  # fmt: skip


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    h = houses.House(m, b, looks.home_mats(b, looks.table(Path(__file__).parent.parent)[ID]), p.z)
    h.build(2)
    if h.doorway:  # the walk to its door, as for the kit's houses
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    raw = {
        k: v
        for k, v in b.items()
        if k not in ("says", "usual", "given", "bay", "storeys", "chimneys")
    }
    second = looks.shaped(raw, SECOND, 1933)
    h = houses.House(m, second, looks.home_mats(second, SECOND), p.z)
    h.build(2)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
