# ws342 f342b: louvre on the Cole addition service panel read flat (slats were level 7 x 6 cm boxes in the same charcoal as the
# backing). Each slat is now tilted 40 deg about its long axis (outer edge down, like a weather louvre) and the recessed backing gets
# its own near-black material so the gaps read as depth. Size/type of the panel stays UNVERIFIED.
import bpy, bmesh, math
from mathutils import Matrix, Vector
TAG='F342B'; o=bpy.data.objects['WS339_Cole_addition_E_service_panel_UNVERIFIED']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen=set(); isl=[]
for f in bm.faces:
    if f.index in seen or f.material_index!=1: continue
    st=[f]; comp=[]; seen.add(f.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.edges:
            for b in e.link_faces:
                if b.index not in seen and b.material_index==1: seen.add(b.index); st.append(b)
    isl.append(comp)
def vol(c):
    vs={v for f in c for v in f.verts}; return vs
isl=[(c,vol(c)) for c in isl]
isl.sort(key=lambda t:-sum(f.calc_area() for f in t[0]))
back=isl[0]; slats=isl[1:]
print(TAG,'material-1 islands',len(isl),'backing area',round(sum(f.calc_area() for f in back[0]),2),flush=True)
assert 20<=len(slats)<=40
# wall normal from backing's largest face
nf=max(back[0],key=lambda f:f.calc_area()).normal.copy(); nf.z=0; nf.normalize()
ax=Vector((-nf.y,nf.x,0))
# which side is outside: slats sit proud of backing along +/-nf
bc=sum((v.co for v in back[1]),Vector())/len(back[1])
sc=sum((v.co for v in slats[0][1]),Vector())/len(slats[0][1])
out=nf if (sc-bc).dot(nf)>0 else -nf
ang=math.radians(40); sgn=1 if ax.cross(out).z<0 else -1
for c,vs in slats:
    cen=sum((v.co for v in vs),Vector())/len(vs)
    R=Matrix.Rotation(sgn*ang,3,ax)
    for v in vs: v.co=cen+R@(v.co-cen)
# check direction: outer-edge verts should be lower
c,vs=slats[0]; cen=sum((v.co for v in vs),Vector())/len(vs)
outer=[v for v in vs if (v.co-cen).dot(out)>0.02]; inner=[v for v in vs if (v.co-cen).dot(out)<-0.02]
dz=sum(v.co.z for v in outer)/max(1,len(outer))-sum(v.co.z for v in inner)/max(1,len(inner))
if dz>0:
    for c,vs in slats:
        cen=sum((v.co for v in vs),Vector())/len(vs); R=Matrix.Rotation(-2*sgn*ang,3,ax)
        for v in vs: v.co=cen+R@(v.co-cen)
    print(TAG,'flipped tilt',flush=True)
m=bpy.data.materials.get('WS342_Louvre_backing_black_UNVERIFIED') or bpy.data.materials['WS339_Louvre_charcoal_UNVERIFIED'].copy()
m.name='WS342_Louvre_backing_black_UNVERIFIED'
bs=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; bs.inputs['Base Color'].default_value=(0.012,0.012,0.014,1); bs.inputs['Roughness'].default_value=0.9
if m.name not in [x.name for x in me.materials if x]: me.materials.append(m)
mi=[x.name for x in me.materials].index(m.name)
for f in back[0]: f.material_index=mi
bm.to_mesh(me); bm.free(); me.update(); print(TAG,'slats tilted',len(slats),'backing mi',mi,'dz',round(dz,3),flush=True)
