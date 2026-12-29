// ses_modeli.h - Sesi harflere çeviren küçük ağın karttaki çıkarım kodu (evrişim + CTC).
//
// Duyduğu harfleri boşluksuz yazar: "oniki". Yanlış duyulan harfleri düzeltip ikiliğe çeviren, dil
// modelidir. egitim/nicemle.py içindeki Int8Ses ile aynı hesabı yapar; bilgisayarda da derlenir.
#pragma once
#include <stdint.h>

#include "matris.h"
#include "ses_ozellik.h"

// Eğitilen ağın boyutları (egitim/ses_modeli.py içindeki AYAR ile aynı olmalı)
constexpr int SES_HARF = 30;    // boş + 29 Türkçe harf
constexpr int SES_KANAL = 96;
constexpr int SES_ILK = 5;      // ilk katman 5 kareye bakar, iki karede bir çıkış verir
constexpr int SES_KATMAN = 6;
constexpr int SES_GENISLEME[SES_KATMAN] = {1, 2, 4, 1, 2, 4};
constexpr int EN_COK_KARE = 260;  // 2,6 saniye

class SesModeli {
 public:
  SesModeli();

  // mel: kare tane SES_MEL'lik satır (SesOzellik'in verdiği). yazi: duyulan harfler, UTF-8 ("oniki").
  // puanlar verilirse her an için SES_HARF puan yazılır (sınama için).
  void dinle(const float *mel, int kare, char *yazi, int boy, float *puanlar = nullptr);

 private:
  struct Katman {
    Matris w;
    const float *norm, *sabit;
  };
  static_assert((EN_COK_KARE + 1) / 2 <= EN_COK_AN, "matris.h: EN_COK_AN küçük");
  Matris giris_, cikis_;
  const float *girisSabit_, *normSon_, *cikisSabit_;
  Katman katman_[SES_KATMAN];
  int8_t girdi_[EN_COK_KARE * SES_MEL];
  float h_[EN_COK_AN * SES_KANAL];   // her an için SES_KANAL sayılık özet; katmanlar üstüne ekler
  int8_t a_[EN_COK_AN * SES_KANAL];
  float olcek_[EN_COK_KARE];
};
