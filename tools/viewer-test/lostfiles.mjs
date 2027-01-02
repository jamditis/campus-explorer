// Whether a download that fails once comes without a reload (viewer/fetching.js `bring`).
//   node lostfiles.mjs URL [PART]   (PART: break off only the files whose path has it)
// The first request of each file below is broken off, in a page with a cold cache and no service worker; then the page is left alone, but for the sound, a route, a search, a walk and a trip to Bloomfield, each tried twice.
// Prints each file with the seconds from its failure to its arrival. Exits 1 when a file did not come, a part that needs it is not there, or the page had an error.
import { open, still } from './lib.mjs';

const [url, part = ''] = process.argv.slice(2); if (!/^https?:/.test(url ?? '')) { console.error('usage: node lostfiles.mjs URL [PART]'); process.exit(2); }
const MODULES = 'finds cards trains ride hud labels tour measure cinema sound-life sound-walk map-draw avatar bloomfield'.split(' ').map(n => `viewer/${n}.js`).concat('viewer/growntrees.js');
const LISTS = 'rooms places finds cards tracks service paths-blocked words kit treecards search'.split(' ').map(n => `viewer/${n}.json`);
const fails = p => p.includes(part) && (MODULES.includes(p) || LISTS.includes(p) || /^textures\/.+\.webp$|^models\/main\/(far_trees|paint)[^/]*\.\w+$|^viewer\/treecards.*\.webp$/.test(p));
const { browser, page } = await open('about:blank', { minutes: 20 }), lost = new Map(), came = new Map(), errors = []; page.on('pageerror', e => errors.push(e.message));
const nameOf = u => new URL(u).pathname.slice(1);
await page.route(u => u.origin === new URL(url).origin && fails(u.pathname.slice(1)), r => { const n = nameOf(r.request().url()); if (lost.has(n)) return r.continue(); lost.set(n, Date.now()); return r.abort('connectionfailed'); });
page.on('response', r => { const n = nameOf(r.url()); if (r.ok() && lost.has(n) && !came.has(n)) came.set(n, Date.now()); });
const until = async (what, f, seconds = 240) => { try { await page.waitForFunction(f, null, { polling: 500, timeout: seconds * 1000 }); console.log('ok     ', what); } catch { console.log('no     ', what); errors.push(`${what}: not there after ${seconds} s`); } };
try {
  await page.goto(still(`${url.replace(/\/$/, '')}/?welcome=0&quality=low&lite=0&sw=0`)); await until('the first view', () => window.__campus?.ready, 600);
  await page.evaluate(() => { const { app } = window.__campus; window.__stays = true; app.sound.toggle(); app.finder.load(); app.route.loadGraph(); });
  await until('the names and the rooms', () => window.__campus.app.places.length > 20 && window.__campus.app.rooms.closed?.length > 0);
  await until('the map, names, tour, measure and film', () => { const t = window.__campus.tools; return ['hud', 'labels', 'tour', 'measure', 'cinema'].every(k => t[k]) && !document.querySelector('#menu button:disabled'); });
  await until('the finds, cards, trains and the ride', () => { const { app } = window.__campus; return app.finds && app.cards && app.trains && app.ride && !app.trainsLost; });
  await until('the far trees and the cards of the trees', () => window.__campus.app.scene.getObjectByName('far_trees') && window.__campus.trees.cardsSettled);
  await until('the grown trees', () => window.__campus.trees.stats.grown);
  await page.evaluate(async () => { const { app } = window.__campus; await app.setMode('walk'); app.route.loadGraph(); app.finder.load(); });
  await until('the walker', () => { const { app } = window.__campus; if (app.player.avatar.getObjectByProperty('isSkinnedMesh', true)) return true; app.wear(); return false; });
  await until('Bloomfield', () => { const { app } = window.__campus; if (app.away === 'bloomfield' && !app.travelling) return true; if (!app.travelling) app.toBloomfield(); return false; }, 600);
  await until('the street props and the words on them', () => { const { app } = window.__campus; return app.props.count > 0 && app.scene.getObjectByName('prop_words'); });
  for (let i = 0; i < 240 && [...lost.keys()].some(n => !came.has(n)); i++) await page.waitForTimeout(500);
  if (!await page.evaluate(() => window.__stays)) errors.push('the page was loaded again');
  for (const [n, at] of lost) console.log(came.has(n) ? `${((came.get(n) - at) / 1000).toFixed(1).padStart(5)} s` : 'no     ', n);
  const gone = [...lost.keys()].filter(n => !came.has(n)), unasked = [...MODULES, ...LISTS].filter(n => fails(n) && !lost.has(n)); if (unasked.length) console.log('never asked for:', unasked.join(', '));
  if (gone.length) errors.push(`did not come: ${gone.join(', ')}`);
} finally { await browser.close(); }
console.log(`${lost.size} files failed once, ${came.size} came`); for (const e of errors) console.error(e); process.exit(errors.length ? 1 : 0);
