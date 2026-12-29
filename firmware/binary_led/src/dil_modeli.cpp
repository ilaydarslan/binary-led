#include "dil_modeli.h"

#include <math.h>
#include <string.h>

// dil_agirliklari.cpp içinde, egitim/nicemle.py üretir
extern const int8_t DIL_AGIRLIK[];
extern const float DIL_OLCEK[];
extern const float DIL_KAZANC[];

DilModeli::DilModeli() {
  const int8_t *w = DIL_AGIRLIK;
  const float *o = DIL_OLCEK, *g = DIL_KAZANC;
  auto matris = [&](int satir, int sutun) {
    Matris m{w, o, satir, sutun};
    w += satir * sutun;
    o += satir;
    return m;
  };
  gomme_ = matris(DIL_HARF, DIL_BOYUT);
  for (Katman &k : katman_) {
    k.q = matris(DIL_BOYUT, DIL_BOYUT);
    k.k = matris(DIL_BOYUT, DIL_BOYUT);
    k.v = matris(DIL_BOYUT, DIL_BOYUT);
    k.o = matris(DIL_BOYUT, DIL_BOYUT);
    k.w1 = matris(DIL_GIZLI, DIL_BOYUT);
    k.w3 = matris(DIL_GIZLI, DIL_BOYUT);
    k.w2 = matris(DIL_BOYUT, DIL_GIZLI);
    k.norm1 = g;
    k.norm2 = g + DIL_BOYUT;
    g += 2 * DIL_BOYUT;
  }
  normSon_ = g;
  for (int p = 0; p < DIL_BAGLAM; p++)
    for (int i = 0; i < BD / 2; i++) {
      double aci = p / pow(10000.0, 2.0 * i / BD);
      cos_[p][i] = (float)cos(aci);
      sin_[p][i] = (float)sin(aci);
    }
}

// Her baş, geçmiş harflerden hangilerine ne kadar bakacağını seçer ve bilgilerini toplar.
void DilModeli::dikkat(int kat, int p) {
  const Katman &K = katman_[kat];
  float n[DIL_BOYUT], q[DIL_BOYUT], k[DIL_BOYUT], v[DIL_BOYUT], y[DIL_BOYUT], oran[DIL_BAGLAM];
  rmsNorm(x_, K.norm1, DIL_BOYUT, n);
  carp(K.q, n, q);
  carp(K.k, n, k);
  carp(K.v, n, v);
  for (int b = 0; b < DIL_BAS; b++) {
    float *qb = q + b * BD, *kb = k + b * BD;
    for (int i = 0; i < BD / 2; i++) {  // RoPE: konum bilgisi, vektörü döndürerek eklenir
      const float c = cos_[p][i], s = sin_[p][i];
      const float q0 = qb[2 * i], q1 = qb[2 * i + 1], k0 = kb[2 * i], k1 = kb[2 * i + 1];
      qb[2 * i] = q0 * c - q1 * s;
      qb[2 * i + 1] = q1 * c + q0 * s;
      kb[2 * i] = k0 * c - k1 * s;
      kb[2 * i + 1] = k1 * c + k0 * s;
    }
  }
  kOlcek_[kat][p] = nicemle(k, DIL_BOYUT, k_[kat][p]);
  vOlcek_[kat][p] = nicemle(v, DIL_BOYUT, v_[kat][p]);
  for (int b = 0; b < DIL_BAS; b++) {
    const float *qb = q + b * BD;
    float enb = -1e30f, toplam = 0;
    for (int t = 0; t <= p; t++) {
      const int8_t *kt = k_[kat][t] + b * BD;
      float puan = 0;
      for (int i = 0; i < BD; i++) puan += qb[i] * kt[i];
      oran[t] = puan * kOlcek_[kat][t] / sqrtf((float)BD);
      enb = fmaxf(enb, oran[t]);
    }
    for (int t = 0; t <= p; t++) toplam += oran[t] = expf(oran[t] - enb);  // softmax
    float *yb = y + b * BD;
    memset(yb, 0, BD * sizeof(float));
    for (int t = 0; t <= p; t++) {
      const int8_t *vt = v_[kat][t] + b * BD;
      const float a = oran[t] / toplam * vOlcek_[kat][t];
      for (int i = 0; i < BD; i++) yb[i] += a * vt[i];
    }
  }
  float c[DIL_BOYUT];
  carp(K.o, y, c);
  for (int i = 0; i < DIL_BOYUT; i++) x_[i] += c[i];
}

