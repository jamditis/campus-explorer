"""The low house of 1.5 storeys at Montgomery and Spruce Street, drawn by the kit as its look says
it
(looks/2_-3.json), with the one thing that a look cannot say: the clipped gables ("jerkinhead
gable" in the
nomination of the Bloomfield Green district, 1977). UNVERIFIED: how much of the gables the clip takes."""  # noqa: E501

import houses
import looks
from shapely.geometry import Point, Polygon

ID = "1289132308"
KNEE = 0.66  # the clip begins at this share of the way from the eaves to the ridge


class Clipped(houses.Part):
    """A ridge along x whose two ends lean in at the top."""

    def ends(self):
        half = (self.y1 - self.y0) / 2
        return half * KNEE, half * (1 - KNEE)  # in from the eaves, back from the gable

    def z(self, x, y):
        knee, _ = self.ends()
        side = min(y - self.y0, self.y1 - y)
        end = knee + max(min(x - self.x0, self.x1 - x), 0.0)
        return self.low + self.rise * min(side, end)

    def knees(self, a, b):
        knee, _ = self.ends()
        if abs(b[1] - a[1]) < 0.05:
            return []
        ts = sorted((k - a[1]) / (b[1] - a[1]) for k in (self.y0 + knee, self.y1 - knee))
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        (knee, back), mid = self.ends(), (self.y0 + self.y1) / 2
        e, f = (self.x0 + back, mid), (self.x1 - back, mid)
        s0, s1 = self.y0 + knee, self.y1 - knee
        a, b, c, d = (self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)
        return [[a, b, (self.x1, s0), f, e, (self.x0, s0)], [c, d, (self.x0, s1), e, f, (self.x1, s1)],  # noqa: E501
                [(self.x1, s0), (self.x1, s1), f], [(self.x0, s1), (self.x0, s0), e]]  # fmt: skip


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(p.own.HERE if hasattr(p.own, "HERE") else __file__.rsplit("/hand/", 1)[0])[
        ID
    ]
    b = b | {"look": looks.of(b, known)}
    b = looks.shaped(b, known) if "says" not in b else b
    road = p.shape("road")
    home = houses.House(
        m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
    )
    home.main.__class__ = Clipped
    with m.inferred(looks.guessed(b, known).__contains__):
        home.build(p.own.detail(Polygon(b["body"][0][0])))
    if home.doorway:
        p.homes.append((ID, *home.doorway))
    p.fronts += home.fronts
