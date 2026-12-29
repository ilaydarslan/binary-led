// riscv_cekirdek.h - Çipin ikinci çekirdeğini RISC-V olarak çalıştırır; birincisi Arm kalır.
//
// RP2350'de iki çekirdek yuvası vardır. Her yuvada hem Arm Cortex-M33 hem RISC-V Hazard3 hazır bekler;
// hangisinin kullanılacağını ARCHSEL yazmacı söyler, çekirdek yeniden başlarken de buna bakılır. Normal programlar iki
// yuvada da aynı türü kullanır. Burada yalnızca 1. yuva RISC-V'ye çevrilir ve ona ayrı derlenmiş bir program
// (firmware/riscv/yardimci.c) verilir. Ayar kalıcı değildir: kart yeniden başlayınca iki yuva da Arm olur.
#pragma once
#ifdef ARDUINO
#include "arayuzler.h"

class RiscvCekirdek : public IYardimci {
 public:
  bool ac();                            // RISC-V'yi başlatır; olmazsa false (program yalnızca Arm ile sürer)
  void kapat();
  bool acik() const { return acik_; }
  void basla(CarpimIsi &is) override;
  bool bitir(int beklenen) override;
  int payi() const { return toplam_ ? (int)(100.0f * yapilan_ / toplam_ + 0.5f) : 0; }  // çarpımların % kaçını yaptı
  void payiSifirla() { yapilan_ = toplam_ = 0; }
  void tanit() const;                   // iki çekirdeğin kimliğini seri porta yazar

 private:
  bool al(uint32_t &ileti);             // posta kutusundan okur; 20 ms'de gelmezse false
  bool programiBaslat();

  alignas(16) uint32_t bellek_[256];    // RISC-V'nin programı (başta) ve yığını (sonda)
  uint32_t misa_ = 0, marchid_ = 0;     // çekirdeğin kendi söylediği kimlik
  uint32_t yapilan_ = 0, toplam_ = 0;
  bool acik_ = false;
};
#endif
