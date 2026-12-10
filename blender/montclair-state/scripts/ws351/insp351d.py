import bpy, math
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for cam,tgt in (((52,150,140.5),(8,196,142.8)),((33.9,176.5,140.4),(19.5,188.6,142.6))):
    c=Vector(cam); f=(Vector(tgt)-c); f.z=0; f.normalize(); r=Vector((f.y,-f.x,0))
    for a in range(-12,13,2):
        for zt in (138.9,139.3,140.5):
            d=(f+r*math.tan(math.radians(a))); p=c+d*30; p.z=zt
            dd=(p-c).normalized()
            org=c.copy(); hit=None
            for k in range(6):
                ok,loc,n,i,ob,_=sc.ray_cast(dg,org,dd)
                if not ok: break
                if ob.name.startswith(('T_','Tree','tree')) or 'Tree' in ob.name or 'tree' in ob.name or 'Shrub' in ob.name or 'grass' in ob.name.lower(): org=loc+dd*0.01; continue
                me=ob.data; mat=me.materials[me.polygons[i].material_index].name if me.materials and i<len(me.polygons) and me.materials[me.polygons[i].material_index] else None
                hit='%s|%s|(%.1f,%.1f,%.2f) n(%.2f,%.2f)'%(ob.name[:45],mat,loc.x,loc.y,loc.z,n.x,n.y); break
            print('R cam%d a%+d z%.1f'%(int(cam[0]),a,zt),hit)
