# n25 (sbx-cenorth): one clean Student Center main entrance (Joe, Dec. 19: "a rectangular hole where a door
# should be ... the doors look like they're just inserted halfway into the wall").
# Faults in "SC entry: piers + recessed glass + band": (1) a 2.0 x 2.4 m opening, 0.7 m deep, with no glass
# (stucco reveals and a concrete floor), and inside it a single skewed pane, SC_S_entry_door_pane, 4 degrees
# off the wall; (2) the grid's vertical mullions run down through both door pairs, and the old door frames
# stand 8-10 cm proud and overlap the grid.
# Fix, per joe-20261201-main-entrance-steps-and-banners.jpg and collegetour-1430-main-entrance-steps.jpg:
#  - delete the opening's reveals/floor and the skewed pane; fill the opening with glass on the glass plane above it;
#  - delete the old door frames, handles and the grid mullion pieces inside the door spans;
#    full-height mullions crossing a door span stop at the door head;
#  - three closed door pairs, one per span, on the glass plane: jambs, head and centre stile 8 cm,
#    5 cm deep (2 cm behind the glass, 3 cm in front), plus pull handles. New object WS_n25_SC_entrance_doors in
#    Buildings_context, material North_SC_mullion_black.
# The glass is opaque in the export, so nobody can walk through any of the old openings.
# Run: blender -b <blend> --python n25_sc_entrance.py [-- --save OUT.blend]
import bpy, bmesh, sys
from mathutils import Vector
NAME = 'WS_n25_SC_entrance_doors'
if NAME in bpy.data.objects:
    raise SystemExit('FNORTH25 already applied')
o = next(o for o in bpy.data.objects if o.name.startswith('SC entry: piers'))
GL, MUL = 'North_SC_glass_dark_tint', 'North_SC_mullion_black'
M = o.matrix_world; Mi = M.inverted(); R = M.to_3x3()
if o.data.users > 1:
    o.data = o.data.copy()
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
mname = lambda f: o.material_slots[f.material_index].material.name if o.material_slots[f.material_index].material else ''
W = lambda v: M @ v.co

# glass plane: the big lower glass face of the west section (u 0..10)
low = [f for f in bm.faces if mname(f) == GL and f.calc_area() > 20 and max(W(v).z for v in f.verts) < 143.3]
g0 = max(low, key=lambda f: f.calc_area())
n = (R @ g0.normal); n.z = 0; n.normalize()
if n.y > 0: n = -n                                  # outward is toward the plaza (south)
t = Vector((-n.y, n.x, 0))
if t.x < 0: t = -t                                  # u grows eastward
P0 = min((W(v) for v in g0.verts), key=lambda p: p.dot(t))
U = lambda p: (p - P0).dot(t); D = lambda p: (Vector((p.x, p.y, P0.z)) - Vector((P0.x, P0.y, P0.z))).dot(n)
Z0 = min(W(v).z for v in g0.verts); ZH = max(W(v).z for v in g0.verts)   # sill 140.8, transom 143.2
SPANS = [(4.95, 6.95), (7.55, 9.55), (10.07, 12.07)]   # two door pairs + the opening (u from the glass's west end)
inspan = lambda u, pad=0.0: any(a - pad <= u <= b + pad for a, b in SPANS)
HEAD = ZH + 0.22                                    # door head top (old frames reached 143.38-143.46)

# 1. the opening at span 3: reveals, head soffit and floor (stucco / paving faces behind the glass plane)
C0, C1 = SPANS[2]
dead = [f for f in bm.faces if mname(f) != GL and mname(f) != MUL
        and all(C0 - 0.02 <= U(W(v)) <= C1 + 0.02 and Z0 - 0.05 <= W(v).z <= ZH + 0.05 for v in f.verts)
        and min(D(W(v)) for v in f.verts) < -0.15]
