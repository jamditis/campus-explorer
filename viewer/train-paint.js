// The painted parts of an NJ Transit train for viewer/train-model.js: window bays, car ends, the stripe, letters and
// number plates, drawn once on a canvas in code (no photograph and no artwork file) and shared by every part of
// every train. PLAN holds where things are on the real cars, in metres; the painter and the shapes both read it.
//
// Sources. [W1] Wikipedia "Bombardier MultiLevel Coach", [W2] Wikipedia "Bombardier ALP-45DP" (length over couplers,
// width, height, floor, wheels, bogie centres). [P] measured in photographs: the side of a coach at Montclair Heights
// (2014), cab car 7020 (2025) and locomotive 4518 at the campus station (2017). A plane was fitted through the
// window corners of each coach picture (error under 2 px), its scale set from the car's length [W1] and its height from
// the 1.295 m floor [W1], so a [P] length is good to about 0.1 m and one near a car's far end to about 0.3 m. What no
// source shows is marked UNVERIFIED.
export const PLAN = {
  coach: {
    half: 1.5, // 10 ft over everything [W1]: 3.05 m, the wall a little inside the door rails
    end: 12.8, height: 4.42, // [W1]; 25.91 m over the couplers
    bays: 8, pitch: 1.69, // eight window bays on each deck, evenly spaced [P, both pictures]
    window: 1.33, // width with its rubber frame [P: 0.77 to 0.79 of the pitch]
    upper: [3.19, 3.84], lower: [1.41, 2.06], // the frames' edges [P]
    seams: [2.99, 2.24], // the double seams over and under the stripe [P]
    stripe: [2.3, 2.65], stripeEnd: 7.24, // [P]
    door: { z: 8.15, half: 0.43, y0: 1.295, y1: 3.3 }, // one leaf on each side near each end, where the sill rises [P]; sill [W1]
    sill: [0.55, 1.03], dip: [7.28, 7.6], // the side reaches down between the bogies, and slants up to the high part [P]
    eave: 3.92, endEave: 3.66, capEave: 3.42, // top of the side wall: between the doors, past them, at the car's end [P]
    cap: 11.7, // where the lowest roof begins [P]
    letters: { z: [10.37, 11.28], y: [2.4, 2.58] }, cabLetters: { z: [10.7, 11.72], y: [2.38, 2.58] }, // [P]
    number: { z: [9.7, 10.36], y: [3.26, 3.55] }, // [P: a white plate on the cab car, bare black figures on a coach]
    flag: { z: [10.98, 11.5], y: [3.13, 3.41] }, // cab car only [P]
  },
  loco: {
    half: 1.475, height: 4.4, // [W2]: 2.95 m wide, 4.4 m high
    end: 10.6, // 21.8 m over the couplers [W2]
    bogies: 13.25, base: 2.8, wheel: 0.559, // [W2]
    front: { half: 1.15, y: [1.14, 3.6], lean: 0.41 }, // a flat front leaning back [P]
    side: { back: 0.7, top: 3.12 }, // the black wedges between front and side; the top of the side wall [P]
    roof: { half: 0.85, y: 4.24, back: 2 }, // [P, good to about 0.3 m]
    mask: [1.77, 3.17], glass: [2.39, 3.1], panes: [[-1.02, -0.05], [0.09, 1.06]], // [P]
    lamps: { y: 2.15, x: 0.1 }, corner: { y: 1.27, x: 0.97 }, tail: { y: 1.27, x: 0.72 }, // [P]
    letters: { x: [-1.02, -0.3], y: [1.85, 2.0] }, patch: { x: [0.3, 1.02], y: [1.85, 2.01] }, plate: { x: [-0.33, 0.33], y: [3.17, 3.45] }, // [P]
    stripe: [1.24, 1.7], stripeEnd: 6.3, // [P, seen at a low angle]
  },
};

/** The livery's tones, matched to the photographs in the viewer's own light. */
export const TONE = {
  metal: '#8f8f8d', light: '#acaca9', shade: '#6f6f6d', vent: '#454644', loco: '#777a7c', front: '#d8dadb', mask: '#3d4145', black: '#141517', glass: '#15191c', sky: '#46525a', rubber: '#1d1e20',
  blue: '#3458a6', red: '#aa2a5c', orange: '#e86f2e', sill: '#dc5a24', plate: '#e4e0d0', white: '#eceeee',
};

