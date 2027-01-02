// The film's own shots in Montclair and the programmes that show them: plain data. Pure. film-plan.js plans a play from it, cinema.js
// plays it. Bloomfield's are in film-bloomfield.js. The poses are chosen from renders of the model (UNVERIFIED as views a person could have there).
//
// A new shot is one entry in SHOTS: the planner (film-plan.js) draws it from then on. `node --test tests/film-shots.test.mjs`
// says whether it moves calmly and has what it needs; tools/viewer-test/poses/film.json lists it for the pictures.
//
// A shot. Metres (x east, y up, -z grid north), degrees, seconds.
//   pos, look  the camera and the point it looks at, each on a spline through its keys (shot-math.js shotPose)
//   fly, chase in place of both: someone flies evenly along the keys of `fly`, and the camera looks at them `from` one side and then `to` another:
//              [degrees from north that it looks, metres behind them, metres over their feet], with the second one reached at the share `by`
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
//   theme      what it is about; a film mixes them: skyline, train, building, detail, art, stadium, lights, inside, place,
//              plan (from above), walk
//   hours      other hours of a film it may play in than the hour of its own `light` (film-plan.js HOURS)
//   air        the only weathers it shows its subject in (a skyline: clear air, if nothing is given)
//   phone      true: a phone shows it too, though its lens is long (film-plan.js NARROW): pictures of its light version were looked at
//   dry        true: not when it has just rained or snowed; the mist that stays over the low ground hides what the shot needs
//   then       the shot that follows it without a cut
//   floods     the floodlights of the stadiums are on
export const SHOTS = {
  // the land
  city: { caption: 'Montclair State University', theme: 'skyline', seconds: 36, fov: 10, light: ['set', -78], far: true, near: 10, still: 0.8,
    pos: [[-703, 173, -636], [-697, 203, -644]], look: [[-205.5, 163, -300], [-205.5, 182, -300]] },
  // the sky and the skyline first, then down onto the campus
  land: { caption: 'Toward Manhattan, 20 km east', theme: 'skyline', hours: 'day dusk', seconds: 34, fov: 36, light: ['set', -20], far: true, near: 10,
    pos: [[-640, 272, -386], [-500, 250, -286]], look: [[-5, 202, -83], [30, 130, -60]] },
  roofs: { caption: 'Alumni Green', theme: 'skyline', hours: 'day dusk', seconds: 26, fov: 40, light: ['set', -76], far: true, near: 10,
    pos: [[-360, 222, 78], [-300, 208, 42]], look: [[140, 125, -55], [180, 125, -65]] },
  // from over the low fog, sideways, so that one tree line and one building slide past the other
  mist: { caption: 'Montclair State University', theme: 'skyline', air: ['fog'], seconds: 28, fov: 16, light: ['rise', 14], far: true, near: 10,
    pos: [[-978, 340, -894], [-1052, 318, -748]], look: [[-172, 150, -355], [-168, 148, -351]] },
  // its lower edge lies along the foot of the building, so that only a corner of the library's flat roof before it shows, at the end
  tower: { caption: 'College of Communication and Media', theme: 'skyline', air: ['clear', 'cloudy', 'rain', 'storm', 'snow'], seconds: 18, hold: 28, ends: [0.4, 0.3], light: ['set', 4, 20], far: true, near: 3, shadow: 215,
    pos: [[-104.5, 181, -84], [-202, 186, -163]], look: [[-19, 166, -15]] },
  mast: { caption: 'The skyline after dark', theme: 'skyline', seconds: 50, fov: 12, light: ['set', 28, 84], far: true, near: 10, still: 0.6,
    pos: [[-1012, 185, -1058], [-959, 200, -1128]], look: [[-224, 206, -442], [-171, 209, -512]] },
  // from the sun between two towers (before that the haze makes them as bright as the sky behind them) until the sky pales
  sunrise: { caption: 'Sunrise behind Manhattan', theme: 'skyline', seconds: 32, fov: 9, light: ['rise', 7, 21], far: true, near: 10, still: 0.7,
    pos: [[-880, 194, -160], [-872, 198, -172]], look: [[-387, 192, 181], [-379, 196, 169]] },
  // whom the visitor walks as, on open wings past University Hall until New York stands before it: the first shot where the film starts from a glide
  wings: { caption: 'Toward Manhattan, 20 km east', theme: 'skyline', seconds: 30, fov: 40, light: ['set', -62], far: true, near: 1, still: 0.12,
    fly: [[-430, 196, -225], [-300, 188, -205], [-190, 181, -170], [-90, 176, -112], [0, 175, -50], [75, 178, -5]], chase: { from: [62, 4.2, 1.1], to: [118, 6.5, 1.7], by: 0.75 } },
  // the railway: one train in three shots, each later than the one before
  line: { caption: 'train', theme: 'train', seconds: 19, fov: 24, light: 'train', train: -88, far: true, near: 3, still: 0.45, // the train comes in from under the lens, and the shot ends as it does, behind the trees
    pos: [[-462, 141.6, 425], [-448, 144.4, 346]], look: [[-323.5, 127.1, -169], [-312, 129, -236]] },
  approach: { caption: 'train', theme: 'train', seconds: 20, fov: 14.2, light: 'train', train: -46, far: true, near: 3, still: 0.5,
    pos: [[-65, 133.5, -983], [-59, 132.5, -985]], look: [[-134.4, 128.4, -640], [-130.4, 127.4, -640]] },
  platform: { caption: 'Montclair State University station', theme: 'train', seconds: 24, fov: 36, light: 'train', train: -19, still: 1,
    pos: [[-36.4, 111.05, -1004], [-36.2, 111.05, -1007]], look: [[-24.5, 110.9, -1110], [-24.5, 110.8, -1110]] },
  // the places: over an hour before sunset, for later the buildings lay their shade on all the ground between them
  promenade: { caption: 'University Promenade', theme: 'walk', hours: 'morning dusk night', seconds: 18, fov: 40, light: ['set', -64], shadow: 110,
    pos: [[-4, 146, -112], [2, 156, -98]], look: [[46, 140.5, -180], [46, 137, -168]] },
  pad: { caption: 'Life Hall', theme: 'detail', hours: 'morning day dawn', then: 'cole', seconds: 16, fov: 40, ends: [0.6, 0], light: ['set', -75], shadow: 110, still: 0,
    pos: [[-25.4, 142.6, -57.5], [-19, 149, -64], [-14.6, 158, -69.5]], look: [[-6, 140.4, -90], [-13.4, 138, -78], [-14.6, 137.5, -72.3]] },
  cole: { caption: 'Susan A. Cole Hall', theme: 'detail', hours: 'morning day dawn', seconds: 20, fov: 40, ends: [0, 0.3], light: ['set', -74], shadow: 110, still: 1,
    pos: [[-102.85, 150.6, 52.95], [-100.4, 147, 41.5], [-97.9, 142, 30.5], [-96, 138.9, 24.6]],
    look: [[-103.4, 134.3, 55.5], [-105, 136.6, 63], [-106.9, 140.3, 76], [-107.5, 141.6, 84]] },
  figures: { caption: 'Street Crossing', theme: 'art', hours: 'morning day', seconds: 16, fov: 34, ends: [0.6, 0.2], light: ['set', -55], shadow: 110, ahead: 4, still: 1,
    pos: [[-171.2, 131.75, 76.6], [-175.6, 131.75, 75.4], [-179, 131.9, 78]], look: [[-175.8, 131.2, 85.2], [-174.6, 131.2, 85.6], [-172, 131.2, 88]] },
  // out through one arch of the arcade, then along its open side: behind its piers each of them hid the theatre
  portico: { caption: 'Alexander Kasser Theater', theme: 'detail', hours: 'morning day dawn', seconds: 18, fov: 44, light: ['set', -50], shadow: 110, still: 1,
    pos: [[-168.6, 132.2, 93.25], [-169.3, 132.2, 91.9], [-169.97, 132.2, 90.54], [-168.26, 132.2, 83.44], [-165.48, 132.2, 74.34]],
    look: [[-203, 136.5, 52], [-204.5, 136.7, 48], [-207, 137.2, 42], [-214, 138.5, 34]] },
  // on foot toward a face in the last of the sun, and at the end all of it is in the frame: an evening shows one of the four (WALKS)
  cels: { caption: 'Center for Environmental and Life Sciences', theme: 'building', hours: 'morning', seconds: 26, fov: 42, light: ['set', -40], shadow: 110, still: 0.8,
    pos: [[5.2, 139.65, -111.1], [18.6, 139.6, -122.7], [28.9, 139.74, -137.25], [31.5, 139.72, -142.6]], look: [[94, 146, -193], [95.7, 149.5, -192]] },
  dickson: { caption: 'Dickson Hall', theme: 'building', hours: 'day', seconds: 24, fov: 44, light: ['set', -40], shadow: 110, still: 0.7,
    pos: [[-223, 136.12, -52.2], [-217.4, 136.15, -54], [-210.8, 136.2, -55.2], [-206, 136.3, -58.2]], look: [[-163, 144, -124], [-163, 150.5, -124]] },
  sprague: { caption: 'Sprague Library', theme: 'building', hours: 'day morning', seconds: 18, fov: 38, light: ['set', -40], shadow: 110,
    pos: [[-158.5, 132.7, 44.3], [-150.4, 133.12, 40.1], [-143, 133.65, 34.2]], look: [[-90, 139.5, 10], [-91, 140.5, 10]] },
  // over the lot before its front: the big trees of the lawn by Normal Avenue hide it from the sidewalk there
  russ: { caption: 'Russ Hall', theme: 'building', hours: 'morning', seconds: 24, fov: 34, light: ['set', -40], shadow: 110, still: 0.7,
    pos: [[-212, 122.6, 251], [-206.5, 122.8, 253.6], [-201, 123, 256.2]], look: [[-153.5, 132.6, 240]] },
  // in the sun: 37 minutes before sunset its terraces are one dark shade
  amphitheatre: { caption: 'Amphitheater', theme: 'place', hours: 'day dusk', seconds: 18, fov: 46, light: ['set', -76], shadow: 110,
    pos: [[-183, 138.8, -3.5], [-186, 142, -2], [-190, 147, 0]], look: [[-170, 137, -20], [-171, 138, -22], [-172, 139, -26]] },
  // from over the roofs of Kasser and Cole Hall toward the red tiles of its two cupolas
  cupolas: { caption: 'Susan A. Cole Hall', theme: 'detail', hours: 'day', seconds: 18, fov: 12, light: ['set', -51], far: true, near: 3,
    pos: [[-215, 170, 20], [-211, 170.6, 17]], look: [[-133, 164.6, 77], [-132.1, 170, 75.95]] },
  seats: { caption: 'Amphitheater', theme: 'place', hours: 'morning', seconds: 14, fov: 46, light: ['set', -240], shadow: 110,
    pos: [[-190, 142, 2], [-186, 141, 1]], look: [[-170, 136, -20], [-168, 136, -21]] },
  // straight down, rising: the ring of brick before Cole Hall, and the lawn's walks as a drawing
  above: { caption: 'Susan A. Cole Hall', theme: 'plan', hours: 'morning', seconds: 16, fov: 50, light: ['set', -400], shadow: 110,
    pos: [[-103.5, 150, 56.7], [-103.5, 178, 56.7]], look: [[-103.5, 136, 56], [-103.5, 136, 56]] },
  lawn: { caption: 'University Hall', theme: 'plan', hours: 'morning', seconds: 16, fov: 50, light: ['set', -250], shadow: 110,
    pos: [[-146, 190, -191], [-146, 228, -191]], look: [[-146, 140, -192], [-146, 140, -192]] },
  // its clock shows the time of the film
  clock: { caption: 'University Hall', theme: 'detail', hours: 'day dusk', seconds: 14, fov: 11, light: ['set', -90], far: true, near: 3,
    pos: [[-128, 174, -232], [-121, 175.5, -232.5]], look: [[-124.5, 175, -285.25], [-124.5, 175, -285.25]] },
  hawk: { caption: 'The Red Hawk', theme: 'art', hours: 'gold morning', seconds: 16, fov: 40, light: ['set', -126], shadow: 110, ahead: 3,
    pos: [[-191, 129.9, 116.2], [-187.9, 129.75, 118]], look: [[-185.8, 131.9, 111.2], [-186, 131.9, 111.4]] },
  // the two white gate houses on Normal Avenue: the first slides in beside the second
  gates: { caption: 'College Avenue', theme: 'place', seconds: 22, fov: 36, light: ['rise', 90], shadow: 110,
    pos: [[-271.6, 120.3, 268.8], [-281.4, 120.5, 269.7]], look: [[-245.9, 122.8, 258.5], [-251.5, 123, 257.7]] },
  field: { caption: 'Sprague Field', theme: 'stadium', hours: 'morning gold', seconds: 18, fov: 48, light: ['set', -120], shadow: 110,
    pos: [[-338, 131, 226], [-334, 127, 214]], look: [[-336, 117, 170], [-336, 117, 160]] },
  stadium: { caption: 'Yogi Berra Stadium', theme: 'stadium', hours: 'day', seconds: 20, fov: 40, light: ['set', -75], shadow: 110,
    pos: [[202, 118.6, -958], [184, 121.5, -984]], look: [[94, 127, -1150], [90, 126, -1150]] },
  coleyard: { caption: 'Susan A. Cole Hall', theme: 'detail', hours: 'day', seconds: 18, fov: 46, light: ['rise', 200], shadow: 110,
    pos: [[-97, 138, 36], [-99.8, 137.6, 45.6]], look: [[-107, 141, 84], [-106.4, 143, 84]] },
  // after dark
  diner: { caption: 'Red Hawk Diner', theme: 'lights', hours: 'dusk', seconds: 16, fov: 46, light: ['set', 50],
    pos: [[-40, 142.2, -349], [-24, 141.6, -350]], look: [[-26, 145, -377], [-25, 145, -377]] },
  carparc: { caption: 'CarParc Diem', theme: 'lights', hours: 'dusk', seconds: 18, fov: 36, light: ['set', 54],
    pos: [[15.62, 127.59, -493.37], [24.98, 127.26, -522.02]], look: [[33.94, 127.34, -548.44], [43.86, 126.39, -576.7]] },
  windows: { caption: 'Dinallo Heights', theme: 'lights', hours: 'dusk', seconds: 18, fov: 40, light: ['set', 58],
    pos: [[141.4, 137.2, -543], [144, 136.34, -562]], look: [[111, 140.5, -588], [118, 140, -609]] },
  lamps: { caption: 'University Promenade', theme: 'lights', hours: 'dawn night', seconds: 16, fov: 34, light: ['set', 22],
    pos: [[-14.5, 140.3, -71], [-17.6, 140.2, -59]], look: [[-21.4, 140.4, -43.9], [-24.4, 140.3, -31.8]] },
  // from the lobby's side of the inner row of doors
  atrium: { caption: 'College of Communication and Media', theme: 'inside', hours: 'night', seconds: 12, fov: 50, light: ['set', 26], ahead: 3,
    pos: [[-14.38, 139.05, -10.7], [-12.73, 140.3, -10.71]], look: [[-2, 140.3, -10.4], [0, 139.9, -11]] },
  // the whole campus and its land, away from its middle
  // up from behind the wooded ridge until Manhattan stands beside the bell tower
  bellsky: { caption: 'University Hall', theme: 'skyline', hours: 'day', seconds: 30, fov: 13, light: ['set', -50], far: true, near: 10,
    pos: [[-469, 168, -524], [-469, 204, -524]], look: [[-124.5, 170, -285], [-124.5, 180, -285]] },
  coleskyline: { caption: 'Susan A. Cole Hall', theme: 'skyline', seconds: 30, fov: 14, light: ['set', -34], far: true, near: 10,
    pos: [[-470, 170, -172], [-492, 176, -140]], look: [[-133, 163, 77], [-133, 166, 77]] },
  // one flight from the quad in the south to the stadiums in the north
  spine: { caption: 'Montclair State University', theme: 'plan', hours: 'morning day', seconds: 50, fov: 48, light: ['set', -70], far: true, near: 3,
    pos: [[-175, 190, 360], [-120, 188, 120], [-70, 192, -120], [-30, 198, -420], [30, 192, -700]], look: [[-130, 140, 130], [-80, 140, -110], [-40, 142, -350], [20, 135, -650], [90, 118, -930]] },
  valley: { caption: 'Montclair State University', theme: 'skyline', hours: 'day morning', seconds: 26, fov: 40, light: ['set', -60], far: true, near: 10,
    pos: [[-420, 235, -1480], [-330, 205, -1330]], look: [[0, 110, -1000], [30, 110, -960]] },
  // buildings, from the north to the south
  village: { caption: 'The Village', theme: 'building', hours: 'morning day', seconds: 26, fov: 46, light: ['set', -65],
    pos: [[-60, 165, -1080], [-90, 170, -1040], [-140, 176, -1015]], look: [[-185, 114, -1165], [-185, 114, -1165]] },
  hawkrow: { caption: 'Hawk Crossings', theme: 'building', hours: 'day', seconds: 24, fov: 44, light: ['set', -70],
    pos: [[-245, 142, -640], [-215, 142, -720], [-190, 144, -800]], look: [[-300, 124, -690], [-280, 124, -770], [-262, 124, -850]] },
  blanton: { caption: 'Blanton Hall', theme: 'building', hours: 'morning day', seconds: 24, fov: 44, light: ['set', -70],
    pos: [[90, 146, -352], [140, 158, -346], [190, 166, -366]], look: [[142, 144, -451], [142, 144, -451]] },
  bohn: { caption: 'Bohn Hall', theme: 'building', hours: 'morning day', seconds: 20, fov: 46, light: ['set', -70],
    pos: [[288, 158, -440], [285, 180, -446]], look: [[229, 156, -383], [225, 150, -380]] },
  swoop: { caption: 'Feliciano School of Business', theme: 'building', hours: 'morning day', seconds: 24, fov: 50, light: ['set', -80],
    pos: [[-268, 136, -62], [-262, 140, -105], [-244, 156, -155], [-222, 182, -205]], look: [[-256, 138, -130], [-228, 143, -205], [-190, 154, -260], [-130, 165, -290]] },
  feliciano: { caption: 'Feliciano School of Business', theme: 'building', hours: 'day', seconds: 20, fov: 44, light: ['set', -60],
    pos: [[-290, 138, -150], [-300, 172, -128]], look: [[-224, 146, -196], [-224, 140, -200]] },
  chapboom: { caption: 'Chapin Hall Quad', theme: 'place', hours: 'morning day', seconds: 24, fov: 48, light: ['set', -80],
    pos: [[-95, 178, 150], [-105, 140, 165], [-112, 130, 172]], look: [[-150, 128, 205], [-185, 132, 195], [-193, 134, 190]] },
  // details and art
  portal: { caption: 'Morehead Hall', theme: 'detail', hours: 'day', seconds: 14, fov: 38, light: ['set', -60],
    pos: [[-50.5, 136.7, 63.6], [-51, 137.6, 64]], look: [[-40, 137.6, 58.6], [-38, 145.5, 59.5]] },
  uhallfoot: { caption: 'University Hall', theme: 'detail', hours: 'day morning', seconds: 16, fov: 48, light: ['set', -70],
    pos: [[-140, 141.2, -168], [-140, 141.4, -180]], look: [[-150, 146, -222], [-132, 170, -262]] },
  chapinfront: { caption: 'Chapin Hall', theme: 'detail', hours: 'morning day', seconds: 16, fov: 38, light: ['set', -75],
    pos: [[-158.5, 129.5, 186.4], [-160.5, 135.8, 185.9]], look: [[-174.2, 129.6, 182.6], [-174.2, 138.2, 182.6]] },
  hawkorbit: { caption: 'The Red Hawk', theme: 'art', hours: 'day', seconds: 18, fov: 46, ahead: 4, light: ['set', -100],
    pos: [[-190.9, 130.6, 113.6], [-187.5, 130.8, 116.3], [-182.4, 131.2, 115.2]], look: [[-186, 131.9, 111.3], [-186, 131.9, 111.3]] },
  crossfig: { caption: 'Street Crossing', theme: 'art', hours: 'day', seconds: 14, fov: 40, light: ['set', -55],
    pos: [[-169.6, 131.7, 89.4], [-172.1, 132.3, 91.2]], look: [[-176, 131.3, 84.8], [-176, 131.3, 84.4]] },
  // the stadiums, by day and under their floodlights
  home: { caption: 'Yogi Berra Stadium', theme: 'stadium', hours: 'morning day', seconds: 20, fov: 50, light: ['set', -75],
    pos: [[166, 112.5, -958], [164, 142, -900]], look: [[172, 110, -1060], [172, 110, -1050]] },
  diogtop: { caption: 'Dioguardi Field', theme: 'stadium', hours: 'morning', seconds: 18, fov: 40, light: ['set', -150],
    pos: [[18, 240, -925], [14, 190, -945]], look: [[18, 109, -930], [14, 109, -950]] },
  sprnight: { caption: 'Sprague Field', theme: 'stadium', hours: 'dusk', seconds: 22, fov: 48, light: ['set', 40], floods: true,
    pos: [[-262, 152, 238], [-340, 160, 266]], look: [[-330, 116, 150], [-338, 116, 150]] },
  sprsnow: { caption: 'Sprague Field', theme: 'stadium', hours: 'dusk', seconds: 20, fov: 46, light: ['set', 40], floods: true,
    pos: [[-278, 134, 247], [-306, 144, 260]], look: [[-338, 116, 152], [-338, 114, 142]] },
  sprlow: { caption: 'Sprague Field', theme: 'stadium', hours: 'dusk', seconds: 18, fov: 48, light: ['set', 40], floods: true,
    pos: [[-333, 117.3, 204], [-337, 118.6, 178]], look: [[-337, 121, 90], [-337, 124, 60]] },
  berranight: { caption: 'Yogi Berra Stadium', theme: 'stadium', hours: 'dusk', seconds: 22, fov: 48, light: ['set', 40], floods: true,
    pos: [[166, 112.5, -958], [164, 142, -900]], look: [[172, 110, -1060], [172, 110, -1050]] },
  softball: { caption: 'MSU Softball Stadium', theme: 'stadium', hours: 'night', seconds: 20, fov: 46, light: ['set', 30], floods: true,
    pos: [[-37, 123.5, -846], [-31, 133, -859]], look: [[-20, 110, -790], [-20, 110, -780]] },
  // lights
  festoon: { caption: 'Alumni Green', theme: 'lights', hours: 'night', seconds: 18, fov: 46, light: ['set', 26],
    pos: [[-139, 134.3, 36.4], [-130.5, 134.3, 41.1]], look: [[-118, 136, 50], [-104, 140, 64]] },
  festoonup: { caption: 'Alumni Green', theme: 'lights', hours: 'night', seconds: 20, fov: 46, light: ['set', 24],
    pos: [[-127, 134.2, 44], [-127.2, 137.3, 43.4], [-128, 145.8, 39]], look: [[-122, 136.8, 52], [-116, 141, 70], [-113, 143, 82]] },
  festoonin: { caption: 'Alumni Green', theme: 'lights', hours: 'night', seconds: 20, fov: 46, light: ['set', 30],
    pos: [[-114.3, 135, 52.1], [-120.5, 134.9, 48.6], [-127, 134.8, 45]], look: [[-133, 136, 39.4], [-141, 136.3, 35.4], [-148, 136.5, 31.4]] },
  tvtower: { caption: 'TV Tower', theme: 'lights', seconds: 20, fov: 46, light: ['set', 16],
    pos: [[-236.4, 126, -525.3], [-227.4, 166, -515.3]], look: [[-270, 140, -549], [-270, 172, -549]] },
  overlook: { caption: 'Overlook Corporate Center', theme: 'lights', hours: 'night', seconds: 20, fov: 56, light: ['set', 34],
    pos: [[52, 142, -1178], [70, 158, -1170]], look: [[142, 134, -1258], [142, 134, -1258]] },
  us46: { caption: 'US 46', theme: 'lights', hours: 'night', seconds: 24, fov: 44, light: ['set', 45],
    pos: [[205, 97, -1418], [246, 94, -1406]], look: [[262, 92, -1352], [284, 91.5, -1362]] },
  // more of the train, and one more room
  // beside the train, over the trees
  // from ahead of it, on the side that the evening sun lights, until it goes by
  follow: { caption: 'train', theme: 'train', seconds: 18, fov: 34, light: 'train', train: -38, ends: [1.1, 0.7], far: true, near: 3,
    pos: [[-83, 124, -857], [-59.5, 122.8, -933], [-47.5, 121.6, -1000], [-41.5, 120.6, -1042]], look: [[-105, 115, -763], [-67, 114, -849], [-46, 113, -925], [-36, 112.5, -965]] },
  // its doors open a second after it stops
  doors: { caption: 'Montclair State University station', theme: 'train', seconds: 14, fov: 50, light: 'train', train: -3,
    pos: [[-23.6, 110.9, -1079], [-23.3, 110.9, -1083]], look: [[-18.9, 110.3, -1097], [-18.7, 110.3, -1099]] },
  depart: { caption: 'train', theme: 'train', seconds: 20, fov: 40, light: 'train', train: 44, far: true, near: 3,
    pos: [[9, 132, -1346], [7, 134, -1354]], look: [[-4, 110, -1200], [3, 107, -1290]] },
  board: { caption: 'College of Communication and Media', theme: 'inside', hours: 'day', seconds: 14, fov: 40, ahead: 3, light: ['set', -100],
    pos: [[3.75, 143, -10.8], [2.9, 142.9, -7.6]], look: [[2.1, 142.8, -4.1], [2.07, 142.8, -4.06]] },
};

