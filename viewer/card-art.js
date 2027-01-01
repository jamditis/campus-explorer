// The two sides of a card as pictures, drawn in code: a ticket with its picture, its name and a stub, and the empty back that card-view.js puts the text on.
import { DISPLAY, TEXT } from './card-type.js';

const W = 750, H = 1050, STUB = 104, EDGE = 20, NOTCH = 22;
export const PAPER = '#efe3c6', INK = '#26302c', SECOND = '#a3261c';
/** Width over height of a card. */
export const SHAPE = W / H;
/** Where the stub begins over the lower edge and how deep the notches beside it are, for a card 1 high. */
export const STUB_AT = STUB / H, NOTCH_AT = NOTCH / H;

/** The largest size of `font` up to `most` at which `text` is at most `wide` pixels. */
function fit(ctx, text, font, most, wide) {
  ctx.font = `${most}px ${font}`;
  const size = Math.min(most, most * wide / ctx.measureText(text).width); ctx.font = `${size}px ${font}`;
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
  const ctx = ticket(canvas, share), foot = H - STUB, left = EDGE + 8, wide = W - 2 * left, top = 250, high = 560; ctx.textBaseline = 'middle';
  ctx.font = `bold 36px ${TEXT}`; ctx.fillText(card.place, left + 24, 62); ctx.textAlign = 'right'; ctx.fillStyle = SECOND; ctx.fillText(`No. ${card.number}`, W - left - 24, 62);
  ctx.textAlign = 'center'; ctx.fillStyle = INK; fit(ctx, card.title, DISPLAY, 130, wide - 48); ctx.fillText(card.title, W / 2, 165);
  ctx.fillStyle = '#cdbf9c'; ctx.fillRect(left, top, wide, high);
  if (picture) { // the middle of it, as `object-fit: cover` shows it
    const k = Math.max(wide / picture.width, high / picture.height), w = wide / k, h = high / k;
    ctx.drawImage(picture, (picture.width - w) / 2, (picture.height - h) / 2, w, h, left, top, wide, high);
  }
  ctx.fillStyle = INK; ctx.fillRect(left, top - 4, wide, 4); ctx.fillRect(left, top + high, wide, 4);
  const kind = `${card.kind.name} · ${card.of}`, mid = (top + high + foot - 14) / 2; fit(ctx, kind, TEXT, 40, wide - 120); const wideOf = ctx.measureText(kind).width; ctx.fillText(kind, W / 2 + 26, mid);
  const mark = (d, x, y, size) => { ctx.save(); ctx.translate(x, y - size / 2); ctx.scale(size / 24, size / 24); ctx.fill(new Path2D(d), 'evenodd'); ctx.restore(); };
  mark(card.kind.icon, W / 2 - wideOf / 2 - 30, mid, 40); if (sign) mark(sign, left + 20, (foot + H) / 2, 48);
  ctx.textAlign = 'right'; ctx.font = `36px ${TEXT}`; ctx.fillText(card.year, W - left - 24, (foot + H) / 2);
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
