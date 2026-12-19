# sbx-cesouth S11 (merge208 CHAIN): the plaza between Susan A. Cole Hall's west portico and the Segal arcade is red-brown
# clay brick pavers (Wikimedia Commons, "Montclair State University (9696959316)", 2013: the freestanding arcade's piers
# stand on herringbone brick; the alumni-green adopt notes read the same pavers off Joe's photos of 2026-11-20). In the
# model 'COLE_plaza_deck_bs' was beige sawcut concrete, and in the viewer one blurry beige sheet. It takes a new flat
# material, red-brown, named into the viewer's "pavers" category: the viewer lays its shared paver texture over it in
# world space (look.js CATS.pavers, 2 m a repeat), so it is crisp at eye level with no new image and no UVs. S02's brick
# bands (a guess at banded concrete) are removed if present. Colour from the photo; bond (herringbone) not modelled.
import bpy
TAG = 'FSOUTH11'
DECK = 'COLE_plaza_deck_bs'; NEW = 'S11_Segal_plaza_clay_pavers_red_UNVERIFIED'
S02 = 'S02_Segal_plaza_brick_bands_UNVERIFIED_spacing'
deck = bpy.data.objects.get(DECK)
if deck is None: raise SystemExit(TAG + ' missing ' + DECK)
m = bpy.data.materials.get(NEW) or bpy.data.materials.new(NEW)
m.use_nodes = True
bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
RGB = (0.30, 0.085, 0.04)          # linear; about #964F38 in sRGB, the photo's sunlit brick
bs.inputs['Base Color'].default_value = (*RGB, 1); bs.inputs['Roughness'].default_value = 0.85
m.diffuse_color = (*RGB, 1)
import numpy as np
old = [s.material.name for s in deck.material_slots]
if deck.data.users > 1: deck.data = deck.data.copy()
# only the faces on Cole's side of the arcade: fit the arc wall's circle, keep the side the portico stands on
arc = next((o for o in bpy.data.objects if o.name.startswith('Plaza long arched wall ARC_ws88')), None)
por = next((o for o in bpy.data.objects if o.name.startswith('Cole Hall west portico arcade')), None)
if arc is None or por is None: raise SystemExit(TAG + ' missing arc wall or portico')
P = np.array([(arc.matrix_world @ v.co).xy for v in arc.data.vertices])
A = np.c_[2 * P, np.ones(len(P))]; sol = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
cx, cy = sol[0], sol[1]; R = float(np.sqrt(sol[2] + cx * cx + cy * cy))
pc = sum((por.matrix_world @ v.co for v in por.data.vertices), __import__('mathutils').Vector()) / len(por.data.vertices)
side = np.hypot(pc.x - cx, pc.y - cy) < R
me = deck.data
import bmesh, math
from mathutils import Vector
if m.name not in [x.name for x in me.materials if x]: me.materials.append(m)
mi = [x.name if x else '' for x in me.materials].index(m.name)
# the arc's angular span seen from its centre
ang = np.arctan2(P[:, 1] - cy, P[:, 0] - cx); a0m = math.atan2(np.sin(ang).mean(), np.cos(ang).mean())
rel = (ang - a0m + np.pi) % (2 * np.pi) - np.pi; lo, hi = a0m + rel.min(), a0m + rel.max()
dw = deck.matrix_world; dwi = dw.inverted()
bm = bmesh.new(); bm.from_mesh(me)
for a in (lo, hi):   # cut the deck along the radial line through each end of the arc
    no = Vector((-math.sin(a), math.cos(a), 0))
    co = dwi @ Vector((cx, cy, 0)); nl = (dwi.to_3x3().transposed() @ no).normalized()
    u = Vector((math.cos(a), math.sin(a), 0))
    fs = [f for f in bm.faces if abs((dw @ f.calc_center_median() - Vector((cx, cy, 0))).dot(no)) < 2.0
          and (dw @ f.calc_center_median() - Vector((cx, cy, 0))).dot(u) > -1.0]
    geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=nl)
n = 0
for f in bm.faces:
    c = dw @ f.calc_center_median(); d = math.hypot(c.x - cx, c.y - cy)
    r = (math.atan2(c.y - cy, c.x - cx) - a0m + math.pi) % (2 * math.pi) - math.pi
    if d < R - 0.3 and rel.min() < r < rel.max():
        f.material_index = mi; n += 1
bm.to_mesh(me); bm.free(); me.update()
print(TAG, 'arc circle', round(cx, 2), round(cy, 2), 'R', round(R, 2), 'portico inside', bool(side), 'faces to pavers', n, 'of', len(me.polygons), flush=True)
gone = 0
o2 = bpy.data.objects.get(S02)
if o2 is not None:
    m2 = o2.data; bpy.data.objects.remove(o2)
    if m2.users == 0: bpy.data.meshes.remove(m2)
    gone = 1
print(TAG, 'deck', old, '+', NEW, 'S02 bands removed', gone, flush=True)
