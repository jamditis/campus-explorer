// Few words on the screen (docs/VIEWER.md "Words on the screen"): controls show names, readouts values, and the notes stand once in the info box.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

const root = new URL('..', import.meta.url), read = f => readFileSync(new URL(f, root), 'utf8'), page = read('index.html');
const part = id => { const a = page.indexOf(`<section id="${id}"`); return page.slice(a, page.indexOf('</section>', a)); };
const words = html => html.replace(/<svg.*?<\/svg>/gs, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

test('a tooltip is a name and a key', () => {
  for (const [, t] of page.matchAll(/ title="([^"]*)"/g)) assert.ok(t.length <= 22, t);
});
test('the menu holds no sentence', () => {
  for (const [, p] of part('menu').matchAll(/<p(?! id="menu-about")(?:\s[^>]*)?>(.*?)<\/p>/gs)) assert.equal(words(p), ''); // but for the credit
  for (const [, o] of part('menu').matchAll(/<(?:button|option|summary|legend|label)[^>]*>(.*?)<\/(?:button|option|summary|legend|label)>/gs)) assert.ok(words(o).length <= 17, words(o)); // the longest is a name: Montclair Heights
});
test('a message says what happened, in one short line', () => {
  for (const f of ['app.js', ...readdirSync(new URL('viewer/', root)).filter(f => f.endsWith('.js')).map(f => `viewer/${f}`)])
    for (const [, , t] of read(f).matchAll(/\btoast\((['`])(.*?)\1/g)) assert.ok(t.length <= 50, `${f}: ${t}`);
});
test('the info box is short too', () => { const n = words(part('info')).split(' ').length; assert.ok(n <= 150, `${n} words`); });
test('follow me shows the measured accuracy, never the guessed compass correction', () => {
  for (const [, t] of read('viewer/follow.js').matchAll(/\bsay\((.*)\);/g)) assert.doesNotMatch(t, /correct|compass|°/, t);
});
