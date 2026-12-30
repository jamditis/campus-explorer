"""The walkers' skeleton, and how clips and bodies from other rigs come onto it (run inside
Blender).

Every joint stands unturned at rest (arms out to the sides, soles flat), so a clip is only how far
each part turns from
that pose. Blender's axes here: the character looks along -y, its left is +x, z is up, metres.
"""

from math import pi

import bpy
from mathutils import Matrix, Quaternion, Vector

PARENT = {
    "hips": None,
    "spine1": "hips",
    "spine2": "spine1",
    "spine3": "spine2",
    "neck": "spine3",
    "head": "neck",
}
JOINT = {
    "hips": (0, -0.05, 0.93),
    "spine1": (0, -0.05, 1.0),
    "spine2": (0, -0.04, 1.15),
    "spine3": (0, -0.04, 1.33),
    "neck": (0, -0.04, 1.5),
    "head": (0, -0.04, 1.58),
}
for _s, _k in (("L", 1), ("R", -1)):
    for _name, _up, _at in (
        ("shoulder", "spine3", (0.06, -0.05, 1.41)),
        ("arm", "shoulder", (0.15, -0.06, 1.43)),
        ("forearm", "arm", (0.33, -0.06, 1.43)),
        ("hand", "forearm", (0.57, -0.08, 1.43)),
        ("thigh", "hips", (0.12, -0.05, 0.93)),
        ("shin", "thigh", (0.12, -0.075, 0.53)),
        ("foot", "shin", (0.12, -0.035, 0.1)),
        ("toe", "foot", (0.12, -0.18, 0.03)),
    ):
        PARENT[f"{_name}.{_s}"] = (
            _up if _up in PARENT and "." not in _up and _up in ("spine3", "hips") else f"{_up}.{_s}"
        )
        JOINT[f"{_name}.{_s}"] = (_k * _at[0], *_at[1:])
BONES = list(PARENT)
JOINT = {k: Vector(v) for k, v in JOINT.items()}
# a limb whose rest direction differs a little from the other rig's: joint to joint
LIMB = {"arm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot"}

CHEST = Vector((0, -0.04, 1.37))  # where the modular packs have that joint

# the bones of Quaternius's Universal Animation Library
LIBRARY = {
    "hips": "DEF-hips",
    "spine1": "DEF-spine.001",
    "spine2": "DEF-spine.002",
    "spine3": "DEF-spine.003",
    "neck": "DEF-neck",
    "head": "DEF-head",
}
for _s in "LR":
    LIBRARY |= {
        f"shoulder.{_s}": f"DEF-shoulder.{_s}",
        f"arm.{_s}": f"DEF-upper_arm.{_s}",
        f"forearm.{_s}": f"DEF-forearm.{_s}",
        f"hand.{_s}": f"DEF-hand.{_s}",
        f"thigh.{_s}": f"DEF-thigh.{_s}",
        f"shin.{_s}": f"DEF-shin.{_s}",
        f"foot.{_s}": f"DEF-foot.{_s}",
        f"toe.{_s}": f"DEF-toe.{_s}",
    }


def load(path):
    """The armature and the meshes of a .glb in an empty scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for t in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(t)
    return rig, [o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups]


def play(rig, name):
    act = next(a for a in bpy.data.actions if a.name.split("|")[-1] == name)
    rig.animation_data.action = act
    rig.animation_data.action_slot = act.slots[0]
    return act.frame_range[0], act.frame_range[1]


def at(frame):
    bpy.context.scene.frame_set(int(frame), subframe=frame % 1)


class Clips:
    """Clips of the animation library on our skeleton."""

    def __init__(self, path):
        self.rig, _ = load(path)
        self.fps = bpy.context.scene.render.fps
        w = self.rig.matrix_world
        self.rest = {
            b: (w @ self.rig.data.bones[n].matrix_local).to_quaternion() for b, n in LIBRARY.items()
        }
        self.head = {b: w @ self.rig.data.bones[n].head_local for b, n in LIBRARY.items()}
        self.align = {}
        for b in BONES:
            kind, _, side = b.partition(".")
            if kind in LIMB:
                end = f"{LIMB[kind]}.{side}"
                ours, theirs = JOINT[end] - JOINT[b], self.head[end] - self.head[b]
                self.align[b] = ours.rotation_difference(theirs)
            else:
                self.align[b] = Quaternion()

        def leg(j):
            return (j["thigh.L"] - j["shin.L"]).length + (j["shin.L"] - j["foot.L"]).length

        self.scale = leg(JOINT) / leg(self.head)

    def pose(self, frame):
        """Each bone's turn in the world, and how far the hips have moved from rest."""
        at(frame)
        w, bones = self.rig.matrix_world, self.rig.pose.bones
        turn = {
            b: (w @ bones[n].matrix).to_quaternion() @ self.rest[b].inverted() @ self.align[b]
            for b, n in LIBRARY.items()
        }
        moved = (w @ bones[LIBRARY["hips"]].head - self.head["hips"]) * self.scale
        return turn, moved

    def sample(self, name, keys, start=0.0):
        """`keys` + 1 poses of a clip and its seconds; a loop may begin at a share of its cycle."""
        a, b = play(self.rig, name)
        out = []
        for i in range(keys + 1):
            s = i / keys
            if start:
                s = (s + start) % 1
            out.append(self.pose(a + (b - a) * s))
        return out, (b - a) / self.fps


