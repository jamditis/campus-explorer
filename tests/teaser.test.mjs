import test from 'node:test';
import assert from 'node:assert/strict';
import { cameraAt, filmFrame, flashLight, frameAt, framesToFilm, horizonAt, inPixels, madeOf, smooth, stageOf, stateOf, timeline, titleShare, toViewer } from '../tools/teaser/path.mjs';
import { storyboard, at, BAR, BEAT, FPS } from '../tools/teaser/storyboard.mjs';
import { readFileSync } from 'node:fs';

const cuts = Object.entries(storyboard.cuts), dist = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
const near = (a, b, e = 1e-9) => assert.ok(Math.abs(a - b) <= e, `${a} is not ${b}`);

test('the clock: 72 beats a minute, a bar is 80 frames, and every cut falls on a bar or its third beat', () => {
  near(BAR * FPS, 80); near(BEAT * 72, 60); assert.equal(at(1), 0); near(at(10, 2) * FPS, 740);
  for (const [name, { shots }] of cuts) {
    const { starts, frames } = timeline(shots, FPS);
    assert.equal(frames, { wide: 1840, tall: 720 }[name]);
    for (const s of starts) assert.equal(s % 40, 0, `${name}: a cut at frame ${s}`);
  }
  assert.equal(storyboard.shots, storyboard.cuts.wide.shots, 'the score reads the wide cut');
});

test('frameAt: the shot, its first frame and the time inside it; nothing outside the film', () => {
  const shots = [{ duration: 1 }, { duration: 2 }];
  assert.deepEqual(frameAt(0, shots, 10), { shot: 0, first: 0, length: 10, sec: 0, t: 0 });
  assert.deepEqual(frameAt(15, shots, 10), { shot: 1, first: 10, length: 20, sec: 0.5, t: 0.25 });
  assert.equal(frameAt(30, shots, 10), null); assert.equal(frameAt(-1, shots, 10), null); assert.equal(frameAt(NaN, shots, 10), null);
});

test('one move over several shots: the camera goes on across the cut, at the same speed', () => {
  for (const [name, { shots }] of cuts) {
    let joins = 0;
    for (let i = 1; i < shots.length; i++) {
      const a = shots[i - 1], b = shots[i];
      if (!a.move || a.move !== b.move) continue;
      joins++;
      assert.equal(a.span[1], b.span[0]);
      const p = [cameraAt(a, 1 - 1 / 80), cameraAt(a, 1), cameraAt(b, 0), cameraAt(b, 1 / 80)].map(c => c.pos);
      near(dist(p[1], p[2]), 0);
      const v0 = dist(p[0], p[1]) / a.duration, v1 = dist(p[2], p[3]) / b.duration;
      assert.ok(Math.abs(v0 - v1) < 0.03 * v0, `${name} ${b.name}: ${v0} then ${v1}`);
    }
    assert.equal(joins, 4, name); // three cuts through the year, one from gold to night
  }
});

test('cameras move with weight: no jump and no jerk from frame to frame, the horizon in reach', () => {
  for (const [name, { shots }] of cuts) for (const shot of shots) {
    const n = Math.round(shot.duration * FPS), path = Array.from({ length: n + 1 }, (_, i) => cameraAt(shot, i / n));
    const v = path.slice(1).map((c, i) => c.pos.map((x, k) => (x - path[i].pos[k]) * FPS));
    const speed = v.map(d => Math.hypot(...d)), top = Math.max(...speed);
    assert.ok(top < 40, `${name} ${shot.name}: ${top.toFixed(1)} m/s`);
    for (let i = 1; i < v.length; i++) assert.ok(dist(v[i], v[i - 1]) < 0.06 * top + 1e-6, `${name} ${shot.name}: a jerk at frame ${i}`);
    for (const c of path) { // a view turned far up or down has leaning walls
      const pitch = Math.atan2(c.look[2] - c.pos[2], Math.hypot(c.look[0] - c.pos[0], c.look[1] - c.pos[1])) * 180 / Math.PI;
      assert.ok(Math.abs(pitch) < 28, `${name} ${shot.name}: ${pitch.toFixed(0)} degrees`);
    }
  }
});

