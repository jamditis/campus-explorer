# ws385 f385a: CCIS high block west eave (v ~34..56.5): dark red soffit like the north and east eaves.
# ray385a.out: west wall stucco at u -3.63..-3.70 for v 34.5..56 (glass recessed at u -3.44..-3.51); the eave underside is the
# tile roof's own underside (QF_CCIS_windows... object, 'Roof_tile_or_membrane'), sloping from z ~154.27 at u -4.0 to ~154.02 at
# u -4.6, edge near u -4.75, so the soffit showed tile colour from below. The architect's Oct 2018 photos
# (refs/cch_mallory/181018_432, 437; never committed) show dark red soffits and large dark red brackets under every CCIS eave.
# Change: new object WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED (WS375 dark red): (1) a soffit sheet 8 mm under the
# tile underside from the innermost to the outermost tile underside hit (up-rays every 0.02 m), stations every 0.25 m in v;
# (2) brackets: the QF object already has dark brackets over the piers at v ~34.5, 39.7, 45.4, 50.8 (listed below); none added.
# UNVERIFIED: no photo of the west eave; soffit colour and brackets copied from the photos of other CCIS eaves.
import bpy, bmesh, re
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
red=bpy.data.materials['WS375_CCIS_high_block_eave_darkred']
ref=bpy.data.objects['WS384_CCIS_high_block_eave_brackets_UNVERIFIED']; cols=list(ref.users_collection)
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def ray(st,d,maxd=4.0):
    for _ in range(8):
        hit,loc,n,i,ob,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: return None
        if ob.hide_render or ob.name.startswith(('Context_skirt','BD_farfield','WS385')): st=loc+d*0.005; continue
        me=ob.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
        mn=me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else 'None'
        return loc,ob.name,mn
    return None
# existing QF brackets near the west eave
qf=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_PH_UNVERIFIED'] if 'QF_CCIS_windows_red_frames_spandrels_brackets_PH_UNVERIFIED' in bpy.data.objects else None
if qf is None:
    qf=[o for o in bpy.data.objects if o.name.startswith('QF_CCIS_windows_red_frames')][0]
mw=qf.matrix_world; ex=[]
for p in qf.data.polygons:
    mn=qf.data.materials[p.material_index].name if qf.data.materials else ''
    if 'bracke' not in mn.lower(): continue
    u,v,z=uvz(mw@p.center)
    if -5.5<u<-3.0 and 30<v<58 and z>152.0: ex.append((u,v,z))
cl=[]
for u,v,z in sorted(ex,key=lambda a:a[1]):
    if cl and v-cl[-1][-1][1]<0.5: cl[-1].append((u,v,z))
    else: cl.append([(u,v,z)])
EXV=[]
for c in cl:
    vs=[a[1] for a in c]; us=[a[0] for a in c]; zs=[a[2] for a in c]
    EXV.append(sum(vs)/len(vs)); print('F385A existing QF bracket v %.2f..%.2f u %.2f..%.2f z %.2f..%.2f n%d'%(min(vs),max(vs),min(us),max(us),min(zs),max(zs),len(c)),'mat',flush=True)
# soffit stations
def under(u,v):
    r=ray(W(u,v,152.6),Z,3.0)
    if r and r[2]=='Roof_tile_or_membrane' and r[1].startswith('QF_CCIS_windows'): return r[0].z
    return None
st=[]
v=34.0
while v<=56.55+1e-6:
    hits=[]; u=-3.60; info=None
    while u>-5.2:
        z=under(u,v)
        if z is not None: hits.append((u,z))
        elif info is None and not hits:
            r=ray(W(u,v,152.6),Z,3.0); info=(round(u,2),r[1][:30],r[2][:30],round(r[0].z,3)) if r else (round(u,2),'none')
        u=round(u-0.02,2)
    # contiguous run from the innermost tile hit
    run=[]
    for h in hits:
        if run and (abs(h[0]-run[-1][0])>0.021 or abs(h[1]-run[-1][1])>0.03): break
        run.append(h)
    if len(run)>=10:
        ui,zi=run[0]; ue,ze=run[-1]; s=(ze-zi)/(ui-ue)
        if -0.55<s<-0.25: st.append((v,ui,zi,s,ue))
        else: print('F385A station v %.2f rejected s %.3f'%(v,s),flush=True)
    else: print('F385A station v %.2f short run %d'%(v,len(run)),info,flush=True)
    v=round(v+0.25,2)
print('F385A stations',len(st),'v %.2f..%.2f'%(st[0][0],st[-1][0]),'inner u %.2f..%.2f'%(min(a[1] for a in st),max(a[1] for a in st)),'edge u %.2f..%.2f'%(min(a[4] for a in st),max(a[4] for a in st)),'slope %.3f..%.3f'%(min(a[3] for a in st),max(a[3] for a in st)),flush=True)
# stations where an existing QF bracket or frame cuts the run (inner u < -3.95 or edge u > -4.65): take the nearest clean
# station's inner and edge u and put z on the same plane (z 154.327 at u -3.88, slope -0.398 outward; all clean stations agree)
good=[a for a in st if not (a[4]>-4.65 or a[1]<-3.95)]
fixed=[]
for i,a in enumerate(st):
    if a in good: continue
    g=min(good,key=lambda b:abs(b[0]-a[0])); ui=g[1]; zi=g[2]+g[3]*(g[1]-ui)
    st[i]=(a[0],ui,zi,g[3],g[4]); fixed.append(a[0])
print('F385A stations patched from neighbours',fixed,flush=True)
for a in st[::8]: print('F385A st v %.2f inner u %.2f z %.3f slope %.3f edge u %.2f'%a,flush=True)
bm=bmesh.new()
def zs_at(sta,u): v,ui,zi,s,ue=sta; return zi+s*(ui-u)
runs=[[st[0]]]
for a in st[1:]:
    if a[0]-runs[-1][-1][0]<0.26: runs[-1].append(a)
    else: runs.append([a])
nsf=0
for r in runs:
    if len(r)<2: continue
    row=[]
    for sta in r:
        v,ui,zi,s,ue=sta; a0=ui+0.02; a1=ue-0.01
        row.append((bm.verts.new(W(a0,v,zs_at(sta,a0)-0.008)),bm.verts.new(W(a1,v,zs_at(sta,a1)-0.008))))
    for k in range(len(row)-1):
        bm.faces.new([row[k][0],row[k][1],row[k+1][1],row[k+1][0]]); nsf+=1
    print('F385A soffit run v %.2f..%.2f'%(r[0][0],r[-1][0]),flush=True)
placed=[]
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED'); bm.to_mesh(me); bm.free(); me.materials.append(red)
ob=bpy.data.objects.new(me.name,me)
for c in cols: c.objects.link(ob)
print('F385A soffit faces',nsf,'brackets',len(placed),placed,'faces',len(me.polygons),'cols',[c.name for c in cols],flush=True)
