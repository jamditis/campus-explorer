// When the hint of the move stick comes (viewer/stick-hint.js): no page, no three.js (tests/stick-hint.test.mjs).

export const FIRST_S = 1.2; // after the walker stands: the glide down has come to rest, and the eye is free
export const AGAIN_S = 12; // without a touch: long enough to look round, and well before the film's 30 s (cinema-math.js)

/** Whether it is due for a visitor who has not walked yet: `still` seconds without a touch, after it has come `times` times. */
export const hintDue = (still, times) => still >= (times ? AGAIN_S : FIRST_S);
