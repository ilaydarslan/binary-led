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

// Nefes, hava akımı ve masa titreşimi 50 Hz'in altında kalır ama konuşmadan güçlü olabilir. Sesi 16 bite
// sığdırırken taşmasın diye önce bunları süzer (art arda iki yüksek geçiren süzgeç).
float I2sMikrofon::suz(int32_t x) {
  constexpr float A = 0.98056f;  // exp(-2 pi 50 / 16000)
  float s = x;
  for (int i = 0; i < 2; i++) {
    sonra_[i] = s - once_[i] + A * sonra_[i];
    once_[i] = s;
    s = sonra_[i];
  }
  return s;
}

int I2sMikrofon::oku(int16_t *ornek, int adet) {
  int n = 0;
  int32_t sol, sag;
  while (n < adet && i2s_.available() >= 8) {
    i2s_.read32(&sol, &sag);  // L/R bacağı GND'de olduğu için ses sol kanaldadır
    // Konuşma, 24 bitlik ölçeğin küçük bir kısmını kullanır: 256'ya değil 32'ye bölmek 8 kat yükseltir
    ornek[n++] = (int16_t)constrain(lroundf(suz(sol >> 8) / 32), -32768, 32767);
  }
  return n;
}
#endif
