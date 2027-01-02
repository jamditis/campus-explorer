import json, os
P = json.load(open(os.path.join(os.path.dirname(__file__), '../town/bloomfield/plan.json')))
x0, y0 = P['box'][0], P['box'][1]
G, S = P['ground'], P['step']
def h(x, y):
    i, j = (x - x0) / S, (y - y0) / S
    a, b = int(i), int(j); fx, fy = i - a, j - b
    at = lambda p, q: G[min(q, len(G) - 1)][min(p, len(G[0]) - 1)]
    return (at(a, b) * (1 - fx) + at(a + 1, b) * fx) * (1 - fy) + (at(a, b + 1) * (1 - fx) + at(a + 1, b + 1) * fx) * fy
