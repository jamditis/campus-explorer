"""The pictures on the hawk, drawn by code: what the sculptor cut into the feathers (quills,
slanting splits, strokes, combed hair), the grain of the bronze rock, and the split side of the
granite block.

The viewer draws neither relief nor vertex colours on metal and stone, so they carry their light
and shade in the tone. The first picture is a sheet of cells, one for each kind of feather, several
side by side so that neighbours differ; the others repeat. The first row of pixels lies at the
foot, as Blender keeps them.
"""

import functools

import numpy as np

SIZE = 512  # pixels a side of the feathers' sheet
GRAIN, REPEAT = 512, 0.60  # pixels a side of the rock's picture, and how many metres it covers
SPLIT, ROUND = (256, 1024), 4  # pixels up and across the block's side, how often it goes round it
SIDE = (0.313, 1.110)  # and the metres it covers up and across
# a cell: left, foot, width and height of the first one in pixels, how many lie side by side, and
# how large it is in metres, so that every stroke has the size it has on the statue
CELLS = {
    "flight": (0, 0, 64, 384, 4, 0.105, 0.95),
    "covert": (256, 0, 64, 176, 4, 0.110, 0.30),
    "scale": (256, 176, 42, 52, 6, 0.050, 0.064),
    "ragged": (256, 228, 42, 92, 6, 0.040, 0.105),
    "hair": (0, 384, 64, 128, 4, 0.030, 0.130),
    "bark": (256, 320, 128, 192, 1, 0.220, 0.450),  # these four lie mirrored round a limb
    "toe": (384, 320, 64, 192, 1, 0.070, 0.370),
    "horn": (448, 320, 32, 192, 1, 0.040, 0.120),
    "beak": (480, 320, 32, 192, 1, 0.120, 0.250),
}
RING = 0.0108  # from one ring of a toe to the next
CERE = 0.36  # where the cere ends, as a share of the beak's sections
MARGIN = 1.5  # pixels at a cell's border that no feather reaches, so that no neighbour shows
# linear colours: the patina, what lies in the cuts, and the metal where hands and rain wear it off
BRONZE, CUT, WORN = (0.086, 0.078, 0.073), (0.010, 0.009, 0.008), (0.250, 0.160, 0.075)
GOLD = (0.380, 0.235, 0.100)  # beak and talons: between the pale gold of 2015 and today's brown
ROCK = (0.074, 0.062, 0.055)
GRANITE = (0.300, 0.311, 0.325)


def place(cell, which, across, along):
    """Where a spot of a feather lies in the sheet (u, v from 0 to 1): `across` it from -1 to 1,
    `along` it from the root (0) to the end (1), on the `which`-th cell of its kind."""
    left, foot, wide, high, count, *_ = CELLS[cell]
    x = left + wide * (np.asarray(which) % count)
    u = x + MARGIN + (wide - 2 * MARGIN) * (0.5 + 0.5 * np.clip(across, -1, 1))
    v = foot + MARGIN + (high - 2 * MARGIN) * np.clip(along, 0, 1)
    return np.stack(np.broadcast_arrays(u, v), -1) / SIZE


def noise(y, x, cells, seed):
    """Smooth even noise from about -1 to 1 at places up (y) and across (x) a picture, given in its
    sides, which repeats; `cells` are its lumps up and across."""
    grid = np.random.default_rng(seed).uniform(-1, 1, cells)
    (i, a), (j, b) = (
        (np.floor(v * n).astype(int), v * n % 1) for v, n in zip((y, x), cells, strict=True)
    )
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    i, j, k, m = i % cells[0], j % cells[1], (i + 1) % cells[0], (j + 1) % cells[1]
    return (1 - a) * (grid[i, j] * (1 - b) + grid[i, m] * b) + a * (
        grid[k, j] * (1 - b) + grid[k, m] * b
    )


def groove(away, wide):
    """A cut as light and shade: how much darker it is in it, and how much lighter on the lip
    beyond. `away` is the distance from its line, positive on the lip's side."""
    return np.exp(-((away / wide) ** 2)), 0.5 * np.exp(-(((away - 1.9 * wide) / wide) ** 2))


