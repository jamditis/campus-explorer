# ws422b (f422b): Fix Feliciano School of Business rooftop architecture (PN_Feliciano_hip_roof_1,2,3,4,6)
# against 2020 NJOGIS ortho (data/ortho2020.png) and measured wall/tier geometry:
# - Replace two misclassified red terracotta pyramids in the middle of the flat deck
#   (PN_Feliciano_hip_roof_2 & 4) with two crisp white stucco/membrane mechanical penthouses (AHUs)
#   plus a clean low stucco equipment screen well matching the 2020 ortho.
# - Rebuild NW corner hip tower (hip_3), North perimeter terracotta hip band (hip_6), and
#   continuous West+South L-shaped perimeter terracotta hip band (hip_1) with clean straight eaves
#   and mitered corners, eliminating the oversized colliding NW blob and disconnected red pillows.
# Preserves all existing object names, material slots (0=stucco, 1=terracotta tile, 2=membrane,
# 3=eave soffit), SE/NE corner towers (hip_0, hip_5), and all rooftop RTUs/drains/vents.
# Note: exact mechanical penthouse louver/curb details are UNVERIFIED architectural reconstruction.

import bpy, bmesh, math
from mathutils import Vector

OX, OY = -225.0, 195.0
TH = math.radians(-3.45)
C, S = math.cos(TH), math.sin(TH)

