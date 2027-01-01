"""The painted lines of the car parks, from the rows that stalls.json holds as numbers."""

import json
import math
from pathlib import Path

WIDE = 0.1  # metres, as a painted line of a stall is
ROWS = json.loads(Path(__file__).with_name("stalls.json").read_text())["rows"]


def lines(row):
    """The outlines of a row's lines."""
    ax, ay, bx, by, n, turn, long = row
    u, v = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    out = []
    for i in range(n):
        x, y = ax + (bx - ax) * i / (n - 1), ay + (by - ay) * i / (n - 1)
        out.append([(round(x + u * a * long / 2 - v * b * WIDE / 2, 3),
                     round(y + v * a * long / 2 + u * b * WIDE / 2, 3))
                    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])  # fmt: skip
    return out


def mend(d):
    """The rows in place of the lines that plan.py lays into a car park without a look at it."""
    d["stall"] = [[ring] for row in ROWS for ring in lines(row)]
