# f_feliciano_walk.py (hlo-cefel): the walk from the round path to Feliciano's east door, and the
# two planting beds beside it. Outlines from the aerial image; heights are the published lawn's
# (feliciano_walk.json, beside this file) plus a few centimetres. Run after f_feliciano.py and
# after hlo-ceuh's uh_court.py, which makes the round path this walk joins.
# Plant species and count UNVERIFIED (photos show low rows of plants in mulch).
import json
import math
import os
import random
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(sys._getframe().f_code.co_filename))
with open(os.path.join(HERE, "feliciano_walk.json")) as fh:
    DATA = json.load(fh)
NEED = ("UH_court_concrete_plain", "WS3_Mulch_bark_dark_brown")
if bpy.data.objects.get("Feliciano_east_door_walk"):
    raise SystemExit("FHCEFELW already applied")
gap = [n for n in NEED if n not in bpy.data.materials]
if gap or "Feliciano School of Business" not in bpy.data.objects:
    raise SystemExit(f"FHCEFELW missing: {gap or 'the rebuilt building (run f_feliciano.py first)'}")
COL = bpy.data.objects["Feliciano School of Business"].users_collection[0]


def drape(name, grid, up, mat, closed=False, skirt=0.2):
    """A strip of quads over a grid of (x, y, ground) rows, `up` above the ground, with a short skirt all round."""
    v, f, m = [], [], len(grid[0])
    for row in grid:
        v += [(x, y, z + up) for x, y, z in row]
    n = len(grid)
    for i in range(n if closed else n - 1):
        a, c = i * m, (i + 1) % n * m
        f += [(a + j, a + j + 1, c + j + 1, c + j) for j in range(m - 1)]
    rows = [[i * m for i in range(n)], [i * m + m - 1 for i in range(n)]]
    lines = [r + r[:1] for r in rows] if closed else [rows[0] + list(range((n - 1) * m, n * m)) + rows[1][::-1] + list(range(m))[::-1]]
    for line in lines:
        for p, q in zip(line, line[1:]):
            if p == q:
                continue
            k = len(v)
            v += [(*v[p][:2], v[p][2] - skirt), (*v[q][:2], v[q][2] - skirt)]
            f.append((p, q, k + 1, k))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(bpy.data.materials[mat])
    top = [p for p in me.polygons if abs(p.normal.z) > .5]
    if sum(p.normal.z for p in top) < 0:
        me.flip_normals()
    me.update()
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    return len(top)


n = drape("Feliciano_east_door_walk", DATA["con"], .06, NEED[0])
for k, bed in enumerate(DATA["beds"]):
    n += drape(f"Feliciano_east_bed_{k}_mulch", bed, .07, NEED[1])

# the old joint lines of the diagonal walk lie on the lawn as dashes: that walk is under the ground
JOINTS = "WS257_W63k_Feliciano_E_walk_sawcut_joints_1p524m_UNVERIFIED"
if JOINTS not in bpy.data.objects:
    raise SystemExit(f"FHCEFELW missing: {JOINTS}")
ob = bpy.data.objects[JOINTS]
bm = bmesh.new()
bm.from_mesh(ob.data)
gone = [f for f in bm.faces if (ob.matrix_world @ f.calc_center_median()).x > -189.5]
if not gone:
    raise SystemExit(f"FHCEFELW no joint lines on the lawn in {JOINTS}")
bmesh.ops.delete(bm, geom=gone, context="FACES")
bm.to_mesh(ob.data)
bm.free()
print(f"FHCEFELW cut {len(gone)} joint faces off the lawn")

# two low plants, used many times: a loose mound and a tuft of arching leaves
GREENS = {"Feliciano_bed_leaves_light_plain": (.14, .23, .05),
          "Feliciano_bed_leaves_mid_plain": (.085, .17, .04)}
rnd = random.Random(5)


def mound():
    v, f, n, m = [(0, 0, .5)], [], 9, 4
    for i in range(1, m + 1):
        a = math.pi * .6 * i / m
        for j in range(n):
            t, r = 2 * math.pi * (j + .5 * (i % 2)) / n, math.sin(a) * .5 * rnd.uniform(.74, 1.18)
            z = .22 + .28 * math.cos(a) * rnd.uniform(.7, 1.2)
            v.append((r * math.cos(t), r * math.sin(t), z))
    f += [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(m - 1):
        a, c = 1 + i * n, 1 + (i + 1) * n
        f += [(a + j, c + j, c + (j + 1) % n, a + (j + 1) % n) for j in range(n)]
    return v, f


def tuft():
    v, f = [], []
    for i in range(10):
        a, k = 2 * math.pi * i / 10 + rnd.uniform(-.15, .15), (1, .8, 1.15)[i % 3]
        s, t = math.cos(a), math.sin(a)
        leaf = [(.04, -.03, -.08), (.28, -.085, .44 * k), (.66, 0, .22 * k), (.28, .085, .44 * k),
                (.04, .03, -.08)]
        o = len(v)
        v += [(s * d - t * e, t * d + s * e, z) for d, e, z in leaf] * 2
        f += [tuple(range(o, o + 5)), tuple(range(o + 9, o + 4, -1))]
    return v, f


protos = []
for (mat, rgb), make in zip(GREENS.items(), (mound, tuft), strict=True):
    m = bpy.data.materials.new(mat)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    v, f = make()
    me = bpy.data.meshes.new(mat.replace("leaves", "plant"))
    me.from_pydata(v, [], f)
    me.materials.append(m)
    me.update()
    protos.append(me)
for i, (x, y, z) in enumerate(DATA["shrubs"]):
    ob = bpy.data.objects.new(f"Feliciano_bed_plant_{i:02d}_UNVERIFIED", protos[rnd.random() < .6])
    s = rnd.uniform(.8, 1.25)
    ob.location, ob.rotation_euler = (x, y, z + .04), (0, 0, rnd.uniform(0, 6.28))
    ob.scale = (s, s, s * rnd.uniform(.85, 1.2))
    COL.objects.link(ob)
print(f"FHCEFELW walk and beds: {n} top faces, {len(DATA['shrubs'])} plants")
