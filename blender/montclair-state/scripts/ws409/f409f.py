# ws409 f409f (CHAIN): Dickson low block NE corner. insp409e: the last north-wall face (x -131.6..-130.1) and the two east-wall faces
# behind the brick skin top out at 144.3-144.6, up to 1 m under the roof edge (145.26), so from the NE lawn you look up into a dark
# triangle under the roof. Their top verts raised to the roof edge.
import bpy
o=bpy.data.objects['Dickson Hall walls']; me=o.data; mw=o.matrix_world; mi=mw.inverted()
assert me.users==1
n=0
for v in me.vertices:
    p=mw@v.co
    if -131.7<p.x<-129.9 and 145.9<p.y<149.3 and 144.2<p.z<144.8:
        print('F409f vert (%.2f,%.2f) z %.2f -> 145.26'%(p.x,p.y,p.z),flush=True); p.z=145.26; v.co=mi@p; n+=1
assert 2<=n<=12, n
me.update()
print('F409f done',n,flush=True)
