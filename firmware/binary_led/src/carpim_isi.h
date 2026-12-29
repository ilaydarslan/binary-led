// carpim_isi.h - İki modelin bütün ağır hesabı: çok sayıda iç çarpım.
//
// Bu dosya iki ayrı işlemci için derlenir: Arm çekirdeği için programın içinde, RISC-V çekirdeği için
// firmware/riscv/yardimci.c içinde. İkisi aynı işe birlikte bakar: ortak sayaçtan ("sira") sıradaki çarpımı
// kim alırsa o yapar. Sonuçlar tam sayıdır, bu yüzden hangi çekirdeğin yaptığı cevabı değiştirmez.
#pragma once
#include <stdint.h>

struct CarpimIsi {
  const int8_t *w, *x;   // k'ıncı çarpım: (w + k * wAdim) ile (x + k * xAdim)
  int32_t wAdim, xAdim;
  int32_t n;             // bir çarpımdaki sayı adedi; 4'ün katı olmalı
  int32_t adet;          // kaç çarpım var
  int32_t *sonuc;
  int32_t sira;          // sıradaki çarpım: iki çekirdeğin ortak sayacı
};

static inline int32_t icCarpim(const int8_t *a, const int8_t *b, int32_t n) {
  int32_t t = 0;
  for (const int8_t *son = a + n; a != son; a += 4, b += 4) t += a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  return t;
}

// İş bitene kadar sıradaki çarpımı alıp yapar. Kaç tane yaptığını döndürür.
static inline int32_t carpimlariYap(struct CarpimIsi *is) {
  const int8_t *w = is->w, *x = is->x;
  const int32_t wAdim = is->wAdim, xAdim = is->xAdim, n = is->n, adet = is->adet;
  int32_t *sonuc = is->sonuc, yapilan = 0;
  for (;;) {
    // Bölünemez toplama: iki çekirdek aynı anda istese bile aynı sıra iki kez verilmez
    const int32_t k = __atomic_fetch_add(&is->sira, 1, __ATOMIC_RELAXED);
    if (k >= adet) return yapilan;
    sonuc[k] = icCarpim(w + k * wAdim, x + k * xAdim, n);
    yapilan++;
  }
}
