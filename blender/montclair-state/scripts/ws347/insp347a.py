# ws347 read-only: dry court plants (count/size/material nodes), gravel strip cobble sizes + wall side, #245 walk-bed shrubs (data users, verts, modifiers)
import bpy, bmesh, math
from mathutils import Vector
OB=bpy.data.objects
def isl(bm,pred=lambda f:True):
    seen=set(); out=[]
    for f in bm.faces:
        if f.index in seen or not pred(f): continue
        st=[f]; g=[]; seen.add(f.index)
        while st:
            x=st.pop(); g.append(x)
            for e in x.edges:
                for h in e.link_faces:
                    if h.index not in seen and pred(h): seen.add(h.index); st.append(h)
        out.append(g)
    return out
o=OB['WS39_Cole_court_low_plants_rows_UNVERIFIED'.replace('WS39','WS339')]; me=o.data
mn=[m.name for m in me.materials]; print('PL mats',mn,flush=True)
DI=mn.index('WS346_Court_low_plants_dry_straw_UNVERIFIED')
bm=bmesh.new(); bm.from_mesh(me)
D=isl(bm,lambda f:f.material_index==DI)
print('PL dry islands',len(D),flush=True)
for g in D[:60]:
    vs={v for f in g for v in f.verts}; P=[v.co for v in vs]
    print('DRY',len(g),[round(min(p[i] for p in P),2) for i in range(3)],[round(max(p[i] for p in P),2) for i in range(3)],flush=True)
bm.free()
m=bpy.data.materials['WS346_Court_low_plants_dry_straw_UNVERIFIED']
for n in m.node_tree.nodes:
    s=n.type+' '+n.name
    if n.type=='VALTORGB': s+=' '+str([tuple(round(c,3) for c in e.color) for e in n.color_ramp.elements])
    if n.type=='HUE_SAT': s+=' '+str([round(n.inputs[k].default_value,3) for k in ('Hue','Saturation','Value')])
    if n.type=='BSDF_PRINCIPLED': s+=' rough %.2f'%n.inputs['Roughness'].default_value
    print('DRYMAT',s,flush=True)
for l in m.node_tree.links: print('DRYLINK',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name,flush=True)
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; me=pb.data; mn=[x.name for x in me.materials]; print('PB mats',mn,flush=True)
CI=mn.index('WS345_Cobble_grey_UNVERIFIED'); bm=bmesh.new(); bm.from_mesh(me)
C=isl(bm,lambda f:f.material_index==CI); import collections
sz=[]
for g in C:
    vs={v for f in g for v in f.verts}; P=[v.co for v in vs]; c=sum(P,Vector())/len(P)
    sz.append(max((p-c).xy.length for p in P)*2)
sz.sort(); print('COB n',len(C),'diam min/med/max',round(sz[0],3),round(sz[len(sz)//2],3),round(sz[-1],3),flush=True)
for g in C[:6]:
    vs={v for f in g for v in f.verts}; P=[v.co for v in vs]; c=sum(P,Vector())/len(P)
    print('COBS',[round(x,3) for x in c],'zmin',round(min(p.z for p in P),3),'zmax',round(max(p.z for p in P),3),flush=True)
bb=[pb.matrix_world@Vector(c) for c in pb.bound_box]; print('PB bb',[round(f(p[i] for p in bb),2) for f in (min,max) for i in range(3)],flush=True)
bm.free()
a=math.radians(-13.55); U=Vector((math.cos(a),math.sin(a))); N=Vector((-U.y,U.x))
for side in 'NS':
    bed=OB['WS330_Cole_walk_bed_%s_under_shrubs_UNVERIFIED'%side]
    ns=[v.co.xy.dot(N) for v in bed.data.vertices]; us=[v.co.xy.dot(U) for v in bed.data.vertices]
    for o in OB:
        if o.name.startswith(('WS13_','WS346_')) and ('Cole_SW_bed' in o.name or 'Cole_walk_bed' in o.name) and min(ns)-0.2<o.location.xy.dot(N)<max(ns)+0.2 and min(us)-0.2<o.location.xy.dot(U)<max(us)+0.2:
            print('SHR',side,o.name,o.data.name,'users',o.data.users,'nv',len(o.data.vertices),'nf',len(o.data.polygons),'dims',[round(x,2) for x in o.dimensions],'scale',[round(x,2) for x in o.scale],'mods',[(m.type,m.name) for m in o.modifiers],'mats',[x.name for x in o.data.materials if x],flush=True)
