#include "matris.h"

#include <math.h>

#pragma GCC optimize("O3", "unroll-loops")  // programın zamanının çoğu bu dosyadaki döngülerde geçer

static inline int32_t icCarpim(const int8_t *a, const int8_t *b, int n) {
  int32_t t = 0;
  for (int i = 0; i < n; i++) t += a[i] * b[i];
  return t;
}

float nicemle(const float *x, int n, int8_t *xq) {
  float enb = 0;
  for (int i = 0; i < n; i++) enb = fmaxf(enb, fabsf(x[i]));
  if (enb == 0) enb = 1;
  const float kat = 127.0f / enb;
  for (int i = 0; i < n; i++) {
    const float s = x[i] * kat;
    xq[i] = (int8_t)(s + (s < 0 ? -0.5f : 0.5f));  // en yakın tam sayı
  }
  return enb / 127.0f;
}

void carp(const Matris &m, const float *x, float *y) {
  int8_t xq[EN_GENIS];
  const float olcek = nicemle(x, m.sutun, xq);
  const int8_t *w = m.w;
  for (int i = 0; i < m.satir; i++, w += m.sutun) y[i] = (float)icCarpim(w, xq, m.sutun) * (m.olcek[i] * olcek);
}

void evrisim(const Matris &m, const int8_t *x, const float *olcek, int kanal, int n, int adim, int genisleme, float *y) {
  const int boy = m.sutun / kanal, yan = boy / 2 * genisleme, cikis = (n + adim - 1) / adim;
  const int8_t *w = m.w;
  for (int i = 0; i < m.satir; i++, w += m.sutun)
    for (int t = 0; t < cikis; t++) {
      float toplam = 0;
      for (int j = 0; j < boy; j++) {
        const int u = t * adim + j * genisleme - yan;  // pencerenin baktığı an; kaydın dışı 0 sayılır
        if (u >= 0 && u < n) toplam += olcek[u] * (float)icCarpim(w + j * kanal, x + u * kanal, kanal);
      }
      y[t * m.satir + i] += toplam * m.olcek[i];
    }
}

void rmsNorm(const float *x, const float *kazanc, int n, float *y) {
  float t = 0;
  for (int i = 0; i < n; i++) t += x[i] * x[i];
  const float r = 1.0f / sqrtf(t / n + 1e-5f);
  for (int i = 0; i < n; i++) y[i] = x[i] * r * kazanc[i];
}
