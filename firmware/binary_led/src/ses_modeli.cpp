#include "ses_modeli.h"

#include <math.h>
#include <string.h>

// ses_agirliklari.cpp içinde, egitim/nicemle.py üretir
extern const int8_t SES_AGIRLIK[];
extern const float SES_OLCEK[];
extern const float SES_KAZANC[];

// Sıra egitim/ses_modeli.py içindeki HARFLER ile aynı olmalı. 0: boş
static const char *const HARFLER[SES_HARF] = {"",  "a", "b", "c", "ç", "d", "e", "f", "g", "ğ", "h", "ı", "i", "j", "k",
                                              "l", "m", "n", "o", "ö", "p", "r", "s", "ş", "t", "u", "ü", "v", "y", "z"};
constexpr float ARALIK = 11.0f;  // en güçlü andan 48 dB aşağısı sessizlik sayılır (egitim/ses_ozellik.py)

SesModeli::SesModeli() {
  const int8_t *w = SES_AGIRLIK;
  const float *o = SES_OLCEK, *g = SES_KAZANC;
  auto matris = [&](int satir, int sutun) {
    Matris m{w, o, satir, sutun};
    w += satir * sutun;
    o += satir;
    return m;
  };
  auto vektor = [&](int n) {
    const float *v = g;
    g += n;
    return v;
  };
  giris_ = matris(SES_KANAL, SES_ILK * SES_MEL);
  girisSabit_ = vektor(SES_KANAL);
  for (Katman &k : katman_) {
    k.w = matris(SES_KANAL, 3 * SES_KANAL);
    k.norm = vektor(SES_KANAL);
    k.sabit = vektor(SES_KANAL);
  }
  cikis_ = matris(SES_HARF, SES_KANAL);
  normSon_ = vektor(SES_KANAL);
  cikisSabit_ = vektor(SES_HARF);
}

void SesModeli::dinle(const float *mel, int kare, char *yazi, int boy, float *puanlar) {
  if (kare > EN_COK_KARE) kare = EN_COK_KARE;
  const int an = (kare + 1) / 2;

  // Ses yüksekliğinden bağımsız olsun: kaydın en güçlü noktası 127, sessizlik 0
  float enb = -1e30f;
  for (int i = 0; i < kare * SES_MEL; i++) enb = fmaxf(enb, mel[i]);
  for (int i = 0; i < kare * SES_MEL; i++)
    girdi_[i] = (int8_t)(fmaxf(mel[i] - enb + ARALIK, 0) * (127 / ARALIK) + 0.5f);
  for (int t = 0; t < kare; t++) olcek_[t] = 3.0f / 127;

  for (int t = 0; t < an; t++) memcpy(h_ + t * SES_KANAL, girisSabit_, SES_KANAL * sizeof(float));
  evrisim(giris_, girdi_, olcek_, SES_MEL, kare, 2, 1, h_);
  for (int k = 0; k < SES_KATMAN; k++) {
    const Katman &K = katman_[k];
    for (int t = 0; t < an; t++) {
      float n[SES_KANAL];
      rmsNorm(h_ + t * SES_KANAL, K.norm, SES_KANAL, n);
      for (int i = 0; i < SES_KANAL; i++) n[i] = fmaxf(n[i] + K.sabit[i], 0);  // ReLU
      olcek_[t] = nicemle(n, SES_KANAL, a_ + t * SES_KANAL);
    }
    evrisim(K.w, a_, olcek_, SES_KANAL, an, 1, SES_GENISLEME[k], h_);
  }

  // CTC: her an en olası harfi seç; tekrarları ve boşları at. "o o _ n i i" -> "oni"
  int onceki = 0, uzunluk = 0;
  for (int t = 0; t < an; t++) {
    float n[SES_KANAL], puan[SES_HARF];
    rmsNorm(h_ + t * SES_KANAL, normSon_, SES_KANAL, n);
    for (int i = 0; i < SES_KANAL; i++) n[i] = fmaxf(n[i], 0);
    carp(cikis_, n, puan);
    int enIyi = 0;
    for (int s = 0; s < SES_HARF; s++) {
      puan[s] += cikisSabit_[s];
      if (puan[s] > puan[enIyi]) enIyi = s;
    }
    if (puanlar) memcpy(puanlar + t * SES_HARF, puan, sizeof puan);
    if (enIyi && enIyi != onceki)
      for (const char *c = HARFLER[enIyi]; *c && uzunluk < boy - 1; c++) yazi[uzunluk++] = *c;
    onceki = enIyi;
  }
  yazi[uzunluk] = 0;
}