/**
 * The programmes: the day a film goes through, hour by hour, and its weather. Which shots play is drawn anew each time (film-plan.js).
 *   needs    weathers the viewer must have. date: always this day. months: with a date of the user's own only in these, and in these as the first film of a visit
 *   acts     one way through the day: `hour` (film-plan.js HOURS), `shots` how many, `weather` clear if left out (two names: the first shot sees one
 *            turn into the other), `after` the weather that has just ended: its snow or its wet ground still lies (weather.js set), `train` it comes by here
 */
export const PROGRAMMES = {
  evening: { needs: [], acts: [{ hour: 'gold', shots: 8, train: true }, { hour: 'dusk', shots: 4 }, { hour: 'night', shots: 4 }] },
  front: { needs: ['cloudy', 'overcast', 'rain', 'storm'], acts: [
    { hour: 'day', shots: 2, weather: 'cloudy' }, { hour: 'gold', shots: 5, weather: ['overcast', 'rain'], train: true }, { hour: 'gold', shots: 2, after: 'rain' },
    { hour: 'dusk', shots: 2, weather: 'rain' }, { hour: 'night', shots: 2, weather: 'storm' }, { hour: 'night', shots: 2, after: 'rain' }] },
  // it gets lighter all the way: just after sunrise fog is only grey
  fog: { needs: ['fog'], acts: [{ hour: 'dawn', shots: 5, weather: 'fog' }, { hour: 'morning', shots: 4, weather: ['fog', 'clear'] }, { hour: 'day', shots: 3 }] },
  // a day in the young leaves, from the sun behind Manhattan to the last light
  spring: { needs: [], date: '2027-04-28', months: [3, 4, 5], acts: [{ hour: 'dawn', shots: 2 }, { hour: 'morning', shots: 4 }, { hour: 'day', shots: 3 }, { hour: 'gold', shots: 5, train: true }, { hour: 'dusk', shots: 2 }] },
  // a hot day that ends in a thunderstorm
  summer: { needs: ['cloudy', 'overcast', 'rain', 'storm'], date: '2026-07-10', months: [6, 7, 8], acts: [
    { hour: 'morning', shots: 2 }, { hour: 'day', shots: 4, weather: ['clear', 'cloudy'] }, { hour: 'gold', shots: 4, weather: ['overcast', 'rain'], train: true },
    { hour: 'dusk', shots: 2, weather: 'storm' }, { hour: 'night', shots: 3, after: 'rain' }] },
  autumn: { needs: [], date: '2026-10-24', months: [9, 10, 11], acts: [{ hour: 'morning', shots: 3 }, { hour: 'day', shots: 3 }, { hour: 'gold', shots: 5, train: true }, { hour: 'dusk', shots: 2 }, { hour: 'night', shots: 3 }] },
  // from the last light on: rain comes, goes, and leaves wet streets
  night: { needs: ['rain'], acts: [{ hour: 'dusk', shots: 5 }, { hour: 'night', shots: 4, weather: 'rain' }, { hour: 'night', shots: 5, after: 'rain' }] },
  winter: { needs: ['overcast', 'snow'], date: '2027-01-12', months: [12, 1, 2, 3], acts: [
    { hour: 'dawn', shots: 2, after: 'snow' }, { hour: 'day', shots: 3, weather: ['overcast', 'snow'], after: 'snow' }, { hour: 'gold', shots: 4, weather: 'snow', train: true },
    { hour: 'dusk', shots: 3, weather: 'snow' }, { hour: 'night', shots: 3, after: 'snow' }] },
};

/**
 * What the film is made of in one place; the planner (film-plan.js) and the player (cinema.js) read all that differs between two places from such a record.
 *   shots, programmes   as above. A name of a shot is never used twice, nor again for another: the device remembers what a visitor has seen by it
 *   middle   the part of the place where most of the well known buildings stand: at most `share` of a film looks at it
 *   rail     the train of the film: the `stop` that its shots count from, the way it goes (`dir`: 'west' is away from New York), whether it must be a `through` train, and what the caption says of it, with its time and on a day when it does not run
 *   about    whether a shot may be made about a place of the map (cinema-math.js subjects); all, if left out
 *   rooms    whether shots may be made in the rooms of viewer/rooms.json
 */
export const MONTCLAIR = {
  shots: SHOTS, programmes: PROGRAMMES, middle: { x: -90, z: 10, r: 200, share: 1 / 3 },
  rail: { stop: 'msu', dir: 'west', through: true, says: time => `The ${time} from New York`, line: 'The Montclair-Boonton Line' }, rooms: true,
  about: ({ tags }) => !['dormitory', 'apartments'].includes(tags?.building), // where people live is a subject of the chosen shots alone
};
