// A card's front as it stands in its room, drawn in code: a ticket with its picture, its name and a stub. card-view.js shows the same ticket large, as text.
import { DISPLAY, TEXT } from './card-type.js';

const W = 750, H = 1050, STUB = 104, EDGE = 20, NOTCH = 22;
export const PAPER = '#efe3c6', INK = '#26302c', SECOND = '#a3261c';
/** Width over height of a card. */
export const SHAPE = W / H;

/** The largest size of `font` up to `most` at which `text` is at most `wide` pixels. */
function fit(ctx, text, font, most, wide) {
  ctx.font = `${most}px ${font}`;
  const size = Math.min(most, most * wide / ctx.measureText(text).width); ctx.font = `${size}px ${font}`;
}
/** Paints the front of `card` on a canvas; `picture` is an image, or null while it is on its way. */
export function paintCard(canvas, card, picture = null) {
  canvas.width = W; canvas.height = H;
  const ctx = canvas.getContext('2d'), foot = H - STUB, left = EDGE + 8, wide = W - 2 * left, top = 250, high = 560;
  ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H); ctx.strokeStyle = ctx.fillStyle = INK; ctx.textBaseline = 'middle';
  ctx.lineWidth = 3; ctx.strokeRect(EDGE, EDGE, W - 2 * EDGE, foot - EDGE - 12); ctx.strokeRect(EDGE + 7, EDGE + 7, W - 2 * EDGE - 14, foot - EDGE - 26);
  ctx.font = `bold 30px ${TEXT}`; ctx.fillText(card.place, left + 24, 62); ctx.textAlign = 'right'; ctx.fillStyle = SECOND; ctx.fillText(`No. ${card.number}`, W - left - 24, 62);
  ctx.textAlign = 'center'; ctx.fillStyle = INK; fit(ctx, card.title, DISPLAY, 130, wide - 48); ctx.fillText(card.title, W / 2, 165);
  ctx.fillStyle = '#cdbf9c'; ctx.fillRect(left, top, wide, high);
  if (picture) { // the middle of it, as `object-fit: cover` shows it
    const k = Math.max(wide / picture.width, high / picture.height), w = wide / k, h = high / k;
    ctx.drawImage(picture, (picture.width - w) / 2, (picture.height - h) / 2, w, h, left, top, wide, high);
  }
  ctx.fillStyle = INK; ctx.fillRect(left, top - 4, wide, 4); ctx.fillRect(left, top + high, wide, 4);
  fit(ctx, `${card.kind.name} · ${card.of}`, TEXT, 40, wide - 48); ctx.fillText(`${card.kind.name} · ${card.of}`, W / 2, (top + high + foot - 14) / 2);
  ctx.setLineDash([5, 8]); ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(NOTCH, foot); ctx.lineTo(W - NOTCH, foot); ctx.stroke(); ctx.setLineDash([]);
  ctx.textAlign = 'right'; ctx.font = `30px ${TEXT}`; ctx.fillText(card.year, W - left - 24, (foot + H) / 2);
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
