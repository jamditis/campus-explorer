"""What no photograph shows, taken out of finished parts into objects of its own. Pure.

A visitor sees the same faces; the object's name says which of them are inferred (AGENTS.md rule 2).
"""

OFF = 0.002


def apart(parts, zones):
    """`parts` ([(label, [(key, faces), ...], rods), ...]) with the faces and rods that lie whole
    in a zone moved to a part `_<name>_UNVERIFIED`. A zone has a `name` and the `part` it cuts,
    and may bound `s`, `u` and `z` and name one material `key`; what it leaves out is not bounded.
    """
    left = {label: (list(pieces), list(rods)) for label, pieces, rods in parts}
    found = {}
    for zone in zones:
        pieces, rods = left[zone["part"]]
        stay, taken = [], []
        for key, faces in pieces:
            if zone.get("key", key) != key:
                stay.append((key, faces))
                continue
            inside = [_within(face, zone) for face in faces]
            for held, to in ((True, taken), (False, stay)):
                some = [f for f, is_in in zip(faces, inside, strict=True) if is_in == held]
                if some:
                    to.append((key, some))
        loose = [r for r in rods if zone.get("key", r[0]) == r[0] and _within(r[2:4], zone)]
        if not taken and not loose:
            raise ValueError(f"nothing of {zone['part']!r} lies in the zone {zone['name']}")
        left[zone["part"]] = stay, [r for r in rods if r not in loose]
        more = found.setdefault(f"_{zone['name']}_UNVERIFIED", ([], []))
        more[0].extend(taken)
        more[1].extend(loose)
    return [(label, *held) for label, held in (*left.items(), *found.items()) if any(held)]


def _within(points, zone):
    return all(
        zone[axis][0] - OFF <= p[k] <= zone[axis][1] + OFF
        for k, axis in enumerate("suz")
        if axis in zone
        for p in points
    )
