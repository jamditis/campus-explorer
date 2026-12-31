// A card's face, drawn in code: a frame, the emblem of viewer/cards.json, the title and the story.
const W = 640, H = 900, PAPER = '#f3ecdc', INK = '#2b2d2a', SERIF = 'Georgia, "Times New Roman", serif';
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

export function drawCard(card, colour) {
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = colour; ctx.lineWidth = 10; ctx.strokeRect(20, 20, W - 40, H - 40);
  ctx.lineWidth = 2; ctx.strokeRect(32, 32, W - 64, H - 64);
  const side = 460, left = (W - side) / 2, top = 54;
  ctx.save(); ctx.beginPath(); ctx.rect(left, top, side, side * 0.86); ctx.clip();
  ctx.translate(left, top - side * 0.1); ctx.scale(side / 100, side / 100); ctx.lineCap = ctx.lineJoin = 'round';
  for (const { d, fill, stroke, width = 1 } of card.emblem ?? []) {
    const path = new Path2D(d);
    if (fill) { ctx.fillStyle = fill; ctx.fill(path); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(path); }
  }
  ctx.restore();
  ctx.lineWidth = 3; ctx.strokeRect(left, top, side, side * 0.86);
  ctx.fillStyle = INK; ctx.textAlign = 'center';
  ctx.font = `bold 44px ${SERIF}`;
  let y = 512;
  for (const line of lines(ctx, card.title, W - 110)) { ctx.fillText(line, W / 2, y); y += 46; }
  ctx.font = `34px ${SERIF}`; y += 12;
  for (const line of lines(ctx, card.text, W - 96)) { ctx.fillText(line, W / 2, y); y += 41; }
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
