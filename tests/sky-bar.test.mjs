// The controls of the sun and weather bar against the table in docs/STATE-MACHINES.md "The bar for sun and weather".
import test from 'node:test';
import assert from 'node:assert/strict';
import { bareOn, handleAt, lightShown, SEASON_DAY, seasonOn, skyColour, skyGradient } from '../viewer/sky-bar-math.js';
import { dayOf, woodsBare, woodsOn } from '../viewer/season-math.js';

const scene = (month, day, o = {}) => { const { now, season } = lightShown({ month, day, follows: true, live: true, weatherNow: true, weather: 'clear', ...o }); return [now, season]; };

test('Now is on only while the time, the weather and the trees are all those of this moment', () => {
  assert.deepEqual(scene(1, 15), [true, 'winter']);
  assert.deepEqual(scene(1, 15, { live: false }), [false, 'winter']); assert.deepEqual(scene(1, 15, { weatherNow: false }), [false, 'winter']);
  assert.deepEqual(scene(1, 15, { follows: false }), [false, 'summer'], 'a link with s=1 in January: the trees are green');
});
test('the season is that of the trees on the screen, in every season and weather', () => {
  for (const [season, [month, day]] of Object.entries(SEASON_DAY)) for (const weather of ['clear', 'cloudy', 'overcast', 'rain', 'storm', 'snow', 'fog']) {
    const chosen = { live: false, weatherNow: false, weather };
    assert.equal(scene(month, day, chosen)[1], weather === 'snow' ? 'winter' : season, `${season}, ${weather}`);
    assert.equal(scene(month, day, { ...chosen, follows: false })[1], weather === 'snow' ? 'winter' : 'summer', `s=1, ${weather}`);
  }
  assert.equal(scene(7, 1, { bare: 0.9 })[1], 'winter', 'the snow has stopped and the leaves are not back'); assert.equal(scene(7, 1, { bare: 0.2 })[1], 'summer');
  assert.equal(scene(3, 20, { weather: 'snow' })[1], 'spring', 'bare trees in March: snow changes nothing about them');
});
test('each season button leads to a day of that season, and only winter keeps snow', () => {
  for (const [season, [month, day]] of Object.entries(SEASON_DAY)) { assert.equal(seasonOn(month), season); assert.equal(bareOn(month, day), season === 'winter'); }
  // the days on which the woods of season-math.js stand bare
  for (const [month, day] of [[1, 15], [3, 1], [12, 1], [11, 25], [4, 10]]) assert.ok(bareOn(month, day) && woodsBare(woodsOn(dayOf(month, day))) > 0.5, `${month}/${day}`);
  for (const [month, day] of [[5, 10], [7, 1], [10, 24]]) assert.ok(!bareOn(month, day) && woodsBare(woodsOn(dayOf(month, day))) < 0.5, `${month}/${day}`);
});
test('the sky over the slider: night, a red horizon, blue at noon, and no jump', () => {
  assert.deepEqual(skyColour(-40), skyColour(-14)); assert.ok(skyColour(-2)[0] > skyColour(-2)[2]); assert.ok(skyColour(60)[2] > skyColour(60)[0]);
  for (let e = -20; e < 60; e += 0.5) skyColour(e).forEach((v, i) => assert.ok(Math.abs(v - skyColour(e + 0.5)[i]) < 20, `${e}`));
  const css = skyGradient(m => 50 * Math.sin((m - 360) / 720 * Math.PI)); assert.match(css, /^linear-gradient\(90deg,rgb\(20,26,51\) 0\.0%,/); assert.match(css, /100\.0%\)$/);
  assert.deepEqual([handleAt(30, 700), handleAt(1, 400), handleAt(1, 1100), handleAt(-20, 60)], ['sun', 'sunrise', 'sunset', 'moon']);
});
