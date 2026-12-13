# ws384 f384a: NEXT (1) CCIS high block eave brackets. The architect's Oct 2018 exterior photos (Clarke Caton Hintz, refs/cch_mallory/
# 181018_432 and 181018_437, never committed) show large dark red scrolled brackets under every CCIS eave, a few metres apart and one
# near each side of a corner. The model's north and east eaves (WS375 east of the step, WS383 west of it) had soffit and fascia only.
# Change: new object WS384_CCIS_high_block_eave_brackets_UNVERIFIED, dark red (WS375 material), under the north eave (u -4.6..17.26)
# and the east eave (v 23..56.56). Each bracket is a corbel profile (0.20 m wide, 0.80 m tall, as deep as the soffit), back face 3 cm
# into the wall, top 1 cm into the soffit. Positions: a regular spacing (~2.8 m north, ~3.2 m east), each moved up to 1 m along the
# eave until rays show plain wall (stucco named '...windows' counts as wall) (no glass/window/frame material) behind it; wall and soffit found by rays at each spot.
# UNVERIFIED: bracket count, spacing and profile are read from photos of other CCIS eaves; no photo of the north or east eave.
import bpy, bmesh, re
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
red=bpy.data.materials['WS375_CCIS_high_block_eave_darkred']
ref=bpy.data.objects['WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED']; cols=list(ref.users_collection)
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def ray(st,d,maxd=4.0):
    for _ in range(8):
        hit,loc,n,i,ob,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: return None
        if ob.hide_render or ob.name.startswith(('Context_skirt','BD_farfield')) or ob.name.startswith('WS384'): st=loc+d*0.005; continue
        me=ob.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
        mn=me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else 'None'
        return loc,ob.name,mn
    return None
BAD=re.compile(r'glass|window|frame|mullion|sash|door|louv',re.I)
# eaves: (name, along axis T, outward N, fixed coord of fascia inner face, candidates along T)
EAVES=[('N',U,V,57.03,[-4.0,-1.2,1.6,4.4,7.2,10.0,12.8,15.6,16.85],(-4.35,16.95)),
       ('E',V,U,18.10,[24.0,27.2,30.4,33.6,36.8,40.0,43.2,46.4,49.6,52.8,56.0],(23.4,56.1))]
WID,H=0.20,0.80
PROF=[(-0.03,0.01),(1.0,0.01),(1.0,-0.12),(0.80,-0.20),(0.60,-0.32),(0.45,-0.50),(0.36,-0.68),(0.30,-0.84),(0.22,-1.0),(-0.03,-1.0)]
bm=bmesh.new(); placed=[]
for nm,T,N,fin,cands,lim in EAVES:
    for c in cands:
        ok=None
        for dt in (0,0.3,-0.3,0.6,-0.6,0.9,-0.9):
            t=c+dt
            if not (lim[0]<=t<=lim[1]): continue
            # point under the soffit, ~0.25 m inside the fascia, in (u,v)
            def P(tt,d_in,z):
                return (W(tt,fin-d_in,z) if nm=='N' else W(fin-d_in,tt,z))
            # soffit underside near the wall and near the fascia (ray up from z 152.5)
            up1=ray(P(t,0.30,152.5),Z); 
            if not up1: print('F384A',nm,'t %.2f no soffit'%t,flush=True); continue
            zs=up1[0].z
            # wall: ray inward from inside the soffit space at 3 heights x 3 offsets
            hits=[]; badh=None; wall=[]
            for zz in (zs-0.15,zs-0.45,zs-0.75):
                for o in (-0.12,0,0.12):
                    r=ray(P(t+o,0.10,zz),-N,3.0)
                    if not r: badh=('nohit',zz,o); break
                    a=uvz(r[0]); wall.append(a[1] if nm=='N' else a[0]); hits.append(r[2])
                    if any(BAD.search(x) and 'stucco' not in x.lower() for x in (r[1],r[2])): badh=(r[1][:30],r[2],round(zz,2),o); break
                if badh: break
            if badh: print('F384A',nm,'t %.2f skip'%t,badh,flush=True); continue
            wf=max(wall)  # outermost wall face
            if max(wall)-min(wall)>0.15: print('F384A',nm,'t %.2f uneven wall'%t,round(min(wall),2),round(wf,2),flush=True); continue
            D=fin-wf
            if not (0.25<D<1.2): print('F384A',nm,'t %.2f bad depth %.2f'%(t,D),flush=True); continue
            up2=ray(P(t,0.06,152.5),Z); zs2=up2[0].z if up2 else zs
            # soffit slope from the two up-rays (d = D-0.30 and D-0.06 measured from the wall)
            s=(zs2-zs)/max(0.24,0.01)
            z0=zs-s*(D-0.30)   # soffit underside at the wall
            if nm=='N' and t<2.95:  # west of the step: WS383 sloped soffit underside, v 56.55 z 154.12 -> v 57.03 z 153.94
                s=-0.18/0.48; z0=154.12+s*(wf-56.55)
            ok=(t,wf,D,z0,s,up1[2],set(hits)); break
        if not ok: print('F384A',nm,'cand %.2f NOT PLACED'%c,flush=True); continue
        t,wf,D,z0,s,smat,hs=ok
        def Q(dd,dz,side):
            d=dd*D if dd>0 else dd
            tt=t+side*WID/2
            zz=z0+s*max(d,0)+dz*H if dz<0 else z0+s*max(d,0)+dz
            return bm.verts.new(W(tt,wf+d,zz) if nm=='N' else W(wf+d,tt,zz))
        A=[Q(dd,dz,-1) for dd,dz in PROF]; B=[Q(dd,dz,1) for dd,dz in PROF]
        bm.faces.new(A); bm.faces.new(B[::-1]); n=len(PROF)
        for i in range(n): bm.faces.new([A[i],A[(i+1)%n],B[(i+1)%n],B[i]])
        placed.append((nm,round(t,2))); print('F384A placed',nm,'t %.2f wall %.2f depth %.2f soffit %.3f slope %.3f'%(t,wf,D,z0,s),smat,sorted(hs),flush=True)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('WS384_CCIS_high_block_eave_brackets_UNVERIFIED'); bm.to_mesh(me); bm.free(); me.materials.append(red)
ob=bpy.data.objects.new(me.name,me)
for c in cols: c.objects.link(ob)
print('F384A brackets',len(placed),placed,'faces',len(me.polygons),'cols',[c.name for c in cols],flush=True)