def make_builder(ob):
    inv_mw = ob.matrix_world.inverted()
    bm = bmesh.new()
    v_cache = {}
    def V(u, v, z):
        k = (round(u, 4), round(v, 4), round(z, 4))
        bv = v_cache.get(k)
        if bv is None:
            wx = OX + u * C - v * S
            wy = OY + u * S + v * C
            bv = bm.verts.new(inv_mw @ Vector((wx, wy, z)))
            v_cache[k] = bv
        return bv

    def face(pts, slot):
        bvs = [V(u, v, z) for (u, v, z) in pts]
        clean = []
        for bv in bvs:
            if not clean or clean[-1] != bv:
                clean.append(bv)
        if len(clean) >= 2 and clean[0] == clean[-1]:
            clean.pop()
        if len(set(clean)) < 3:
            return None
        try:
            f = bm.faces.new(clean)
            f.material_index = slot
            f.smooth = False
            return f
        except ValueError:
            return None

    def quad_up(u0, u1, v0, v1, z, slot):
        return face([(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], slot)

    def box(u0, u1, v0, v1, z0, z1, side_slot, top_slot=None):
        face([(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], side_slot)
        face([(u1, v1, z0), (u0, v1, z0), (u0, v1, z1), (u1, v1, z1)], side_slot)
        face([(u0, v1, z0), (u0, v0, z0), (u0, v0, z1), (u0, v1, z1)], side_slot)
        face([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], side_slot)
        if top_slot is not None:
            quad_up(u0, u1, v0, v1, z1, top_slot)

    def parapet_ring(u0, u1, v0, v1, z0, z1, t=0.20, slot=0, sides=("S","N","W","E")):
        if "S" in sides: box(u0, u1, v0, v0 + t, z0, z1, slot, top_slot=slot)
        if "N" in sides: box(u0, u1, v1 - t, v1, z0, z1, slot, top_slot=slot)
        if "W" in sides: box(u0, u0 + t, v0, v1, z0, z1, slot, top_slot=slot)
        if "E" in sides: box(u1 - t, u1, v0, v1, z0, z1, slot, top_slot=slot)

    def hip(u0, u1, v0, v1, z_base, z_eave, z_peak, tile_slot=1, wall_slot=0):
        # Solid base curb from z_base to z_eave
        if z_eave > z_base + 0.01:
            box(u0 + 0.02, u1 - 0.02, v0 + 0.02, v1 - 0.02, z_base, z_eave, wall_slot, top_slot=None)
        du = u1 - u0
        dv = v1 - v0
        cu = 0.5 * (u0 + u1)
        cv = 0.5 * (v0 + v1)
        if dv >= du:
            half_r = max(0.0, 0.5 * (dv - du))
            r0 = (cu, cv - half_r, z_peak)
            r1 = (cu, cv + half_r, z_peak)
            if half_r < 0.05:
                pk = (cu, cv, z_peak)
                face([(u0, v0, z_eave), (u1, v0, z_eave), pk], tile_slot)
                face([(u1, v0, z_eave), (u1, v1, z_eave), pk], tile_slot)
                face([(u1, v1, z_eave), (u0, v1, z_eave), pk], tile_slot)
                face([(u0, v1, z_eave), (u0, v0, z_eave), pk], tile_slot)
            else:
                face([(u0, v0, z_eave), (u1, v0, z_eave), r0], tile_slot)
                face([(u1, v0, z_eave), (u1, v1, z_eave), r1, r0], tile_slot)
                face([(u1, v1, z_eave), (u0, v1, z_eave), r1], tile_slot)
                face([(u0, v1, z_eave), (u0, v0, z_eave), r0, r1], tile_slot)
        else:
            half_r = max(0.0, 0.5 * (du - dv))
            r0 = (cu - half_r, cv, z_peak)
            r1 = (cu + half_r, cv, z_peak)
            face([(u0, v0, z_eave), (u1, v0, z_eave), r1, r0], tile_slot)
            face([(u1, v0, z_eave), (u1, v1, z_eave), r1], tile_slot)
            face([(u1, v1, z_eave), (u0, v1, z_eave), r0, r1], tile_slot)
            face([(u0, v1, z_eave), (u0, v0, z_eave), r0], tile_slot)

    def commit():
        bm.normal_update()
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        # Ensure flat-shaded clean normals and clean uniform light-grey roofc if present
        rc = ob.data.attributes.get("roofc")
        if rc is not None:
            for vi in range(len(ob.data.vertices)):
                rc.data[vi].color = (0.865, 0.854, 0.782, 1.0)
        ob.data.update()

    return box, parapet_ring, hip, commit

Z_DECK = 161.28

# 1. hip_2 -> South White Rooftop Mechanical Penthouse (AHU) + low stucco equipment screen
ob2 = bpy.data.objects["PN_Feliciano_hip_roof_2_UNVERIFIED"]
box2, par2, hip2, commit2 = make_builder(ob2)
box2(-11.5, -1.8, -5.0, -0.4, Z_DECK, 165.05, side_slot=0, top_slot=2)
par2(-11.5, -1.8, -5.0, -0.4, 164.95, 165.25, t=0.22, slot=0)
# Low screened equipment well wall around both AHUs (W, S, N sides; open on E)
par2(-12.5, -0.8, -6.0, 7.2, Z_DECK, 162.85, t=0.28, slot=0, sides=("W","S","N"))
commit2()

# 2. hip_4 -> North White Rooftop Mechanical Penthouse (AHU)
ob4 = bpy.data.objects["PN_Feliciano_hip_roof_4_UNVERIFIED"]
box4, par4, hip4, commit4 = make_builder(ob4)
box4(-11.5, -1.8, 1.2, 6.2, Z_DECK, 165.05, side_slot=0, top_slot=2)
par4(-11.5, -1.8, 1.2, 6.2, 164.95, 165.25, t=0.22, slot=0)
commit4()

# 3. hip_3 -> Crisp NW Corner Terracotta Hip Tower (no longer swallowing the flat deck)
ob3 = bpy.data.objects["PN_Feliciano_hip_roof_3_UNVERIFIED"]
box3, par3, hip3, commit3 = make_builder(ob3)
hip3(-19.2, -12.6, 11.2, 23.2, Z_DECK, 161.42, 165.25, tile_slot=1, wall_slot=0)
commit3()

# 4. hip_6 -> Crisp North Perimeter Terracotta Hip Band (joins NW tower cleanly)
ob6 = bpy.data.objects["PN_Feliciano_hip_roof_6_UNVERIFIED"]
box6, par6, hip6, commit6 = make_builder(ob6)
hip6(-13.0, 8.8, 17.8, 22.8, Z_DECK, 161.42, 163.80, tile_slot=1, wall_slot=0)
commit6()

# 5. hip_1 -> Crisp West + South L-shaped Perimeter Terracotta Hip Band (joins NW tower cleanly)
ob1 = bpy.data.objects["PN_Feliciano_hip_roof_1_UNVERIFIED"]
box1, par1, hip1, commit1 = make_builder(ob1)
# West run
hip1(-19.2, -14.6, -20.0, 11.6, Z_DECK, 161.42, 163.70, tile_slot=1, wall_slot=0)
# South run (stops cleanly west of Roof_hvac at u=7.7)
hip1(-19.2, 7.2, -20.0, -15.6, Z_DECK, 161.42, 163.60, tile_slot=1, wall_slot=0)
commit1()

print(f"F422b Feliciano rooftop rebuilt: hip1={len(ob1.data.polygons)} hip2={len(ob2.data.polygons)} hip3={len(ob3.data.polygons)} hip4={len(ob4.data.polygons)} hip6={len(ob6.data.polygons)}")
