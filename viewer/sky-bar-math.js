// Pure. What the bar for sun and weather shows and asks for (viewer/sky-bar.js): the season of a day, the one button for
// right now, and the colours of the sky along the day.

/** The seasons by the month, and the day that each one's button goes to (month, day): young leaves, full green, the height of the colour (season-math.js YEAR), bare. */
export const SEASON_DAY = { spring: [5, 1], summer: [7, 1], fall: [10, 24], winter: [1, 15] };
export const seasonOn = month => (month < 3 || month === 12 ? 'winter' : month < 6 ? 'spring' : month < 9 ? 'summer' : 'fall');
/** Whether the trees of this date stand bare by themselves, so that snow changes nothing about them: 18 November to 25 April, as on the opening still (index.html). */
export const bareOn = (month, day) => month === 12 || month < 4 || month === 4 && day < 25 || month === 11 && day >= 18;

/**
 * What the controls show: the scene, whatever set it. `follows`: the trees stand by the date (app.season; off: a link with
 * s=1, in summer green). `bare`: how much of their leaves snow has taken (app.weather.state.bare).
 * @returns {{ now: boolean, season: string, snowed: boolean }} `snowed`: snow has made winter of a day with leaves
 */
export function lightShown({ month, day, follows, live, weatherNow, weather, bare = 0 }) {
  const snowed = (weather === 'snow' || bare > 0.5) && !(follows && bareOn(month, day));
  return { now: live && weatherNow && follows, season: snowed ? 'winter' : follows ? seasonOn(month) : 'summer', snowed };
}

// the sky over the slider by the sun's height in degrees. UNVERIFIED: by eye, beside the viewer's own sky
const SKY = [[-14, [20, 26, 51]], [-7, [62, 54, 112]], [-2, [224, 102, 62]], [5, [240, 192, 98]], [14, [143, 198, 238]], [40, [88, 166, 228]]];
export function skyColour(elevation) {
  const i = SKY.findIndex(([e]) => e > elevation); if (i === 0) return SKY[0][1]; if (i < 0) return SKY.at(-1)[1];
  const [[a, from], [b, to]] = [SKY[i - 1], SKY[i]], k = (elevation - a) / (b - a); return from.map((v, c) => Math.round(v + (to[c] - v) * k));
}
/** The day as a CSS gradient. `heightAt(minute)`: the sun's height; `at(share)`: where that share of the day stands on the track. */
export function skyGradient(heightAt, at = k => `${(k * 100).toFixed(1)}%`) {
  return `linear-gradient(90deg,${Array.from({ length: 73 }, (_, i) => `rgb(${skyColour(heightAt(Math.min(i * 20, 1439)))}) ${at(i / 72)}`).join(',')})`;
}
/** The handle: the sun, the sun at the horizon on its way up or down, or the moon. */
export const handleAt = (elevation, minute) => (elevation > 6 ? 'sun' : elevation < -4 ? 'moon' : minute < 720 ? 'sunrise' : 'sunset');
