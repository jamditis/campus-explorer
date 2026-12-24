"""Sloped metal skirts round flat roofs, and other trims drawn along an outline whose sides have
materials of their own. Pure; faces are rings of (s, u, z) that look out, an outline is
anticlockwise as seen from above.
"""

import math

from .lines import mitre
from .relief import merged
from .seams import ribs


def _ways(points, closed):
    """The way out, mitred, at each point of an outline."""
    pairs = list(zip(points, [*points[1:], points[0]], strict=True))
    out = []
    for p, q in pairs if closed else pairs[:-1]:
        n = math.dist(p, q)
        out.append(((q[1] - p[1]) / n, (p[0] - q[0]) / n))
    if closed:
        return [mitre(out[k - 1], out[k]) for k in range(len(out))]
    return [out[0], *(mitre(a, b) for a, b in zip(out, out[1:], strict=False)), out[-1]]


def along(points, profile, whats, closed=False):
    """A band along an outline as {what: faces}. `profile` is an anticlockwise ring of (out, z);
    `whats` names the material of each of its edges, and the last one that of the two ends of a
    band that is not `closed`."""
    n, rows = len(profile), []
    for (s, u), (x, y) in zip(points, _ways(points, closed), strict=True):
        rows.append([(s + o * x, u + o * y, z) for o, z in profile])
    out = {}
    for a, b in zip(rows, [*rows[1:], rows[0]] if closed else rows[1:], strict=False):
        for j, what in zip(range(n), whats, strict=False):
            ring = [a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]]
            out.setdefault(what, []).append(ring)
    if not closed:
        out.setdefault(whats[n], []).extend([rows[0], rows[-1][::-1]])
    return out


def seamed(faces, n, what="seam"):
    """The standing seams on sloping `faces`: `n` has their `pitch`, `rib` (width), `high`."""
    made = [f for ring in faces for f in ribs(ring, n["pitch"], n["rib"], n["high"], 0.02)]
    return {what: made}


def skirt(points, z, n, closed=False):
    """A skirt whose lip follows `points` at the level `z`: {"green", "fascia", "soffit", "rim"}.
    `n` has the slope's `run` and `rise`, the `fascia` under the lip, how far the soffit reaches
    `inner`, the width of the level `rim`, how far its back goes `down` from it, and the seams."""
    run, top, low = n["run"], z + n["run"] * n["rise"], z - n["fascia"]
    back = -run - n["rim"]
    profile = [(n.get("nose", 0.0), low), (0.0, z), (-run, top), (back, top)]
    profile += [(back, top - n["down"]), (-n["inner"], top - n["down"]), (-n["inner"], low)]
    whats = ["fascia", "green", "rim", "rim", "dark", "dark", "soffit", "dark"]
    if back > -n["inner"]:
        profile[4:] = [(back, low)]
        whats = ["fascia", "green", "rim", "rim", "soffit", "dark"]
    made = along(points, profile, whats, closed)
    return merged(made, seamed(made["green"], n, "green"))
