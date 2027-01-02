"""The walkers: bodies on one skeleton with one set of clips, as raw numbers for walker_pack.mjs.

  blender --background --python tools/walker/build.py -- ASSETS OUT

ASSETS holds the download that CREDITS.md lists, by the name given there.
"""

import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
from glide import beat, flare, glide, loop
from hawk import hawk
from hawkette import hawkette
from rig import ALL, BONES, JOINT, PARENT, Clips, first_step, ground, local, stride
from screech import JOINTS, SKELETON, clips, screech

CREASE = math.radians(48)
RAYS = 48

# colours as sRGB; UNVERIFIED design choices
PLUMAGE = {
    "bark": "#5d4030",
    "umber": "#452e23",
    "night": "#2b1f1a",
    "rust": "#96593a",
    "tan": "#c39a6e",
    "cream": "#ecdcc0",
    "streak": "#7b4c33",
    "brick": "#a83a22",
    "red": "#b3282d",
    "beak": "#e8b13a",
    "horn": "#2c2a2b",
    "scale": "#dba63a",
    "amber": "#e9a21f",
    "pupil": "#120d0b",
    "snow": "#efe6d5",
    "sand": "#cbb08a",
    "fawn": "#a67c55",
    "ash": "#6f4f38",
    "lemon": "#f2c43c",
}


