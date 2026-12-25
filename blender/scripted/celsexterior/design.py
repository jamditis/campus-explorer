"""What repeats on every side of the building, once: the window, the round-headed opening, the base
with its cap and the string course."""

import json
from pathlib import Path

DESIGN = json.loads(Path(__file__).with_name("design.json").read_text())["design"]
