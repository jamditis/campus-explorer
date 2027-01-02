# poses.py FIRST LAST TIME TAG: ahead at each point, and one turned to the fronts at every second point.
import json, sys
from ground import h
pts = json.load(open('points.json'))
a, b, t, tag = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
FIG = ['hawk', 'hawkette', 'screech']
out = []
for i in range(a, b):
    p = pts[i]; x, z = p['q'][0], 7040 - p['q'][1]
    for kind, (dx, dy) in (('a', p['h']), ('f', p['n'])):
        if kind == 'f' and i % 2: continue
        out.append({'name': f'{tag}{i:04d}{kind}', 'away': 'bloomfield', 'mode': 'walk', 'view': 'third',
                    'camera': [round(x, 1), round(h(x, 7040 - z) + 1.8, 2), round(z, 1)],
                    'target': [round(x + dx * 10, 1), round(h(x + dx * 10, 7040 - z + dy * 10) + 1.65, 2), round(z - dy * 10, 1)], 'weather': 'clear',
                    'time': f'2027-01-15T{t}:00-05:00', 'walk': {'as': FIG[p['si'] % 3]}})
json.dump(out, open(f'{tag}{a:04d}.json', 'w'), indent=0)
print(len(out), sorted({pts[i]['st'] for i in range(a, b)}))
