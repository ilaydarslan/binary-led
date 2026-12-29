// ayarlar.h - Kablo ve kurulum ayarları. Pin değiştirirseniz docs/ADIM_ADIM.md ve şema da değişmeli.
#pragma once

#ifndef MIKROFON
#define MIKROFON 0  // 0: yazı yalnızca seri porttan, 1: ayrıca INMP441 mikrofondan
#endif
#ifndef RISCV_YARDIM
#define RISCV_YARDIM 1  // 1: modelin çarpımlarını Arm ve RISC-V çekirdekleri paylaşır, 0: hepsini Arm yapar
#endif
#ifndef LED_SAYISI
#define LED_SAYISI 4  // 4 LED ile 0-15, 7 LED ile 0-99 gösterilir
#endif

// GP numaraları. İlk pin en sağdaki basamaktır (1'ler), sonra 2'ler, 4'ler, 8'ler...
constexpr int LED_PINLERI[7] = {2, 3, 4, 5, 6, 7, 8};

// INMP441: SCK -> GP10, WS -> GP11, SD -> GP12. WS ayrıca yazılmaz: arduino-pico'nun I2S
// kütüphanesi onu her zaman SCK'nin bir sonraki pinine koyar (I2S.h, setBCLK).
constexpr int MIK_SCK = 10;
constexpr int MIK_SD = 12;