class _Cell:
    """One cell while it is drawn: metres across from the middle (`x`) and up from the root (`y`),
    its tone, and how much of it is worn metal or lies in the dark."""

    def __init__(self, cell, which):
        *_, w, h, _, self.wide, self.high = CELLS[cell]
        self.shape, self.rng = (h, w), np.random.default_rng([len(cell), which])
        self.x = ((np.arange(w) + 0.5) / w - 0.5)[None] * self.wide
        self.y = ((np.arange(h) + 0.5) / h)[:, None] * self.high
        self.tone = 1 + 0.16 * self.noise(self.high / 0.030, self.wide / 0.030)
        self.tone *= 1 + 0.14 * self.noise(h / 3, w / 3)
        self.worn, self.dark = np.zeros(self.shape), np.zeros(self.shape)
        self.metal = WORN

    def noise(self, up, across):
        """Fresh noise with about so many lumps up and across the cell."""
        cells = max(2, round(up)), max(2, round(across))
        seed = self.rng.integers(1 << 30)
        return noise(self.y / self.high, self.x / self.wide + 0.5, cells, seed)

    def cut(self, away, wide, deep, where=1.0):
        """A groove along a line, `deep` from 0 to 1, where a share `where` tells."""
        dark, light = groove(away, wide)
        self.dark = np.maximum(self.dark, deep * dark * where)
        self.tone = self.tone * (1 + 0.8 * deep * light * where)

    def quill(self, at, thick):
        """The shaft: a ridge between two grooves, thinner toward the end."""
        thick = thick * (1 - 0.6 * self.y / self.high)
        off = self.x - at
        self.tone = self.tone * (1 + 0.8 * np.exp(-((off / thick) ** 2)))
        for side in (-1, 1):
            self.cut(side * off - 1.6 * thick, 0.55 * thick, 0.85)

    def splits(self, at, places, steep, wide):
        """Cuts that run aslant from the shaft to the edge, where the vane has parted: they open
        toward it. `places` are pairs of a height and a side. No two are alike."""
        for y, side in places:
            out = side * (self.x - at)
            slant = steep * self.rng.uniform(0.8, 1.5)
            bow = y + slant * out * (1 - 0.35 * out / (0.5 * self.wide))
            open_ = wide * self.rng.uniform(0.5, 1.1)
            open_ = open_ * (0.35 + 1.3 * np.clip(out / (0.5 * self.wide), 0, 1))
            begin = self.rng.uniform(0.08, 0.30) * self.wide
            deep = self.rng.uniform(0.55, 0.95) * np.clip((out - begin) / 0.008, 0, 1)
            self.cut((self.y - bow) / np.hypot(1, slant), open_, 1.0, deep)

    def barbs(self, at, steep):
        """Fine strokes along the barbs, uneven like the marks of a modelling tool."""
        along = (self.y - steep * np.abs(self.x - at)) / self.high
        side = np.where(self.x > at, 0.25, 0.75) + (self.x - at) / self.wide / 2
        cells = max(2, round(self.high / 0.011)), 4
        strokes = noise(along, side, cells, self.rng.integers(1 << 30))
        cells = max(2, round(self.high / 0.0055)), 6
        strokes = strokes + 0.6 * noise(along, side, cells, self.rng.integers(1 << 30))
        self.tone = self.tone * (1 + 0.20 * strokes)
        self.worn = np.maximum(self.worn, np.clip(0.9 * strokes - 0.75, 0, 0.35))

    def rim(self, inside, wide, worn):
        """The rounded edge: it catches the light, here and there down to the metal, and past it
        all is dark. `inside` is the distance from it."""
        spots = self.noise(self.shape[0] / 20, 3)
        edge = np.exp(-(((inside - 0.8 * wide) / wide) ** 2))
        self.tone = self.tone * (1 + 0.45 * edge)
        self.worn = np.maximum(self.worn, edge * np.clip(worn + 1.6 * spots, 0, 1))
        self.dark = np.maximum(self.dark, np.clip(0.5 - inside / (0.8 * wide), 0, 1))

    def colour(self):
        bronze = np.array(BRONZE) * self.tone[..., None]
        out = bronze + (np.array(self.metal) - bronze) * self.worn[..., None]
        return out + (np.array(CUT) - out) * self.dark[..., None]


def _flight(cell):
    """A long feather: a strong quill, a few splits where they happened, uneven barbs."""
    at = 0.003 * cell.rng.uniform(-1, 1) + 0.004 * np.sin(5 * cell.y)
    cell.barbs(at, 1.8)
    cell.quill(at, 0.0045)
    count = cell.rng.integers(3, 6)
    heights = np.sort(cell.rng.uniform(0.10, 0.90, count))
    sides = np.where(cell.rng.random(count) < 0.6, 1, -1)
    cell.splits(at, zip(heights, sides, strict=True), 2.0, 0.0028)
    cell.rim(0.5 * cell.wide - np.abs(cell.x), 0.0035, -0.25)


