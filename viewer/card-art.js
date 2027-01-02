// The two sides of a card as pictures, drawn in code: a ticket with its picture, its name and a stub, and the empty back that card-view.js puts the text on.
import { DISPLAY, TEXT } from './card-type.js';

const W = 750, H = 1050, STUB = 104, EDGE = 20, NOTCH = 22;
export const PAPER = '#efe3c6', INK = '#26302c', SECOND = '#a3261c';
/** Width over height of a card. */
export const SHAPE = W / H;
/** Where the stub begins over the lower edge and how deep the notches beside it are, for a card 1 high. */
export const STUB_AT = STUB / H, NOTCH_AT = NOTCH / H;

/** The largest size of `font` up to `most` at which `text` is at most `wide` pixels. */
function fit(ctx, text, font, most, wide, weight = '') {
  ctx.font = `${weight}${most}px ${font}`;
  const size = Math.min(most, most * wide / ctx.measureText(text).width); ctx.font = `${weight}${size}px ${font}`;
}
/** `text` in lines of at most `wide` pixels in the font of `ctx`. */
function linesOf(ctx, text, wide) {
  const lines = [''];
  for (const word of text.split(' ')) { const more = `${lines.at(-1)} ${word}`.trim(); if (!lines.at(-1) || ctx.measureText(more).width <= wide) lines[lines.length - 1] = more; else lines.push(word); }
  return lines;
}
/** A canvas `share` of the full size with the paper, the double frame and the line of holes over the stub. */
function ticket(canvas, share) {
  canvas.width = W * share; canvas.height = H * share;
  const ctx = canvas.getContext('2d'), foot = H - STUB; ctx.scale(share, share);
  ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H); ctx.strokeStyle = ctx.fillStyle = INK;
  ctx.lineWidth = 3; ctx.strokeRect(EDGE, EDGE, W - 2 * EDGE, foot - EDGE - 12); ctx.strokeRect(EDGE + 7, EDGE + 7, W - 2 * EDGE - 14, foot - EDGE - 26);
  ctx.setLineDash([5, 8]); ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(NOTCH, foot); ctx.lineTo(W - NOTCH, foot); ctx.stroke(); ctx.setLineDash([]);
  return ctx;
}
/** The back without its text. */
export function paintBack(canvas) { ticket(canvas, 1); return canvas; }
/** Paints the front of `card`. `picture`: an image, or null while it is on its way; `sign`: the mark of its set, one path in a square of 24; `share`: of the full size. */
export function paintCard(canvas, card, { picture = null, sign = '', share = 1 } = {}) {
  const ctx = ticket(canvas, share), foot = H - STUB, left = EDGE + 8, wide = W - 2 * left, top = 205; ctx.textBaseline = 'middle';
  const k = Math.min(1.5, Math.max(1, parseFloat(getComputedStyle(document.documentElement).fontSize) / 16)), type = `${40 * k}px ${TEXT}`, step = 44 * k; // the sentence grows with the reader's own text size
  ctx.font = type; const lines = linesOf(ctx, card.what, wide - 44), high = 642 - step * lines.length; // the picture has what it leaves
  ctx.font = `bold 36px ${TEXT}`; ctx.fillText(card.place, left + 24, 62); ctx.textAlign = 'right'; ctx.fillStyle = SECOND; ctx.fillText(`No. ${card.number}`, W - left - 24, 62);
  ctx.textAlign = 'center'; ctx.fillStyle = INK; fit(ctx, card.title, DISPLAY, 116, wide - 48); ctx.fillText(card.title, W / 2, 142);
  ctx.fillStyle = '#cdbf9c'; ctx.fillRect(left, top, wide, high);
  if (picture) { // the middle of it, as `object-fit: cover` shows it
    const k = Math.max(wide / picture.width, high / picture.height), w = wide / k, h = high / k;
    ctx.drawImage(picture, (picture.width - w) / 2, (picture.height - h) / 2, w, h, left, top, wide, high);
  }
  ctx.fillStyle = INK; ctx.fillRect(left, top - 4, wide, 4); ctx.fillRect(left, top + high, wide, 4);
  ctx.font = type; ctx.textAlign = 'left'; lines.forEach((line, i) => ctx.fillText(line, left + 22, top + high + 12 + step * (i + 0.5))); ctx.textAlign = 'center';
  const kind = `${card.kind.name} · ${card.of}`, mid = foot - 46; fit(ctx, kind, TEXT, 32, wide - 120, 'bold '); const wideOf = ctx.measureText(kind).width; ctx.fillText(kind, W / 2 + 26, mid);
  const mark = (d, x, y, size) => { ctx.save(); ctx.translate(x, y - size / 2); ctx.scale(size / 24, size / 24); ctx.fill(new Path2D(d), 'evenodd'); ctx.restore(); };
  mark(card.kind.icon, W / 2 - wideOf / 2 - 30, mid, 34); if (sign) mark(sign, left + 20, (foot + H) / 2, 48);
  ctx.textAlign = 'right'; ctx.font = `bold 38px ${TEXT}`; ctx.fillText(card.year, W - left - 24, (foot + H) / 2);
  return canvas;
}
/** A star of four points in a soft glow, for the spark over a card: drawn for additive light, so black is nothing. */
export function drawSpark() {
  const canvas = document.createElement('canvas'), W2 = 64; canvas.width = canvas.height = 2 * W2;
  const ctx = canvas.getContext('2d'), glow = ctx.createRadialGradient(W2, W2, 0, W2, W2, W2);
  for (const [at, a] of [[0, 0.95], [0.25, 0.5], [1, 0]]) glow.addColorStop(at, `rgba(255,206,92,${a})`);
  ctx.fillStyle = glow; ctx.fillRect(0, 0, 2 * W2, 2 * W2); ctx.translate(W2, W2); ctx.fillStyle = '#fffcee';
  for (let i = 0; i < 2; i++) { ctx.beginPath(); ctx.moveTo(-W2, 0); ctx.quadraticCurveTo(0, -3, W2, 0); ctx.quadraticCurveTo(0, 3, -W2, 0); ctx.fill(); ctx.rotate(Math.PI / 2); }
  return canvas;
}
/** A soft band of light that leans, for the glint: white, seen by its alpha. */
export function drawGlint() {
  const canvas = document.createElement('canvas'); canvas.width = 128; canvas.height = 128;
  const ctx = canvas.getContext('2d'), band = ctx.createLinearGradient(30, 0, 98, 34);
  for (const [at, a] of [[0, 0], [0.35, 0.1], [0.5, 0.75], [0.65, 0.1], [1, 0]]) band.addColorStop(at, `rgba(255,250,235,${a})`);
  ctx.fillStyle = band; ctx.fillRect(0, 0, 128, 128);
  return canvas;
}
