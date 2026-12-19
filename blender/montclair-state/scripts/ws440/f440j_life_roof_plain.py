# cm_life_roof_plain.py (sbx-cemid): Life Hall roof as plain materials with straight tile borders.
# Roof_tile_or_membrane__life_ws401 picks tile or membrane per pixel from world position and normal (ws401 f401h boxes,
# ws405 f405a north pavilion square, ws407 f407b SW valley wedge); the web export bakes that wrong. This script
#   1. reads the tile mask from the material's own nodes (EM_inv input 1), so it keeps every ws401/405/407 rule;
#   2. finds the straight lines of the mask (each comparison on a linear function of world x, y) and cuts only the
#      faces the line crosses, so the tile/membrane border is a straight line and not the LiDAR triangle edge;
#   3. gives each face one plain material: tile -> roof_tile() of ~/hlo-workers/shared/fronts.py, flat or sloped
#      membrane -> CM_roof_membrane_plain_UNVERIFIED, vertical -> Eave_fascia_dark_wood, underside -> Stucco_plain_white
#      (a face with open sky above it is a flipped roof face and is read with its normal turned up).
# Run BEFORE cm_roof_plain_materials.py (that script then finds no Life Hall faces left on the class materials).
import bpy, bmesh, sys, time
T0 = time.time()
from mathutils import Vector
OB = bpy.data.objects["Life Hall roof (LiDAR)"]
SRC = "Roof_tile_or_membrane__life_ws401"
CLASS = {SRC, "Roof_tile_or_membrane", "Eave_tile_top_soffit_under"}

sys.path.insert(0, "/home/jamditis/hlo-workers/shared")
try:
    from fronts import roof_tile
except Exception:
    def roof_tile():   # same material as fronts.roof_tile (fallback if the shared file is not there)
        name = "MSU_roof_tile_plain_red"
        if name not in bpy.data.materials:
            m = bpy.data.materials.new(name); m.use_nodes = True
            s = m.node_tree.nodes["Principled BSDF"]
            s.inputs["Base Color"].default_value = (0.41, 0.13, 0.068, 1); s.inputs["Roughness"].default_value = 0.8
            m.diffuse_color = (0.41, 0.13, 0.068, 1)
        return name
TILE = bpy.data.materials[roof_tile()]
def plain(name, src, k):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[src].copy(); m.name = name
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED' and not n.inputs['Base Color'].is_linked:
                c = n.inputs['Base Color'].default_value; n.inputs['Base Color'].default_value = (c[0] * k, c[1] * k, c[2] * k, c[3])
        m.diffuse_color = tuple(x * k for x in m.diffuse_color[:3]) + (1,)
    return m
MEMB = plain("CM_roof_membrane_plain_UNVERIFIED", "OG_roof_membrane_light_grey_UNVERIFIED", (150 / 230) ** 2.2)  # as cm_roof_plain_materials
SOFF = bpy.data.materials["Stucco_plain_white"]; FASC = bpy.data.materials["Eave_fascia_dark_wood"]

