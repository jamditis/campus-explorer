"""Seats of cast concrete at Stone Hall: the wavy benches in the court (their shape: wave.py) and
the round seat wall at the entrance; and the timber rail above the slope north of Bohn Hall."""

import geom
import kit
from stonebohn import wave

SAND = "#c6b7a4"  # pale sandy concrete in the photograph of the court
WHITE = "#dcd9d0"  # the seat wall, bright from the air
BEAM = 0.16  # metres, the timber beam in the drone photograph
POSTS = 2.4  # metres between its posts at most


def _stone(plan, own):
    colour = plan.get("colour", own)
    return kit.mat("plaster", f"cast_stone_{colour[1:]}", kit.srgb(colour), 0.9)


def build_bench(plan, name):
    b = kit.Builder(name)
    verts, faces = wave.sheet(plan)
    cut = len(faces) - wave.rim(plan)
    b.faces(verts, faces[:cut], _stone(plan, SAND), smooth=True)
    for f in faces[cut:]:  # the edge has its own vertices, so it stays crisp
        b.faces([verts[k] for k in f], [(0, 1, 2, 3)], _stone(plan, SAND))
    return [b.finish(weld=0.0, recalc=False)]


def build_seat(plan, name):
    """A wall to sit on along `line` (corners with a radius make true arcs), `thickness` wide, from
    `foot` to `top`."""
    line, half = geom.expand(plan["line"], False), plan["thickness"] / 2
    ring = geom.offset(line, -half) + geom.offset(line, half)[::-1]
    b = kit.Builder(name)
    b.prism(ring, plan["foot"], plan["top"], _stone(plan, WHITE))
    return [b.finish()]


def build_timber_rail(plan, name):
    """A beam on posts along `line`, its top at `top`, the posts down to `foot` in the ground."""
    b, wood = kit.Builder(name), kit.mat("wood", "platform_timber", kit.srgb("#8b7a63"))
    line, top, half = plan["line"], plan["top"], BEAM / 2
    for (x, y), (u, v) in zip(line, line[1:], strict=False):
        b.beam((x, y, top - half), (u, v, top - half), BEAM, BEAM, wood)
    for x, y, _ in geom.resample([tuple(q) for q in line], POSTS):
        b.beam((x, y, plan["foot"]), (x, y, top - BEAM), BEAM * 0.9, BEAM * 0.9, wood)
    return [b.finish()]
