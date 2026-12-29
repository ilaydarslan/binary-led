// gostergeler.h - Sonucu gösteren parçalar: LED'ler, karttaki küçük ışık, seri port.
#pragma once
#include "arayuzler.h"

// LED'ler: "1100" -> soldan ikisi yanar. Yeni sonuç gelene kadar yanık kalır.
class LedGosterge : public IGosterge {
 public:
  LedGosterge(const int *pinler, int adet) : pin_(pinler), adet_(adet) {}
  void basla();                          // pinleri hazırlar, bağlantı denemesi yapar
  void deneme();                         // LED'leri sırayla yakar: kablo kontrolü
  const char *pinler();                  // pinlerin gerçek durumu: "1100"
  void goster(const Sonuc &s) override;
  void guncelle() override;

 private:
  void yaz(uint32_t bitler);
  const int *pin_;
  int adet_;
  uint32_t desen_ = 0, basla_ = 0;
  int yanipSon_ = 0;                     // kalan yanıp sönme (anlaşılmadı / sığmadı uyarısı)
};

// Karttaki ışık: LED bağlı değilken de sonuç görülsün. Uzun yanma 1, kısa yanma 0.
class KartIsigi : public IGosterge {
 public:
  explicit KartIsigi(int pin) : pin_(pin) {}
  void basla();
  void goster(const Sonuc &s) override;
  void guncelle() override;

 private:
  int pin_;
  char desen_[10] = "";
  uint32_t basla_ = 0;
};

class SeriGosterge : public IGosterge {
 public:
  explicit SeriGosterge(int ledSayisi) : ledSayisi_(ledSayisi) {}
  void goster(const Sonuc &s) override;

 private:
  int ledSayisi_;
};