# ---- the mask, evaluated from the material's nodes
nt = bpy.data.materials[SRC].node_tree
src_sock = nt.nodes["EM_inv"].inputs[1].links[0].from_socket
OPS = {"MULTIPLY": lambda a, b, c: a * b, "ADD": lambda a, b, c: a + b, "SUBTRACT": lambda a, b, c: a - b,
       "MULTIPLY_ADD": lambda a, b, c: a * b + c, "GREATER_THAN": lambda a, b, c: float(a > b),
       "LESS_THAN": lambda a, b, c: float(a < b), "MAXIMUM": lambda a, b, c: max(a, b), "MINIMUM": lambda a, b, c: min(a, b),
       "ABSOLUTE": lambda a, b, c: abs(a), "DIVIDE": lambda a, b, c: a / b if b else 0.0, "POWER": lambda a, b, c: a ** b if a > 0 else 0.0,
       "SQRT": lambda a, b, c: max(a, 0.0) ** 0.5, "FLOOR": lambda a, b, c: float(int(a // 1)), "FRACT": lambda a, b, c: a % 1.0,
       "COMPARE": lambda a, b, c: float(abs(a - b) <= max(c, 1e-5))}
_memo = {}
def comp(sock):
    """Compile a node output into a function of (P, N); shared nodes compile once."""
    key = (sock.node.name, sock.name)
    if key in _memo: return _memo[key]
    n = sock.node
    if n.type == 'SEPXYZ':
        src = n.inputs[0].links[0].from_socket; k = "XYZ".index(sock.name)
        fn = (lambda P, N, k=k: P[k]) if src.name == "Position" else (lambda P, N, k=k: N[k])
    elif n.type == 'MATH':
        if n.operation not in OPS: raise RuntimeError("op not handled: %s %s" % (n.name, n.operation))
        op = OPS[n.operation]; ins = [comp_in(n.inputs[i]) for i in range(3)]
        fn = lambda P, N, op=op, ins=ins: op(ins[0](P, N), ins[1](P, N), ins[2](P, N))
    else:
        raise RuntimeError("mask node not handled: %s %s" % (n.name, n.type))
    _memo[key] = fn; return fn
def comp_in(s):
    if s.is_linked: return comp(s.links[0].from_socket)
    d = s.default_value; return lambda P, N, d=d: d
def val(sock, P, N): return comp(sock)(P, N)
def inp(s, P, N): return comp_in(s)(P, N)
def mask(P, N): return val(src_sock, P, N) > 0.5

# straight lines of the mask: comparison nodes whose first input is linear in world x, y (and free of z and normal)
def lines():
    out = []
    for n in nt.nodes:
        if n.type != 'MATH' or n.operation not in ("GREATER_THAN", "LESS_THAN") or not n.inputs[0].is_linked: continue
        if n.name not in {l.from_node.name for l in nt.links} : continue
        f = lambda x, y, z=150.0, nz=0.5: inp(n.inputs[0], Vector((x, y, z)), Vector((0, 0, nz)))
        try:
            f0 = f(0, 0); fx = f(1, 0) - f0; fy = f(0, 1) - f0
            if abs(f(0, 0, 140.0, 0.9) - f0) > 1e-6 or abs(f(3, 5) - (f0 + 3 * fx + 5 * fy)) > 1e-4: continue
        except Exception: continue
        g = (fx * fx + fy * fy) ** 0.5
        if g < 1e-9: continue
        t = n.inputs[1].default_value
        nrm = Vector((fx / g, fy / g, 0)); out.append((nrm, (t - f0) / g, n.name))   # plane: nrm . p = d
    return out
LINES = lines()
print("FCMLIFE t", round(time.time() - T0, 1)); print("FCMLIFE mask lines", len(LINES), [l[2] for l in LINES])

# ---- cut the faces the lines cross (only where the mask changes across the face)
mw = OB.matrix_world; inv = mw.inverted(); me = OB.data
mats = [m.name if m else None for m in me.materials]
cls = {i for i, n in enumerate(mats) if n in CLASS}
bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
cuts = 0
for nrm, d, nm in LINES:
    bm.faces.ensure_lookup_table()
    geo = []
    for f in bm.faces:
        if f.material_index not in cls: continue
        s = [nrm.dot(v.co) - d for v in f.verts]
        if min(s) < -0.02 and max(s) > 0.02:
            N = f.normal if f.normal.z >= -0.2 else -f.normal
            if len({mask(v.co, N) for v in f.verts} | {mask(f.calc_center_median(), N)}) > 1:
                geo.append(f)
    if not geo: continue
    g = list({e for f in geo for e in f.edges}) + list({v for f in geo for v in f.verts}) + geo
    r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=nrm * d, plane_no=nrm, dist=0.002)
    cuts += len(geo)
print("FCMLIFE cut t", round(time.time() - T0, 1), flush=True)
bm.faces.ensure_lookup_table()
DG = bpy.context.evaluated_depsgraph_get(); SC = bpy.context.scene
def open_sky(c): return not SC.ray_cast(DG, c + Vector((0, 0, 0.05)), Vector((0, 0, 1)), distance=60)[0]
names = list(mats)
def slot(m):
    if m.name not in names: me.materials.append(m); names.append(m.name)
    return names.index(m.name)
for m in (TILE, MEMB, SOFF, FASC): slot(m)
from collections import Counter
rep = Counter()
for f in bm.faces:
    if f.material_index not in cls: continue
    c = f.calc_center_median(); N = f.normal.copy()
    if N.z < -0.2 and open_sky(c): N = -N
    if N.z < -0.2: m = SOFF
    elif mats[f.material_index] == "Eave_tile_top_soffit_under": m = TILE if N.z > 0.2 else FASC   # eave course: tile on top
    elif mask(c, N): m = TILE
    elif N.z > 0.2: m = MEMB
    else: m = FASC
    f.material_index = slot(m); rep[m.name] += 1
bm.transform(inv); bm.to_mesh(me); bm.free(); me.update()
left = sum(1 for p in me.polygons if me.materials[p.material_index].name in CLASS)
OB["cm_note_life_plain"] = "sbx-cemid: ws401/405/407 tile mask as plain materials, borders cut straight"
print("FCMLIFE t", round(time.time() - T0, 1)); print("FCMLIFE faces cut", cuts, "| assigned", dict(rep), "| class faces left", left, "| faces now", len(me.polygons))
