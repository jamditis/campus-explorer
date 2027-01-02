// How a visit opens: the page's own first script (index.html), before any module has loaded.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { sunPosition } from '../viewer/sun.js';
import { CAMPUS } from '../viewer/geo.js';
import { still } from '../tools/viewer-test/lib.mjs';
import { withTiny } from '../tools/web-export/tiny_stills.mjs';
import { SORTS, woodsBare, woodsOn } from '../viewer/season-math.js';
import { joinedStyles } from '../tools/web-export/join_styles.mjs';
import { fileURLToPath } from 'node:url';

const script = /<script>\n([\s\S]*?)<\/script>/.exec(readFileSync(new URL('../index.html', import.meta.url), 'utf8'))[1];
/** Run the script at `now` on a page: does it show the still of the afternoon? */
function poster(now, { hash = '', search = '', home = false, chose = null, trees = false, dark = false, start = false, back = false } = {}) {
  const seen = [], page = { documentElement: { dataset: {}, classList: { add: c => seen.push(c) } } }, D = class extends Date { static now() { return now; } };
  new Function('document', 'location', 'matchMedia', 'navigator', 'Date', 'localStorage', script)(page, { hash, search }, () => ({ matches: home }), {}, D, { getItem: k => { if (chose === 'shut') throw new Error('storage is off'); return k === 'campus-trees' ? chose : k === 'campus-welcome' && back ? '1' : null; } });
  if (start) return seen.includes('start');
  if (dark) return 'dark' in page.documentElement.dataset;
  return trees ? page.documentElement.dataset.trees : seen.includes('poster');
}
const height = t => sunPosition(new Date(t), CAMPUS.lat, CAMPUS.lon).elevation;

