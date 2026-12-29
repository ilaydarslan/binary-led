#ifdef ARDUINO
#include "seri_girdi.h"

#include <Arduino.h>

bool SeriGirdi::al(char *yazi, int boy) {
  while (Serial.available()) {
    const char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (n_ == 0) continue;  // boş satır ya da \r\n çiftinin ikincisi
      satir_[n_] = 0;
      n_ = 0;
      strlcpy(yazi, satir_, boy);
      return true;
    }
    if (n_ < (int)sizeof satir_ - 1) satir_[n_++] = c;
  }
  return false;
}
#endif