def _covert(cell):
    """A covert: a quill, a split or two, and a dark root under the row before."""
    at = 0.004 * cell.rng.uniform(-1, 1) + 0.005 * np.sin(9 * cell.y)
    cell.barbs(at, 1.5)
    cell.quill(at, 0.0040)
    count = cell.rng.integers(1, 4)
    heights = cell.rng.uniform(0.09, 0.23, count)
    cell.splits(
        at, zip(heights, cell.rng.permutation([1, -1, 1])[:count], strict=True), 1.6, 0.0028
    )
    cell.rim(_petal(cell, 0.50 * cell.wide, 0.75), 0.004, -0.15)
    cell.tone = cell.tone * np.clip(0.45 + 1.4 * cell.y / cell.high, 0, 1)


def _petal(cell, half, round_from):
    """How far a spot lies inside a tongue that is `half` wide on either side and round from a
    share `round_from` of its length on."""
    long = (1 - round_from) * cell.high
    y = np.maximum(cell.y - round_from * cell.high, 0) / long
    return half * (1 - np.hypot(cell.x / half, y) ** 2) / 1.6


def _scale(cell):
    """A small round feather: strokes that fan out from its root, some of them cut into its rim."""
    fan = np.arctan2(cell.x, cell.y + 0.25 * cell.high)
    count = cell.rng.integers(3, 6)
    for turn in np.linspace(-0.34, 0.34, count) + cell.rng.uniform(-0.08, 0.08, count):
        through = cell.rng.random() < 0.45
        ends = np.array((0.42, 1.1) if through else (0, cell.rng.uniform(0.55, 0.86))) * cell.high
        off = (fan - turn) * (cell.y + 0.25 * cell.high)
        inside = np.clip(np.minimum(cell.y - ends[0], ends[1] - cell.y) / 0.006, 0, 1)
        cell.cut(off, 0.0015 if through else 0.0011, 0.9 if through else 0.7, inside)
    cell.rim(_petal(cell, 0.49 * cell.wide, 0.44), 0.0026, cell.rng.uniform(-0.7, 0.0))
    cell.tone = cell.tone * np.clip(-0.10 + 1.9 * cell.y / cell.high, 0.1, 1)


def _strands(cell, apart, wave):
    """Leg feathers and bark: fine ridges side by side that run up with a gentle wave."""
    bend = wave * np.sin(2 * np.pi * (cell.y / (0.55 * cell.high) + cell.rng.random()))
    count = max(2, round(cell.wide / apart))
    place = (cell.x + bend) / cell.wide * count
    place = place + 0.55 * cell.noise(5, count) + 0.30 * cell.noise(16, 2 * count)
    each = np.random.default_rng(5).uniform(0.75, 1.25, count)[np.floor(place).astype(int) % count]
    ridge = 0.5 - 0.5 * np.cos(2 * np.pi * place)
    cell.tone = cell.tone * each * (0.72 + 0.62 * ridge)
    cell.dark = np.maximum(
        cell.dark, np.clip(0.75 - 3.2 * ridge, 0, 0.75) * np.clip(0.7 + cell.noise(8, count), 0, 1)
    )
    spots = np.clip(cell.noise(9, count) - 0.40, 0, 1)
    cell.worn = np.maximum(cell.worn, np.clip(2.2 * ridge - 1.4, 0, 1) * spots)


def _hair(cell):
    """A lock of the head: a flat bundle of strands that wave side by side between dark edges,
    parted by a few cuts, each deep in another place."""
    t, s = cell.y / cell.high, 2 * cell.x / cell.wide
    turn, more = cell.rng.random(2)
    wave = 0.13 * np.sin(2 * np.pi * (1.1 * t + turn)) + 0.05 * np.sin(2 * np.pi * (2.6 * t + more))
    ridge = np.sqrt(np.clip(1 - (s - 0.5 * wave) ** 2, 0, 1))
    cell.tone = cell.tone * (0.70 + 0.55 * ridge)
    for at in cell.rng.permutation(np.linspace(-0.70, 0.70, 6))[:4] + cell.rng.uniform(
        -0.1, 0.1, 4
    ):
        line = at * (1.1 - 0.35 * t) + wave + 0.10 * cell.noise(3, 1)
        begin, end = cell.rng.uniform(-0.2, 0.4), cell.rng.uniform(0.65, 1.1)
        ends = np.clip(np.minimum(t - begin, end - t) / 0.18, 0, 1)
        wide = cell.rng.uniform(0.0006, 0.0014)
        cell.cut(cell.x - 0.5 * cell.wide * line, wide, cell.rng.uniform(0.5, 0.95), ends)
    cell.tone = cell.tone * np.clip(0.55 + 3 * t, 0, 1)
    cell.dark = np.maximum(cell.dark, np.clip(0.9 - 3.4 * ridge, 0, 0.9))
    spots = np.clip(cell.noise(6, 3) - 0.6, 0, 1)
    cell.worn = np.clip(2.5 * ridge - 1.6, 0, 1) * spots


