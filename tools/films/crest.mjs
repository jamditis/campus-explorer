// The university's crest (viewer/crest.svg) as a picture, for the end cards: node crest.mjs OUT.png [SIZE]
// It is only drawn larger, never altered; machine.py asks for it once.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';

const [out, size = 1040] = process.argv.slice(2);
const { chromium } = createRequire(`${process.env.PLAYWRIGHT_PATH ?? '/opt/node-tools/node_modules'}/`)('playwright');
const svg = readFileSync(new URL('../../viewer/crest.svg', import.meta.url), 'utf8').replace('width="260" height="260"', `width="${size}" height="${size}"`);
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, args: ['--no-sandbox'] });
const page = await browser.newPage({ viewport: { width: +size, height: +size } });
await page.setContent(`<body style="margin:0">${svg}`);
writeFileSync(out, await page.screenshot());
await browser.close();