test('horizonAt: where the horizon stands in the frame', () => {
  const eye = [0, 0, 20]; // at the height of the far land: no dip
  near(horizonAt({ pos: eye, look: [0, 100, 20], fov: 40 }), 0.5);
  near(horizonAt({ pos: eye, look: [0, 100, 20 - 100 * Math.tan(20 * Math.PI / 180)], fov: 40 }), 0, 1e-9); // half the lens down: at the top edge
  assert.ok(horizonAt({ pos: [0, 0, 300], look: [0, 100, 300], fov: 40 }) > 0.5, 'from high up it lies lower');
});

test('the view turns with weight too, and the last of the gold runs on into the night', () => {
  const turn = (a, b) => { const u = c => { const d = c.look.map((v, i) => v - c.pos[i]), l = Math.hypot(...d); return d.map(v => v / l); }; return dist(u(a), u(b)) * 180 / Math.PI * FPS; };
  for (const [name, { shots }] of cuts) for (const shot of shots) {
    const n = Math.round(shot.duration * FPS), path = Array.from({ length: n + 1 }, (_, i) => cameraAt(shot, i / n)), rate = path.slice(1).map((c, i) => turn(path[i], c));
    assert.ok(Math.max(...rate) < 6, `${name} ${shot.name}: turns at ${Math.max(...rate).toFixed(1)} degrees a second`);
    for (let i = 1; i < rate.length; i++) assert.ok(Math.abs(rate[i] - rate[i - 1]) < 0.4, `${name} ${shot.name}: the view jerks at frame ${i}`);
  }
});

test('motion blur: a shot with a shutter gives the states while it is open, the others none', () => {
  const cut = { shots: [{ name: 'a', duration: 1, pos: [[0, 0, 0], [24, 0, 0]], look: [[50, 0, 0], [74, 0, 0]], ends: [1, 1], fov: 40, time: 0, shadow: { at: [0, 0, 0], half: 1 }, shutter: { open: 0.5, n: 5 } }] };
  const q = filmFrame(cut, 6, 24);
  assert.equal(q.more.length, 4); near(q.state.pos[0], 6, 1e-6);
  q.more.forEach((s, i) => near(s.pos[0], 6 + (i + 1) / 5 * 0.5, 1e-6));
  assert.deepEqual(filmFrame(storyboard.cuts.wide, 0, FPS).more, []);
});

test('a frame is a function of its number: the same twice, in any order, and plain data for the page', () => {
  for (const [, cut] of cuts) for (const f of [0, 41, 399, 400, 719]) {
    const a = filmFrame(cut, f, FPS); filmFrame(cut, (f + 333) % 720, FPS);
    const b = filmFrame(cut, f, FPS);
    assert.deepEqual(a, b); assert.deepEqual(JSON.parse(JSON.stringify([a.stage, a.state])), [a.stage, a.state]);
  }
  assert.equal(filmFrame(storyboard.cuts.tall, 720, FPS), null);
});

test('places turn into the viewer\'s axes', () => assert.deepEqual(toViewer([3, 5, 7]), [3, 7, -5]));

test('light, weather and trains run on the film\'s clock', () => {
  const { shots } = storyboard, get = n => shots.find(s => s.name === n);
  const clock = get('clock'), a = stateOf(clock, 0), b = stateOf(clock, clock.duration / 2), c = stateOf(clock, clock.duration);
  assert.equal(a.time, Date.parse(clock.time)); assert.equal(c.time, Date.parse(clock.time2)); assert.ok(a.time < b.time && b.time < c.time);
  assert.deepEqual(stageOf(clock).lapse, [a.time, c.time]); assert.equal(stageOf(get('storm')).lapse, null);
  near(stateOf(get('storm'), 2).clock - stateOf(get('storm'), 1).clock, 1); near(stateOf(get('storm'), 2).sway - stateOf(get('storm'), 1).sway, 1);
  const train = get('train'); near(stateOf(train, 2).train - stateOf(train, 1).train, train.train.rate);
  assert.ok(stateOf(train, train.duration).train >= 24540, 'the train has stopped at the end of its shot'); // trains-math.js: train 211 stands from 24540 s
  assert.equal(stateOf(get('gates'), 1).train, null); assert.equal(stageOf(train).shadowLive, true);
  for (const s of shots) { assert.ok(Number.isFinite(stateOf(s, 0).time), s.name); assert.ok(Array.isArray(stageOf(s).shadow.focus)); }
});

