"""The hall's plan files that more than one of its modules reads."""

import json
from pathlib import Path


def _read(name):
    text = (Path(__file__).parent / f"{name}.json").read_text(encoding="utf-8")
    return json.loads(text)["buildings"][0]


WEST, EAST, PORTAL = _read("west"), _read("east"), _read("portal")