def heads(turn, moved):
    """Where every joint is in a pose."""
    out = {}
    for b in BONES:
        up = PARENT[b]
        out[b] = JOINT[b] + moved if up is None else out[up] + turn[up] @ (JOINT[b] - JOINT[up])
    return out


def ground(poses, always=False):
    """A loop's hips lifted or lowered so that its lowest sole is on the ground: in every pose
    (`always`: a walk has a foot
    down at all times), else in its lowest one."""
    lows = [min(sole(t, m).values()) for t, m in poses]
    return [
        (t, m - Vector((0, 0, low if always else min(lows))))
        for (t, m), low in zip(poses, lows, strict=True)
    ]


def sole(turn, moved):
    """The height of the lowest point of each foot: heel, ball or tip."""
    h, out = heads(turn, moved), {}
    for s in "LR":
        foot, toe = h[f"foot.{s}"], h[f"toe.{s}"]
        heel = foot + turn[f"foot.{s}"] @ Vector((0, 0.05, -0.1))
        ball = toe + turn[f"foot.{s}"] @ Vector((0, 0, -0.03))
        tip = toe + turn[f"toe.{s}"] @ Vector((0, -0.09, -0.03))
        out[s] = min(heel.z, ball.z, tip.z)
    return out


def stride(poses, seconds):
    """Metres of ground one cycle covers: how fast the foot that carries runs back under the body,
    for the whole cycle.
    """
    n, speeds = len(poses) - 1, []
    hs = [(heads(*p), sole(*p)) for p in poses]
    for i in range(n):
        for s in "LR":
            if hs[i][1][s] < 0.025 and hs[i + 1][1][s] < 0.025:
                speeds.append((hs[i + 1][0][f"toe.{s}"].y - hs[i][0][f"toe.{s}"].y) * n)
    speeds.sort()
    return speeds[len(speeds) // 2]


def first_step(clips, name, keys=48):
    """The share of the cycle at which the left foot is farthest ahead: all loops begin there, so
    they mix in step.
    """
    poses, _ = clips.sample(name, keys)
    ahead = [heads(t, m)["foot.L"].y - heads(t, m)["hips"].y for t, m in poses[:-1]]
    return ahead.index(min(ahead)) / keys


def local(turn, moved):
    """A pose as the file has it: each joint's turn in its parent's axes."""
    return {
        b: turn[b] if PARENT[b] is None else turn[PARENT[b]].inverted() @ turn[b] for b in BONES
    }, moved


def body(path, bones, pose_fingers="Run"):
    """The meshes of a character of Quaternius's modular packs at rest on our joints, its fingers
    half closed.

    Returns a list of parts: (object name, material name, corner points, corner weights by bone),
    one entry a face.
    """
    rig, meshes = load(path)
    w = rig.matrix_world
    a, _ = play(rig, pose_fingers)
    at(a)
    turns = {}
    for b in rig.pose.bones:
        if any(k in b.name for k in ("Thumb", "Index", "Middle", "Ring", "Pinky")):
            turns[b.name] = b.matrix_basis.copy()
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.matrix_basis = turns.get(b.name, Matrix())
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    # one of the files has its character elsewhere, looking the other way: by its joints it comes to
    # where the others stand
    chest, foot, toe = (w @ rig.data.bones[n].head_local for n in ("Chest", "Foot.L", "PT.L"))
    spin = Matrix.Rotation(pi if toe.y > foot.y else 0, 4, "Z")
    stand = Matrix.Translation(CHEST - spin @ chest) @ spin
    faces = []
    for o in meshes:
        e = o.evaluated_get(graph)
        m = e.to_mesh()
        put = stand @ e.matrix_world
        names = [g.name for g in o.vertex_groups]
        pts = [put @ v.co for v in m.vertices]
        weights = [
            {names[g.group]: g.weight for g in v.groups if g.weight > 0} for v in o.data.vertices
        ]
        for p in m.polygons:
            mat = o.data.materials[p.material_index].name.split(".")[0]
            faces.append(
                (
                    o.name.split(".")[0],
                    mat,
                    [pts[i].copy() for i in p.vertices],
                    [bones(weights[i], pts[i]) for i in p.vertices],
                )
            )
        e.to_mesh_clear()
    return faces


def modular(weights, p):
    """The weights of the modular packs' bones as weights of ours."""
    out = {}
    for name, w in weights.items():
        stem, _, side = name.partition(".")
        stem = stem.rstrip("0123456789")
        b = {
            "Body": "hips",
            "Hips": "hips",
            "Root": "hips",
            "Abdomen": "spine1",
            "Torso": "spine2",
            "Chest": "spine3",
            "Neck": "neck",
            "Head": "head",
        }.get(stem)
        if b is None:
            s = name.replace("_end", "")[-1]
            b = {
                "Shoulder": "shoulder",
                "UpperArm": "arm",
                "LowerArm": "forearm",
                "UpperLeg": "thigh",
                "LowerLeg": "shin",
                "Foot": "foot",
            }.get(stem, "hand") + f".{s}"
            if stem == "Foot" and p.y < -0.15:
                b = f"toe.{s}"
        out[b] = out.get(b, 0) + w
    return out
