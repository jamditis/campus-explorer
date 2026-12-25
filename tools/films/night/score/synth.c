/* One analogue voice: detuned saw or pulse oscillators (band-limited by polyBLEP) that drift, through
   a four-pole resonant low-pass (zero-delay ladder, soft clipping at its input), in stereo.
   Runs at twice the film's rate; score.py brings it down. No chance: every drift comes from `seed`. */
#include <math.h>
#include <stdint.h>
#define PI 3.14159265358979323846
#define MAXO 16

static double rnd(uint32_t *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return *s / 2147483648.0 - 1.0; }

static double blep(double t, double dt) {
  if (t < dt) { t /= dt; return t + t - t * t - 1.0; }
  if (t > 1.0 - dt) { t = (t - 1.0) / dt; return t * t + t + t + 1.0; }
  return 0.0;
}

/* freq, cut, amp: n values each. For each of the no oscillators: cents, gain, pan (-1..1), pw
   (0 = saw, else pulse of that width). drift in cents, noise gain, res 0..4, drive. */
void voice(int n, double sr, const double *freq, const double *cut, const double *amp, int no,
           const double *cents, const double *gain, const double *pan, const double *pw,
           double drift, double noise, double res, double drive, uint32_t seed,
           double *outl, double *outr) {
  double ph[MAXO], dr[MAXO], tg[MAXO], ratio[MAXO], gl[MAXO], gr[MAXO], s[2][4] = {{0}};
  double nz = 0, wob = 0, wobt = 0;
  uint32_t r = seed * 2654435761u + 1u;
  if (no > MAXO) no = MAXO;
  for (int k = 0; k < 8; k++) rnd(&r);
  for (int o = 0; o < no; o++) {
    ph[o] = 0.5 + 0.5 * rnd(&r); dr[o] = tg[o] = drift * rnd(&r); ratio[o] = 1;
    double a = (pan[o] + 1) * PI / 4; gl[o] = gain[o] * cos(a) * 1.41421356; gr[o] = gain[o] * sin(a) * 1.41421356;
  }
  double c1 = 1 - exp(-1.0 / (0.25 * sr / 64)), G = 0, g = 0;
  for (int i = 0; i < n; i++) {
    if (i % 64 == 0) {                         /* slow drift: a new aim now and then, reached slowly */
      for (int o = 0; o < no; o++) {
        if (rnd(&r) > 1 - 2 * 64 / (0.6 * sr)) tg[o] = drift * rnd(&r);
        dr[o] += c1 * (tg[o] - dr[o]);
        ratio[o] = exp2((cents[o] + dr[o]) / 1200);
      }
      if (rnd(&r) > 1 - 2 * 64 / (0.4 * sr)) wobt = rnd(&r);
      wob += c1 * (wobt - wob);
    }
    if (i % 8 == 0) {
      double fc = cut[i] * (1 + 0.02 * wob);
      if (fc > 0.45 * sr) fc = 0.45 * sr;
      if (fc < 15) fc = 15;
      g = tan(PI * fc / sr); G = g / (1 + g);
    }
    double x[2] = {0, 0};
    for (int o = 0; o < no; o++) {
      double dt = freq[i] * ratio[o] / sr, v;
      if (pw[o] > 0) {
        double p2 = ph[o] + 1 - pw[o]; if (p2 >= 1) p2 -= 1;
        v = (ph[o] < pw[o] ? 1.0 : -1.0) + blep(ph[o], dt) - blep(p2, dt) - (2 * pw[o] - 1);
      } else v = 2 * ph[o] - 1 - blep(ph[o], dt);
      x[0] += gl[o] * v; x[1] += gr[o] * v;
      ph[o] += dt; if (ph[o] >= 1) ph[o] -= 1;
    }
    if (noise > 0) { nz = rnd(&r) * noise; x[0] += nz; x[1] += nz; }
    double G2 = G * G, G4 = G2 * G2, q = 1 / (1 + g);
    for (int c = 0; c < 2; c++) {
      double S = q * (G2 * G * s[c][0] + G2 * s[c][1] + G * s[c][2] + s[c][3]);
      double u = tanh(drive * (x[c] * (1 + 0.45 * res) - res * S) / (1 + res * G4)) / drive;
      for (int p = 0; p < 4; p++) { double v = (u - s[c][p]) * G, y = v + s[c][p]; s[c][p] = y + v; u = y; }
      (c ? outr : outl)[i] = u * amp[i];
    }
  }
}