/** Numbers on the cars. 4518, 7522 (hard to read) and 7020 are in the photographs; the others are of the same series, chosen here (UNVERIFIED). */
export const NUMBERS = {
  loco: ['4518', '4503', '4507', '4512', '4521', '4526', '4530', '4534'],
  coach: ['7522', '7505', '7513', '7531', '7540', '7518', '7536', '7509'],
  cab: ['7020', '7003', '7008', '7015', '7027', '7031', '7036', '7043'],
};

// ---- the sheet: 2048 x 1024, each region [x, y, width, height] from the top left ----
export const SHEET = { w: 2048, h: 1024 };
export const REGION = {
  coachEnd: [8, 8, 622, 392], cabEnd: [646, 8, 622, 392], cabFront: [1284, 8, 480, 496], bay: [1780, 8, 254, 506],
  locoFront: [8, 416, 468, 492], louvre: [492, 416, 144, 506], letters: [652, 416, 512, 100], lettersWhite: [652, 528, 512, 100], lettersLoco: [1692, 904, 340, 66],
  patch: [1180, 548, 256, 64], flag: [1452, 544, 160, 86], leaf: [1692, 540, 129, 300], grille: [1836, 540, 96, 96], plain: [1960, 540, 48, 48],
  locoPanel: [1836, 644, 196, 124], locoDoor: [1836, 776, 196, 124],
  locoNumber: [652, 640, 1024, 56], coachNumber: [652, 704, 1024, 56], cabNumber: [652, 768, 1024, 56],
  stripe: [652, 840, 1024, 64], locoStripe: [652, 920, 1024, 64],
};
/** One of the eight numbers of a row, as a share of the sheet's width: the step from one to the next. */
export const NUMBER_STEP = REGION.locoNumber[2] / 8 / SHEET.w;
/** The locomotive's side wall as one panel shows it, and again for a panel with a door: metres along and up, and the door's half-width. */
export const LOCO_PANEL = { length: 1.6, y: [1.05, PLAN.loco.side.top], door: 0.38 };
/** What the part of a car past its door is drawn from: metres along the car and up. */
export const END = { z: [8.65, 12.8], y: [1.03, 3.66] };

/** A point of a region as texture coordinates; `u` from its left, `v` from its bottom, both 0 to 1. */
export function uvAt(name, u, v) {
  const [x, y, w, h] = REGION[name];
  return [(x + u * w) / SHEET.w, 1 - (y + (1 - v) * h) / SHEET.h];
}

const FONT = '"Helvetica Neue", Helvetica, Arial, "Liberation Sans", sans-serif';