test('the strike and the bell fall where the score has them', () => {
  const mark = Object.fromEntries(storyboard.markers.map(m => [m.name, m.frame])), wide = storyboard.cuts.wide;
  assert.equal(filmFrame(wide, mark.flash - 1, FPS).state.flash, null);
  assert.equal(filmFrame(wide, mark.flash, FPS).state.flash.light, 1);
  near(mark.flash / FPS, at(10, 2), 1e-6); near(mark.bell / FPS, at(15, 4), 1e-6);
  assert.equal(filmFrame(wide, mark.bell, FPS).name, 'clock');
  assert.equal(flashLight(-0.01), 0); assert.equal(flashLight(2), 0); assert.ok(flashLight(0.17) > flashLight(0.15), 'a second pulse');
});

test('framesToFilm: steps from each shot\'s first frame, one shot, a range, and parts that make up the whole', () => {
  const { shots } = storyboard.cuts.tall, all = framesToFilm(shots, FPS);
  assert.equal(all.length, 720);
  const parts = [1, 2, 3].flatMap(i => framesToFilm(shots, FPS, { part: [i, 3] }));
  assert.deepEqual(parts, all);
  const some = framesToFilm(shots, FPS, { step: 9 });
  for (const s of timeline(shots, FPS).starts) assert.ok(some.includes(s));
  assert.deepEqual(framesToFilm(shots, FPS, { only: ['storm'], step: 40 }), [240, 280]);
  assert.deepEqual(framesToFilm(shots, FPS, { from: 5, to: 8 }), [5, 6, 7]);
});

test('a shot is filmed anew when it changes and when it only moves: its files are named by the frame of the film', () => {
  const [, cut] = cuts[0], made = c => c.shots.map((_, i) => JSON.stringify(madeOf(c, i, FPS)));
  const before = made(cut), change = (i, more) => ({ ...cut, shots: cut.shots.map((s, j) => (j === i ? { ...s, ...more } : s)) });
  assert.deepEqual(made(cut), before);
  const longer = made(change(1, { duration: cut.shots[1].duration + 80 / FPS })); // a bar more: every later shot moves by 80 frames
  assert.deepEqual(longer.map((m, i) => m === before[i]), before.map((_, i) => i < 1));
  const later = made(change(2, { time: '2026-04-01T12:00:00Z', time2: undefined })); // only the light of one shot
  assert.deepEqual(later.map((m, i) => m === before[i]), before.map((_, i) => i !== 2));
});

test('titles: come and go inside their time, stay long enough to read, and stay in the picture', () => {
  assert.equal(smooth(-1), 0); assert.equal(smooth(2), 1);
  for (const [name, cut] of cuts) {
    const end = timeline(cut.shots, FPS).frames / FPS;
    for (const t of cut.titles) {
      const text = t.crest ? 'the crest' : t.lines.map(l => l.text).join(' ');
      assert.equal(titleShare(t, t.from), 0); near(titleShare(t, t.to), 0);
      assert.ok(t.to <= end + 1e-6, text);
      const full = Array.from({ length: Math.round(end * FPS) }, (_, f) => titleShare(t, f / FPS)).filter(a => a > 0.95).length / FPS;
      assert.ok(full >= 0.9 + 0.03 * text.length, `${name} "${text}" is whole for ${full.toFixed(1)} s`);
      if (t.crest) assert.ok(t.crest.y >= 0.05 && t.crest.y + t.crest.size < 0.5, `${name}: the crest in the upper half`);
      for (const l of t.lines ?? []) {
        const px = l.size * cut.height * (390 / cut.width); // on a phone 390 points wide
        assert.ok(px >= (name === 'wide' ? 9 : 17), `${name} "${l.text}": ${px.toFixed(1)} points on a phone`);
        const wide = l.text.length * 0.48 * l.size * cut.height / cut.width, left = t.align === 'left' ? t.x : t.x - wide / 2; // 0.48: a little more than the widest of these lines in Inter Display
        assert.ok(left > 0.04 && left + wide < 0.97, `${name} "${l.text}" runs from ${left.toFixed(2)} to ${(left + wide).toFixed(2)}`);
      }
    }
  }
});

