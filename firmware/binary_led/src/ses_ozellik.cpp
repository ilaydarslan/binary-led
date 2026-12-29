#include "ses_ozellik.h"

#include <math.h>
#include <string.h>

SesOzellik::SesOzellik() {
  const double IKI_PI = 6.283185307179586;
  for (int i = 0; i < SES_PENCERE; i++) hann_[i] = (float)(0.5 - 0.5 * cos(IKI_PI * i / SES_PENCERE));
  for (int i = 0; i < SES_PENCERE / 2; i++) {
    cos_[i] = (float)cos(IKI_PI * i / SES_PENCERE);
    sin_[i] = (float)sin(IKI_PI * i / SES_PENCERE);
  }
  // Bant sınırları 80 Hz - 7600 Hz arasında, mel ölçeğinde eşit aralıklı
  double kose[SES_MEL + 2];
  const double alt = 2595 * log10(1 + 80 / 700.0), ust = 2595 * log10(1 + 7600 / 700.0);
  for (int i = 0; i < SES_MEL + 2; i++) kose[i] = 700 * (pow(10, (alt + (ust - alt) * i / (SES_MEL + 1)) / 2595) - 1);
  for (int k = 0; k <= SES_PENCERE / 2; k++) {
    const double f = (double)k * SES_HIZI / SES_PENCERE;
    int b = -1;
    while (b < SES_MEL + 1 && f >= kose[b + 1]) b++;
    bant_[k] = (int8_t)b;  // -1 ya da SES_MEL + 1: bütün bantların dışında
    pay_[k] = b < 0 || b > SES_MEL ? 0 : (float)((f - kose[b]) / (kose[b + 1] - kose[b]));
  }
}

bool SesOzellik::ekle(int16_t ornek, float *mel) {
  pencere_[dolu_++] = ornek;
  if (dolu_ < SES_PENCERE) return false;
  for (int i = 0; i < SES_PENCERE; i++) {
    re_[i] = pencere_[i] * (1.0f / 32768) * hann_[i];
    im_[i] = 0;
  }
  dolu_ -= SES_ADIM;  // pencereler üst üste biner: 10 ms ilerle, kalanını sakla
  memmove(pencere_, pencere_ + SES_ADIM, dolu_ * sizeof pencere_[0]);
  fourier();
  float guc[SES_MEL + 2] = {};  // guc[0] ve sonuncusu kullanılmaz
  for (int k = 0; k <= SES_PENCERE / 2; k++) {
    const int b = bant_[k];
    if (b < 0 || b > SES_MEL) continue;
    const float p = re_[k] * re_[k] + im_[k] * im_[k];
    guc[b + 1] += p * pay_[k];
    guc[b] += p * (1 - pay_[k]);
  }
  for (int m = 0; m < SES_MEL; m++) mel[m] = logf(guc[m + 1] + 1e-6f);
  return true;
}

// Hızlı Fourier dönüşümü (radix-2): 512 örnekten 257 frekansın gücü bulunur.
void SesOzellik::fourier() {
  const int N = SES_PENCERE;
  for (int i = 1, j = 0; i < N; i++) {  // örnekleri bit sırası ters çevrilmiş yerlerine koy
    int b = N >> 1;
    for (; j & b; b >>= 1) j ^= b;
    j ^= b;
    if (i < j) {
      const float t = re_[i];
      re_[i] = re_[j];
      re_[j] = t;
    }
  }
  for (int boy = 2; boy <= N; boy *= 2) {
    const int yari = boy / 2, adim = N / boy;
    for (int k = 0; k < yari; k++) {
      const float c = cos_[k * adim], s = -sin_[k * adim];
      for (int i = k; i < N; i += boy) {
        const int j = i + yari;
        const float a = re_[j] * c - im_[j] * s, b = re_[j] * s + im_[j] * c;
        re_[j] = re_[i] - a;
        im_[j] = im_[i] - b;
        re_[i] += a;
        im_[i] += b;
      }
    }
  }
}
