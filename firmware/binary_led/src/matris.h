// matris.h - İki modelin de kullandığı küçük hesaplar: int8 matris çarpımı, evrişim, normalleştirme.
#pragma once
#include <stdint.h>

#ifdef ARDUINO
#include <pico.h>
#define HIZLI_BELLEK __not_in_flash("agirlik")  // RAM: flash'tan okumaktan yaklaşık 3 kat hızlı (ölçüldü)
#else
#define HIZLI_BELLEK
#endif

// Satır başına bir ölçekle nicemlenmiş matris: gerçek ağırlık = w * olcek[satır]
struct Matris {
  const int8_t *w;
  const float *olcek;
  int satir, sutun;
};
constexpr int EN_GENIS = 172;  // carp ile kullanılan en geniş matrisin sütun sayısı

// Vektörü int8'e çevirir: en büyük sayı 127'ye denk gelir. x = xq * (dönen ölçek)
float nicemle(const float *x, int n, int8_t *xq);

// y = M x
void carp(const Matris &m, const float *x, float *y);

// Zaman ekseninde evrişim. x: her an için "kanal" tane sayı, n an. Her çıkış anı, girdinin birbirinden
// "genisleme" uzaklıktaki m.sutun / kanal komşu anına bakar; "adim" anda bir çıkış üretilir.
// Sonuç y'ye eklenir: y[t] += M * [x[t*adim - genisleme], x[t*adim], x[t*adim + genisleme]]
void evrisim(const Matris &m, const int8_t *x, const float *olcek, int kanal, int n, int adim, int genisleme, float *y);

// Vektörün ortalama büyüklüğünü 1'e getirir, sonra öğrenilen kazançla çarpar.
void rmsNorm(const float *x, const float *kazanc, int n, float *y);