# 2. mullion faces inside a door span below the door head (old frames, handles, lower grid pieces); faces of the
#    long transom reach outside the span and stay. Taller mullion faces crossing a span stop at the door head.
clipped = 0
for f in [f for f in bm.faces if mname(f) == MUL]:
    ps = [W(v) for v in f.verts]; us = [U(p) for p in ps]; zs = [p.z for p in ps]
    for a, b in SPANS:
        if all(a - 0.15 <= u <= b + 0.15 for u in us):
            if max(zs) <= HEAD + 0.12:
                dead.append(f)
            elif min(zs) < HEAD and max(zs) > HEAD + 1:
                for v in f.verts:
                    p = W(v)
                    if p.z < HEAD:
                        v.co = Mi @ Vector((p.x, p.y, HEAD)); clipped += 1
            break
dead = list(set(dead))
bmesh.ops.delete(bm, geom=dead, context='FACES')

# 3. glass in the opening, on the plane of the glass above it
up = [f for f in bm.faces if mname(f) == GL and all(C0 - 0.05 <= U(W(v)) <= C1 + 0.05 for v in f.verts)
      and min(W(v).z for v in f.verts) > ZH - 0.05]
gC = max(up, key=lambda f: f.calc_area())
bot = sorted((W(v) for v in gC.verts if abs(W(v).z - ZH) < 0.06), key=U)
dC = sum(D(p) for p in bot) / len(bot)
gi = o.material_slots.find(GL)
corner = lambda u, z, d: Mi @ (Vector((P0.x, P0.y, 0)) + t * u + n * d + Vector((0, 0, z)))
q = [bm.verts.new(corner(C0, Z0, dC)), bm.verts.new(corner(C1, Z0, dC)), bm.verts.new(corner(C1, ZH, dC)), bm.verts.new(corner(C0, ZH, dC))]
fq = bm.faces.new(q); fq.material_index = gi
fq.normal_update()
if (R @ fq.normal).dot(n) < 0: fq.normal_flip()
bm.to_mesh(o.data); bm.free(); o.data.update()
pane = bpy.data.objects.get('SC_S_entry_door_pane_UNVERIFIED')
if pane: bpy.data.objects.remove(pane, do_unlink=True)
print(f'FNORTH25 {len(dead)} faces deleted (opening + old door frames), {clipped} mullion verts clipped to {HEAD:.2f}, opening glassed at d={dC:.3f}, pane removed={bool(pane)}')

# 4. new door frames
verts, faces = [], []
def box(u0, u1, z0, z1, d0, d1):
    b = len(verts)
    for z in (z0, z1):
        for u, d in ((u0, d0), (u1, d0), (u1, d1), (u0, d1)):
            verts.append(Vector((P0.x, P0.y, 0)) + t * u + n * d + Vector((0, 0, z)))
    faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
                  (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])
for k, (a, b) in enumerate(SPANS):
    dg = dC if k == 2 else 0.0
    d0, d1 = dg - 0.02, dg + 0.03
    w = 0.08; m = (a + b) / 2
    box(a, a + w, Z0, HEAD, d0, d1); box(b - w, b, Z0, HEAD, d0, d1)        # jambs
    box(a, b, HEAD - w, HEAD, d0, d1)                                     # head
    box(m - 0.04, m + 0.04, Z0, HEAD - w, d0, d1)                         # meeting stiles
    box(a + w, b - w, Z0, Z0 + 0.12, d0, d1)                              # bottom rail
    for s in (-1, 1):                                                     # pull handles
        box(m + s * 0.14 - 0.015, m + s * 0.14 + 0.015, Z0 + 0.95, Z0 + 1.35, d1, d1 + 0.05)
me = bpy.data.meshes.new(NAME); me.from_pydata([tuple(v) for v in verts], [], faces)
me.materials.append(bpy.data.materials[MUL]); me.validate(); me.update()
ob = bpy.data.objects.new(NAME, me); bpy.data.collections['Buildings_context'].objects.link(ob)
print(f'FNORTH25 {NAME}: {len(faces)} faces ({2 * len(faces)} triangles) in Buildings_context')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], copy=True)
