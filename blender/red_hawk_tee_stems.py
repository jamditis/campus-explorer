"""Remove exact internal partitions from the Red Hawk Deck's concrete tee stems.

Use a copy of the source release. The script refuses unfamiliar mesh topology
and never overwrites a Blender file.

    blender -b MAIN.blend --python-exit-code 1 --python blender/red_hawk_tee_stems.py -- OUT.blend
"""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import bmesh
import bpy


def compact_tee_stems(obj):
    """Keep the existing oriented surface and only weld exact internal seams."""
    mesh = obj.data
    if (
        obj.type != "MESH" or mesh.users != 1 or obj.modifiers or mesh.shape_keys
        or mesh.has_custom_normals or mesh.uv_layers or obj.vertex_groups
        or any(
            not a.is_internal and a.name not in {"position", "sharp_face"}
            for a in mesh.attributes
        )
        or [slot.name for slot in obj.material_slots] != ["ex_painted_soffit"]
    ):
        raise RuntimeError("The tee-stem mesh has unsupported data; nothing was saved")
    if (len(mesh.vertices), len(mesh.edges), len(mesh.polygons)) != (95880, 144016, 71176):
        raise RuntimeError("The tee-stem mesh differs from the verified release")

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    verts = set(bm.verts)
    component = {}
    eligible = {}
    while verts:
        first = verts.pop()
        stack = [first]
        connected = {first}
        while stack:
            for edge in stack.pop().link_edges:
                for vert in edge.verts:
                    if vert in verts:
                        verts.remove(vert)
                        connected.add(vert)
                        stack.append(vert)
        component.update(dict.fromkeys(connected, first))
        faces = {face for vert in connected for face in vert.link_faces}
        edges = {edge for vert in connected for edge in vert.link_edges}
        if len(connected) != 8 or len(faces) != 6 or len(edges) != 12:
            continue
        if any(not edge.is_manifold or not edge.is_contiguous for edge in edges):
            continue
        center = sum((v.co for v in connected), first.co * 0) / len(connected)
        seed = next(iter(faces))
        direction = 1 if (center - seed.calc_center_median()).dot(seed.normal) > 0 else -1
        if not all(
            len(face.verts) == 4
            and direction * (center - face.verts[0].co).dot(face.normal) > 1e-5
            and all(
                direction * (v.co - face.verts[0].co).dot(face.normal) > -1e-4
                for v in connected
            )
            for face in faces
        ):
            continue
        eligible[first] = direction
    groups = defaultdict(list)
    def key(face):
        return tuple(sorted(tuple(v.co) for v in face.verts))
    for face in bm.faces:
        groups[key(face)].append(face)
    removed = set()
    weld = {}
    def rep(vert):
        while vert in weld:
            vert = weld[vert]
        return vert
    for pair in groups.values():
        if len(pair) != 2:
            continue
        a, b = pair
        ra, rb = component[a.verts[0]], component[b.verts[0]]
        if (
            ra == rb or ra not in eligible or rb not in eligible
            or eligible[ra] != eligible[rb] or a.normal.dot(b.normal) > -0.99999
        ):
            continue
        if a.material_index != b.material_index or a.smooth != b.smooth:
            continue
        av = {tuple(v.co): v for v in a.verts}
        for vert in b.verts:
            left, right = rep(av[tuple(vert.co)]), rep(vert)
            if left != right:
                weld[right] = left
        removed.update(pair)
    if len(removed) != 19878:
        raise RuntimeError(f"Expected 19,878 internal quads, found {len(removed)}")
    def signature(face):
        ring = tuple(tuple(v.co) for v in face.verts)
        return min(ring[i:] + ring[:i] for i in range(len(ring))), face.material_index, face.smooth
    expected = Counter(signature(f) for f in bm.faces if f not in removed)
    before = (len(bm.verts), len(bm.edges), len(bm.faces))
    boundary = Counter(sum(1 for f in edge.link_faces) for edge in bm.edges if not edge.is_manifold)
    bmesh.ops.delete(bm, geom=list(removed), context="FACES_ONLY")
    bmesh.ops.weld_verts(bm, targetmap={v:rep(v) for v in weld})
    after = (len(bm.verts), len(bm.edges), len(bm.faces))
    new_boundary = Counter(
        len(edge.link_faces) for edge in bm.edges if not edge.is_manifold
    )
    actual = Counter(signature(f) for f in bm.faces)
    if actual != expected or new_boundary != boundary or after != (56124, 104260, 51298):
        raise RuntimeError("The outer faces or expected topology changed; nothing was saved")
    print(f"{obj.name}: {before} vertices/edges/faces to {after}", flush=True)
    bm.to_mesh(mesh)
    bm.free()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1 or not bpy.data.filepath:
        raise RuntimeError("Open a source .blend and supply one new output .blend")
    output = Path(args[0]).resolve()
    if output.suffix != ".blend" or output.exists():
        raise RuntimeError("Supply a new .blend filename")
    obj = bpy.context.scene.objects.get("ew_rhd_tee_stems")
    if obj is None or obj.type != "MESH":
        raise RuntimeError("Expected the Red Hawk Deck tee-stem mesh in the scene")
    compact_tee_stems(obj)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


if __name__ == "__main__":
    main()
