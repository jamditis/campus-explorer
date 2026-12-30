"""The cream gambrel house on Montgomery Street: the kit's house from its look (looks/2_-3.json),
with the posts under its glazed balcony in brick up to the beam (seen in the street, view of 2024).
The kit's `pier` has brick only to the height of a rail. UNVERIFIED: how thick the posts are."""

from pathlib import Path

import houses
import looks
import porches as fore
from shapely.geometry import Point

ID = "s480_-448"
kit_post = fore.post


def brick(house, q, kind, z, top, round_=0.14):
    if kind != "pier":
        return kit_post(house, q, kind, z, top, round_)
    c = house.xy(*q)
    house.m.box(c, house.u, (0.24, 0.24), house.low + z, house.low + top, house.mats["pier"])


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    b = looks.shaped(b, known)
    home = houses.House(m, b, looks.home_mats(b, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    fore.post = brick
    try:
        with m.inferred(looks.guessed(b, known).__contains__):
            home.build(p.own.detail(Point(b["at"])))
    finally:
        fore.post = kit_post
    if home.doorway:
        p.homes.append((ID, *home.doorway))
    p.fronts += home.fronts
