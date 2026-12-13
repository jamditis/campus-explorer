# ws389 insp389a (read-only): CCIS high block north wall line. Rays south (-V) from v 66 at several heights along u -6..19 give the
# first surface hit (north wall face / eave fascia) with object and material; rays down from z 170 at v 55.5..59.5 give the eave edge.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ray(o,d):
    r,loc,n,fi,ob,_=sc.ray_cast(dg,o,d)
    if not r: return None
    mt=None
    try:
        me=ob.data; mi=me.polygons[fi].material_index if fi<len(me.polygons) else 0; mt=me.materials[mi].name if me.materials and me.materials[mi] else None
    except Exception: pass
    return loc,ob.name,mt
for z in (139.5,141.0,144.0,148.0,151.0,153.5,154.3):
    for u in range(-6,20):
        p=O+U*u+V*66; h=ray(Vector((p.x,p.y,z)),-V)
        if h: uu,vv,zz=uvz(h[0]); print('INSP389A S-ray z %.1f u %5.1f -> v %.2f %s | %s'%(z,u,vv,h[1][:60],h[2]),flush=True)
        else: print('INSP389A S-ray z %.1f u %5.1f -> none'%(z,u),flush=True)
for u in (-5,-3,-1,1,3,5,8,11,14,16.5,17.5):
    row=[]
    for vv in (55.5,56.0,56.5,57.0,57.5,58.0,58.5,59.0,59.5,60.0):
        p=O+U*u+V*vv; h=ray(Vector((p.x,p.y,170)),Vector((0,0,-1)))
        row.append('%.1f:%s'%(vv,('%.2f/%s'%(h[0].z,h[1][:18])) if h else '-'))
    print('INSP389A down u %5.1f '%u+' '.join(row),flush=True)
