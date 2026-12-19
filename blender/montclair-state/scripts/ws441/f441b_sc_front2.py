# n28 (sbx-cenorth): Student Center front, second round (coordinator, Dec. 19, 2026, against
# student-center/joe-20261201-main-entrance-steps-and-banners.jpg and msu-main-entrance-frontal-closer-msu-2023.jpg).
# REPLACES n23 and n26 (run n28 instead of them; n22 and n25 stay). Run after n22 (letter colour) and n25.
#  1. Sign: FreeSerif Regular (thin serif, /usr/share/fonts/truetype/freefont/FreeSerif.ttf on halo), letters
#     0.75 m (about half the band), spaced so the line spans 3/4 of the entrance glass (12.8 m of 17.1 m),
#     same centre and orientation as the old letters, material North_SC_letters_dark, curve resolution 3.
#  2. Towers: three double ledges per tower face (two 10 cm lips 10 cm proud with an 8 cm shadow line between,
#     28 cm in all) at the quarter heights, cutting each tower into stacked blocks. Lips end flush where a face
#     meets the glass or wall and meet at outside corners (no stubs). New object WS_n28_SC_tower_ledges in
#     Buildings_context, material SC_precast_white_stucco_plain (smooth).
#     The tower faces themselves move to SC_precast_white_stucco_piers, which the viewer draws with ribs (#563).
#  3. Banners: both rebuilt 1.5 x 5.2 m, plain red with a 0.55 m black band at the top and black rods, 3 cm out
#     from the tower face and drawn from both sides (the right one faced into its tower and did not show).
#  4. The dark louver panel on the right tower's top (SE_louver_dark on the roof penthouses) is deleted.
#  5. Grass showing through the entry court paving at the foot of the glass: a copy of the court slab's top faces
#     3 cm under it (WS_n28_SC_entry_court_underlay), so terrain cannot show through gaps, plus one paving strip
#     along the glass foot at 140.84 (WS_n28_SC_glass_foot_strip), where the patch lies outside the slab.
#  6. Stair risers darker (linear 0.19/0.20/0.205, halfway back from n22's 0.27 to the old 0.115).
# Run: blender -b <blend> --python n28_sc_front2.py [-- --save OUT.blend]
import bpy, bmesh, sys, os
from mathutils import Vector, Matrix
FONT = '/usr/share/fonts/truetype/freefont/FreeSerif.ttf'
src = next((o for o in bpy.data.objects if o.name.startswith('SC entry: piers')), None)
let = next((o for o in bpy.data.objects if o.name.startswith('SC lettering')), None)
ban = next((o for o in bpy.data.objects if o.name.startswith('SC facade banners')), None)
ph = next((o for o in bpy.data.objects if o.name.startswith('SE_SC_roof_penthouses')), None)
if None in (src, let, ban, ph) or not os.path.exists(FONT):
    raise SystemExit('FNORTH28 missing SC entry, lettering, banners, penthouses or font')
if 'WS_n28_SC_tower_ledges' in bpy.data.objects:
    raise SystemExit('FNORTH28 already applied')
PLAIN = bpy.data.materials['SC_precast_white_stucco_plain_UNVERIFIED']
PIERS = bpy.data.materials['SC_precast_white_stucco_piers_UNVERIFIED']
def link(ob):
    bpy.data.collections['Buildings_context'].objects.link(ob); return ob

# ---- wall frame from the entrance glass: u along the glass (east), n outward (plaza), P0 its west end
M = src.matrix_world; R = M.to_3x3()
gl = [p for p in src.data.polygons if src.material_slots[p.material_index].material.name == 'North_SC_glass_dark_tint'
      and p.area > 20 and max((M @ src.data.vertices[i].co).z for i in p.vertices) < 143.3]
g0 = max(gl, key=lambda p: p.area)
nw = R @ g0.normal; nw.z = 0; nw.normalize()
if nw.y > 0: nw = -nw
tw = Vector((-nw.y, nw.x, 0)); tw = tw if tw.x > 0 else -tw
P0 = min((M @ src.data.vertices[i].co for i in g0.vertices), key=lambda p: p.dot(tw))
GLASS_W = max((M @ src.data.vertices[i].co - P0).dot(tw) for p in src.data.polygons
              if src.material_slots[p.material_index].material.name == 'North_SC_glass_dark_tint' for i in p.vertices)

# ---- 2. towers: tall exposed faces of the entry object
tall = []
for p in src.data.polygons:
    n = R @ p.normal; n.z = 0
    if n.length < 0.9: continue
    vs = [M @ src.data.vertices[i].co for i in p.vertices]
    if max(v.z for v in vs) - min(v.z for v in vs) > 13 and p.area > 15:
        tall.append((p, n.normalized(), vs))
if len(tall) != 6:
    raise SystemExit(f'FNORTH28 expected 6 tower faces, found {len(tall)}')
pi = src.material_slots.find(PIERS.name)
if pi < 0:
    src.data.materials.append(PIERS); pi = len(src.material_slots) - 1
for p, _, _ in tall:
    p.material_index = pi
