"""Two neighbours on Montgomery Street, the kit's houses from their looks (looks/2_-3.json), with
the posts of their porches in brick up to the beam: the cream gambrel house, under its glazed
balcony (seen in the street, view of 2024), and the dark grey one west of it, at the corner of its
porch (view of 2018), which has a round white vent over its attic window too. The
kit's `pier` has brick only to the height of a rail.
UNVERIFIED: how thick the posts are, how wide the vent is."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
from shapely.geometry import Point

IDS = ("s480_-448", "s467_-451")
VENT = (15.5, 4.5, 9.85, 0.24)  # of s467_-451: its place on the front, its height and radius
kit_post = fore.post


def brick(house, q, kind, z, top, round_=0.14):
    if kind != "pier":
        return kit_post(house, q, kind, z, top, round_)
    c = house.xy(*q)
    house.m.box(c, house.u, (0.24, 0.24), house.low + z, house.low + top, house.mats["pier"])


def build(m, p):
    for b in p.d["buildings"]:
        if b["id"] in IDS:
            one(m, p, b)


def one(m, p, b):
    known, road = looks.table(Path(__file__).parents[1])[b["id"]], p.shape("road")
    b = looks.shaped(b, known)
    home = houses.House(m, b, looks.home_mats(b, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    fore.post = brick
    try:
        with m.inferred(looks.guessed(b, known).__contains__):
            home.build(p.own.detail(Point(b["at"])))
    finally:
        fore.post = kit_post
    if b["id"] == "s467_-451":
        x, y, z, r = VENT
        turn = [math.tau * k / 16 for k in range(16)]
        m.poly([home.pt(x + 0.03, y + r * math.cos(t), z + r * math.sin(t)) for t in turn],
               home.mats["trim"])  # fmt: skip
    if home.doorway:
        p.homes.append((b["id"], *home.doorway))
    p.fronts += home.fronts
