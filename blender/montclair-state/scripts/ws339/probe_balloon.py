import time
def avail():
    for l in open('/proc/meminfo'):
        if l.startswith('MemAvailable'): return int(l.split()[1])//1024
def total(): 
    for l in open('/proc/meminfo'):
        if l.startswith('MemTotal'): return int(l.split()[1])//1024
blocks=[]
print('start avail', avail(), 'total', total(), flush=True)
for i in range(30):
    a=avail()
    if a < 1300: print('stop at floor', a, flush=True); break
    blocks.append(bytearray(100*1024*1024))
    for j in range(0, len(blocks[-1]), 4096): blocks[-1][j]=1
    time.sleep(2)
    print(i, 'held', len(blocks)*100, 'avail', avail(), flush=True)
blocks=[]
for k in range(10):
    time.sleep(3); print('after release', avail(), flush=True)