groups = {}
for item in tall:
    groups.setdefault(sum(v.x for v in item[2]) / len(item[2]) < P0.x + GLASS_W * tw.x / 2, []).append(item)
verts, faces = [], []
def box(a, b, n, z0, z1, d0, d1):
    base = len(verts)
    for z in (z0, z1):
        for q, d in ((a, d0), (b, d0), (b, d1), (a, d1)):
            verts.append(q + n * d + Vector((0, 0, z)))
    faces.extend([(base, base + 3, base + 2, base + 1), (base + 4, base + 5, base + 6, base + 7), (base, base + 1, base + 5, base + 4),
                  (base + 1, base + 2, base + 6, base + 5), (base + 2, base + 3, base + 7, base + 6), (base + 3, base, base + 4, base + 7)])
PROUD = 0.10
for g in groups.values():
    cen = sum((sum(it[2], Vector()) / len(it[2]) for it in g), Vector()) / len(g)
    for p, n, vs in g:
        mid = sum(vs, Vector()) / len(vs)
        if Vector((mid.x - cen.x, mid.y - cen.y, 0)).dot(n) < 0: n = -n
        ends = [Vector((v.x, v.y, 0)) for it in g if it[0] is not p for v in it[2]]
        corner = lambda q: any((q - e).length < 0.05 for e in ends)
        z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
        for k in (1, 2, 3):
            zc = z0 + (z1 - z0) * k / 4
            pts = [a.lerp(b, (zc - a.z) / (b.z - a.z)) for a, b in zip(vs, vs[1:] + vs[:1]) if (a.z - zc) * (b.z - zc) < 0]
            if len(pts) != 2: continue
            a, b = (Vector((q.x, q.y, 0)) for q in pts)
            t = (b - a).normalized()
            a, b = a - t * (PROUD if corner(a) else 0.0), b + t * (PROUD if corner(b) else 0.0)
            box(a, b, n, zc - 0.14, zc - 0.04, -0.01, PROUD)       # lower lip
            box(a, b, n, zc + 0.04, zc + 0.14, -0.01, PROUD)       # upper lip; the 8 cm between is the shadow line
me = bpy.data.meshes.new('WS_n28_SC_tower_ledges'); me.from_pydata([tuple(v) for v in verts], [], faces)
me.materials.append(PLAIN)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
me.validate(); me.update(); link(bpy.data.objects.new('WS_n28_SC_tower_ledges', me))
print(f'FNORTH28 towers: 6 faces now SC_precast_white_stucco_piers; {len(faces) // 6} ledge lips ({2 * len(faces)} triangles)')

# ---- 1. sign
Ml = let.matrix_world
ws = [Ml @ v.co for v in let.data.vertices]
centre = (Vector((min(v.x for v in ws), min(v.y for v in ws), min(v.z for v in ws))) +
          Vector((max(v.x for v in ws), max(v.y for v in ws), max(v.z for v in ws)))) / 2
Rl = let.rotation_euler.to_matrix()
def text_mesh(space):
    cu = bpy.data.curves.new('n28_sc_sign', 'FONT')
    cu.body = 'STUDENT CENTER'; cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = 1.32; cu.space_character = space; cu.extrude = 0.015; cu.resolution_u = 3
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tob = bpy.data.objects.new('n28_tmp_text', cu); bpy.context.scene.collection.objects.link(tob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tob, do_unlink=True); bpy.data.curves.remove(cu)
    xs = [v.co.x for v in me.vertices]
    return me, max(xs) - min(xs)
TARGET = 0.75 * GLASS_W
m1, w1 = text_mesh(1.0); bpy.data.meshes.remove(m1)
m2, w2 = text_mesh(2.0); bpy.data.meshes.remove(m2)
space = 1.0 + (TARGET - w1) / (w2 - w1)
me, w = text_mesh(space)
pts = [Rl @ v.co for v in me.vertices]
c0 = (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) +
      Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))) / 2
for v, p in zip(me.vertices, pts): v.co = p - c0
me.materials.clear(); me.materials.append(bpy.data.materials['North_SC_letters_dark'])
old = let.data; let.data = me; let.matrix_world = Matrix.Translation(centre)
if old.users == 0: bpy.data.meshes.remove(old)
hgt = max(p.z for p in pts) - min(p.z for p in pts)
print(f'FNORTH28 sign: spacing {space:.2f}, width {w:.2f} m of {GLASS_W:.2f} m glass, letter height {hgt:.2f} m, {len(me.polygons)} faces')

# ---- 3. banners
RED, BLK = 'North_SC_banner_red', 'North_SC_mullion_black'
Mb = ban.matrix_world
reds = [p for p in ban.data.polygons if ban.material_slots[p.material_index].material.name.startswith(RED) and p.area > 1]
tower_c = [sum((sum(it[2], Vector()) / len(it[2]) for it in g), Vector()) / len(g) for g in groups.values()]
specs = []
for p in reds:
    vs = [Mb @ ban.data.vertices[i].co for i in p.vertices]
    z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
    bot = [v for v in vs if abs(v.z - z0) < 0.05]
    a, b = min(bot, key=lambda v: (v.x, v.y)), max(bot, key=lambda v: (v.x, v.y))
    mid = Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, 0))
    n = (Mb.to_3x3() @ p.normal); n = Vector((n.x, n.y, 0)).normalized()
    tc = min(tower_c, key=lambda c: (Vector((c.x, c.y, 0)) - mid).length)
    if (mid - Vector((tc.x, tc.y, 0))).dot(n) < 0: n = -n            # away from its tower
    specs.append((mid, (b - a).normalized(), z1, n))
