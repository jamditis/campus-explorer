// The films' plans (tools/films): every picture of every shot has a camera, and nothing depends on one machine's folders.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { cameraAt, keyed } from '../tools/teaser/path.mjs';
import * as loud from '../tools/films/loud/cut/state.mjs';
import * as travel from '../tools/films/travel/cut/state.mjs';

const HOME = new URL('../tools/films/', import.meta.url), read = f => readFileSync(new URL(f, HOME), 'utf8'), plan = film => JSON.parse(read(`${film}/shots.json`));
/** The same plan, number by number: another version of Node may round the last digit of a sine differently. */
const same = (a, b, at) => {
  if (typeof a === 'number' && typeof b === 'number') return assert.ok(Math.abs(a - b) < 1e-9, `${at}: ${a}, ${b}`);
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object') return assert.equal(a, b, at);
  assert.deepEqual(Object.keys(a), Object.keys(b), at); for (const k of Object.keys(a)) same(a[k], b[k], `${at} ${k}`);
};
const finite = v => (Array.isArray(v) ? v.every(finite) : Number.isFinite(v));
/** Shots follow each other without a gap from 0 to the film's end. */
const whole = (shots, frames) => { let f = 0; for (const s of shots) { assert.equal(s.first, f, s.name); f += s.frames; } assert.equal(f, frames); assert.equal(new Set(shots.map(s => s.name)).size, shots.length); };

/** The travel film's two cuts: the 4:3 film and the vertical one. */
const travels = () => { const p = plan('travel'); return [['', p], ...Object.entries(p.cuts)]; };

test('travel: 1,536 pictures a cut, each model shot with a camera and a light for every picture', () => {
  for (const [, p] of travels()) { whole(p.shots, 1536); for (const s of p.shots.filter(s => s.kind === 'model')) for (const n of travel.pictures(s)) { const q = travel.stateOf(s, n); assert.ok(finite([q.pos, q.look, q.fov, q.time, q.clock]), `${s.name} ${n}`); } }
});

test('travel: words of the vertical film keep clear of the buttons a phone lays over it', () => {
  const p = plan('travel').cuts.tall, words = p.shots.flatMap(s => s.words).filter(w => w.on === 'picture'); assert.equal(words.length, 4);
  for (const w of words) { // y: the base line of the first line of letters
    const top = w.y - w.size * .75, foot = w.y + w.size * (1.02 * (w.text.split('\n').length - 1) + .25);
    assert.ok(w.size >= 44 && top >= p.height * .14 && foot <= p.height * .8, w.text);
  }
});

test('travel: the cameras that finish.py reads are those of the plan', () => {
  const at = f => fileURLToPath(new URL(`travel/${f}`, HOME)), folder = mkdtempSync(join(tmpdir(), 'films-'));
  try {
    for (const [cut, kept] of [['', 'cams.json'], ['tall', 'cams_tall.json']]) {
      execFileSync('node', [at('cut/cams.mjs'), at('shots.json'), join(folder, kept), cut]);
      same(JSON.parse(readFileSync(join(folder, kept), 'utf8')), JSON.parse(read(`travel/cut/${kept}`)), kept);
    }
  } finally { rmSync(folder, { recursive: true }); }
});

test('loud: both cuts, every raw picture with a camera and a light', () => {
  for (const [name, cut] of Object.entries(plan('loud').cuts)) {
    const raw = cut.shots.filter(s => s.pos && s.raw); assert.equal(raw.reduce((n, s) => n + s.raw, 0), 507, name);
    for (const s of raw) for (let i = 0; i < s.raw; i++) { const q = loud.stateOf(s, i); assert.ok(finite([q.pos, q.look, q.fov, q.time, q.clock]), `${name} ${s.name} ${i}`); }
  }
});

test('night: 1,216 pictures, the camera never jumps inside a shot', () => {
  const p = plan('night'); whole(p.shots, 1216);
  for (const s of p.shots) {
    const cams = Array.from({ length: s.frames + 1 }, (_, n) => cameraAt({ ...s, duration: s.frames / p.fps }, n / s.frames));
    assert.ok(cams.every(c => finite([c.pos, c.look, c.fov])), s.name);
    const step = cams.slice(1).map((c, i) => Math.hypot(...c.pos.map((v, k) => v - cams[i].pos[k])));
    assert.ok(Math.max(...step) < 1, `${s.name}: ${Math.max(...step)} m from one picture to the next`);
  }
});

test('a view set by bearing and pitch stays between its keys and stands still where it turns back', () => {
  const keys = [[0, 0], [.4, 10], [.6, 10], [1, 4]], at = t => keyed(keys, t)[0];
  for (const [t, v] of keys) assert.ok(Math.abs(at(t) - v) < 1e-9);
  for (let t = 0; t <= 1; t += .01) assert.ok(at(t) >= -1e-9 && at(t) <= 10 + 1e-9, `${t}: ${at(t)}`);
  assert.ok(Math.abs(at(.5) - 10) < 1e-9);
  const c = cameraAt({ pos: [[0, 0, 0]], aim: [[0, 90, 0], [1, 90, 0]], fov: 30, duration: 1 }, .5);
  assert.ok(Math.abs(c.look[0] - 500) < 1e-6 && Math.abs(c.look[1]) < 1e-6);
});

test('no tool or plan names a folder of the machine it was written on', () => {
  const files = execFileSync('git', ['ls-files', '--cached', '--others', '--exclude-standard', '.'], { cwd: fileURLToPath(HOME), encoding: 'utf8' }).split('\n').filter(f => /\.(py|mjs|sh|json|md)$/.test(f));
  assert.ok(files.length > 40);
  for (const f of files) assert.doesNotMatch(read(f), /scratchpad|\/tmp\/(?!films)|\/home\/|\/root\//, f);
});

test('every program that opens the viewer widens rain and snow with the picture', () => {
  for (const [f, how] of [['../teaser/capture.mjs', /fall: \+opt\('fall', plan\.fall \?\? 1\)/], ['../teaser/stage.mjs', /thicken\(page, inPixels\(fall, scale \* over\)\)/], ['travel/cut/film.mjs', /big = Math\.min\(W, H\) \/ 540;[^]*fall: big/], ['loud/cut/film.mjs', /big = job\.h \/ \(job\.h > job\.w \? 960 : 540\);[^]*fall: big/], ['night/cut/film.mjs', /thicken\(page, job\.sizes\.rain\)/], ['night/cuts.py', /k = height\(w\) \/ 710 if TALL else w \/ 960\n\s+return dict\(rain=k/]]) assert.match(read(f), how, f);
});

test('every film draws stars and far lamps larger with the picture', () => {
  for (const [f, how] of [['travel/cut/film.mjs', /stageOf\(s\), dots: big/], ['loud/cut/film.mjs', /stageOf\(s\), dots: big/], ['night/cut/film.mjs', /dots: job\.sizes\.dots/], ['../teaser/page.mjs', /lightPoints\(shot\.dots \?\? 1, shot\.glow \?\? 0\)/]]) assert.match(read(f), how, f);
});

test('every font has its licence and every score its credits beside it', () => {
  for (const film of ['night', 'travel', 'loud']) {
    const fonts = readdirSync(new URL(`${film}/fonts/`, HOME)), texts = fonts.filter(f => f.endsWith('.txt'));
    for (const f of fonts.filter(f => f.endsWith('.ttf'))) assert.ok(texts.some(t => t.toLowerCase().includes(f.split(/[-.]/)[0])), `${film}/${f}`);
    assert.match(read(`${film}/score/CREDITS.md`), /CC0/);
  }
});