/** Paints the whole sheet with a 2D context whose units are the sheet's pixels. Glass is left partly clear (alpha 0.4): the shader takes that as the mask for gloss and light. */
export function paintTrain(g) {
  const T = TONE, C = PLAN.coach, L = PLAN.loco;
  g.fillStyle = T.metal; g.fillRect(0, 0, SHEET.w, SHEET.h);

  /** A pen in metres for a region that shows x0..x1 by y0..y1. */
  const pen = (name, x0, x1, y0, y1) => {
    const [rx, ry, rw, rh] = REGION[name], X = x => rx + (x - x0) / (x1 - x0) * rw, Y = y => ry + (y1 - y) / (y1 - y0) * rh, k = rw / Math.abs(x1 - x0);
    const path = (a, b, c, d, r) => {
      const x = Math.min(X(a), X(b)), y = Y(d), w = Math.abs(X(b) - X(a)), h = Y(c) - Y(d), q = Math.min(r * k, w / 2, h / 2);
      g.beginPath(); g.moveTo(x + q, y); g.arcTo(x + w, y, x + w, y + h, q); g.arcTo(x + w, y + h, x, y + h, q); g.arcTo(x, y + h, x, y, q); g.arcTo(x, y, x + w, y, q); g.closePath();
    };
    const p = {
      X, Y, k,
      box(a, b, c, d, colour, r = 0) { path(a, b, c, d, r); g.fillStyle = colour; g.fill(); },
      ring(a, b, c, d, colour, width, r = 0) { path(a, b, c, d, r); g.strokeStyle = colour; g.lineWidth = width * k; g.stroke(); },
      /** Glass in a rubber frame: a hole in the paint, filled thinly. */
      glass(a, b, c, d, r, frame = T.rubber, rim = 0.045, top = T.sky, low = T.glass) {
        p.box(a, b, c, d, frame, r);
        const m = Math.sign(b - a) * rim;
        path(a + m, b - m, c + rim, d - rim, Math.max(0.01, r - rim)); g.save(); g.clip(); g.clearRect(rx, ry, rw, rh);
        const sky = g.createLinearGradient(0, Y(d), 0, Y(c)); sky.addColorStop(0, top); sky.addColorStop(1, low); // a little of the sky in its upper part
        g.globalAlpha = 0.4; g.fillStyle = sky; g.fillRect(rx, ry, rw, rh); g.restore();
      },
      disc(x, y, r, colour) { g.beginPath(); g.arc(X(x), Y(y), r * k, 0, 7); g.fillStyle = colour; g.fill(); },
      line(points, width, colour) { g.beginPath(); points.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); g.strokeStyle = colour; g.lineWidth = width * k; g.stroke(); },
      /** A seam between two sheets of the side: a bright edge over a dark one. */
      seam(y, a = x0, b = x1) { p.line([[a, y + 0.009], [b, y + 0.009]], 0.016, T.light); p.line([[a, y - 0.009], [b, y - 0.009]], 0.016, T.shade); },
      /** Brake dust over the lowest part, up to `y`; past the region's edges, so none shows where two pictures meet. */
      dust(y) { const f = g.createLinearGradient(0, Y(y), 0, Y(y0)); f.addColorStop(0, 'rgba(58,48,36,0)'); f.addColorStop(1, 'rgba(58,48,36,.34)'); g.fillStyle = f; g.fillRect(rx - 6, Y(y), rw + 12, Y(y0) - Y(y) + 6); },
      louvres(a, b, c, d, n, colour = T.vent) {
        for (let i = 0; i < n; i++) { const s = (d - c) / n; p.box(a, b, c + (i + 0.2) * s, c + (i + 0.85) * s, colour); }
      },
    };
    return p;
  };

  // one window bay, sill to eave: both decks' windows and the seams (the stripe goes over it in a strip of its own)
  {
    const b = pen('bay', 0, C.pitch, C.sill[0], C.eave), a = (C.pitch - C.window) / 2;
    for (const y of C.seams) { b.seam(y + 0.03); b.seam(y - 0.03); }
    b.glass(a, C.pitch - a, ...C.upper, 0.13); b.glass(a, C.pitch - a, ...C.lower, 0.13);
    for (const deck of [C.upper, C.lower]) seats(g, b, a + 0.045, C.pitch - a - 0.045, deck[0] + 0.045, deck[1] - 0.045);
    b.seam(1.08); b.box(0.55, 0.82, 0.62, 0.66, T.light); // a reflector at the sill
    b.dust(1.5);
  }
  // between the last window and the door: the tall air grille by the eave and a small one below the stripe
  {
    const z0 = C.bays / 2 * C.pitch, b = pen('louvre', z0, C.door.z - C.door.half, C.sill[0], C.eave);
    for (const y of C.seams) { b.seam(y + 0.03); b.seam(y - 0.03); }
    b.box(6.88, 7.14, 3.32, 3.88, T.light); b.louvres(6.93, 7.09, 3.36, 3.84, 4);
    b.ring(6.98, 7.12, 1.98, 2.16, T.shade, 0.012, 0.02); b.louvres(7, 7.1, 2, 2.14, 4, T.shade);
    b.box(7.42, 7.55, 2.72, 2.9, T.white); b.box(7.42, 7.55, 2.86, 2.9, T.sill); // the notices beside the door
    b.box(7.3, 7.6, 1.12, 1.16, T.light);
    b.dust(1.5);
  }
  // the locomotive's side wall, one panel and one panel with a door: lighter toward the roof, where the sky shows in it
  for (const [name, door] of [['locoPanel', false], ['locoDoor', true]]) {
    const { length, y: [y0, y1], door: half } = LOCO_PANEL, b = pen(name, 0, length, y0, y1), [rx, ry, rw, rh] = REGION[name];
    const tone = g.createLinearGradient(0, ry, 0, ry + rh);
    for (const [at, colour] of [[0, '#94999d'], [0.22, '#82868a'], [0.55, T.loco], [1, '#64676a']]) tone.addColorStop(at, colour);
    g.fillStyle = tone; g.fillRect(rx - 4, ry - 4, rw + 8, rh + 8);
    for (const y of [1.8, 2.72]) b.seam(y);
    b.line([[0.012, y0], [0.012, y1]], 0.02, T.shade); b.line([[0.034, y0], [0.034, y1]], 0.016, T.light);
    for (let y = y0 + 0.12; y < y1; y += 0.16) b.disc(0.085, y, 0.012, T.shade);
    if (door) {
      const m = length / 2;
      b.ring(m - half, m + half, 1.14, 2.96, '#3f4244', 0.035, 0.08); b.ring(m - half + 0.035, m + half - 0.035, 1.17, 2.93, T.light, 0.014, 0.06);
      b.glass(m - 0.17, m + 0.17, 2.26, 2.74, 0.07); b.box(m + half - 0.13, m + half - 0.09, 1.88, 2.18, T.black, 0.015); b.box(m - 0.13, m + 0.13, 2.04, 2.14, T.plate);
    } else {
      b.ring(0.38, 0.82, 1.86, 2.42, T.shade, 0.012, 0.03); b.box(0.74, 0.77, 2.08, 2.2, '#3f4244'); // a small hatch
    }
    b.dust(1.6);
  }
  // a car's end past the door, drawn as its left end stands in the picture; letters and numbers have cells of their own
  const ends = name => {
    const b = pen(name, ...END.z, ...END.y);
    b.seam(2.97); b.seam(1.96);
    // the joints between two sheets, with their rivets
    for (const z of [9.25, 11.25]) { b.line([[z, 1.03], [z, 3.66]], 0.014, T.shade); b.line([[z + 0.018, 1.03], [z + 0.018, 3.66]], 0.012, T.light); for (let y = 1.2; y < 3.6; y += 0.17) b.disc(z - 0.05, y, 0.011, T.shade); }
    for (const z of [9.2, 10.5, 11.6]) b.box(z, z + 0.3, 1.12, 1.16, T.light);
    b.dust(1.5);
    return b;
  };
  {
    const b = ends('coachEnd'); // [P, the 2014 picture's far end: to about 0.3 m]
    for (const z of [10.55, 10.95]) { b.ring(z, z + 0.24, 1.52, 1.76, T.shade, 0.016, 0.03); b.box(z + 0.09, z + 0.15, 1.6, 1.64, T.black); } // two small hatches
    b.box(9.45, 9.68, 1.62, 1.72, T.white); b.box(9.45, 9.68, 1.72, 1.76, '#a2332c'); b.box(10.0, 10.22, 2.08, 2.13, T.white); // notices
    b.box(8.86, 9.1, 2.42, 2.66, '#2456a8', 0.02); b.disc(8.96, 2.6, 0.026, T.white); b.line([[8.96, 2.57], [8.96, 2.5], [9.02, 2.5], [9.04, 2.46]], 0.022, T.white); b.ring(8.92, 9.03, 2.44, 2.55, T.white, 0.016, 0.055); // the wheelchair sign by the door
    b.glass(9.72, 10.3, 2.24, 2.9, 0.1); // one small window at the middle level
    b.box(11.34, 12.1, 1.25, 3.42, T.shade); b.box(11.38, 12.06, 1.27, 3.38, T.light); b.box(11.41, 12.03, 1.27, 3.35, T.metal); b.glass(11.58, 11.86, 2.2, 3.05, 0.09); // the end door, over the steps
    b.box(12.45, 12.47, 1.03, 3.66, T.shade); b.box(10.05, 10.1, 3.08, 3.2, T.sill); // the end frame; the door light
  }
  {
    const b = ends('cabEnd'); // [P, cab car 7020]
    b.glass(11.74, 12.27, 2.5, 3.24, 0.12);
    b.box(12.36, 12.62, 1.36, 2.2, T.light, 0.02); b.box(12.41, 12.57, 1.42, 2.14, T.shade, 0.03); b.line([[12.49, 1.5], [12.49, 2.06]], 0.03, T.white); // the hand grip in its pocket
    b.ring(10.62, 11.5, 1.32, 2, T.light, 0.05, 0.08); b.ring(10.68, 11.44, 1.38, 1.94, T.shade, 0.03, 0.06); b.box(11.0, 11.12, 1.6, 1.78, T.shade); // the round-cornered hatch
    b.ring(9.9, 10.16, 1.36, 1.6, T.shade, 0.02, 0.03); b.box(12.05, 12.18, 1.32, 1.55, T.shade, 0.02);
    b.box(10.55, 10.65, 3.28, 3.52, T.light, 0.05); b.box(12.68, 12.8, 1.03, 3.66, T.light); b.box(12.67, 12.685, 1.03, 3.66, T.shade);
  }
  // the cab car's front [P]: two windscreens, the centre door, round lamp housings, the headlight's oval glass
  {
    const b = pen('cabFront', -1.5, 1.5, C.sill[1], C.sill[1] + 3.1);
    b.box(-1.5, 1.5, C.sill[1], C.sill[1] + 3.1, T.light); // cleaner metal than the sides
    for (const m of [-1, 1]) {
      b.box(m * 0.58, m * 1.43, 2.37, 3.25, T.shade, 0.14); b.box(m * 0.6, m * 1.41, 2.39, 3.23, T.front, 0.13); b.glass(m * 0.65, m * 1.36, 2.44, 3.18, 0.1);
      b.disc(m * 1.07, 1.45, 0.2, T.shade); b.disc(m * 1.07, 1.45, 0.17, T.light); b.disc(m * 1.07, 1.45, 0.12, T.plate);
      b.disc(m * 1.1, 3.6, 0.16, T.shade); b.disc(m * 1.1, 3.6, 0.13, T.light); b.disc(m * 1.1, 3.6, 0.075, '#7d1714');
      b.line([[m * 1.18, 2.58], [m * 0.98, 3.3]], 0.025, T.black);
      b.box(m * 0.62, m * 1.36, 2.24, 2.34, T.black); b.box(m * 0.62, m * 1.36, 1.8, 1.9, T.black); // rubber-faced rails under the glass
      b.box(m * 1.28, m * 1.38, 1.7, 2.5, T.black);
    }
    b.box(-0.5, 0.5, 1.1, 3.4, T.shade); b.box(-0.44, 0.44, 1.12, 3.36, T.metal); b.glass(-0.24, 0.24, 2.3, 3.05, 0.06); b.line([[0.33, 1.9], [0.33, 2.5]], 0.03, T.white);
    b.box(-0.32, 0.32, 3.72, 3.97, T.rubber, 0.12); b.box(-0.28, 0.28, 3.755, 3.935, T.plate, 0.09);
    njTransit(g, b.X(-1.27), b.Y(2.18), b.X(-0.6) - b.X(-1.27), T.black);
    stripes(g, b.X(0.68), b.Y(2.18), b.X(1.27) - b.X(0.68), b.Y(2.03) - b.Y(2.18), [[0, T.blue], [0.45, T.red], [0.75, T.orange]], 4, 0.16); // the small patch, as on cab car 6032 (UNVERIFIED on this type)
  }
  // the locomotive's front [P, 4518]; the letters, the patch and the plate have cells of their own
  {
    const f = L.front, b = pen('locoFront', -f.half, f.half, ...f.y);
    b.box(-f.half, f.half, ...f.y, T.front); b.box(-f.half + 0.03, f.half - 0.03, ...L.mask, T.mask);
    b.ring(-f.half + 0.05, f.half - 0.05, L.glass[0] - 0.05, L.glass[1] + 0.05, T.black, 0.02, 0.06);
    for (const [x0, x1] of L.panes) {
      b.box(x0 - 0.04, x1 + 0.04, L.glass[0] - 0.04, L.glass[1] + 0.04, T.black, 0.09); b.glass(x0, x1, ...L.glass, 0.07, '#4a4f54', 0.02, '#6c7982', '#39434a'); // it leans back, so it shows more of the sky
    }
    for (const [x, y, u, v] of [[-0.6, 2.28, -0.34, 3.0], [0.58, 2.28, 0.18, 2.85]]) { b.line([[x, y], [u, v]], 0.035, T.black); b.line([[x + 0.06, y], [u + 0.02, v - 0.2]], 0.018, T.black); } // wipers
    b.line([[0.02, 2.55], [0.02, 2.95]], 0.035, T.black);
    b.box(-0.26, 0.26, 1.98, 2.33, T.black, 0.06); for (const m of [-1, 1]) { b.disc(m * L.lamps.x, L.lamps.y, 0.1, T.light); b.disc(m * L.lamps.x, L.lamps.y, 0.085, T.plate); }
    for (const m of [-1, 1]) {
      b.disc(m * L.corner.x, L.corner.y, 0.13, T.shade); b.disc(m * L.corner.x, L.corner.y, 0.11, T.light); b.disc(m * L.corner.x, L.corner.y, 0.08, T.plate);
      b.disc(m * L.tail.x, L.tail.y, 0.085, T.shade); b.disc(m * L.tail.x, L.tail.y, 0.065, '#5d1512');
    }
  }
  // letters: 'NJ TRANSIT' black on metal, and white on the locomotive's mask
  for (const [name, back, ink] of [['letters', T.metal, T.black], ['lettersWhite', T.mask, T.white], ['lettersLoco', T.loco, T.black]]) {
    const [x, y, w, h] = REGION[name]; g.fillStyle = back; g.fillRect(x - 6, y - 6, w + 12, h + 12); njTransit(g, x + 0.012 * w, y + 0.1 * h, 0.976 * w, ink);
  }
  // numbers: figures on a black plate (locomotive), bare on the metal (coach), on a white plate (cab car)
  for (const [kind, list] of Object.entries(NUMBERS)) {
    const [x, y, w, h] = REGION[`${kind}Number`], step = w / list.length;
    list.forEach((n, i) => {
      const x0 = x + i * step;
      if (kind === 'loco') { g.fillStyle = T.black; g.fillRect(x0, y - 3, step, h + 6); g.strokeStyle = T.shade; g.lineWidth = 2; g.strokeRect(x0 + 5, y + 3, step - 10, h - 6); }
      if (kind === 'cab') { roundRect(g, x0 + 4, y + 3, step - 8, h - 6, 12); g.fillStyle = T.black; g.fill(); roundRect(g, x0 + 8, y + 7, step - 16, h - 14, 9); g.fillStyle = T.plate; g.fill(); }
      words(g, n, x0 + (kind === 'coach' ? 22 : 18), y + 12, step - (kind === 'coach' ? 44 : 36), h - 24, kind === 'loco' ? T.white : T.black);
    });
  }
  // the stripe between the decks: lines of each colour grow into the one before, and into bare metal at both ends [P]
  {
    const [x, y, w, h] = REGION.stripe, at = p => (p * C.pitch + C.stripeEnd) / (2 * C.stripeEnd); // p in bays from the middle, from the blue end
    stripes(g, x, y, w, h, [[at(-4.2), T.blue, at(-3.55)], [at(-1.95), T.red, at(-1.05)], [at(1.15), T.orange, at(1.8)], [at(3.48), T.metal, at(4.26)]], 12);
    const [lx, ly, lw, lh] = REGION.locoStripe; g.fillStyle = T.loco; g.fillRect(lx - 6, ly - 6, lw + 12, lh + 12); stripes(g, lx, ly, lw, lh, [[0, T.blue, 0.06], [0.3, T.red, 0.42], [0.58, T.orange, 0.7], [0.93, T.loco, 1]], 12);
  }
  { // the slanted patch on the locomotive's front: orange, magenta, blue
    const [x, y, w, h] = REGION.patch; g.fillStyle = T.mask; g.fillRect(x - 6, y - 6, w + 12, h + 12);
    const s = 34, grd = g.createLinearGradient(x, 0, x + w, 0);
    for (const [t, c] of [[0, '#e9a9a0'], [0.12, T.orange], [0.35, '#d8607a'], [0.55, '#b04aa8'], [0.78, T.blue], [1, '#c9d3ea']]) grd.addColorStop(t, c);
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + w - s, y); g.lineTo(x + w, y + h); g.lineTo(x + s, y + h); g.closePath(); g.fillStyle = grd; g.fill();
  }
  { // the flag: thirteen stripes and a blue corner; its stars are smaller than a pixel here
    const [x, y, w, h] = REGION.flag;
    for (let i = 0; i < 13; i++) { g.fillStyle = i % 2 ? '#d9d6cf' : '#a3262f'; g.fillRect(x, y + i * h / 13, w, h / 13 + 0.5); }
    g.fillStyle = '#2c3a68'; g.fillRect(x, y, w * 0.4, h * 7 / 13);
    g.fillStyle = '#cfd2dc'; for (let j = 0; j < 5; j++) for (let i = 0; i < 6; i++) g.fillRect(x + 5 + i * 10, y + 4 + j * 9, 2.5, 2.5);
  }
  { // a door leaf with its narrow window
    const w = C.door.half * 2, b = pen('leaf', 0, w, C.door.y0, C.door.y1);
    b.box(0, 0.03, C.door.y0, C.door.y1, T.rubber); b.box(w - 0.03, w, C.door.y0, C.door.y1, T.rubber); b.glass(w / 2 - 0.15, w / 2 + 0.15, 2.2, 3.08, 0.09); b.box(w / 2 - 0.1, w / 2 + 0.1, 2.23, 2.28, '#d9b32a');
  }
  { // an air intake on the locomotive's roof side
    const [x, y, w, h] = REGION.grille; g.fillStyle = T.black; g.fillRect(x - 6, y - 6, w + 12, h + 12);
    g.fillStyle = '#34373a'; for (let i = 0; i < 12; i++) g.fillRect(x + 5, y + 5 + i * 7.4, w - 10, 2.6);
  }
  { // what every part without a picture is drawn with: white, clear enough for the light behind a doorway
    const [x, y, w, h] = REGION.plain; g.clearRect(x - 8, y - 8, w + 16, h + 16); g.globalAlpha = 0.4; g.fillStyle = '#fff'; g.fillRect(x - 8, y - 8, w + 16, h + 16); g.globalAlpha = 1;
  }
}

