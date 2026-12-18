# ws414 f414a (CHAIN):
# 1. Rename 'Speech Building walls' -> 'Speech Building walls (ws412 NW eave height UNVERIFIED)' (PR #479 Codex P1).
# 2. Close the small dark triangle under Speech Building's NW eave junction by raising missed wall-top verts
#    (v132, v136, v137, v140, v141 at u 18.3..20.6, v 165.0..167.8, z 141.5..142.09) to z = 142.10 (UNVERIFIED height).
# 3. Assign Wall_stucco_mission to the two newly vertical NE north-step faces (polys 53 and 54, verts {84,532,85}
#    and {532,84,569}) on 'Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)' (PR #479 Codex P2).
import bpy, math
from mathutils import Vector

# --- 1 & 2: Speech Building walls ---
w = bpy.data.objects.get('Speech Building walls') or bpy.data.objects.get('Speech Building walls (ws412 NW eave height UNVERIFIED)')
assert w is not None, "Speech Building walls not found"
w.name = 'Speech Building walls (ws412 NW eave height UNVERIFIED)'
me = w.data; mw = w.matrix_world; mi = mw.inverted()
assert me.users == 1

A = math.radians(65.4 - 90.0)
def uv(p):
    return (p.x * math.cos(A) + p.y * math.sin(A), -p.x * math.sin(A) + p.y * math.cos(A))

ZT = 142.10
raised = 0
for v in me.vertices:
    p = mw @ v.co
    u, vv = uv(p)
    if 18.0 <= u <= 21.0 and 164.8 <= vv <= 168.0 and 141.0 < p.z < 142.095:
        print("F414A wall vert %d (u=%.2f, v=%.2f) z %.2f -> %.2f" % (v.index, u, vv, p.z, ZT), flush=True)
        p.z = ZT
        v.co = mi @ p
        raised += 1
me.update()
assert raised >= 2, "Expected >=2 NW eave junction verts raised, got %d" % raised
w['mx_note_ws414a'] = 'ws414: renamed object to include UNVERIFIED per AGENTS.md; raised NW eave junction wall tops (u 18..21) to z=142.10 to close dark triangle (height UNVERIFIED)'

# --- 3: Speech Building roof NE vertical faces material ---
ro = bpy.data.objects['Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)']
rme = ro.data; rmw = ro.matrix_world
assert rme.users == 1
stucco_idx = next((i for i, m in enumerate(rme.materials) if m and m.name == 'Wall_stucco_mission'), None)
assert stucco_idx is not None, "Wall_stucco_mission not on Speech roof"

reassigned = 0
for p in rme.polygons:
    vs = set(p.vertices)
    if vs in ({84, 532, 85}, {532, 84, 569}):
        n = (rmw.to_3x3() @ p.normal).normalized()
        assert abs(n.z) < 0.2, "Expected vertical face on poly %d, got nz=%.2f" % (p.index, n.z)
        old_mat = rme.materials[p.material_index].name if p.material_index < len(rme.materials) and rme.materials[p.material_index] else None
        p.material_index = stucco_idx
        print("F414A roof poly %d verts=%s mat %s -> Wall_stucco_mission" % (p.index, list(p.vertices), old_mat), flush=True)
        reassigned += 1
rme.update()
assert reassigned == 2, "Expected 2 NE vertical roof faces reassigned, got %d" % reassigned
ro['mx_note_ws414a'] = 'ws414: assigned Wall_stucco_mission to newly vertical NE north-step wall faces (polys 53, 54)'
print("F414A done: renamed walls, raised=%d, reassigned=%d" % (raised, reassigned), flush=True)
