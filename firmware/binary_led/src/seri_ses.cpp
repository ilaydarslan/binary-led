#ifdef ARDUINO
#include "seri_ses.h"

#include <Arduino.h>

int SeriSes::oku(int16_t *ornek, int adet) {
  if (bitti()) return 0;
  const int n = (int)Serial.readBytes((char *)ornek, min(adet, (int)kalan_) * sizeof ornek[0]) / (int)sizeof ornek[0];
  kalan_ = n ? kalan_ - n : 0;  // bir saniye boyunca hiç gelmezse bilgisayar vazgeçmiştir
  return n;
}
#endif
