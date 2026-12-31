// i2s_mikrofon.h - Adapter: INMP441 mikrofonu ve arduino-pico'nun I2S kütüphanesini ISesKaynagi'na uydurur.
#pragma once
#ifdef ARDUINO
#include <I2S.h>

#include "arayuzler.h"

class I2sMikrofon : public ISesKaynagi {
 public:
  I2sMikrofon(int sck, int sd) : sck_(sck), sd_(sd) {}
  bool basla();
  void kapat() { i2s_.end(); }  // saat vuruşu durur, mikrofon uykuya geçer
  int oku(int16_t *ornek, int adet) override;

 private:
  float suz(int32_t x);

  I2S i2s_{INPUT};
  int sck_, sd_;
  float once_[2] = {}, sonra_[2] = {};  // süzgecin bir önceki girdileri ve çıktıları
};
#endif
