"""The painted lines of the car parks, from the rows that stalls.json holds as numbers."""

import json
import math
from pathlib import Path

WIDE = 0.1  # metres, as a painted line of a stall is
TWO = 7.0  # metres: a longer line has a car at each end, nose to nose
ROWS = json.loads(Path(__file__).with_name("stalls.json").read_text())["rows"]


def lines(row):
    """The outlines of a row's lines, one for each car's length."""
    ax, ay, bx, by, n, turn, long = row
    u, v = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ends = [(-long / 2, 0), (0, long / 2)] if long > TWO else [(-long / 2, long / 2)]
    out = []
    for i in range(n):
        x, y = ax + (bx - ax) * i / (n - 1), ay + (by - ay) * i / (n - 1)
        for a, b in ends:
            spots = ((a, -WIDE / 2), (b, -WIDE / 2), (b, WIDE / 2), (a, WIDE / 2))
            out.append([(round(x + u * s - v * t, 3), round(y + v * s + u * t, 3))
                        for s, t in spots])  # fmt: skip
    return out


def mend(d):
    """The rows in place of the lines that plan.py lays into a car park without a look at it."""
    d["stall"] = [[ring] for row in ROWS for ring in lines(row)]
