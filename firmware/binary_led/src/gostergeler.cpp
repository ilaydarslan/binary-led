#ifdef ARDUINO
#include "gostergeler.h"

#include <Arduino.h>

// --- LED'ler ---
void LedGosterge::basla() {
  for (int i = 0; i < adet_; i++) pinMode(pin_[i], OUTPUT);
  deneme();
}

void LedGosterge::yaz(uint32_t bitler) {
  for (int i = 0; i < adet_; i++) digitalWrite(pin_[i], (bitler >> i) & 1);  // pin_[0]: en sağdaki basamak
}

void LedGosterge::deneme() {
  for (int i = 0; i < adet_; i++) {  // sağdan sola teker teker, sonra hepsi
    yaz(1u << i);
    delay(250);
  }
  yaz(~0u);
  delay(500);
  yaz(desen_ = 0);
}

const char *LedGosterge::pinler() {
  static char durum[8];
  for (int i = 0; i < adet_; i++) durum[i] = digitalRead(pin_[adet_ - 1 - i]) ? '1' : '0';
  durum[adet_] = 0;
  return durum;
}

void LedGosterge::goster(const Sonuc &s) {
  const uint32_t deger = strtoul(s.ikilik, nullptr, 2);
  const bool anlasildi = s.ikilik[0] == '0' || s.ikilik[0] == '1';
  const bool sigdi = deger < (1u << adet_);
  if (anlasildi) desen_ = sigdi ? deger : 0;    // anlaşılmadıysa önceki sayı yanık kalır
  yanipSon_ = !anlasildi ? 2 : sigdi ? 0 : 6;   // 1 kez: anlaşılmadı, 3 kez: LED'lere sığmadı
  basla_ = millis();
  yaz(desen_);
}

void LedGosterge::guncelle() {
  if (!yanipSon_ || millis() - basla_ < 150) return;
  basla_ = millis();
  yanipSon_--;
  yaz(yanipSon_ % 2 ? ~0u : desen_);
}

// --- karttaki ışık ---
void KartIsigi::basla() { pinMode(pin_, OUTPUT); }

void KartIsigi::goster(const Sonuc &s) {
  strlcpy(desen_, s.ikilik[0] == '?' ? "" : s.ikilik, sizeof desen_);
  basla_ = millis();
}

void KartIsigi::guncelle() {
  uint32_t t = millis() - basla_;
  bool yan = false;
  for (const char *c = desen_; *c; c++) {
    const uint32_t sure = *c == '1' ? 700 : 150;
    if (t < sure) {
      yan = true;
      break;
    }
    t -= sure;
    if (t < 350) break;  // iki basamak arası boşluk
    t -= 350;
  }
  digitalWrite(pin_, yan);
}

// --- seri port ---
void SeriGosterge::goster(const Sonuc &s) {
  Serial.printf("%s -> %s", s.yazi, s.ikilik);
  if (s.ikilik[0] == '?') {
    Serial.print("  0-99 arasında bir sayı bulamadım");
  } else {
    const uint32_t deger = strtoul(s.ikilik, nullptr, 2);
    Serial.printf("  (%lu)", (unsigned long)deger);
    if (deger >= (1u << ledSayisi_)) Serial.printf("  %d LED'e sığmaz", ledSayisi_);
  }
  Serial.printf("  [%lu ms]\n", (unsigned long)s.ms);
}
#endif
