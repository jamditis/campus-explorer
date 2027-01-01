// A card's front, drawn in code: a frame, the emblem of viewer/cards.json and the title. Its back is text (card-view.js).
const W = 750, H = 1050, PAPER = '#f3ecdc', INK = '#2b2d2a', SERIF = 'Georgia, "Times New Roman", serif';
/** Width over height of a card. */
export const SHAPE = W / H;

/** The words of `text` in lines that are at most `wide` pixels. */
function lines(ctx, text, wide) {
  const out = [];
  for (const word of text.split(' ')) {
    const longer = out.length ? `${out.at(-1)} ${word}` : word;
    if (out.length && ctx.measureText(longer).width <= wide) out[out.length - 1] = longer; else out.push(word);
  }
  return out;
}

/** The front as a canvas, `scale` times 750 by 1050 pixels. */
export function drawCard(card, colour, scale = 1) {
  const canvas = document.createElement('canvas'); canvas.width = W * scale; canvas.height = H * scale;
  const ctx = canvas.getContext('2d'); ctx.scale(scale, scale);
  ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = colour; ctx.lineWidth = 16; ctx.strokeRect(24, 24, W - 48, H - 48);
  const side = 630, left = (W - side) / 2, top = 60;
  ctx.save(); ctx.beginPath(); ctx.rect(left, top, side, side); ctx.clip();
  ctx.translate(left, top); ctx.scale(side / 100, side / 100); ctx.lineCap = ctx.lineJoin = 'round';
  for (const { d, fill, stroke, width = 1 } of card.emblem ?? []) {
    const path = new Path2D(d);
    if (fill) { ctx.fillStyle = fill; ctx.fill(path); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(path); }
  }
  ctx.restore();
  ctx.lineWidth = 4; ctx.strokeRect(left, top, side, side);
  ctx.fillStyle = INK; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.font = `bold 76px ${SERIF}`;
  const words = lines(ctx, card.title, side), middle = (top + side + H - 32) / 2;
  words.forEach((line, i) => ctx.fillText(line, W / 2, middle + (i - (words.length - 1) / 2) * 86));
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