def _ragged(cell):
    _strands(cell, 0.0085, 0.0015)
    cell.rim(_petal(cell, 0.5 * cell.wide, 0.7), 0.0022, -0.4)
    cell.tone = cell.tone * np.clip(0.35 + 1.5 * cell.y / cell.high, 0, 1)


def _bark(cell):
    _strands(cell, 0.0095, 0.006)


def _toe(cell):
    """Half a toe, from the wrinkled sole on the left to the back on the right with its fine rings,
    some of them broken."""
    back = np.clip((cell.x / cell.wide + 0.16) / 0.08, 0, 1)
    at = cell.y + 0.0030 * cell.noise(30, 2) + 0.0012 * cell.noise(60, 6)
    turn = at / RING % 1 - 0.5
    cell.tone = cell.tone * (1 + back * (0.22 * np.cos(2 * np.pi * turn + 0.9)))
    cell.cut(
        (np.abs(turn) - 0.5) * RING, 0.0012, 0.85, back * np.clip(0.8 + cell.noise(35, 3), 0, 1)
    )
    worn = np.clip(cell.noise(16, 3) - 0.25, 0, 1) * np.clip(1 - 5 * np.abs(turn + 0.1), 0, 1)
    cell.worn = back * worn
    folds = cell.noise(26, 5) + 0.6 * cell.noise(9, 9)
    cell.tone = cell.tone * np.clip(1 - 0.50 * (1 - back) * (1 - 1.1 * folds), 0.15, None)


def _horn(cell):
    """The talons: the patina worn to golden brown, with fine streaks along them, darker at the
    root and toward the tip."""
    cell.metal = GOLD
    streaks = 0.5 * cell.noise(5, 8) + 0.5 * cell.noise(14, 14)
    cell.tone = cell.tone * (1.15 + 0.25 * streaks)
    t = cell.y / cell.high
    cell.worn = np.clip(0.74 - 0.22 * t + 0.30 * streaks + 0.20 * cell.noise(5, 2), 0.3, 1)
    cell.dark = np.clip(1 - t / 0.05, 0, 0.8) * np.ones(cell.shape)


def _beak(cell):
    """The beak: a cere of dark bronze, golden along its lower edge, the dark step at its end, and
    the horn of the hook in patches of gold and steel."""
    t, up = cell.y / cell.high, 2 * cell.x / cell.wide  # from the edge (-1) to the ridge (1)
    cell.metal = GOLD
    patches = 0.6 * cell.noise(8, 3) + 0.4 * cell.noise(20, 7)
    horn = np.clip((t - CERE) / 0.03, 0, 1)
    fresh = 0.35 * np.exp(-(((t - CERE - 0.10) / 0.09) ** 2))
    gold = 0.78 - 0.15 * np.clip(up, 0, 1) + fresh + 0.30 * patches
    cell.worn = np.clip(horn * gold + (1 - horn) * (0.46 - 0.30 * up + 0.30 * patches), 0, 1)
    cell.tone = cell.tone * (1.15 + 0.20 * cell.noise(10, 9))
    cell.cut((t - CERE) * cell.high, 0.004, 0.85)


DRAW = {
    "flight": _flight,
    "covert": _covert,
    "scale": _scale,
    "ragged": _ragged,
    "hair": _hair,
    "bark": _bark,
    "toe": _toe,
    "horn": _horn,
    "beak": _beak,
}


def srgb(linear):
    """Linear light as screen values, both from 0 to 1."""
    linear = np.clip(linear, 0, 1)
    low = linear < 0.0031308
    return np.where(low, 12.92 * linear, 1.055 * np.maximum(linear, 1e-9) ** (1 / 2.4) - 0.055)


@functools.cache
def feathers():
    """The feathers' sheet as linear colours (SIZE, SIZE, 3)."""
    sheet = np.full((SIZE, SIZE, 3), BRONZE)
    for name, (left, foot, wide, high, count, *_) in CELLS.items():
        for k in range(count):
            cell = _Cell(name, k)
            DRAW[name](cell)
            x = left + k * wide
            sheet[foot : foot + high, x : x + wide] = cell.colour()
    return sheet


