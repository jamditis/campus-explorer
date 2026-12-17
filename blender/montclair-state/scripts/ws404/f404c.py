# ws404 f404a: Life Hall north tile pavilion gets the ws403 clean hip treatment, and the hip/ridge caps on both pavilions are refitted.
# (1) apply geo404 (lh404_xyz.json: straight hips, straight valleys into the pale band) and flat-shade the touched membrane faces;
# (2) Life Hall roof shader: both pavilion tile masks follow their two valley lines (prep404); W replaces the ws403 45-degree approximation, N replaces the v>87.3/u<13.8 box;
#     both pavilions: near-flat faces below the flat top (z < 147.70) count as slope, so hips no longer show pale triangles;
# (3) cap tiles (new faces take tcol colours sampled from the old pieces): drop old cap pieces on both pavilions and on the pale band hip at u~12 (scan hips), add half-round barrel caps along the new
#     hips and along the crease between hip tops and valley tops (caps404.json).
import bpy, bmesh, json, math
from mathutils import Vector
S='/workspace/nj-scenes/montclair-state/scripts/ws404/'
P={int(k):x for k,x in json.load(open(S+'lh404_xyz.json')).items()}
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1
Mi=ob.matrix_world.inverted()
for i,w in P.items(): me.vertices[i].co=Mi@Vector(w)
ps=set(P); f=0
for p in me.polygons:
    if p.material_index==0 and any(i in ps for i in p.vertices): p.use_smooth=False; f+=1
me.update()
cj=json.load(open(S+'caps404.json')); m=cj['masks']
nt=bpy.data.materials['Roof_tile_or_membrane__life_ws401'].node_tree; N=nt.nodes; L=nt.links
def math_(name,op,a=None,b=None):
    n=N.new('ShaderNodeMath'); n.name=name; n.operation=op
    for k,x in enumerate((a,b)):
        if isinstance(x,(int,float)): n.inputs[k].default_value=x
        elif x is not None: L.new(x,n.inputs[k])
    return n
uo=N['LH401_u'].outputs[0]; vo=N['LH401_v'].outputs[0]
ms={}
for key,(a,b,c) in sorted(m.items()):
    au=math_('LH404_%s_au'%key,'MULTIPLY',uo,a); bv=math_('LH404_%s_bv'%key,'MULTIPLY',vo,b)
    s=math_('LH404_%s_s'%key,'ADD',au.outputs[0],bv.outputs[0]); ms[key]=math_('LH404_%s_gt'%key,'GREATER_THAN',s.outputs[0],c)
kN=sorted(k for k in ms if k[0]=='N'); kW=sorted(k for k in ms if k[0]=='W')
nm=math_('LH404_boxN','MULTIPLY',ms[kN[0]].outputs[0],ms[kN[1]].outputs[0])
box=N['LH401_box']; L.new(nm.outputs[0],box.inputs[0])
g1=math_('LH404_W_u0','LESS_THAN',uo,0.0); g2=math_('LH404_W_v55','GREATER_THAN',vo,55.0); g3=math_('LH404_W_v82','LESS_THAN',vo,82.0)
wa=math_('LH404_W_a','MULTIPLY',ms[kW[0]].outputs[0],ms[kW[1]].outputs[0]); wb=math_('LH404_W_b','MULTIPLY',g1.outputs[0],g2.outputs[0])
wc=math_('LH404_W_c','MULTIPLY',wa.outputs[0],wb.outputs[0]); wm=math_('LH404_boxW','MULTIPLY',wc.outputs[0],g3.outputs[0])
L.new(wm.outputs[0],box.inputs[1])
zl=math_('LH404_zlow','LESS_THAN',N['LH401_pos'].outputs['Z'],147.70)
sl=N['LH401_slope']; s1=[x for x in sl.inputs if x.is_linked and x.links[0].from_node.name=='LH401_nz1'][0]
mx=math_('LH404_flatok','MAXIMUM',N['LH401_nz1'].outputs[0],zl.outputs[0]); L.new(mx.outputs[0],s1)
# caps
co=bpy.data.objects['Life Hall hip + ridge cap tiles']; cm=co.data; assert cm.users==1
CM=co.matrix_world; CMi=CM.inverted()
U=(0.9777832367586061,-0.20961856290382183); V=(0.20961856290382183,0.9777832367586061)
bm=bmesh.new(); bm.from_mesh(cm); bm.verts.ensure_lookup_table()
TC=bm.faces.layers.float_color.get('tcol'); import random; random.seed(404)
pal=[tuple(fc[TC]) for fc in bm.faces] if TC else []
print('F404 tcol samples',len(pal),pal[:3])
seen=set(); drop=[]; keep=0
for v0 in bm.verts:
    if v0.index in seen: continue
    comp=[]; st=[v0]; seen.add(v0.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    c=sum((CM@x.co for x in comp),Vector())/len(comp); u=c.x*U[0]+c.y*U[1]; vv=c.x*V[0]+c.y*V[1]
    if (vv>80 and u<16) or (u<-1 and 55<vv<80): drop+=comp
    else: keep+=1
nd=len(drop); bmesh.ops.delete(bm,geom=drop,context='VERTS')
up=Vector((0,0,1)); npieces=0
def piece(A,t,s,nr,L0,r0,r1,seg=8):
    global npieces
    ring=[]
    for x,r in ((0,r0),(L0,r1)):
        ring.append([bm.verts.new(CMi@(A+t*x+(s*math.cos(math.pi*j/seg)+nr*math.sin(math.pi*j/seg))*r)) for j in range(seg+1)])
    col=random.choice(pal) if pal else None
    for j in range(seg):
        fc=bm.faces.new((ring[0][j],ring[1][j],ring[1][j+1],ring[0][j+1]))
        if col: fc[TC]=col
    npieces+=1
for kind,segs in (('hip',cj['hips']),('ridge',cj['ridges'])):
    for a,b in segs:
        A=Vector(a); B=Vector(b)
        if A.z>B.z: A,B=B,A
        if kind=='hip': A=A-(B-A).normalized()*0.12
        A=A+Vector((0,0,-0.04)); B=B+Vector((0,0,-0.04))
        t=(B-A); Lt=t.length; t.normalize(); s=t.cross(up).normalized(); nr=s.cross(t).normalized()
        if nr.z<0: nr=-nr; s=-s
        k=max(1,round((Lt-0.05)/0.42))
        for i in range(k):
            x0=i*(Lt-0.05)/k
            piece(A+t*x0,t,s,nr,(Lt-0.05)/k+0.06,0.125,0.105)
bm.normal_update(); bm.to_mesh(cm); bm.free(); cm.update()
for p in cm.polygons: p.use_smooth=True
ob['mx_note_ws404']='N pavilion clean hips; both tile masks on valley lines (%d verts, %d flat faces); N tile mask follows valleys; z<147.70 counts as slope in both pavilions'%(len(P),f)
co['mx_note_ws404']='caps refitted: dropped %d verts of old pieces (%d other pieces kept), added %d barrel pieces on new hips and creases'%(nd,keep,npieces)
print('F404 ws404a',ob['mx_note_ws404'],'|',co['mx_note_ws404'])