if len(specs) != 2:
    raise SystemExit(f'FNORTH28 expected 2 banners, found {len(specs)}')
ri = next(i for i, s in enumerate(ban.material_slots) if s.material and s.material.name.startswith(RED))
bi = next(i for i, s in enumerate(ban.material_slots) if s.material and s.material.name == BLK)
bm = bmesh.new()
for mid, t, z1, n in specs:
    base = mid + n * 0.03; half = 0.75; top = z1 + 0.5; bottom = top - 5.2; band = top - 0.55
    def quad(zb, zt, mi):
        q = [bm.verts.new(base + t * s * half + Vector((0, 0, z))) for s, z in ((-1, zb), (1, zb), (1, zt), (-1, zt))]
        bm.faces.new(q).material_index = mi
        bm.faces.new(list(reversed([bm.verts.new(v.co.copy()) for v in q]))).material_index = mi   # back side
    def rod(z):
        g = bmesh.ops.create_cube(bm, size=1.0)
        for v in g['verts']:
            v.co = base + t * v.co.x * (2 * half + 0.12) + n * (v.co.y * 0.06) + Vector((0, 0, z + v.co.z * 0.06))
        for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = bi
    quad(bottom, band, ri); quad(band, top, bi); rod(top); rod(bottom)
for f in bm.faces: f.normal_update()
bm.to_mesh(ban.data); bm.free(); ban.data.update()
print(f'FNORTH28 banners: 2 rebuilt 1.5 x 5.2 m, black top band, double-sided, {len(ban.data.polygons)} faces')

# ---- 4. louver panel
slots = [i for i, s in enumerate(ph.material_slots) if s.material and s.material.name.startswith('SE_louver_dark')]
if ph.data.users > 1: ph.data = ph.data.copy()
bm = bmesh.new(); bm.from_mesh(ph.data)
gone = [f for f in bm.faces if f.material_index in slots]
bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(ph.data); bm.free(); ph.data.update()
print(f'FNORTH28 louver: {len(gone)} faces deleted')

# ---- 5. court underlay: a copy of the court slab's top faces 3 cm under it, so terrain cannot show through gaps
court = next((o for o in bpy.data.objects if o.name.startswith('StudentCenter court paving slab')), None)
if court is None:
    raise SystemExit('FNORTH28 missing court paving slab')
Mc = court.matrix_world; Rc = Mc.to_3x3()
uv, uf = [], []
for p in court.data.polygons:
    if (Rc @ p.normal).normalized().z < 0.9: continue
    base = len(uv); uv += [tuple(Mc @ court.data.vertices[i].co - Vector((0, 0, 0.03))) for i in p.vertices]
    uf.append(tuple(range(base, base + len(p.vertices))))
me = bpy.data.meshes.new('WS_n28_SC_entry_court_underlay'); me.from_pydata(uv, [], uf)
me.materials.append(court.material_slots[0].material); me.update()
link(bpy.data.objects.new('WS_n28_SC_entry_court_underlay', me))
print(f'FNORTH28 court underlay: {len(uf)} faces copied from the court slab, 3 cm lower')
# the grass patch sits at the glass foot just east of the left tower, outside the court slab (terrain 140.69-140.72,
# paving 140.86): one paving strip along the whole glass foot, 30 cm in to 1 m out, at 140.84
FZ = 140.84
foot = [tuple(P0 + tw * u + nw * d + Vector((0, 0, FZ - P0.z))) for u, d in ((0, -0.3), (GLASS_W, -0.3), (GLASS_W, 1.0), (0, 1.0))]
me = bpy.data.meshes.new('WS_n28_SC_glass_foot_strip'); me.from_pydata(foot, [], [(0, 3, 2, 1) if nw.cross(tw).z > 0 else (0, 1, 2, 3)])
me.materials.append(court.material_slots[0].material); me.update()
link(bpy.data.objects.new('WS_n28_SC_glass_foot_strip', me))
print(f'FNORTH28 glass foot strip: 1 face, {GLASS_W:.2f} x 1.30 m at {FZ:.2f}')
# ---- 6. stair risers halfway back to their old dark (0.115 before n22, 0.27 after), so the steps do not read as a ramp
rm = bpy.data.materials['WS317_SC_front_stair_riser_concrete_grey_PH08']
rb = next(x for x in rm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
for l in list(rb.inputs['Base Color'].links):
    rm.node_tree.links.remove(l)
rb.inputs['Base Color'].default_value = (0.19, 0.20, 0.205, 1)
print('FNORTH28 risers: base colour 0.19 0.20 0.205')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], copy=True)
