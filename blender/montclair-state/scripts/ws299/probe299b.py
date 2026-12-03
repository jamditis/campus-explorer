# ws299 probe (no save): corners of COLE_plaza_deck_bs's boundary in the SW quadrant (x<-180, y<-70) and the curb object's verts there
import bpy, bmesh
SRC='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr,to): to.objects=['COLE_plaza_deck_bs','COLE_plaza_edge_bs','Terrain_LiDAR_DTM_1m']
D,C,T=to.objects
mw=D.matrix_world; bm=bmesh.new(); bm.from_mesh(D.data)
bv=set()
for e in bm.edges:
    if e.is_boundary: bv.update(e.verts)
P=sorted([(round((mw@v.co).x,2),round((mw@v.co).y,2),round((mw@v.co).z,2)) for v in bv if (mw@v.co).y<-72],key=lambda p:p[1],reverse=True)
print('DECKB',len(P)); print('DECKB',P[::1][:200])
cm=C.matrix_world
cv=[cm@v.co for v in C.data.vertices]
sw=[v for v in cv if v.y<-72 and v.x<-180]
print('CURB sw verts',len(sw), 'z',min((v.z for v in sw),default=0),max((v.z for v in sw),default=0))
print('CURB sample',[(round(v.x,2),round(v.y,2),round(v.z,2)) for v in sw[:40]])
tm=T.matrix_world
tv=[tm@v.co for v in T.data.vertices]
tt=[(round(v.x,1),round(v.y,1),round(v.z,2)) for v in tv if -201<v.x<-185 and -90<v.y<-72]
print('TERR',len(tt),sorted(tt)[:200])
print('TERR mods',[ (m.type,m.name) for m in T.modifiers])
