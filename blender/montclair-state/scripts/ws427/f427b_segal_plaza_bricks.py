"""sbx-cesouth S02: red brick paver bands across the Segal plaza between Kasser and Cole.

Joe's photo of December 1, 2026 (joe-20261201-pm-segal-statues-arcade-plaza) shows the plaza as large concrete slabs
divided by red brick paver bands about 0.4 m wide. The model's plaza deck (COLE_plaza_deck_bs) was plain concrete.
This lays one grid of bands on the deck, square to Cole Hall's west front (13.3 degrees off grid north), each band
draped on the deck by ray casts and lifted 12 mm. Band spacing (6 m) and width (0.4 m) are UNVERIFIED, by eye from
the photo. Bands stop where the deck stops (steps, arcade, lawn).
"""
import math
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "FSOUTH02"
DECK = "COLE_plaza_deck_bs"
BRICK = "WS3_Brick_pavers_running_bond"
NAME = "S02_Segal_plaza_brick_bands_UNVERIFIED_spacing"
SPACING, WIDTH, LIFT, STEP = 6.0, 0.4, 0.012, 0.5
ANG = math.radians(-13.3)

def main():
    deck = bpy.data.objects.get(DECK)
    mat = bpy.data.materials.get(BRICK)
    if deck is None or mat is None:
        raise SystemExit(f"{TAG} missing {DECK if deck is None else BRICK}")
    if bpy.data.objects.get(NAME):
        raise SystemExit(f"{TAG} {NAME} already exists")

    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_object(deck, dg)
    bm.transform(deck.matrix_world)
    tree = BVHTree.FromBMesh(bm)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    top = max(v.co.z for v in bm.verts) + 5
    bm.free()
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    half = max(max(xs) - min(xs), max(ys) - min(ys)) * 0.75
    u = Vector((math.cos(ANG), math.sin(ANG), 0))
    v = Vector((-u.y, u.x, 0))


    def hit(p, lift):
        h = tree.ray_cast(Vector((p.x, p.y, top)), Vector((0, 0, -1)), 20)
        if h[0] is None or h[1].z < 0.9:  # only the deck's top faces
            return None
        return h[0].z + lift


    out = bmesh.new()
    quads = 0
    lift = LIFT
    for axis, side in ((u, v), (v, u)):
        k = -half
        while k <= half:
            base = Vector((cx, cy, 0)) + side * k
            t = -half
            prev = None
            while t <= half:
                c = base + axis * t
                a, b = c - side * (WIDTH / 2), c + side * (WIDTH / 2)
                za, zb = hit(a, lift), hit(b, lift)
                cur = None
                if za is not None and zb is not None and abs(za - zb) < 0.15:
                    cur = (out.verts.new((a.x, a.y, za)), out.verts.new((b.x, b.y, zb)))
                    if prev is not None:
                        f = out.faces.new((prev[0], cur[0], cur[1], prev[1]))
                        f.normal_update()
                        if f.normal.z < 0:
                            f.normal_flip()
                        quads += 1
                prev = cur
                t += STEP
            k += SPACING
        # the two directions cross: the second set is lifted 2 mm more so the crossings do not flicker
        lift += 0.002
    for x in [x for x in out.verts if not x.link_faces]:
        out.verts.remove(x)
    me = bpy.data.meshes.new(NAME)
    out.to_mesh(me)
    out.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(NAME, me)
    for c in deck.users_collection:
        c.objects.link(ob)
    print(f"{TAG} {quads} band quads on {DECK}")


main()
