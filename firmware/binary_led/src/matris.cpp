#include "matris.h"

#include <math.h>

#include "arayuzler.h"

#pragma GCC optimize("O3", "unroll-loops")  // programın zamanının çoğu bu dosyadaki döngülerde geçer
#include "carpim_isi.h"

static IYardimci *yardimci = nullptr;

void yardimciAta(IYardimci *y) { yardimci = y; }

// "adet" tane iç çarpım: k'ıncısı (w + k * wAdim) ile (x + k * xAdim). Yardımcı varsa iki çekirdek paylaşır.
static void carpimlar(const int8_t *w, int wAdim, const int8_t *x, int xAdim, int n, int adet, int32_t *sonuc) {
  CarpimIsi is{w, x, wAdim, xAdim, n, adet, sonuc, 0};
  if (yardimci) {
    yardimci->basla(is);
    if (yardimci->bitir(adet - carpimlariYap(&is))) return;
    yardimci = nullptr;  // cevap vermedi: iş baştan yapılır, program bundan sonra tek çekirdekle sürer
    is.sira = 0;
  }
  carpimlariYap(&is);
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
  int32_t sonuc[EN_GENIS];
  const float olcek = nicemle(x, m.sutun, xq);
  carpimlar(m.w, m.sutun, xq, 0, m.sutun, m.satir, sonuc);
  for (int i = 0; i < m.satir; i++) y[i] = (float)sonuc[i] * (m.olcek[i] * olcek);
}

void evrisim(const Matris &m, const int8_t *x, const float *olcek, int kanal, int n, int adim, int genisleme, float *y) {
  static int32_t sonuc[EN_COK_BOY][EN_COK_AN];
  const int boy = m.sutun / kanal, yan = boy / 2 * genisleme, cikis = (n + adim - 1) / adim;
  for (int i = 0; i < m.satir; i++) {
    for (int j = 0; j < boy; j++) {  // j'inci komşu: t anı için girdinin t * adim + kay anı
      const int kay = j * genisleme - yan;
      const int ilk = kay < 0 ? (adim - 1 - kay) / adim : 0;  // kaydın dışına düşen anlar atlanır (0 sayılır)
      int son = n > kay ? (n - 1 - kay) / adim + 1 : 0;
      if (son > cikis) son = cikis;
      if (son > ilk)
        carpimlar(m.w + i * m.sutun + j * kanal, 0, x + (ilk * adim + kay) * kanal, adim * kanal, kanal, son - ilk,
                  sonuc[j] + ilk);
    }
    for (int t = 0; t < cikis; t++) {
      float toplam = 0;
      for (int j = 0; j < boy; j++) {
        const int u = t * adim + j * genisleme - yan;
        if (u >= 0 && u < n) toplam += olcek[u] * (float)sonuc[j][t];
      }
      y[t * m.satir + i] += toplam * m.olcek[i];
    }
  }
}

void rmsNorm(const float *x, const float *kazanc, int n, float *y) {
  float t = 0;
  for (int i = 0; i < n; i++) t += x[i] * x[i];
  const float r = 1.0f / sqrtf(t / n + 1e-5f);
  for (int i = 0; i < n; i++) y[i] = x[i] * r * kazanc[i];
}