test('the still of the afternoon shows by day only, and the page\'s short sum of the sun is right to half a degree', () => {
  let shown = 0, turns = 0;
  for (let day = 0; day < 1100; day += 3) for (let min = 0; min < 1440; min += 7) {
    const t = Date.UTC(2026, 0, 1 + day, 0, min), el = height(t), on = poster(t); shown += on; turns += Math.abs(el - 12) < 0.6;
    if (Math.abs(el - 12) >= 0.6) assert.equal(on, el > 12, `${new Date(t).toISOString()}: the sun is ${el.toFixed(1)} degrees up`);
  }
  assert.ok(shown > 1e4 && turns > 100, `${shown} ${turns}`);
});
test('no still over a shared view, or on the home screen; the checks\' fixed afternoon always has it', () => {
  const noon = Date.UTC(2026, 11, 22, 17), night = Date.UTC(2026, 11, 23, 2);
  assert.equal(poster(noon), true); assert.equal(poster(night), false); assert.equal(poster(night, { search: '?lite=0&live=0' }), true);
  assert.equal(poster(noon, { hash: '#v=1' }), false); assert.equal(poster(noon, { home: true }), false);
});
test('the card is there from the first paint with the sharp still, and on a first visit at any hour', () => {
  const noon = Date.UTC(2026, 11, 22, 17), night = Date.UTC(2026, 11, 23, 2);
  assert.equal(poster(noon, { start: true }), true); assert.equal(poster(noon, { start: true, back: true }), true);
  assert.equal(poster(night, { start: true }), true); assert.equal(poster(night, { start: true, back: true }), false);
  for (const o of [{ hash: '#v=1' }, { home: true }, { search: '?live=0' }]) assert.equal(poster(night, { ...o, start: true }), false); assert.equal(poster(noon, { search: '?live=0', start: true }), false, 'the checks open on the campus without a choice'); assert.equal(poster(night, { chose: 'shut', start: true }), false);
});
test('every visit has the campus picture behind its loading bar, darker once the sun is down', () => {
  const noon = Date.UTC(2026, 11, 22, 17), night = Date.UTC(2026, 11, 23, 2);
  for (const o of [{}, { hash: '#v=1' }, { home: true }]) {
    for (const t of [noon, night]) assert.equal(poster(t, { ...o, trees: true }), 'winter');
    assert.equal(poster(noon, { ...o, dark: true }), false); assert.equal(poster(night, { ...o, dark: true }), true);
  }
  assert.equal(poster(night, { search: '?live=0', dark: true }), false, 'the checks open in an afternoon');
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.match(css, /#load::before\{[^}]*background:var\(--still\)[^}]*filter:blur/); assert.match(css, /html\.poster #load::before\{[^}]*filter:none/, 'the first visit fades into the same picture: it stays sharp');
  assert.ok(!/load-floor/.test(css + page), 'the red grid is gone');
});
test('the first paint has the campus: every still is also in the style sheet, under the real one, and the page shows nothing before the loading screen', async () => {
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), page = readFileSync(new URL('../index.html', import.meta.url), 'utf8'), asked = [];
  const built = await withTiny(css, async f => { asked.push(f); return Buffer.from(f); });
  assert.equal(new Set(asked).size, 6); assert.equal(asked.length, 6);
  const pairs = [...built.matchAll(/--still:url\(([^)]+)\);--tiny:url\(data:image\/webp;base64,([^)]+)\)/g)];
  assert.equal(pairs.length, built.match(/--still:/g).length); for (const [, file, data] of pairs) assert.equal(Buffer.from(data, 'base64').toString(), file);
  assert.match(css, /#load::before\{[^}]*var\(--still\)[^}]*var\(--tiny\)/, 'the real still lies on top');
  await assert.rejects(withTiny(css, async () => Buffer.alloc(3000)), /3000 bytes/); await assert.rejects(withTiny('', async () => Buffer.alloc(1)), /no still/);
  assert.match(page, /<body>\n<div id="load">/); assert.match(page, /<link rel="expect" href="#load" blocking="render">/);
});
test('the crest, the bar and the words wait a moment in their own room, and a failure shows them at once', () => {
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.match(css, /\.load-body\{[^}]*opacity:0;animation:load-body [^}]*forwards\}/); assert.match(css, /#load\.failed \.load-body\{opacity:1;animation:none\}/);
  assert.match(css, /html:not\(\.start,\.again\) #load:not\(\.failed\) \.load-body:has\(\.load-mark:not\(\.in\)\)>\*\{opacity:0\}/, 'all of them come with the crest');
  assert.match(css, /html:not\(\.again\) \.load-mark:not\(\.in\)\{opacity:0\}/); assert.match(page, /class="load-mark"><img [^>]*onload="this\.parentNode\.classList\.add\('in'\)"/);
});
/** Run the page's first script after a reload for a new version that left `kept` (viewer/offline.js). */
function goesOn(kept, now = Date.UTC(2027, 0, 2, 17)) {
  const names = new Set(), vars = {}, window = {}, store = new Map(kept ? [['campus-reload', JSON.stringify(kept)]] : []), dataset = {};
  const session = { getItem: k => store.get(k) ?? null, removeItem: k => store.delete(k) }, D = class extends Date { static now() { return now; } };
  new Function('document', 'location', 'matchMedia', 'navigator', 'Date', 'localStorage', 'sessionStorage', 'window', script)({ documentElement: { dataset, style: { setProperty: (k, v) => { vars[k] = v; } }, classList: { add: c => names.add(c), contains: c => names.has(c) } }, createElement: () => ({}), head: { append() {} } },
    { hash: '', search: '' }, () => ({ matches: false }), {}, D, { getItem: () => '1' }, session, window);
  return { names: [...names], vars, window, dataset, left: store.size };
}
test('after a reload for a new version the loading screen goes on where it was, once, with the choice made on the card', () => {
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), night = Date.UTC(2027, 0, 3, 5);
  const on = goesOn({ ran: 2650 }); assert.deepEqual([on.names, on.vars, on.window, on.left], [['again', 'poster', 'start'], { '--load-ran': '2650ms' }, {}, 0]);
  const walk = goesOn({ ran: 900, way: 'walk' }); assert.deepEqual([walk.names, walk.window], [['again'], { campusAsked: 'walk' }], 'the plain look, with the bar');
  const shut = goesOn({ ran: 900, way: 'close' }); assert.deepEqual([shut.names, shut.window, shut.dataset.chosen], [['again', 'poster', 'start'], { campusAsked: 'close' }, 'close'], 'the still stays sharp'); assert.equal(card({ asked: 'close' }).at.welcome.hidden, true, 'and the card closed');
  const day = goesOn({ ran: 900, day: true }, night); assert.deepEqual([day.window, 'dark' in day.dataset, 'dark' in goesOn(null, night).dataset], [{ campusDay: true }, false, true]);
  assert.deepEqual(goesOn(null).names, ['poster', 'start']);
  for (const [what, late] of [['\n.load-body{', '1s'], ['html.start #welcome{', '.25s'], ['.load-mark::after{', '0ms']]) assert.ok(css.split(what)[1].split('}')[0].includes(`calc(${late} - var(--load-ran,0ms))`), `${what} goes on too`);
});
test('both opening screens name the university under its crest, whose file stays as the university made it', () => {
  const page = readFileSync(new URL('../index.html', import.meta.url), 'utf8'), crest = readFileSync(new URL('../viewer/crest.svg', import.meta.url));
  for (const id of ['load', 'welcome']) {
    const part = page.slice(page.indexOf(`id="${id}"`)); const head = part.slice(0, part.indexOf('</h2>'));
    assert.match(head, /src="\.\/viewer\/crest\.svg"/, id); assert.match(head, />Montclair State University$/, id);
  }
  assert.deepEqual(readFileSync(new URL('../favicon.svg', import.meta.url)), crest, 'the tab shows the same crest');
  assert.equal(createHash('sha256').update(crest).digest('hex'), 'b64d6666c3c7c8a3a61ae32ce5d8e19d5ba39352a6e21d011a9d965790b23a36');
});
/** Run the page's second script, which stands after the card, on a page with or without the card in its first paint. */
function card({ start = true, dark = false, online = true, asked } = {}) {
  const page = readFileSync(new URL('../index.html', import.meta.url), 'utf8'), src = /<\/section>\n<script>\n([\s\S]*?)<\/script>/.exec(page)[1];
  const names = new Set(start ? ['poster', 'start'] : []), heard = {}, window = { campusAsked: asked, addEventListener: (type, run) => { heard[type] = run; } }, dataset = dark ? { dark: '' } : {};
  const at = new Proxy({ welcome: { hidden: true }, 'welcome-day': { hidden: true }, error: { hidden: true }, 'load-text': { textContent: 'Preparing campus…', focus() { at.focused = 'load-text'; } } }, { get: (t, id) => (t[id] ??= { focus() { t.focused = id; }, classList: { add: c => names.add(`${id}.${c}`), toggle(c, on) { t[id][c] = on; } }, setAttribute(k, v) { t[id][k] = v; } }) });
  const web = { now: 0, tick: null, file: null, kept: null, reloads: 0 }, body = { children: ['load', 'canvas', 'error'].map(id => Object.assign(at[id], { id })) };
  new Function('document', 'window', 'performance', 'PerformanceObserver', 'setInterval', 'clearInterval', 'navigator', 'location', 'sessionStorage', src)({ body, documentElement: { dataset, classList: { add: c => names.add(c), contains: c => names.has(c), remove: (...all) => all.forEach(c => names.delete(c)) } }, getElementById: id => at[id] }, window,
    { now: () => web.now }, class { constructor(run) { web.file = run; } observe() {} disconnect() { web.file = null; } }, run => { web.tick = run; }, () => { web.tick = null; }, { onLine: online }, { reload() { web.reloads++; } }, { setItem: (key, value) => { web.kept = [key, JSON.parse(value)]; } });
  /** The time goes on to `s` seconds after the start, and the page looks at it each second. */
  web.to = s => { while (web.now < s * 1000) { web.now += 1000; web.tick?.(); } };
  return { at, window, names, dataset, heard, web };
}
test('before the scripts are in, Tab alone brings the rings of the controls', () => {
  const { names, heard } = card(); heard.keydown({ key: 'w' }); assert.ok(!names.has('by-tab')); heard.keydown({ key: 'Tab' }); assert.ok(names.has('by-tab'));
});
test('a tap on the card before the scripts are in shows the loading bar, and is kept for them', () => {
  for (const way of ['walk', 'bloomfield', 'find']) {
    const { at, window, names, dataset } = card();
    assert.equal(at.welcome.hidden, false); at[`welcome-${way}`].onclick();
    assert.equal(at.welcome.hidden, true); assert.equal(window.campusAsked, way); assert.equal(dataset.chosen, way); assert.equal(names.size, 0, 'the plain look, with the bar'); assert.equal(at.focused, 'load-text', 'the focus goes to the loading words');
  }
  const { at, window, names } = card(); assert.deepEqual([at['menu-call'].on, at['menu-call']['aria-label']], [true, 'Close']); at['menu-call'].onclick(); assert.deepEqual([at['menu-call'].on, at['menu-call']['aria-label']], [false, 'Menu']); assert.equal(window.campusAsked, 'close'); assert.equal(at.welcome.hidden, true); assert.equal(names.size, 2, 'from above the campus comes as the still shows it: that stays sharp');
  assert.equal(card({ start: false }).at.welcome.hidden, true);
});
test('after sunset the card offers the day from the first paint, and an early tap on it is kept', () => {
  assert.equal(card().at['welcome-day'].hidden, true);
  const { at, window, dataset } = card({ dark: true }); assert.equal(at['welcome-day'].hidden, false); at['welcome-day'].onclick();
  assert.equal(window.campusDay, true); assert.equal('dark' in dataset, false); assert.equal(at['welcome-day'].hidden, true); assert.equal(at.welcome.hidden, false, 'the card stays'); assert.equal(at.focused, 'welcome-walk');
});
test('when a script of the viewer does not come, the page itself says so, with a way on that keeps the choice', () => {
  const page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  assert.match(page, /<script type="module" src="\.\/app\.js" onload="campusScripts\(true\)" onerror="campusScripts\(false\)">/);
  for (const came of [false, true]) { // true: the files are in, but they do not fit together, so nothing ran
    const { at, window, names, web, heard } = card(); window.campusScripts(came);
    assert.equal(at.error.hidden, false); assert.equal(at.welcome.hidden, true, 'the card would lie over it'); assert.ok(names.has('load.failed') && !names.has('start'));
    assert.equal(at['error-text'].textContent, 'Part of the page did not load.'); assert.equal(at.focused, 'retry'); assert.ok(at.canvas.inert && !at.error.inert); assert.equal(web.tick, null);
    at.retry.onclick(); assert.equal(web.reloads, 1); assert.equal(web.kept[0], 'campus-reload'); heard.online(); assert.equal(web.reloads, 2, 'by itself when the device is online again');
  }
  const { at, window, web } = card({ online: false }); at['welcome-walk'].onclick(); window.campusScripts(false);
  assert.match(at['error-text'].textContent, /^You are offline/); at.retry.onclick(); assert.equal(web.kept[1].way, 'walk');
});
test('scripts that run say nothing, and a reason that the viewer gave itself stays', () => {
  const fine = card(); fine.window.__campus = {}; fine.window.campusScripts(true); assert.equal(fine.at.error.hidden, true); assert.equal(fine.at.welcome.hidden, false); assert.equal(fine.web.tick, null);
  for (const slow of [false, true]) {
    const { at, window, web } = card({ start: false }); if (slow) web.to(31);
    at.error.hidden = false; at['error-text'].textContent = 'WebGL'; window.campusScripts(true); assert.equal(at['error-text'].textContent, 'WebGL');
    if (slow) assert.equal(at['error-title'].textContent, 'Couldn’t open the campus');
  }
});
test('scripts that only hang: the words after 15 s without a file, a way on after 30 s, and both go when the viewer runs', () => {
  const { at, window, web } = card({ start: false }); web.to(14); assert.equal(at['load-text'].textContent, 'Preparing campus…'); web.file(); // a file came in
  web.to(28); assert.equal(at['load-text'].textContent, 'Preparing campus…'); web.to(30); assert.equal(at['load-text'].textContent, 'Slow connection…'); assert.equal(at.error.hidden, true);
  web.to(45); assert.equal(at.error.hidden, false); assert.equal(at['error-title'].textContent, 'Slow connection'); assert.equal(at.focused, 'retry'); assert.ok(at.canvas.inert && !at.load.inert, 'no hidden control takes the focus');
  web.file(); assert.equal(at.error.hidden, true, 'files come again'); assert.equal(at.focused, 'load-text'); assert.equal(at['load-text'].textContent, 'Preparing campus…');
  web.to(61); assert.equal(at['load-text'].textContent, 'Slow connection…'); web.to(76); assert.equal(at.error.hidden, false); window.__campus = {}; window.campusScripts(true); assert.equal(at.error.hidden, true);
  const first = card(); first.web.to(60); assert.equal(first.at.error.hidden, true, 'the start card is up: nobody waits yet'); first.at['welcome-walk'].onclick(); first.web.to(61); assert.equal(first.at.error.hidden, false);
});
test('the still shows the trees of the day: as bare, as coloured or as green as most of the woods are then', () => {
  for (let day = 1; day <= 365; day++) {
    const t = Date.UTC(2027, 0, day, 17), at = poster(t, { trees: true }), woods = woodsOn(day), down = woodsBare(woods), red = woods[SORTS.length * 8] / woodsOn(290)[SORTS.length * 8];
    if (down > 0.75) assert.equal(at, 'winter', `day ${day}`); if (down < 0.2 && red < 0.2) assert.equal(at, 'summer', `day ${day}`); if (down < 0.6 && red > 0.8) assert.equal(at, 'autumn', `day ${day}`);
  }
  const winter = Date.UTC(2026, 11, 24, 17);
  for (const chose of [null, 'date', 'shut']) assert.equal(poster(winter, { trees: true, chose }), 'winter', `${chose}`);
  assert.equal(poster(winter, { trees: true, search: '?season=1' }), 'winter');
  assert.equal(poster(winter, { trees: true, search: '?season=0' }), 'summer'); assert.equal(poster(winter, { trees: true, search: '?live=0' }), 'summer', 'the checks\' day is in September'); assert.equal(poster(winter, { chose: 'shut' }), true);
});
test('the six stills are there under the names that the page asks for, small enough for a first paint, and no other', () => {
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), viewer = new URL('../viewer/', import.meta.url), all = ['autumn', 'summer', 'winter'].flatMap(k => [`poster-${k}-tall.webp`, `poster-${k}-wide.webp`]);
  assert.deepEqual([...new Set(css.match(/(?<=url\(viewer\/)poster-[a-z-]+\.webp/g))].sort(), all); assert.deepEqual(readdirSync(viewer).filter(f => f.startsWith('poster-')).sort(), all);
  for (const f of all) { const b = readFileSync(new URL(f, viewer)); assert.equal(b.toString('latin1', 8, 12), 'WEBP', f); assert.ok(b.length <= 92 * 1024, `${f}: ${b.length}`); }
});
test('the start card has two small pictures and no other', () => {
  const viewer = new URL('../viewer/', import.meta.url), all = ['place-bloomfield.webp', 'place-montclair.webp']; assert.deepEqual(readdirSync(viewer).filter(f => f.startsWith('place-')).sort(), all);
  for (const f of all) { const b = readFileSync(new URL(f, viewer)); assert.equal(b.toString('latin1', 8, 12), 'WEBP', f); assert.ok(b.length <= 25 * 1024, `${f}: ${b.length}`); }
});
test('every page a tool opens holds the campus still in time, so no check depends on the hour or asks for the weather, and tells of a shader that fails', () => {
  const tools = new URL('../tools/', import.meta.url), files = readdirSync(tools, { recursive: true }).filter(f => f.endsWith('.mjs') && !f.includes('node_modules'));
  const opens = files.flatMap(f => [...readFileSync(new URL(f, tools), 'utf8').matchAll(/\bpage\.goto\(.*/g)].map(m => [f, m[0]]));
  assert.ok(opens.length >= 7, `${opens.length} found`); for (const [f, line] of opens) assert.match(line, /\bstill\(/, `${f}: ${line}`);
  assert.equal(still('http://x/?a=1#v=1'), 'http://x/?a=1&live=0&shaders=1#v=1'); assert.equal(still('http://x/?live=1'), 'http://x/?live=1&shaders=1');
});
test('the page asks for the still that its style sheet shows, by season and by shape, and then for the pictures of the card, before the style sheet and the scripts', () => {
  const css = joinedStyles(fileURLToPath(new URL('..', import.meta.url))), page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  const [wide, tall] = css.split('@media (orientation:portrait){');
  const shown = (part, trees) => new RegExp(trees === 'summer' ? '(?:^|[\\s}])#load\\{[^}]*?--still:url\\(([^)]+)\\)' : `data-trees=${trees}\\] #load\\{--still:url\\(([^)]+)\\)`).exec(part)[1];
  for (const [month, trees] of [[6, 'summer'], [9, 'autumn'], [0, 'winter']]) for (const portrait of [false, true]) {
    const ask = (hour, seen) => {
      const links = [], names = new Set(), t = Date.UTC(2026, month, 20, hour), D = class extends Date { static now() { return t; } };
      const doc = { documentElement: { dataset: {}, classList: { add: c => names.add(c), contains: c => names.has(c) } }, createElement: () => ({}), head: { append: l => links.push(l) } };
      new Function('document', 'location', 'matchMedia', 'navigator', 'Date', 'localStorage', script)(doc, { hash: '', search: '' }, q => ({ matches: portrait && /portrait/.test(q) }), {}, D, { getItem: () => seen });
      for (const { rel, as, fetchPriority } of links) assert.deepEqual([rel, as, fetchPriority], ['preload', 'image', 'high']);
      return links.map(l => l.href);
    };
    const still = `./${shown(portrait ? tall : wide, trees)}`, places = ['montclair', 'bloomfield'].map(k => `./viewer/place-${k}.webp`);
    for (const p of places) assert.ok(css.includes(`url(${p.slice(2)})`), p);
    assert.deepEqual(ask(17, '1'), [still, ...places], 'by day: the still, then the two pictures of the card');
    assert.deepEqual(ask(4, null), [still, ...places], 'a first visit after dark has the card too'); assert.deepEqual(ask(4, '1'), [still], 'a later one has not');
  }
  assert.ok(page.indexOf("rel: 'preload'") < page.indexOf('rel="stylesheet"'), 'a script under the style sheet waits for it');
});
