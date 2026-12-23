"""The skin of a distance field as a closed mesh: surface nets on a grid with uneven steps."""

import numpy as np


def nets(field, lines):
    """Vertices and quads (anticlockwise from outside) of the zero level of `field`.

    `field` is negative inside and sampled at the crossings of the three sorted coordinate lists
    `lines`. Every cell the surface passes gets one vertex, the mean of the places where it cuts
    the cell's edges; every grid edge it cuts gets one quad round it. The mesh is closed as long
    as the outermost layer of the grid lies outside.
    """
    inside = field < 0
    cell = np.zeros(tuple(n - 1 for n in field.shape), int)
    corners = [np.s_[:-1], np.s_[1:]]
    for i in corners:
        for j in corners:
            for k in corners:
                cell += inside[i, j, k]
    where = np.nonzero((cell > 0) & (cell < 8))
    number = np.full(cell.shape, -1)
    number[where] = np.arange(len(where[0]))
    total, count = np.zeros((len(where[0]), 3)), np.zeros(len(where[0]))
    quads = []
    for axis in range(3):
        other = [a for a in range(3) if a != axis]
        low, high = [slice(None)] * 3, [slice(None)] * 3
        low[axis], high[axis] = np.s_[:-1], np.s_[1:]
        a, b = field[tuple(low)], field[tuple(high)]
        cut = np.nonzero((a < 0) != (b < 0))
        va, vb = a[cut], b[cut]
        t = va / (va - vb)
        at = np.empty((len(t), 3))
        for c in range(3):
            at[:, c] = lines[c][cut[c]]
        at[:, axis] += t * (lines[axis][cut[axis] + 1] - lines[axis][cut[axis]])
        ring = []
        for s, r in ((-1, -1), (0, -1), (0, 0), (-1, 0)):  # the four cells round the edge
            index = list(cut)
            index[other[0]] = cut[other[0]] + s
            index[other[1]] = cut[other[1]] + r
            vertex = number[tuple(index)]
            np.add.at(total, vertex, at)
            np.add.at(count, vertex, 1)
            ring.append(vertex)
        ring = np.stack(ring, 1)
        flip = (va < 0) == (axis == 1)
        ring[flip] = ring[flip][:, ::-1]
        quads.append(ring)
    return total / count[:, None], np.concatenate(quads)


def largest(verts, faces):
    """The mesh without loose crumbs: only its largest connected piece."""
    label = np.arange(len(verts))
    while True:
        low = label[faces].min(axis=1)
        new = label.copy()
        np.minimum.at(new, faces.ravel(), np.repeat(low, faces.shape[1]))
        new = new[new]
        if (new == label).all():
            break
        label = new
    keep = label == np.bincount(label).argmax()
    number = np.cumsum(keep) - 1
    return verts[keep], number[faces[keep[faces[:, 0]]]]


def open_edges(faces):
    """How many edges of a mesh lack their neighbour on the other side: 0 for a closed surface."""
    a = faces.ravel()
    b = np.roll(faces, -1, axis=1).ravel()
    n = faces.max() + 1
    there, back = np.unique(a * n + b, return_counts=True), np.unique(b * n + a, return_counts=True)
    same = len(there[0]) == len(back[0]) and (there[0] == back[0]).all()
    return 0 if same and (there[1] == back[1]).all() else len(np.setxor1d(there[0], back[0])) or 1


def volume(verts, faces):
    """Enclosed volume; negative when the faces look inward."""
    p = verts[faces]
    return (
        sum(
            np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, i], p[:, i + 1])).sum()
            for i in range(1, faces.shape[1] - 1)
        )
        / 6.0
    )
