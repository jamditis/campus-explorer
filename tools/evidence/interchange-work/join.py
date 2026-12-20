import seamq as q,numpy as np,math,sys
E=q.load(sys.argv[1]);L=math.hypot(75.1,182.1);hx,hy=75.1/L,182.1/L
G=np.concatenate([t for e,t in E if 'SW_ground' in e['mesh'] or 'skirt' in e['mesh']])
at=lambda s,t:float(q.top(G,470.5+hx*s+hy*t,811.1+hy*s-hx*t))
T=np.arange(-10.5,10.4,.25);a=np.array([at(-3.02,t) for t in T]);b=np.array([at(-2.98,t) for t in T]);d=b-a
print('join step cm, t -10.5..10.4:',(d*100).round(1).tolist());m=abs(T)<6;print('road max |step|',np.nanmax(abs(d[m])).round(3),'nan',np.isnan(d).sum())
