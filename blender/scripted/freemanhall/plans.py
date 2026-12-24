"""The hall's plan files, for the modules that read one another's numbers."""

import json
from pathlib import Path


def read(name):
    text = (Path(__file__).parent / f"{name}.json").read_text(encoding="utf-8")
    return json.loads(text)["buildings"][0]
