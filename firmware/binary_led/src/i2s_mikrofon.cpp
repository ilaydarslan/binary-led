#ifdef ARDUINO
#include "i2s_mikrofon.h"

#include "ses_ozellik.h"

bool I2sMikrofon::basla() {
  i2s_.setBCLK(sck_);         // SCK. WS'yi kütüphane kendiliğinden bir sonraki pine koyar.
  i2s_.setDATA(sd_);
  i2s_.setBitsPerSample(32);  // INMP441 bir örnek için 32 saat vuruşu ister, 24'ünde veri yollar
  i2s_.setBuffers(16, 2 * SES_ADIM);  // 16 x 10 ms, sol ve sağ kanal
  const bool oldu = i2s_.begin(SES_HIZI);
  gpio_pull_down(sd_);        // kablo takılı değilse rastgele değil 0 okunsun
  return oldu;
}

int I2sMikrofon::oku(int16_t *ornek, int adet) {
  int n = 0;
  int32_t sol, sag;
  while (n < adet && i2s_.available() >= 8) {
    i2s_.read32(&sol, &sag);  // L/R bacağı GND'de olduğu için ses sol kanaldadır
    // Konuşma, 24 bitlik ölçeğin çok küçük bir kısmını kullanır: üst 16 bit yerine 4 bit aşağısı (16 kat)
    ornek[n++] = (int16_t)constrain(sol >> 12, -32768, 32767);
  }
  return n;
}
#endif
