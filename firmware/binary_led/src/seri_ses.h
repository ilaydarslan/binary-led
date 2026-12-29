// seri_ses.h - Adapter: bilgisayardan USB ile yollanan sesi mikrofon yerine koyar.
//
// Mikrofon bağlı değilken ses tanımayı gerçek kartta sınamak içindir (testler/test_kart_ses.py).
#pragma once
#include "arayuzler.h"

class SeriSes : public ISesKaynagi {
 public:
  void basla(int32_t adet) { kalan_ = adet; }
  bool bitti() const { return kalan_ <= 0; }
  int oku(int16_t *ornek, int adet) override;

 private:
  int32_t kalan_ = 0;
};