/**
 * What is seen through a coach's window, from x0 to x1 and y0 to y1 in the pen's metres: the wall and the seat backs.
 * Glass that stays thin shines after dark; what is painted over it shines less, so the ceiling lamps stand out at the
 * top and the seats stand dark against them.
 */
function seats(g, b, x0, x1, y0, y1) {
  const w = x1 - x0, h = y1 - y0;
  g.save(); g.beginPath(); g.rect(b.X(x0), b.Y(y1), b.X(x1) - b.X(x0), b.Y(y0) - b.Y(y1)); g.clip();
  g.globalAlpha = 0.22; b.box(x0, x1, y0, y1 - h * 0.2, '#333845');
  g.globalAlpha = 0.6; for (const at of [0.04, 0.54]) b.box(x0 + w * at, x0 + w * (at + 0.3), y0 - 0.1, y0 + h * 0.46, '#1b2444', 0.08);
  g.globalAlpha = 0.5; for (const at of [0.34, 0.84]) b.box(x0 + w * at, x0 + w * (at + 0.1), y0 - 0.1, y0 + h * 0.34, '#222a48', 0.05);
  g.restore();
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
/** Bold letters fitted into a box, whatever font the device has. */
function words(g, text, x, y, w, h, colour) {
  g.save(); g.font = `bold 100px ${FONT}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.fillStyle = colour;
  g.translate(x, y + h); g.scale(w / Math.max(1, g.measureText(text).width), h / 72); g.fillText(text, 0, 0); g.restore(); // capitals are 0.72 of the size high
}
/** 'NJ TRANSIT' as on the cars: an N whose last stroke runs on into the hook of the J, then the word. The box is `w` wide and 0.155 w high. */
function njTransit(g, x, y, w, ink) {
  const s = w / 100; // the whole is 100 units wide
  g.save(); g.translate(x, y); g.scale(s, s); g.strokeStyle = g.fillStyle = ink; g.lineWidth = 3.4; g.lineJoin = 'miter'; g.lineCap = 'butt';
  g.beginPath(); g.moveTo(1.7, 14.6); g.lineTo(1.7, 1.8); g.bezierCurveTo(5.2, 1.6, 5, 11.6, 9, 11.4); g.lineTo(9, 0); g.stroke();
  g.beginPath(); g.moveTo(14.6, 0); g.lineTo(14.6, 10); g.bezierCurveTo(14.6, 16.6, 6, 16.6, 5.4, 11.4); g.stroke();
  g.restore();
  words(g, 'TRANSIT', x + 19.5 * s, y + 0.4 * s, 80 * s, 11.6 * s, ink);
}
/**
 * A band whose colours change by lines: each step [from, colour, full] starts as thin points of the new colour at
 * `from` and covers the whole height at `full` (shares of the width; without `full`, `spread` after `from`).
 */
function stripes(g, x, y, w, h, steps, lines, spread = 0.1) {
  for (const [from, colour, full = from + spread] of steps) {
    const a = x + from * w, b = x + full * w, s = h / lines;
    g.fillStyle = colour; g.fillRect(b, y, Math.max(0, x + w - b), h);
    g.beginPath();
    for (let i = 0; i < lines; i++) { const m = y + (i + 0.5) * s; g.moveTo(a, m); g.lineTo(b + 0.5, m - s / 2); g.lineTo(b + 0.5, m + s / 2); g.closePath(); }
    g.fill();
  }
}
