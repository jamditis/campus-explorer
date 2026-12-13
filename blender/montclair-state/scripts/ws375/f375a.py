# ws375 f375a: CCIS high block rebuild step 4 cleanup. The WS374 straight east wall (u 17.05..17.25) and roof replaced the old
# world-axis diagonal cover wall (u 16.6/v 22.8 -> u 2.7/v 56.0) and the flat 141.1 low roof east of it. Removes what is now hidden or
# pokes out: (1) the diagonal cover wall, the NE junction cover panel (QH, stood proud of the E bay/new wall junction as a slanted slab)
# and the WS364 north wing east eave (dark band at the south end of the new slope); (2) window parts on the diagonal
# (QF_qe_cover_wall_windows_kept_red, QE window units) within 0.8 m of its line; (3) old roof/coping faces of the low roof and the
# diagonal eave inside the block, and old faces standing 0.1-0.35 m proud of the new east wall (thin vertical lines and eave stubs);
# (4) raises the bottom of the WS374 east wall from 137.4 to 140.6 so the existing lower storey (stucco skin with recessed windows,
# u ~17.3) shows again instead of being buried behind the new wall.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
P0=Vector((16.6,22.8)); P1=Vector((2.7,56.0)); D=(P1-P0).normalized(); N=Vector((D.y,-D.x))
def ddiag(u,v): return (Vector((u,v))-P0).dot(N)   # signed distance; sign tells side
SE=ddiag(17.0,40.0)  # sign of the east side
def east_of_diag(u,v,m=0.8): return ddiag(u,v)*(1 if SE>0 else -1) > -m
def inblock(u,v): return 2.5<u<17.27 and 23.3<v<56.3 and east_of_diag(u,v)
def neardiag(u,v): return abs(ddiag(u,v))<0.8 and 22.5<v<56.4
OUTV=(23.5,56.6)
rep={}
for n in ('QE_CCIS_drape_cover_wall_east_UNVERIFIED','QH_CCIS_NE_junction_cover_UNVERIFIED','WS364_CCIS_N_wing_E_eave_PH09_UNVERIFIED'):
    o=bpy.data.objects.get(n)
    if o:
        try: _OFF[:]=[(a,b) for a,b in _OFF if a!=n]   # merge208 modifier restore list
        except NameError: pass
        bpy.data.objects.remove(o,do_unlink=True); rep[n]='removed'
def cull(name,test):
    o=bpy.data.objects[name]; mw=o.matrix_world
    if o.data.users>1: o.data=o.data.copy()
    bm=bmesh.new(); bm.from_mesh(o.data); kill=[]
    for f in bm.faces:
        vs=[uvz(mw@v.co) for v in f.verts]
        cu=sum(x[0] for x in vs)/len(vs); cv=sum(x[1] for x in vs)/len(vs); cz=sum(x[2] for x in vs)/len(vs)
        if test(cu,cv,cz,vs): kill.append(f)
    n0=len(bm.faces); bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(o.data); bm.free(); rep[name]='%d -> %d faces'%(n0,n0-len(kill))
out_test=lambda cu,cv,cz,vs: cu>17.27 and OUTV[0]<cv<OUTV[1] and cz>140.5 and min(x[0] for x in vs)>17.26
cull('QF_qe_cover_wall_windows_kept_red_UNVERIFIED',lambda cu,cv,cz,vs: neardiag(cu,cv) and cz>140.5)
cull('QE_CCIS_window_units_entrances_UNVERIFIED',lambda cu,cv,cz,vs: neardiag(cu,cv) and cz>140.5)
lowroof=lambda cu,cv,cz,vs: inblock(cu,cv) and 140.5<cz and max(x[2] for x in vs)<154.75 and (cz<141.8 or neardiag(cu,cv))
cull('Center for Computing and Information Science roof (LiDAR)',lambda cu,cv,cz,vs: lowroof(cu,cv,cz,vs) or (out_test(cu,cv,cz,vs) and not 140.5<cz<141.0 or (out_test(cu,cv,cz,vs) and max(x[2] for x in vs)>141.8)))
for n in ('el coping strips Center for Computing and Information Science (','ek coping caps Center for Computing and Information Science (ge'):
    full=[o.name for o in bpy.data.objects if o.name.startswith(n)][0]
    cull(full,lambda cu,cv,cz,vs: (inblock(cu,cv) and 140.5<cz<154.75) or out_test(cu,cv,cz,vs))
cull('QF_CCIS_windows_red_frames_spandrels_brackets_photo',lambda cu,cv,cz,vs: out_test(cu,cv,cz,vs) and cz>153.5)
# (4) east wall bottom up to 140.6: only the east box island (the one with verts at u 17.25)
o=bpy.data.objects['WS374_CCIS_high_block_E_N_walls_LIDAR_UNVERIFIED']; mw=o.matrix_world; mwi=mw.inverted()
bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
seed=[v for v in bm.verts if uvz(mw@v.co)[0]>17.2][0]; isl={seed}; st=[seed]
while st:
    a=st.pop()
    for e in a.link_edges:
        b=e.other_vert(a)
        if b not in isl: isl.add(b); st.append(b)
k=0
for v in isl:
    w=mw@v.co
    if w.z<137.5: w.z=140.6; v.co=mwi@w; k+=1
bm.to_mesh(o.data); bm.free(); o.data.update(); rep['east wall island verts %d, bottom verts raised'%len(isl)]=k
for kk,vv in rep.items(): print('F375A',kk,vv,flush=True)
