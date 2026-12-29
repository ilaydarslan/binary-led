#ifdef ARDUINO
#include "riscv_cekirdek.h"

#include <Arduino.h>
#include <hardware/structs/otp.h>
#include <hardware/structs/psm.h>
#include <hardware/structs/scb.h>
#include <pico/multicore.h>

#include "carpim_isi.h"
#include "riscv_programi.h"

static_assert(sizeof RISCV_PROGRAMI <= 512, "RISC-V programı büyüdü: bellek_ de büyümeli");

void RiscvCekirdek::kapat() {
  hw_set_bits(&psm_hw->frce_off, PSM_FRCE_OFF_PROC1_BITS);
  while (!(psm_hw->frce_off & PSM_FRCE_OFF_PROC1_BITS)) {}
  hw_clear_bits(&otp_hw->archsel, OTP_ARCHSEL_CORE1_BITS);
  acik_ = false;
}

bool RiscvCekirdek::ac() {
  kapat();
  memcpy(bellek_, RISCV_PROGRAMI, sizeof RISCV_PROGRAMI);
  hw_set_bits(&otp_hw->archsel, OTP_ARCHSEL_CORE1_BITS);       // 1. yuva açılınca RISC-V olsun
  hw_clear_bits(&psm_hw->frce_off, PSM_FRCE_OFF_PROC1_BITS);   // ve aç
  acik_ = programiBaslat() && al(misa_) && al(marchid_);
  if (!acik_) kapat();
  return acik_;
}

// Yeni açılan çekirdek, çipin içindeki hazır programda (bootrom) bekler. Ona sırayla 0, 0, 1, hata adresi, yığın ve
// başlangıç adresi yollanır; her birini geri söyler. Kural RP2350 belgesinde yazar, Arm için de RISC-V için de aynıdır.
bool RiscvCekirdek::programiBaslat() {
  uint32_t cevap;
  if (!al(cevap)) return false;  // "uyandım"
  const uint32_t program = (uint32_t)bellek_, yigin = (uint32_t)(bellek_ + 256);
  const uint32_t sira[] = {0, 0, 1, program, yigin, program};
  for (int adim = 0, deneme = 0; adim < 6; deneme++) {
    if (deneme > 100) return false;
    if (sira[adim] == 0) multicore_fifo_drain();
    multicore_fifo_push_blocking(sira[adim]);
    if (!al(cevap)) return false;
    adim = cevap == sira[adim] ? adim + 1 : 0;
  }
  return true;
}

bool RiscvCekirdek::al(uint32_t &ileti) {
  const uint32_t basla = micros();
  while (!multicore_fifo_rvalid())
    if (micros() - basla > 20000) return false;
  ileti = sio_hw->fifo_rd;
  return true;
}

void RiscvCekirdek::basla(CarpimIsi &is) {
  __dmb();  // önce işin tarifi belleğe yazılsın, sonra haber gitsin
  toplam_ += is.adet;
  multicore_fifo_push_blocking((uint32_t)&is);
}

bool RiscvCekirdek::bitir(int beklenen) {
  uint32_t yapilan;
  if (al(yapilan) && (int)yapilan == beklenen) {  // iki çekirdeğin yaptıkları toplamı tutmalı
    __dmb();
    yapilan_ += yapilan;
    return true;
  }
  kapat();
  return false;
}

void RiscvCekirdek::tanit() const {
  Serial.printf("0. çekirdek: %s (CPUID 0x%08lx)\n", (scb_hw->cpuid & 0xFFF0) == 0xD210 ? "Arm Cortex-M33" : "?",
                (unsigned long)scb_hw->cpuid);
  if (!acik_) {
    Serial.println("1. çekirdek: kapalı (RISC-V başlatılamadı), bütün işi Arm yapıyor");
    return;
  }
  Serial.printf("1. çekirdek: %s (marchid %lu, misa 0x%08lx); çipin durum yazmacı: %s\n",
                marchid_ == 27 ? "RISC-V Hazard3" : "?", (unsigned long)marchid_, (unsigned long)misa_,
                otp_hw->archsel_status & OTP_ARCHSEL_STATUS_CORE1_BITS ? "RISC-V" : "Arm");
}
#endif
