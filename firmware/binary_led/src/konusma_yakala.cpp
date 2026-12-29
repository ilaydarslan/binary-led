#include "konusma_yakala.h"

#include <string.h>

// Bantların en az altıda biri gürültünün 9 dB üstündeyse kare "sesli"dir. Gürültü tahminini de günceller.
bool KonusmaYakala::sesliMi(const float *mel) {
  int yuksek = 0;
  for (int b = 0; b < SES_MEL; b++) yuksek += mel[b] > taban_[b] + 2.0f;
  const bool sesli = yuksek >= 5;
  for (int b = 0; b < SES_MEL; b++) {
    const float fark = mel[b] - taban_[b];
    if (fark < 0) taban_[b] += 0.1f * fark;   // ortam sessizleşti: çabuk uy
    else if (!sesli) taban_[b] += 0.03f * fark;
  }
  return sesli;
}

bool KonusmaYakala::ekle(const float *mel) {
  if (isinma_ < ISINMA) {  // ilk 0,3 saniye: ortamı dinle
    if (mel[SES_MEL / 2] < -13.0f) return false;  // mikrofon daha uyanmadı, bütün örnekler 0
    for (int b = 0; b < SES_MEL; b++) taban_[b] = isinma_ ? taban_[b] + (mel[b] - taban_[b]) / (isinma_ + 1) : mel[b];
    isinma_++;
    return false;
  }
  if (n_ == (konusuyor_ ? EN_COK_KARE : ONCE)) {
    if (konusuyor_) {  // 2,6 saniyeyi aştı: tek bir sayı değil, belki ortam gürültüsü arttı
      sifirla();
      return false;
    }
    memmove(kare_[0], kare_[1], (--n_) * sizeof kare_[0]);
  }
  memcpy(kare_[n_++], mel, sizeof kare_[0]);

  const bool sesli = sesliMi(mel);
  sesli_ += konusuyor_ && sesli;
  if (!konusuyor_) {
    art_ = sesli ? art_ + 1 : 0;
    if (art_ < BASLAMA) return false;
    konusuyor_ = true;
    sesli_ = art_;
    sessiz_ = 0;
    return false;
  }
  sessiz_ = sesli ? 0 : sessiz_ + 1;
  if (sessiz_ < BITIS) return false;
  if (sesli_ >= EN_AZ_SESLI) return true;
  basaDon();
  return false;
}
