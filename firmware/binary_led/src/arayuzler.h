// arayuzler.h - Parçaların birbirini tanımadan konuşmasını sağlayan arayüzler (DIP).
//
//   IGirdi     (Strategy)  yazının geldiği yer: seri port ya da mikrofon
//   IGosterge  (Observer)  sonucu duyan yer: LED'ler, karttaki ışık, seri port
//   ISesKaynagi (Adapter)  ses örneklerinin geldiği yer: INMP441; bilgisayarda .wav dosyası
//   IYardimci  (Strategy)  çarpımları paylaşan ikinci çekirdek: RISC-V; yoksa bütün işi Arm yapar
#pragma once
#include <stdint.h>

struct CarpimIsi;

struct Sonuc {
  const char *yazi;    // "on iki"
  const char *ikilik;  // "1100", anlaşılmadıysa "?"
  uint32_t ms;         // modelin düşünme süresi
};

class IGirdi {
 public:
  virtual ~IGirdi() = default;
  virtual bool al(char *yazi, int boy) = 0;  // yeni bir yazı hazırsa doldurur; beklemez
};

class IGosterge {
 public:
  virtual ~IGosterge() = default;
  virtual void goster(const Sonuc &s) = 0;
  virtual void guncelle() {}  // yanıp sönme gibi zamanla değişen işler için sürekli çağrılır
};

class ISesKaynagi {
 public:
  virtual ~ISesKaynagi() = default;
  virtual int oku(int16_t *ornek, int adet) = 0;  // hazır olan kadarını verir (16 kHz, tek kanal)
};

class IYardimci {
 public:
  virtual ~IYardimci() = default;
  virtual void basla(CarpimIsi &is) = 0;   // işe katılır; ana çekirdek beklemez, aynı işe o da başlar
  virtual bool bitir(int beklenen) = 0;    // elindekini bitirmesini bekler. Cevap gelmezse ya da "beklenen" kadar
                                           // çarpım yapmadıysa false: iş baştan, yardımcısız yapılır
};
