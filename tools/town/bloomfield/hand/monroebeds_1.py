"""What stands before five houses of Monroe Place and Beach Street, and a look cannot say: clipped
bushes, a cone, a weeping bush, flowers at a porch, two beds of ivy, and before the apartment house
two hedges and a sign board. The houses of IDS are the kit's own, from their looks (looks/1_0.json).
Seen in the street, October 2026 (Beach Street in a view of 2025). UNVERIFIED: the sizes, how many
there are and their exact places."""

import json
from pathlib import Path

import garden
import houses
import looks
from shapely.geometry import Point

IDS = {"1202455755", "1289161148", "1289161151", "1289161154", "1289161164"}
FLATS = "1202455756"
FRAME = ((262.59, 24.14), (0.9966, -0.0827))  # of FLATS: its left front corner, along its front
# places are x, y in the building's own frame (`at`, `turn` of the plan)
BUSHES = {  # at, radius, height
    "1202455755": [((x, -0.9), 0.5, 0.85) for x in (1.3, 2.9, 9.6, 11.2)],
    "1289161151": [((3.0, -1.7), 0.95, 1.7), ((3.0, -1.7), 1.25, 1.1)],  # the weeping one
}
CONES = {"1289161154": [((12.4, 1.2), 0.6, 2.9)]}
FLOWERS = {"1289161148": [(9.2 + 0.45 * k, -0.35) for k in range(11)]}
BEDS = {"1289161164": [((x, 22.4), (x, 33.0), 3.2, 0.09) for x in (2.9, 8.8)]}  # of ivy
HEDGES = {FLATS: [((0.3, -1.3), (11.8, -1.3), 0.7, 0.9), ((20.4, -1.3), (31.8, -1.3), 0.7, 0.9)]}
SIGN = (13.6, -0.6)
RED = ("leaf", "flower_b5484a", "#b5484a")
WHITE, POST = looks.paint("#e9e7df"), looks.paint("#3a3b3a")


def build(m, p):
    here = {b["id"]: b for b in p.d["buildings"]}
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for key in sorted(IDS & here.keys()):
        house(m, p, here[key], table[key], years.get(key), road)
    with m.inferred():
        for key in sorted((BUSHES | CONES | FLOWERS | BEDS | HEDGES).keys() & here.keys()):
            stand(m, p.z, key, here[key])


def house(m, p, b, known, year, road):
    """The kit's house as its look says it."""
    b = looks.shaped(b, known, year)
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts


def stand(m, ground, key, b):
    (ox, oy), (ux, uy) = FRAME if key == FLATS else (b["at"], b["turn"])

    def spot(q):
        return ox + ux * q[0] - uy * q[1], oy + uy * q[0] + ux * q[1]

    for q, r, high in BUSHES.get(key, ()):
        garden.bush(m, spot(q), ground(*spot(q)), r, high)
    for q, r, high in CONES.get(key, ()):
        garden.cypress(m, spot(q), ground(*spot(q)), r, high, garden.BODY)
    for k, q in enumerate(FLOWERS.get(key, ())):
        garden.bush(
            m,
            spot(q),
            ground(*spot(q)),
            *((0.17, 0.52, RED) if k % 3 == 1 else (0.3, 0.45, garden.BODY)),
        )
    for a, c, wide, high in (*BEDS.get(key, ()), *HEDGES.get(key, ())):
        garden.hedge(m, spot(a), spot(c), ground, wide, high)
    if key == FLATS:
        z = ground(*spot(SIGN))
        for x in (-0.75, 0.75):
            m.box(spot((SIGN[0] + x, SIGN[1])), (ux, uy), (0.05, 0.05), z - 0.2, z + 1.5, POST)
        m.box(spot(SIGN), (ux, uy), (0.7, 0.03), z + 0.7, z + 1.45, WHITE, bottom=True)
