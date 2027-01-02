// The film's shots in Bloomfield and the programmes that show them: plain data in the form of film-shots.js, which says what each field means. Pure.
// cinema.js loads it when a film starts in the town. The poses are chosen from renders of the model (UNVERIFIED as views a person could have there).
//
// Only public places and streets are a subject: no house, no apartment building, no residence hall, and no view toward the lit window of a home. So a
// shot that plays after dark looks along a street, over the Green or at the skyline.
// A name of a shot is used once in both places: the device remembers by it what a visitor has seen.
export const SHOTS = {
  // wide: the town, and New York behind it
  town: { caption: 'Toward Manhattan, 18 km east', theme: 'skyline', hours: 'day dusk', seconds: 32, fov: 30, light: ['set', -20], far: true, near: 10,
    pos: [[-600, 174.7, 6988], [-500, 159, 7018]], look: [[300, 105.4, 7264], [330, 99.4, 7272]] },
  towncity: { caption: 'The skyline after dark', theme: 'skyline', hours: 'night', seconds: 36, fov: 9, light: ['set', 24, 50], dry: true, phone: true, far: true, near: 10, still: 0.6,
    pos: [[420, 400, 7076], [434, 404, 7086]], look: [[540, 400, 7103], [554, 404, 7113]] },
  spire: { caption: 'Bloomfield Presbyterian Church', theme: 'skyline', hours: 'day dusk', seconds: 28, fov: 12, light: ['set', -50], phone: true, far: true, near: 10,
    pos: [[-165, 87.6, 6710], [-150, 87.4, 6720]], look: [[90, 81.3, 6771], [90, 80.3, 6773]] },
  // as `wings` on the campus: over the high school, past the steeple and along the Green
  townwings: { caption: 'Toward Manhattan, 18 km east', theme: 'skyline', seconds: 30, fov: 40, light: ['set', -62], far: true, near: 1, still: 0.3,
    fly: [[-180, 104, 6610], [-90, 97, 6672], [0, 92, 6738], [56, 90, 6815], [78, 90, 6910], [92, 91, 7000], [125, 95, 7090]], chase: { from: [128, 4.2, 1.1], to: [104, 6.5, 1.7], by: 0.9 } },
  // the railway: one train in two shots, the second later than the first
  townline: { caption: 'train', theme: 'train', seconds: 17, fov: 30, light: 'train', train: -29, far: true, near: 3,
    pos: [[-252, 62.1, 7338], [-243, 56.2, 7362]], look: [[-196, 48.9, 7556], [-205, 47, 7530]] },
  townplatform: { caption: 'Bloomfield station', theme: 'train', seconds: 20, fov: 40, light: 'train', train: -12, still: 0.8,
    pos: [[-230.3, 44.1, 7449.4], [-229.3, 44.1, 7452.6]], look: [[-205, 43.5, 7510], [-207, 43.5, 7510]] },
  // streets and the Green
  sixpoints: { caption: 'Six Points', theme: 'place', hours: 'day', seconds: 24, fov: 44, light: ['set', -62],
    pos: [[-66, 54.4, 7450], [-54, 50.6, 7432]], look: [[-5, 41.3, 7370], [-8, 42.5, 7352]] },
  avenue: { caption: 'Bloomfield Avenue', theme: 'walk', hours: 'dusk', seconds: 22, fov: 38, light: ['set', 18],
    pos: [[-60, 41.1, 7334], [-68, 42, 7317]], look: [[-120, 45.1, 7220], [-128, 45.2, 7205]] },
  broadstreet: { caption: 'Broad Street', theme: 'walk', hours: 'night', seconds: 20, fov: 44, light: ['set', 54],
    pos: [[-5, 41.3, 7317], [-7, 40.7, 7331]], look: [[-20, 41.8, 7420], [-24, 41.7, 7434]] },
  broadgreen: { caption: 'Broad Street', theme: 'place', hours: 'day gold', seconds: 22, fov: 42, light: ['rise', 130],
    pos: [[26, 48.3, 6868], [24.5, 46.8, 6880]], look: [[8, 42.1, 7060], [7, 42, 7072]] },
  // past the steeple of the church onto the front of the school
  highschool: { caption: 'Bloomfield High School', theme: 'building', hours: 'day gold', seconds: 24, fov: 44, light: ['rise', 130],
    pos: [[84, 72, 6836], [104, 74, 6786], [104, 70, 6744]], look: [[12, 52, 6752], [8, 52, 6742], [4, 51, 6730]] },
  greenlamps: { caption: 'Bloomfield Town Green', theme: 'lights', seconds: 18, fov: 32, light: ['set', 10],
    pos: [[20, 45.2, 7140], [20.9, 44.9, 7135.8]], look: [[35, 45.9, 7000], [35.9, 46, 6995.8]] },
  // details
  angel: { caption: 'Soldiers\' and Sailors\' Monument', theme: 'art', hours: 'day dusk', seconds: 18, fov: 34, ahead: 5, light: ['set', -62],
    pos: [[-4, 41.9, 7181], [-2, 42, 7178]], look: [[12.3, 45.1, 7188.6], [12.3, 46.4, 7188.6]] },
  steeple: { caption: 'Bloomfield Presbyterian Church', theme: 'building', hours: 'day morning', seconds: 22, fov: 34, light: ['set', -62],
    pos: [[58, 44.1, 6806], [56, 49.1, 6809]], look: [[88, 57.3, 6776], [89, 71.3, 6774]] },
  westminster: { caption: 'Westminster Arts Center', theme: 'building', hours: 'day', seconds: 22, fov: 50, light: ['set', -62],
    pos: [[92, 41.6, 7354], [95, 43.1, 7350]], look: [[132, 48.5, 7305], [132, 62.5, 7305]] },
  library: { caption: 'Bloomfield Public Library', theme: 'building', hours: 'day', seconds: 20, fov: 40, light: ['set', -62],
    pos: [[16, 42.7, 7042], [12, 43.6, 7052]], look: [[-6, 46, 7021], [-8, 46, 7022]] },
};

/** The days of a film, as in film-shots.js PROGRAMMES. */
export const PROGRAMMES = {
  evening: { needs: [], acts: [{ hour: 'gold', shots: 5, train: true }, { hour: 'dusk', shots: 3 }, { hour: 'night', shots: 3 }] },
  front: { needs: ['overcast', 'rain'], acts: [{ hour: 'gold', shots: 4, weather: ['overcast', 'rain'], train: true }, { hour: 'dusk', shots: 2, weather: 'rain' }, { hour: 'night', shots: 2, after: 'rain' }] },
  winter: { needs: ['overcast', 'snow'], date: '2027-01-12', months: [12, 1, 2, 3], acts: [
    { hour: 'day', shots: 2, weather: ['overcast', 'snow'], after: 'snow' }, { hour: 'gold', shots: 3, weather: 'snow', train: true }, { hour: 'dusk', shots: 2, weather: 'snow' }, { hour: 'night', shots: 2, after: 'snow' }] },
};

// The map calls a hall where students live a building of the college, as it does one with classrooms. So a shot is made only about a place whose name says what it is.
const PUBLIC = /\b(church|library|school|arts center|gymnasium|borough hall|college hall)\b/i;

export const BLOOMFIELD = {
  shots: SHOTS, programmes: PROGRAMMES, middle: { x: 45, z: 7110, r: 200, share: 1 / 3 },
  rail: { stop: 'bloomfield', dir: 'west', says: time => `The ${time} toward Montclair`, line: 'The Montclair-Boonton Line' },
  about: ({ kind, name }) => kind === 'landmark' || PUBLIC.test(name),
};