test('the end title stands in the sky: from its first light on, the horizon and the towers on it lie below every line', () => {
  for (const [name, cut] of cuts) {
    const last = cut.shots.at(-1), first = timeline(cut.shots, FPS).starts.at(-1), end = cut.titles.filter(t => t.from >= first / FPS);
    assert.ok(end.some(t => t.crest) && end.some(t => t.lines), name);
    for (const t of end) {
      let base = t.y; const low = t.crest ? t.crest.y + t.crest.size : Math.max(...t.lines.map((l, i) => { if (i) base += t.lines[i - 1].size + (l.gap ?? 0); return base + 0.24 * l.size; })); // 0.24: the letters' tails
      for (let f = 0; f < last.duration * FPS; f++) {
        const a = titleShare(t, (first + f) / FPS); if (a < 0.02) continue;
        const h = horizonAt(cameraAt(last, f / FPS / last.duration));
        assert.ok(h - 0.014 > low, `${name}: at frame ${first + f} the horizon is at ${h.toFixed(3)}, a line ends at ${low.toFixed(3)}`);
      }
    }
  }
});

test('the end title names the university, what this is and where, and the film calls itself nothing else', () => {
  for (const [name, cut] of cuts) {
    const text = cut.titles.flatMap(t => t.lines ?? []).map(l => l.text).join(' ');
    for (const part of ['Montclair State University', 'Walk and fly through the campus in 3D', 'jamditis.github.io/campus-explorer']) assert.ok(text.includes(part), `${name}: ${part}`);
    assert.ok(!text.includes('Campus Explorer'), name);
  }
});

test('every grade the storyboard names is in finish.py', () => {
  const py = readFileSync(new URL('../tools/teaser/finish.py', import.meta.url), 'utf8');
  for (const [, { shots }] of cuts) for (const s of shots) for (const g of [s.grade, s.grade2].filter(Boolean)) assert.match(py, new RegExp(`'${g}': +\\(`), s.name);
});

test('rain, stars and far lamps: the plan holds their size for every shot, and a change films the shot anew', () => {
  assert.equal(inPixels(3, 1), 3); near(inPixels(4.5, 0.5), 2.25); assert.equal(inPixels(3, 0.1), 1, 'never below the viewer\'s own size');
  for (const [name, cut] of cuts) {
    assert.ok(cut.fall >= 1, name);
    cut.shots.forEach((shot, i) => {
      const { dots, glow } = stageOf(shot); assert.ok(dots >= 1 && glow >= 0, `${name} ${shot.name}`);
      assert.equal(glow > 0, shot.grade === 'night', `${name} ${shot.name}: the night's lamps are points of light`);
      const made = c => JSON.stringify(madeOf(c, i, FPS)), other = more => ({ ...cut, shots: cut.shots.map((s, k) => (k === i ? { ...s, ...more } : s)) }), as = made(cut);
      for (const c of [{ ...cut, fall: cut.fall + 1 }, other({ dots: dots + 1 }), other({ glow: glow + 1 })]) assert.notEqual(made(c), as, `${name} ${shot.name}`);
    });
  }
  assert.deepEqual([stageOf({ ...cuts[0][1].shots[0], dots: undefined, glow: undefined })].map(s => [s.dots, s.glow]), [[1, 0]], 'a plan without them has the viewer\'s own');
});

test('the shader text that page.mjs changes for points of light is still in the viewer', () => {
  const read = f => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), page = read('tools/teaser/page.mjs');
  for (const [file, text] of [['viewer/sky.js', 'smoothstep(0.5, 0.1, length(c))'], ['viewer/skyline-glsl.js', '( 1.0 - smoothstep( 0.35, 1.0, r ) )'], ['viewer/skyline-glsl.js', '* glare ) * skDot;']]) {
    assert.ok(page.includes(`'${text}'`), text); assert.ok(read(file).includes(text), `${file}: ${text}`);
  }
});