@functools.cache
def rock():
    """The rock's grain as linear colours (GRAIN, GRAIN, 3): lumps, pits and short strokes of the
    tool, and thin broken crests rubbed down to the metal. It repeats."""
    y, x = (np.mgrid[:GRAIN, :GRAIN] + 0.5) / GRAIN
    bend = [0.045 * noise(y, x, (5, 5), k) + 0.012 * noise(y, x, (17, 17), k + 20) for k in (1, 2)]
    y, x = y + bend[0], x + bend[1]
    broad, small = noise(y, x, (6, 6), 3), noise(y, x, (21, 21), 4)
    grain, fine = noise(y, x, (64, 64), 5), noise(y, x, (170, 170), 7)
    crest = 1 - np.abs(noise(y, x, (13, 13), 8))
    crest = crest**9 * np.clip(0.4 + 1.6 * noise(y, x, (9, 9), 9), 0, 1)
    strokes = 1 - np.abs(noise(y + x, x - y, (46, 14), 6))
    strokes = strokes**6 * np.clip(noise(y, x, (11, 11), 10), 0, 1)
    tone = 1 + 0.35 * broad + 0.30 * small + 0.30 * grain + 0.22 * fine
    metal = 0.75 * crest * (0.7 + 0.6 * grain) + 0.55 * strokes * (0.8 + 0.6 * fine)
    metal = np.clip(metal + 0.10 * (tone - 1.2), 0, 0.6)[..., None]
    pits = np.clip(-1.3 * (grain + 0.5 * fine) - 0.80, 0, 0.6) + np.clip(
        -0.9 * small - 0.45, 0, 0.5
    )
    pits = np.clip(pits, 0, 0.8)[..., None]
    out = np.array(ROCK) * np.clip(tone, 0.3, None)[..., None]
    out = out + (np.array(WORN) - out) * metal
    return out + (np.array(CUT) - out) * pits


@functools.cache
def clefts():
    """The same grain in the shade between the boulders, half as fine."""
    n = GRAIN // 2
    return 0.55 * rock().reshape(n, 2, n, 2, 3).mean(axis=(1, 3))


@functools.cache
def split():
    """The block's split side as linear colours, lit from above: shallow dents that broke out of
    the stone, dark under their upper edges, with sharp crests between them; the deepest make a
    ragged ledge in its lower third. It repeats round the block."""
    high, wide = SPLIT
    y, x = np.mgrid[:high, :wide] + 0.5
    y, x = y / high, x / wide
    rng = np.random.default_rng(12)
    bent = [0.035 * noise(y, x, (5, 16), k) + 0.012 * noise(y, x, (14, 47), k + 2) for k in (1, 2)]
    at = np.stack([y * SIDE[0] + bent[0], x * SIDE[1] + bent[1]])
    out = np.zeros(SPLIT)
    for i in range(44):
        low = i % 3 == 0  # one of those along the ledge
        middle = rng.uniform((0.03, 0), (0.10, SIDE[1]) if low else SIDE)
        half = rng.uniform((0.025, 0.05), (0.050, 0.13)) * (1 if low else 0.9)
        off = at - middle[:, None, None]
        off[1] = (off[1] + SIDE[1] / 2) % SIDE[1] - SIDE[1] / 2
        dent = 1 - (off[0] / half[0]) ** 2 - (off[1] / half[1]) ** 2
        out = np.minimum(out, -rng.uniform(0.006, 0.016 if low else 0.010) * dent)
    out = out + 0.0022 * noise(y, x, (17, 59), 5) + 0.0012 * noise(y, x, (40, 140), 6)
    up = np.gradient(out, axis=0) * high / SIDE[0]
    left = (np.roll(out, -1, axis=1) - np.roll(out, 1, axis=1)) * wide / SIDE[1] / 2
    light = (0.62 - 0.42 * up - 0.18 * left) / np.sqrt(1 + 0.5 * (up**2 + left**2)) / 0.62
    # its grains: pale feldspar, grey quartz and dark mica
    grain = noise(y, x, (95, 337), 8) + 0.6 * noise(y, x, (190, 674), 9)
    mica = np.clip(3 * (noise(y, x, (120, 426), 10) - 0.45), 0, 1)
    tone = np.clip(light, 0.40, 1.35) * (1 + 0.20 * grain) * (1 - 0.55 * mica)
    return np.array(GRANITE) * tone[..., None]