// İleri besleme (SwiGLU): toplanan bilgiyi işler.
void DilModeli::besleme(int kat) {
  const Katman &K = katman_[kat];
  float n[DIL_BOYUT], a[DIL_GIZLI], b[DIL_GIZLI], c[DIL_BOYUT];
  rmsNorm(x_, K.norm2, DIL_BOYUT, n);
  carp(K.w1, n, a);
  carp(K.w3, n, b);
  for (int i = 0; i < DIL_GIZLI; i++) a[i] = a[i] / (1.0f + expf(-a[i])) * b[i];
  carp(K.w2, a, c);
  for (int i = 0; i < DIL_BOYUT; i++) x_[i] += c[i];
}

const float *DilModeli::ilerle(int harf, int konum) {
  const int8_t *e = gomme_.w + harf * DIL_BOYUT;
  for (int i = 0; i < DIL_BOYUT; i++) x_[i] = e[i] * gomme_.olcek[harf];
  for (int k = 0; k < DIL_KATMAN; k++) {
    dikkat(k, konum);
    besleme(k);
  }
  float n[DIL_BOYUT];
  rmsNorm(x_, normSon_, DIL_BOYUT, n);
  carp(gomme_, n, puan_);
  return puan_;
}

int DilModeli::cevapla(const char *yazi, char *cikti) {
  int harf[EN_UZUN_ISTEM];
  const int n = sadelestir(yazi, harf);
  int konum = 0, uzunluk = 0;
  ilerle(SATIR, konum++);
  for (int i = 0; i < n; i++) ilerle(harf[i], konum++);
  const float *puan = ilerle(harfNumarasi('='), konum++);  // "=": cevap başlasın
  while (uzunluk < EN_UZUN_CEVAP) {
    int enIyi = 0;
    for (int h = 1; h < DIL_HARF; h++)
      if (puan[h] > puan[enIyi]) enIyi = h;
    const char c = harfYazisi(enIyi)[0];
    if (c != '0' && c != '1') break;  // satır sonu ya da "?": cevap bitti
    cikti[uzunluk++] = c;
    if (uzunluk == EN_UZUN_CEVAP || konum == DIL_BAGLAM) break;
    puan = ilerle(enIyi, konum++);
  }
  if (!uzunluk) cikti[uzunluk++] = '?';
  cikti[uzunluk] = 0;
  return uzunluk;
}

void DilModeli::uret(char *cikti, float sicaklik, uint32_t (*rastgele)()) {
  int harf = SATIR;
  cikti[0] = 0;
  for (int konum = 0; konum < DIL_BAGLAM; konum++) {
    const float *puan = ilerle(harf, konum);
    float enb = puan[0], toplam = 0, olasilik[DIL_HARF];
    for (int h = 1; h < DIL_HARF; h++) enb = fmaxf(enb, puan[h]);
    for (int h = 0; h < DIL_HARF; h++) toplam += olasilik[h] = expf((puan[h] - enb) / sicaklik);
    float zar = (rastgele() >> 8) / 16777216.0f * toplam;  // olasılığı yüksek harf daha sık seçilir
    for (harf = 0; harf < DIL_HARF - 1 && zar >= olasilik[harf]; harf++) zar -= olasilik[harf];
    if (harf == SATIR) break;
    strcat(cikti, harfYazisi(harf));
  }
}
