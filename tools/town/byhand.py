"""The hand-made buildings of a place: one module each in the place's folder `hand/`, found there by
its name alone. A module has `ID` (or `IDS`) of the buildings it draws, `build(m, p)`, and if the
plan's outline is not the ground it covers, `footprint()`. It may have `plaza()` (its walks),
`green()` (where the plan's ground beside it is lawn) and `sheets()` (where it lays a thin sheet, as
a drive, over the ground)."""

import importlib.util
import sys
from pathlib import Path

from shapely.ops import unary_union


def modules(folder):
    """The modules of a place, by their names in order."""
    out = []
    for path in sorted((Path(folder) / "hand").glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"hand_{path.stem}", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        out.append(module)
    return out


def ids(module):
    return set(getattr(module, "IDS", ())) | ({module.ID} if hasattr(module, "ID") else set())


def owned(found):
    """{building: its module}; two modules for one building are a mistake."""
    out = {}
    for module in found:
        for k in ids(module):
            if k in out:
                raise ValueError(f"{k}: both {out[k].__name__} and {module.__name__} draw it")
            out[k] = module
    return out


def shapes(found, name):
    """What the modules' `plaza`, `green` or `sheets` cover together."""
    return unary_union([getattr(q, name)() for q in found if hasattr(q, name)])
