// The film's own shots and the programmes that show them: plain data. Pure. cinema-math.js plans a play from it, cinema.js
// plays it. The poses are chosen from renders of the model (UNVERIFIED as views a person could have there).
//
// A shot. Metres (x east, y up, -z grid north), degrees, seconds.
//   pos, look  the camera and the point it looks at, each on a spline through its keys (shot-math.js shotPose)
//   fov        the vertical lens on a 16:9 screen; or `hold`: metres at the look point as tall as half the frame, whatever
//              the distance (a dolly zoom)
//   ends       speed at the start and the end, as shares of the mean speed (default 0.6 and 0.3)
//   near       near plane (default 0.3). The big views need a far one, or what lies a few centimetres over the ground
//              flickers in the distance
//   light      the shot's own light: ['set' or 'rise', minutes from it], with a third number a time lapse to it, or 'train':
//              the light of the train's arrival. A light that stands still keeps clear of the last 12 minutes before
//              sunset and the 4 after it: the sun's shadows would be longer than its light's (weather-math.js LOW_SUN)
//   train      seconds from the train's arrival at the campus station at the shot's start
//   shadow     half the width of the box that casts shadows, fixed, so that shadow edges stay as sharp all the way
//   still      share of the move that stands for the shot when motion is reduced (default 0.5)
//   far        sees the whole campus, so it waits for every tile
//   ahead      least distance to the first surface the lens points at (default 10; tested, not used by the player)
export const SHOTS = {
  // the land
  city: { caption: 'Montclair State University', seconds: 36, fov: 10, light: ['set', -78], far: true, near: 10, still: 0.8,
    pos: [[-703, 173, -636], [-697, 203, -644]], look: [[-205.5, 163, -300], [-205.5, 182, -300]] },
  // the sky and the skyline first, then down onto the campus
  land: { caption: 'Toward Manhattan, 20 km east', seconds: 34, fov: 36, light: ['set', -20], far: true, near: 10,
    pos: [[-640, 272, -386], [-500, 250, -286]], look: [[-5, 202, -83], [30, 130, -60]] },
  roofs: { caption: 'Alumni Green', seconds: 26, fov: 40, light: ['set', -76], far: true, near: 10,
    pos: [[-360, 222, 78], [-300, 208, 42]], look: [[140, 125, -55], [180, 125, -65]] },
  // from over the low fog, sideways, so that one tree line and one building slide past the other
  mist: { caption: 'Montclair State University', seconds: 28, fov: 16, light: ['rise', 14], far: true, near: 10,
    pos: [[-978, 340, -894], [-1052, 318, -748]], look: [[-172, 150, -355], [-168, 148, -351]] },
  // its lower edge lies along the foot of the building, so that only a corner of the library's flat roof before it shows, at the end
  tower: { caption: 'College of Communication and Media', seconds: 18, hold: 28, ends: [0.4, 0.3], light: ['set', 4, 20], far: true, near: 3, shadow: 215,
    pos: [[-104.5, 181, -84], [-202, 186, -163]], look: [[-19, 166, -15]] },
  mast: { caption: 'The skyline after dark', seconds: 50, fov: 12, light: ['set', 28, 84], far: true, near: 10, still: 0.6,
    pos: [[-1012, 185, -1058], [-959, 200, -1128]], look: [[-224, 206, -442], [-171, 209, -512]] },
  // from the sun between two towers (before that the haze makes them as bright as the sky behind them) until the sky pales
  sunrise: { caption: 'Sunrise behind Manhattan', seconds: 32, fov: 9, light: ['rise', 7, 21], far: true, near: 10, still: 0.7,
    pos: [[-880, 194, -160], [-872, 198, -172]], look: [[-387, 192, 181], [-379, 196, 169]] },
  // the railway: one train in three shots, each later than the one before
  line: { caption: 'train', seconds: 19, fov: 24, light: 'train', train: -88, far: true, near: 3, still: 0.45, // the train comes in from under the lens, and the shot ends as it does, behind the trees
    pos: [[-462, 141.6, 425], [-448, 144.4, 346]], look: [[-323.5, 127.1, -169], [-312, 129, -236]] },
  approach: { caption: null, seconds: 20, fov: 14.2, light: 'train', train: -46, far: true, near: 3, still: 0.5,
    pos: [[-65, 133.5, -983], [-59, 132.5, -985]], look: [[-134.4, 128.4, -640], [-130.4, 127.4, -640]] },
  platform: { caption: 'Montclair State University station', seconds: 24, fov: 36, light: 'train', train: -19, still: 1,
    pos: [[-36.4, 111.05, -1004], [-36.2, 111.05, -1007]], look: [[-24.5, 110.9, -1110], [-24.5, 110.8, -1110]] },
  // the places: over an hour before sunset, for later the buildings lay their shade on all the ground between them
  promenade: { caption: 'University Promenade', seconds: 18, fov: 40, light: ['set', -64], shadow: 110,
    pos: [[-4, 146, -112], [2, 156, -98]], look: [[46, 140.5, -180], [46, 137, -168]] },
  pad: { caption: 'Life Hall', seconds: 16, fov: 40, ends: [0.6, 0], light: ['set', -75], shadow: 110, still: 0,
    pos: [[-25.4, 142.6, -57.5], [-19, 149, -64], [-14.6, 158, -69.5]], look: [[-6, 140.4, -90], [-13.4, 138, -78], [-14.6, 137.5, -72.3]] },
  cole: { caption: 'Susan A. Cole Hall', seconds: 20, fov: 40, ends: [0, 0.3], light: ['set', -74], shadow: 110, still: 1,
    pos: [[-102.85, 150.6, 52.95], [-100.4, 147, 41.5], [-97.9, 142, 30.5], [-96, 138.9, 24.6]],
    look: [[-103.4, 134.3, 55.5], [-105, 136.6, 63], [-106.9, 140.3, 76], [-107.5, 141.6, 84]] },
  figures: { caption: 'Street Crossing', seconds: 16, fov: 34, ends: [0.6, 0.2], light: ['set', -55], shadow: 110, ahead: 4, still: 1,
    pos: [[-171.2, 131.75, 76.6], [-175.6, 131.75, 75.4], [-179, 131.9, 78]], look: [[-175.8, 131.2, 85.2], [-174.6, 131.2, 85.6], [-172, 131.2, 88]] },
  // out through one arch of the arcade, then along its open side: behind its piers each of them hid the theatre
  portico: { caption: 'Alexander Kasser Theater', seconds: 18, fov: 44, light: ['set', -50], shadow: 110, still: 1,
    pos: [[-168.6, 132.2, 93.25], [-169.3, 132.2, 91.9], [-169.97, 132.2, 90.54], [-168.26, 132.2, 83.44], [-165.48, 132.2, 74.34]],
    look: [[-203, 136.5, 52], [-204.5, 136.7, 48], [-207, 137.2, 42], [-214, 138.5, 34]] },
  // on foot toward a face in the last of the sun, and at the end all of it is in the frame: an evening shows one of the four (WALKS)
  cels: { caption: 'Center for Environmental and Life Sciences', seconds: 26, fov: 42, light: ['set', -40], shadow: 110, still: 0.8,
    pos: [[5.2, 139.65, -111.1], [18.6, 139.6, -122.7], [28.9, 139.74, -137.25], [31.5, 139.72, -142.6]], look: [[94, 146, -193], [95.7, 149.5, -192]] },
  dickson: { caption: 'Dickson Hall', seconds: 24, fov: 44, light: ['set', -40], shadow: 110, still: 0.7,
    pos: [[-223, 136.12, -52.2], [-217.4, 136.15, -54], [-210.8, 136.2, -55.2], [-206, 136.3, -58.2]], look: [[-163, 144, -124], [-163, 150.5, -124]] },
  sprague: { caption: 'Sprague Library', seconds: 18, fov: 38, light: ['set', -40], shadow: 110,
    pos: [[-158.5, 132.7, 44.3], [-150.4, 133.12, 40.1], [-143, 133.65, 34.2]], look: [[-90, 139.5, 10], [-91, 140.5, 10]] },
  // over the lot before its front: the big trees of the lawn by Normal Avenue hide it from the sidewalk there
  russ: { caption: 'Russ Hall', seconds: 24, fov: 34, light: ['set', -40], shadow: 110, still: 0.7,
    pos: [[-212, 122.6, 251], [-206.5, 122.8, 253.6], [-201, 123, 256.2]], look: [[-153.5, 132.6, 240]] },
  // in the sun: 37 minutes before sunset its terraces are one dark shade
  amphitheatre: { caption: 'Amphitheater', seconds: 18, fov: 46, light: ['set', -76], shadow: 110,
    pos: [[-183, 138.8, -3.5], [-186, 142, -2], [-190, 147, 0]], look: [[-170, 137, -20], [-171, 138, -22], [-172, 139, -26]] },
  // from over the roofs of Kasser and Cole Hall toward the red tiles of its two cupolas
  cupolas: { caption: 'Susan A. Cole Hall', seconds: 18, fov: 12, light: ['set', -51], far: true, near: 3,
    pos: [[-215, 170, 20], [-211, 170.6, 17]], look: [[-133, 164.6, 77], [-132.1, 170, 75.95]] },
  seats: { caption: 'Amphitheater', seconds: 14, fov: 46, light: ['set', -240], shadow: 110,
    pos: [[-190, 142, 2], [-186, 141, 1]], look: [[-170, 136, -20], [-168, 136, -21]] },
  // straight down, rising: the ring of brick before Cole Hall, and the lawn's walks as a drawing
  above: { caption: 'Susan A. Cole Hall', seconds: 16, fov: 50, light: ['set', -400], shadow: 110,
    pos: [[-103.5, 150, 56.7], [-103.5, 178, 56.7]], look: [[-103.5, 136, 56], [-103.5, 136, 56]] },
  lawn: { caption: 'University Hall', seconds: 16, fov: 50, light: ['set', -250], shadow: 110,
    pos: [[-146, 190, -191], [-146, 228, -191]], look: [[-146, 140, -192], [-146, 140, -192]] },
  // its clock shows the time of the film
  clock: { caption: 'University Hall', seconds: 14, fov: 11, light: ['set', -90], far: true, near: 3,
    pos: [[-128, 174, -232], [-121, 175.5, -232.5]], look: [[-124.5, 175, -285.25], [-124.5, 175, -285.25]] },
  hawk: { caption: 'The Red Hawk', seconds: 16, fov: 40, light: ['set', -126], shadow: 110, ahead: 3,
    pos: [[-191, 129.9, 116.2], [-187.9, 129.75, 118]], look: [[-185.8, 131.9, 111.2], [-186, 131.9, 111.4]] },
  gates: { caption: 'Chapin Hall', seconds: 20, fov: 34, light: ['rise', 90], shadow: 110,
    pos: [[-256, 120.5, 287], [-252, 121, 273]], look: [[-236, 123.8, 200], [-230, 124.4, 180]] },
  field: { caption: 'Sprague Field', seconds: 18, fov: 48, light: ['set', -120], shadow: 110,
    pos: [[-338, 131, 226], [-334, 127, 214]], look: [[-336, 117, 170], [-336, 117, 160]] },
  stadium: { caption: 'Yogi Berra Stadium', seconds: 20, fov: 40, light: ['set', -75], shadow: 110,
    pos: [[202, 118.6, -958], [184, 121.5, -984]], look: [[94, 127, -1150], [90, 126, -1150]] },
  coleyard: { caption: 'Susan A. Cole Hall', seconds: 18, fov: 46, light: ['rise', 200], shadow: 110,
    pos: [[-97, 138, 36], [-103.4, 137.1, 58.2]], look: [[-107, 141, 84], [-107, 142.5, 84]] },
  // after dark
  diner: { caption: 'Red Hawk Diner', seconds: 16, fov: 46, light: ['set', 50],
    pos: [[-40, 142.2, -349], [-24, 141.6, -350]], look: [[-26, 145, -377], [-25, 145, -377]] },
  carparc: { caption: 'CarParc Diem', seconds: 18, fov: 36, light: ['set', 54],
    pos: [[15.62, 127.59, -493.37], [24.98, 127.26, -522.02]], look: [[33.94, 127.34, -548.44], [43.86, 126.39, -576.7]] },
  windows: { caption: 'Dinallo Heights', seconds: 18, fov: 40, light: ['set', 58],
    pos: [[141.4, 137.2, -543], [144, 136.34, -562]], look: [[111, 140.5, -588], [118, 140, -609]] },
  lamps: { caption: 'University Promenade', seconds: 16, fov: 34, light: ['set', 22],
    pos: [[-14.5, 140.3, -71], [-17.6, 140.2, -59]], look: [[-21.4, 140.4, -43.9], [-24.4, 140.3, -31.8]] },
  // from the lobby's side of the inner row of doors
  atrium: { caption: 'College of Communication and Media', seconds: 12, fov: 50, light: ['set', 26], ahead: 3,
    pos: [[-14.38, 139.05, -10.7], [-12.73, 140.3, -10.71]], look: [[-2, 140.3, -10.4], [0, 139.9, -11]] },
};

