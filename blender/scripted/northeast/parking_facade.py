"""Precast parking deck faces with shallow bays at the actual slab levels."""

import math

import kit


def _rectangle(builder, point, a, b, low, high, material):
    if b > a and high > low:
        builder.faces([point(a, low), point(b, low), point(b, high), point(a, high)],
                      [(0, 1, 2, 3)], material)  # fmt: skip


def _bay(builder, point, start, end, low, high, rise, depth, wall, lining):
    if rise:
        middle, radius = (start + end) / 2, (end - start) / 2
        angles = [math.pi * i / 12 for i in range(13)]
        head = [(middle - radius * math.cos(a), high - rise + rise * math.sin(a)) for a in angles]
        for (a, za), (b, zb) in zip(head[:-1], head[1:], strict=True):
            builder.faces([point(a, za), point(b, zb), point(b, high), point(a, high)],
                          [(0, 1, 2, 3)], wall)  # fmt: skip
    else:
        head = [(start, high), (end, high)]

    loop = [(start, low), (end, low), *reversed(head)]
    count = len(loop)
    outer = [point(s, z) for s, z in loop]
    inner = [point(s, z, depth) for s, z in loop]
    faces = [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
    builder.faces(outer + inner, faces, wall)
    builder.faces(inner, [tuple(range(count))], lining)


def _level(builder, point, length, floor, pitch, level, count, spec, wall, lining):
    low = floor + 1.06
    high = floor + pitch - 0.40
    _rectangle(builder, point, 0, length, floor, low, wall)
    _rectangle(builder, point, 0, length, high, floor + pitch, wall)

    # Solid corners meet the adjacent return without crossing the recessed bays.
    margin = spec["depth"] + 0.3
    bay = (length - 2 * margin) / count
    _rectangle(builder, point, 0, margin, low, high, wall)
    _rectangle(builder, point, length - margin, length, low, high, wall)
    for i in range(count):
        a = margin + i * bay
        _rectangle(builder, point, a, a + 0.38, low, high, wall)
        _rectangle(builder, point, a + bay - 0.38, a + bay, low, high, wall)
        left, right = a + 0.38, a + bay - 0.38
        if level == 0:
            channel = (right - left) / 3
            for j in range(3):
                start = left + j * channel
                _bay(builder, point, start, start + channel - 0.23, low, high, 0,
                     spec["depth"], wall, lining)  # fmt: skip
                _rectangle(builder, point, start + channel - 0.23, start + channel,
                           low, high, wall)  # fmt: skip
        else:
            rise = min(high - low - 0.25, spec["arch_rise"]) if level == 1 else 0
            _bay(builder, point, left, right, low, high, rise, spec["depth"], wall, lining)


def build(builder, ring, levels, spec, wall):
    base, floor, roof_deck, count = levels
    pitch = (roof_deck - floor) / count
    lining = kit.mat("concrete", "parking_facade_bay_back", kit.srgb("#484746"), rough=0.93)
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

        def point(s, z, depth=0.0, a=a, dx=dx, dy=dy):
            return a[0] + s * dx - depth * dy, a[1] + s * dy + depth * dx, z

        if length < 2 * spec["depth"] + 7.0:
            _rectangle(builder, point, 0, length, base, roof_deck, wall)
            continue
        _rectangle(builder, point, 0, length, base, floor, wall)
        bays = max(1, round((length - 2 * spec["depth"]) / spec["spacing"]))
        for level in range(count):
            _level(builder, point, length, roof_deck - (level + 1) * pitch, pitch,
                   level, bays, spec, wall, lining)  # fmt: skip
