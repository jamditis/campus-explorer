# ws414 f414b (CHAIN): Eliminate grass-tip sawtooth spikes and wall-base trench along Speech Building's
# NE wall base on QM_terrain_band_underlay_UNVERIFIED without lowering the exterior lawn (so zero Terrain_LiDAR_DTM_1m
# spikes are uncovered).
import bpy, bmesh, math
from mathutils import Vector

o = bpy.data.objects['QM_terrain_band_underlay_UNVERIFIED']
me = o.data; mw = o.matrix_world; mi = mw.inverted()
assert me.users == 1

A = math.radians(65.4 - 90.0)
def uv(p):
    return (p.x * math.cos(A) + p.y * math.sin(A), -p.x * math.sin(A) + p.y * math.cos(A))

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()

# Sample exterior lawn grade just outside the wall-base trench: u in [20..42.5], v in [168.5..171.5]
ext_samples = []
for v in bm.verts:
    p = mw @ v.co
    u, vv = uv(p)
    if 20.0 <= u <= 42.5 and 168.5 <= vv <= 171.5 and p.z > 136.5:
        ext_samples.append((u, p.z))
assert len(ext_samples) >= 10, "Too few exterior lawn samples: %d" % len(ext_samples)

def target_lawn_z(u_query):
    num = 0.0; den = 0.0
    for u_s, z_s in ext_samples:
        du = abs(u_s - u_query)
        if du <= 3.5:
            w = 1.0 / (0.3 + du * du)
            num += w * z_s
            den += w
    if den > 0:
        return num / den
    return min(ext_samples, key=lambda s: abs(s[0] - u_query))[1]

raised = 0
seam_ids = set()
for v in bm.verts:
    p = mw @ v.co
    u, vv = uv(p)
    if 21.0 <= u <= 41.5 and 162.5 <= vv <= 168.5:
        tz = target_lawn_z(u)
        if p.z < tz - 0.05:
            p.z = tz
            v.co = mi @ p
            raised += 1
        if 164.0 <= vv <= 169.0:
            seam_ids.add(v.index)

for _ in range(8):
    updates = {}
    for idx in seam_ids:
        v = bm.verts[idx]
        nbrs = [e.other_vert(v) for e in v.link_edges]
        if not nbrs: continue
        avg_z = sum((mw @ n.co).z for n in nbrs) / len(nbrs)
        cur_z = (mw @ v.co).z
        if avg_z > cur_z:
            updates[idx] = 0.5 * cur_z + 0.5 * avg_z
    for idx, z in updates.items():
        v = bm.verts[idx]
        p = mw @ v.co
        p.z = z
        v.co = mi @ p

bm.normal_update()
bm.to_mesh(me)
bm.free()
me.update()

print("F414B QM_terrain_band_underlay_UNVERIFIED raised=%d seam_smoothed=%d" % (raised, len(seam_ids)), flush=True)
assert raised >= 20, "Expected >=20 sunken NE wall-base verts raised, got %d" % raised
o['mx_note_ws414b'] = 'ws414: raised sunken wall-base/trench vertices along Speech NE wall (u 21..41.5, v 162.5..168.5) to smooth exterior lawn grade without lowering exterior lawn (grade UNVERIFIED)'