def linear(hexa):
    out = []
    for i in (1, 3, 5):
        c = int(hexa[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def painted(faces, colours):
    return [(part, linear(colours[m]), pts, ws) for part, m, pts, ws in faces]


def finish(faces, bones=ALL):
    """One mesh: normals smooth but for real edges, and how much sky each corner sees laid into its
    colour. A face: part, colour (or one for each corner), corners, weights, and perhaps
    its corners' normals.
    """
    key = lambda p: (round(p.x, 4), round(p.y, 4), round(p.z, 4))  # noqa: E731
    tris, near = [], {}
    for part, col, pts, ws, *own in faces:
        cols = col if isinstance(col[0], list) else [col] * len(pts)
        for k in range(1, len(pts) - 1):
            t = (pts[0], pts[k], pts[k + 1])
            n = (t[1] - t[0]).cross(t[2] - t[0])
            if n.length < 1e-9:
                continue
            three = (0, k, k + 1)
            ns = [own[0][i] for i in three] if own else (None,) * 3
            tris.append(
                (
                    part,
                    [cols[i] for i in three],
                    t,
                    [ws[i] for i in three],
                    n.normalized(),
                    n.length,
                    ns,
                )
            )
            for p in t:
                near.setdefault((part, key(p)), []).append(len(tris) - 1)
    # Screech's open mouth shows only when they run or jump: it shades nothing
    pts = [p for t in tris if t[0] not in ("mouth", "tongue") for p in t[2]]
    tree = BVHTree.FromPolygons(pts, [(i, i + 1, i + 2) for i in range(0, len(pts), 3)])
    sky = []
    for i in range(RAYS):  # even over the half sphere round +z, more of them near its middle
        a, r = i * 2.399963, ((i + 0.5) / RAYS) ** 0.5

        sky.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r))))
    up, seen = Vector((0, 0, 1)), {}

    def light(p, n):
        k = (key(p), key(n))
        if k not in seen:
            q = up.rotation_difference(n)
            seen[k] = sum(tree.ray_cast(p + n * 0.004, q @ d, 0.35)[0] is None for d in sky) / RAYS
        return seen[k]

    verts, index, out = (
        {},
        [],
        {"position": [], "normal": [], "color": [], "joints": [], "weights": []},
    )
    limit = math.cos(CREASE)
    for part, cols, t, ws, n, _, ns in tris:
        for p, w, col, given in zip(t, ws, cols, ns, strict=True):
            m = given.copy() if given else Vector()
            for i in [] if given else near[(part, key(p))]:
                if tris[i][4].dot(n) > limit:
                    m += tris[i][4] * tris[i][5]
            m = m.normalized() if m.length else n
            # the lid comes out from under the brow when it shuts
            shade = 0.45 + 0.55 * (0.8 if part == "lid" else light(p, m)) ** 0.8
            c = [round(v * shade, 4) for v in col]
            four = sorted(w.items(), key=lambda kv: -kv[1])[:4]
            total = sum(v for _, v in four)
            four = [(bones.index(b), v / total) for b, v in four if v / total > 0.01]
            k = (key(p), tuple(round(v, 2) for v in m), tuple(c), tuple(four))
            if k not in verts:
                verts[k] = len(verts)
                out["position"] += turned(p)
                out["normal"] += turned(m)
                out["color"] += [*c, 1]
                four += [(0, 0)] * (4 - len(four))
                out["joints"] += [b for b, _ in four]
                out["weights"] += [v for _, v in four]
            index.append(verts[k])
    return {**out, "index": index, "triangles": len(index) // 3}


def turned(p):
    """Blender's axes to the viewer's: y up, and the character looks along -z."""
    return [round(-p.x, 5), round(p.z, 5), round(p.y, 5)]


def motion(poses, seconds):
    """A clip for the hawks. A pose: the turns of BONES in the world, where the hips go and, on open
    wings, the turn and the place of each feather bone in its parent's axes."""
    names = BONES + [b for p in poses[:1] for f in p[2:] for b in f]
    turns, moves, drawn = {b: [] for b in names}, [], {b: [] for b in names[len(BONES) :]}
    for turned_, hips, *feathers in poses:
        q, m = local(turned_, hips)
        for b, (turn, out) in (feathers[0] if feathers else {}).items():
            q[b] = turn
            drawn[b] += turned(JOINT[b] - JOINT[PARENT[b]] + Vector(out))
        for b in names:
            t = q[b]
            if (
                turns[b]
                and sum(x * y for x, y in zip(turns[b][-4:], (-t.x, t.z, t.y, t.w), strict=True))
                < 0
            ):
                t = -t
            turns[b] += [round(v, 5) for v in (-t.x, t.z, t.y, t.w)]
        moves += turned(JOINT["hips"] + m)
    drawn = {b: v for b, v in drawn.items() if not b.startswith("fan")}
    return {"seconds": round(seconds, 4), "turns": turns, "hips": moves, "moves": drawn}


def bones_of(parent, joint):
    names = list(parent)
    return [
        {
            "name": b,
            "parent": parent[b] and names.index(parent[b]),
            "at": turned(joint[b] - (joint[parent[b]] if parent[b] else Vector())),
        }
        for b in names
    ]


def own_motion(poses, seconds, cycle):
    """A clip of screech.py: only the bones it turns, and the feet, which hang from the hips and
    move by themselves."""
    names = sorted({b for turns, _, _ in poses for b in turns})
    out = {"seconds": seconds, "turns": {b: [] for b in names}, "hips": [], "moves": {}}
    feet = {
        s: (out["turns"].setdefault(f"foot.{s}", []), out["moves"].setdefault(f"foot.{s}", []))
        for s in "LR"
    }
    for turns, hips, at in poses:
        out["hips"] += turned(JOINTS["hips"] + hips)
        for b in names:
            q = turns.get(b, Quaternion())
            out["turns"][b] += [round(v, 5) for v in (-q.x, q.z, q.y, q.w)]
        for s, (turn, move) in feet.items():
            place, pitch = at[s]
            q = Quaternion((1, 0, 0), math.radians(pitch))
            turn += [round(v, 5) for v in (-q.x, q.z, q.y, q.w)]
            x, y, z = place
            move += turned(JOINTS[f"foot.{s}"] - JOINTS["hips"] - hips + Vector((x, -y, z)))
    return {**out, **({"stride": round(cycle, 3)} if cycle else {})}


def write(out, name, bones, made, mesh):
    print("WALKER", name, mesh["triangles"], "triangles", len(mesh["position"]) // 3, "points")
    (out / f"{name}.json").write_text(json.dumps({"bones": bones, "clips": made, "mesh": mesh}))


def main():
    assets, out = (Path(a) for a in sys.argv[sys.argv.index("--") + 1 :][:2])
    out.mkdir(parents=True, exist_ok=True)
    library, made = Clips(assets / "library.glb"), {}
    for name, source in (("walk", "Walk_Loop"), ("jog", "Jog_Fwd_Loop"), ("sprint", "Sprint_Loop")):
        poses, seconds = library.sample(source, 24, start=first_step(library, source))
        poses = ground(poses, name == "walk")
        made[name] = {**motion(poses, seconds), "stride": round(stride(poses, seconds), 3)}
    turn, _ = library.sample("Idle_Loop", 1)[0][
        0
    ]  # the viewer shows one pose of it: nothing is drawn while nobody moves
    for b in turn:
        if b.split(".")[0] in (
            "thigh",
            "shin",
            "foot",
            "toe",
        ):  # the feet nearer together than a fighter's
            turn[b] = turn[b].slerp(Quaternion(), 0.55)
    made["idle"] = motion(ground([(turn, Vector())] * 2), 1)
    made["air"] = motion(*library.sample("Jump_Loop", 12))
    made["land"] = motion(*library.sample("Jump_Land", 20))
    made["glide"], made["flare"] = motion(loop(glide), 2.4), motion(loop(flare), 0.5)
    made["beat"] = motion(loop(beat, 14), 0.62)
    bodies = {"hawk": painted(hawk(), PLUMAGE), "hawkette": painted(hawkette(), PLUMAGE)}
    for name, faces in bodies.items():
        write(out, name, bones_of(PARENT, JOINT), made, finish(faces))
    parent = {b: up for b, (up, _) in SKELETON.items()}
    write(
        out,
        "screech",
        bones_of(parent, JOINTS),
        {n: own_motion(*c) for n, c in clips().items()},
        finish(screech(), list(SKELETON)),
    )


if __name__ == "__main__":
    main()
