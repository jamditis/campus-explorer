# Where a walker stands: one spot for each 5 m cell along every walk, path and crossing of the walking graphs, plus a lattice round each station.
import json, math
R = '../../../viewer/'
STATIONS = {'montclair': [(-23.7, -1106.2), (-444.4, 298.2)], 'bloomfield': [(-230.3, 7449.4), (-606, 6618)]}
for place, f in (('montclair', 'paths'), ('bloomfield', 'paths-bloomfield')):
    j = json.load(open(R + f + '.json')); n = j['nodes']; cells = {}
    for e in j['edges']:
        a, b, flags = e[0], e[1], e[2]
        if flags & 4 and not flags & 8: continue  # the middle of a street
        ax, az, bx, bz = n[2*a], n[2*a+1], n[2*b], n[2*b+1]
        steps = max(1, int(math.hypot(bx-ax, bz-az) / 1.5))
        for i in range(steps + 1):
            x, z = ax + (bx-ax)*i/steps, az + (bz-az)*i/steps
            cells.setdefault((int(x//5), int(z//5)), (round(x, 1), round(z, 1), 'walk'))
    lattice = [(sx+dx, sz+dz) for sx, sz in STATIONS[place] for dx in range(-45, 46, 5) for dz in range(-45, 46, 5)]
    if place == 'bloomfield':  # the whole of the town's station, its bridge and the old deck beside it (s along the tracks, v to the street)
        lattice += [(-212 + 0.2726*s + 0.9621*v, 7465 + 0.9621*s - 0.2726*v) for s in range(-145, 116, 4) for v in range(-32, 27, 4)]
    for x, z in lattice:  # a station spot looks from every floor there, so it takes the place of a walk spot's kind
        key = (int(x//5), int(z//5))
        cells[key] = (*cells[key][:2], 'station') if key in cells else (round(x, 1), round(z, 1), 'station')
    pts = sorted(cells.values(), key=lambda p: (int(p[0]//60), int(p[1]//60) * (1 if int(p[0]//60) % 2 == 0 else -1)))  # neighbours after each other
    json.dump(pts, open(f'points-{place}.json', 'w')); print(place, len(pts))
