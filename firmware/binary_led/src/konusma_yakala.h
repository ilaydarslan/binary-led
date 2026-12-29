// konusma_yakala.h - Hiç durmadan gelen sesin içinden konuşulan parçayı ayırır.
//
// Her frekans bandında ortamın gürültüsünü öğrenir. Ses bunun belirgin üstüne çıkınca kayıt başlar
// (başı kesilmesin diye 0,2 saniye öncesiyle birlikte), 0,4 saniye sessizlik olunca biter.
#pragma once
#include "ses_modeli.h"

class KonusmaYakala {
 public:
  // 10 ms'lik bir kare ekler. Bir konuşma tamamlandıysa true: kareler() ve kareSayisi() ile okunur,
  // işi bitince basaDon() çağrılır.
  bool ekle(const float *mel);
  const float *kareler() const { return kare_[0]; }
  int kareSayisi() const { return n_ - (BITIS - SONRA); }
  void basaDon() { n_ = art_ = sesli_ = sessiz_ = 0, konusuyor_ = false; }
  void sifirla() { basaDon(), isinma_ = 0; }  // ortamın gürültüsünü de baştan öğren

 private:
  static constexpr int ISINMA = 30;      // açılışta gürültüyü öğrenme süresi (kare)
  static constexpr int ONCE = 25;        // konuşma başladığı anlaşılana kadar saklanan kare
  static constexpr int BASLAMA = 5;      // art arda bu kadar sesli kare: konuşma başladı
  static constexpr int BITIS = 40;       // art arda bu kadar sessiz kare: konuşma bitti
  static constexpr int SONRA = 20;       // sondaki sessizliğin ses modeline verilen kısmı
  static constexpr int EN_AZ_SESLI = 12; // daha kısası tıkırtıdır
  bool sesliMi(const float *mel);

  float taban_[SES_MEL];  // bant başına ortam gürültüsü (log güç)
  int isinma_ = 0;
  float kare_[EN_COK_KARE][SES_MEL];
  int n_ = 0, art_ = 0, sesli_ = 0, sessiz_ = 0;
  bool konusuyor_ = false;
};