// one train: along the foot of the campus, below its hill, into the station
const RAIL = weather => ['line', 'approach', 'platform'].map(shot => ({ shot, weather }));

/**
 * The programmes. Each goes one way through the day (the train comes when it comes), begins and ends with a strong picture, and
 * puts unlike shots side by side: far and near, from above and at eye level. A row is one shot in one light and one weather:
 *   shot      a name in SHOTS, or several: each time the one shown longest ago (cinema-math.js chosen), or `slot`: a kind, another shot each time: 'walk', one of WALKS; 'inside' or 'arc', made from the
 *             campus data while the film runs
 *   light     if not the shot's own
 *   weather   clear if left out; two names: the second begins while the shot plays, `turn` [seconds in, seconds it takes]
 *   after     the weather that has just ended: its snow or its wet ground still lies (weather.js set)
 *   join      'match': a slower, even cross-fade between two frames of the same shape
 * needs: weathers the viewer must have. date: always this day. months: with a date of the user's own only in these, and in
 * these also as the first film of a visit.
 */
export const PROGRAMMES = {
  evening: { needs: [], rows: [
    { shot: 'city' }, ...RAIL('clear'), { shot: ['roofs', 'clock'], light: ['set', -76] }, { shot: 'pad' }, { shot: 'cole', join: 'match' }, { shot: 'promenade' },
    { shot: ['figures', 'seats'], light: ['set', -55] }, { shot: ['portico', 'cupolas'], light: ['set', -50] },
    { slot: 'inside', light: ['set', -46] }, { slot: 'arc', light: ['set', -42] }, { slot: 'walk', light: ['set', -40] }, { shot: 'land' },
    { shot: 'tower' }, { shot: ['lamps', 'diner'], light: ['set', 22] }, { shot: 'atrium' }, { shot: 'mast' },
  ] },
  front: { needs: ['cloudy', 'overcast', 'rain', 'storm'], rows: [
    { shot: 'land', light: ['set', -75], weather: ['cloudy', 'overcast'], turn: [2, 12] }, { shot: 'portico', light: ['set', -70], weather: ['overcast', 'rain'] },
    { shot: 'promenade', light: ['set', -66], weather: 'rain' }, { slot: 'inside', light: ['set', -58], weather: 'rain' }, ...RAIL('rain'),
    // the first rain has gone: mist in the valley, a rainbow over it (in this frame only near the equinoxes)
    { shot: 'city', light: ['set', -30], after: 'rain' },
    { shot: 'atrium', light: ['set', 18], weather: 'rain' }, { shot: 'lamps', weather: 'rain' }, { shot: 'tower', light: ['set', 30], weather: 'storm' },
    { shot: 'mast', light: ['set', 36, 88] },
  ] },
  // it gets lighter all the way: just after sunrise fog is only grey
  fog: { needs: ['fog'], rows: [
    { shot: 'lamps', light: ['rise', -22], weather: 'fog' }, { shot: 'mist', weather: 'fog' }, { shot: 'pad', light: ['rise', 48], weather: 'fog' },
    { shot: 'cole', light: ['rise', 49], weather: 'fog', join: 'match' }, { shot: 'promenade', light: ['rise', 52], weather: 'fog' },
    { shot: 'portico', light: ['rise', 54], weather: 'fog' }, { shot: 'land', light: ['rise', 58], weather: ['fog', 'clear'], turn: [2, 24] },
  ] },
  // a day in the young leaves, from the sun behind Manhattan to the last light
  spring: { needs: [], date: '2027-04-28', months: [3, 4, 5], rows: [
    { shot: 'sunrise' }, { shot: 'gates' }, { slot: 'walk', light: ['rise', 110] }, { shot: 'promenade', light: ['rise', 130] }, { slot: 'inside', light: ['rise', 150] },
    { shot: 'coleyard' }, { shot: 'above' }, { shot: 'seats' }, ...RAIL('clear'), { shot: 'roofs' }, { shot: 'portico' }, { shot: 'land' },
  ] },
  // a hot day that ends in a thunderstorm
  summer: { needs: ['cloudy', 'overcast', 'rain', 'storm'], date: '2026-07-10', months: [6, 7, 8], rows: [
    { shot: 'lawn' }, { shot: 'seats' }, { shot: 'field' }, { shot: 'stadium', weather: ['clear', 'cloudy'], turn: [2, 12] },
    { shot: 'land', light: ['set', -66], weather: ['cloudy', 'overcast'], turn: [2, 12] }, { shot: 'portico', light: ['set', -58], weather: 'rain' },
    ...RAIL('rain'), { shot: 'atrium', light: ['set', 18], weather: 'rain' }, { shot: 'tower', light: ['set', 30], weather: 'storm' },
    { shot: 'windows', weather: 'rain' }, { shot: 'mast', light: ['set', 64, 110], after: 'rain' },
  ] },
  autumn: { needs: [], date: '2026-10-24', months: [9, 10, 11], rows: [
    { shot: 'lawn' }, { shot: 'hawk' }, { shot: 'field' }, { shot: 'clock' }, ...RAIL('clear'), { shot: 'roofs' }, { shot: 'promenade' }, { shot: 'cupolas' },
    { slot: 'inside', light: ['set', -46] }, { slot: 'walk', light: ['set', -40] }, { shot: 'land' }, { shot: 'diner' }, { shot: 'windows' },
  ] },
  // from the last light on: rain comes, goes, and leaves wet streets
  night: { needs: ['rain'], rows: [
    { shot: 'tower' }, { shot: 'lamps' }, { shot: 'atrium' }, { shot: 'diner', weather: 'rain' }, { shot: 'carparc', weather: 'rain' },
    { shot: 'windows', after: 'rain' }, { shot: 'mast', light: ['set', 76, 118] },
  ] },
  winter: { needs: ['overcast', 'snow'], date: '2027-01-12', months: [12, 1, 2, 3], rows: [
    { shot: 'sunrise', after: 'snow' }, { shot: 'land', light: ['rise', 30], after: 'snow' },
    { shot: 'amphitheatre', light: ['set', -62], weather: ['overcast', 'snow'], after: 'snow' }, { shot: 'cole', light: ['set', -58], weather: 'snow' },
    { shot: 'promenade', light: ['set', -54], weather: 'snow' }, { slot: 'inside', light: ['set', -42], weather: 'snow' }, ...RAIL('snow'),
    { shot: 'tower', weather: 'snow' }, { shot: 'atrium', light: ['set', 22], weather: 'snow' }, { shot: 'lamps', light: ['set', 26], weather: 'snow' },
  ] },
};

/** The walks: a row's `slot: 'walk'` shows one of them. Only where none is near (a phone far from them) is one made from the path network. */
export const WALKS = ['cels', 'dickson', 'sprague', 'russ'];

/** Shots of a few squares, as a phone holds them in full (near-math.js); those that belong together are one group. */
export const LITE = [['pad', 'cole'], ['figures'], ['portico'], ['amphitheatre'], ['hawk'], ['coleyard']];
/** Their light there, when it is not the shot's own: a phone's film goes from 78 minutes before sunset into the night. */
export const LITE_LIGHT = { hawk: ['set', -70], coleyard: ['set', -60] };
