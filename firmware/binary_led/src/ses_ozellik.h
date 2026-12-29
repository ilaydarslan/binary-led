// ses_ozellik.h - Sesi, ağın okuyacağı "resme" çevirir (log-mel spektrogram): her 10 ms için sesin
// 32 frekans bandındaki gücü. Bantlar kulağın duyuşuna göre dizilir. egitim/ses_ozellik.py'nin eşi.
#pragma once
#include <stdint.h>

constexpr int SES_HIZI = 16000;   // saniyedeki örnek sayısı
constexpr int SES_PENCERE = 512;  // 32 ms
constexpr int SES_ADIM = 160;     // 10 ms
constexpr int SES_MEL = 32;

class SesOzellik {
 public:
  SesOzellik();
  // Bir ses örneği ekler. Yeni bir 10 ms'lik kare tamamlandıysa mel'i (SES_MEL sayı) doldurup true döndürür.
  bool ekle(int16_t ornek, float *mel);
  void basaDon() { dolu_ = 0; }

 private:
  void fourier();  // re_, im_: sesi frekanslarına ayırır (FFT)

  int16_t pencere_[SES_PENCERE];
  int dolu_ = 0;
  float hann_[SES_PENCERE], cos_[SES_PENCERE / 2], sin_[SES_PENCERE / 2];
  float re_[SES_PENCERE], im_[SES_PENCERE];
  // Her frekans en çok iki komşu banda pay verir: bant_[k]'ye pay_[k], bir öncekine 1 - pay_[k]
  int8_t bant_[SES_PENCERE / 2 + 1];
  float pay_[SES_PENCERE / 2 + 1];
};
