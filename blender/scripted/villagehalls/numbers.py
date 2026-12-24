"""The numbers of a design that several buildings share: the plan of a hall names a file of the
folder `design` and gives only what is its own."""

import json
from functools import cache
from pathlib import Path


@cache
def design(name):
    return json.loads((Path(__file__).parent / "design" / f"{name}.json").read_text())
