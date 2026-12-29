// yardimci.c - Çipin RISC-V çekirdeğinde çalışan program.
//
// Arm çekirdeği posta kutusuna (SIO FIFO) bir çarpım işinin adresini bırakır. Bu program işe katılır, bitince kaç
// çarpım yaptığını geri yollar. Çarpım kodu Arm ile ortaktır (carpim_isi.h), yalnızca başka işlemci için derlenir.
// araclar/riscv_derle.py bunu makine koduna çevirip Arm programının içine koyar (riscv_programi.h).
#include "../binary_led/src/carpim_isi.h"

#define KUTU_DURUM (*(volatile uint32_t *)0xD0000050)  // bit 0: okunacak ileti var, bit 1: yazacak yer var
#define KUTU_YAZ (*(volatile uint32_t *)0xD0000054)
#define KUTU_OKU (*(volatile uint32_t *)0xD0000058)

// İlk çalışan yer. Yığını (sp) Arm tarafı hazırlar. Beklenmedik bir hata olursa çekirdek "dur" döngüsünde kalır;
// Arm cevap alamayınca RISC-V'yi kapatıp işi tek başına sürdürür.
__attribute__((naked, section(".ilk"))) void basla(void) {
  __asm__("la t0, dur\n csrw mtvec, t0\n j calis\n .align 2\n dur: j dur");
}

static void yolla(uint32_t ileti) {
  while (!(KUTU_DURUM & 2)) {}
  KUTU_YAZ = ileti;
}

static uint32_t al(void) {
  while (!(KUTU_DURUM & 1)) {}
  return KUTU_OKU;
}

__attribute__((used)) void calis(void) {
  uint32_t misa, marchid;  // çekirdeğin kimliği: hangi komut kümesi, hangi tasarım (27: Hazard3)
  __asm__("csrr %0, misa" : "=r"(misa));
  __asm__("csrr %0, marchid" : "=r"(marchid));
  yolla(misa);
  yolla(marchid);
  for (;;) {
    const int32_t yapilan = carpimlariYap((struct CarpimIsi *)al());
    __atomic_thread_fence(__ATOMIC_SEQ_CST);  // önce sonuçlar belleğe yazılsın, sonra haber gitsin
    yolla((uint32_t)yapilan);
  }
}
