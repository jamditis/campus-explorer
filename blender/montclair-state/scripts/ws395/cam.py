import sys
O=(5.04,191.07); U=(0.9188,-0.3947); V=(0.3947,0.9188)
def w(u,v,z): return (O[0]+U[0]*u+V[0]*v, O[1]+U[1]*u+V[1]*v, z)
a=[float(x) for x in sys.argv[1:]]
c=w(*a[0:3]); t=w(*a[3:6])
print('%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%g'%(c+t+(a[6],)))
