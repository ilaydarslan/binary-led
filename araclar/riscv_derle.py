#!/usr/bin/env python3
"""riscv_derle.py - RISC-V çekirdeğinin programını derler ve Arm programına gömülecek C dizisine çevirir.

  python araclar/riscv_derle.py      firmware/riscv/yardimci.c -> firmware/binary_led/src/riscv_programi.h

araclar/derle.py bunu kendiliğinden çağırır. RISC-V derleyicisi arduino-pico kart paketiyle birlikte gelir.
"""
import pathlib
import struct
import subprocess
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
KAYNAK = KOK / "firmware" / "riscv"
HEDEF = KOK / "firmware" / "binary_led" / "src" / "riscv_programi.h"
PAKET = pathlib.Path.home() / "AppData/Local/Arduino15/packages/rp2040/tools/pqt-gcc-riscv"
# RP2350'deki Hazard3 çekirdeğinin komut kümesi (arduino-pico'nun boards.txt dosyasındaki ile aynı)
BAYRAKLAR = ["-march=rv32imac_zicsr_zifencei_zba_zbb_zbs_zbkb", "-mabi=ilp32", "-mcmodel=medany", "-O3", "-ffreestanding",
             "-nostdlib", "-nostartfiles", "-Wall", "-Wextra", "-Werror"]


def derleyici():
    """Derleyicinin klasörü ya da None."""
    return next((y.parent for y in sorted(PAKET.glob("*/bin/riscv32-unknown-elf-gcc.exe"))), None)


def uret(klasor):
    """riscv_programi.h dosyasının olması gereken içeriği."""
    ara = KOK / "build" / "riscv"
    ara.mkdir(parents=True, exist_ok=True)
    elf, ikili = ara / "yardimci.elf", ara / "yardimci.bin"
    subprocess.run([klasor / "riscv32-unknown-elf-gcc.exe", *BAYRAKLAR, "-T", KAYNAK / "yardimci.ld", KAYNAK / "yardimci.c",
                    "-o", elf], check=True)
    subprocess.run([klasor / "riscv32-unknown-elf-objcopy.exe", "-O", "binary", elf, ikili], check=True)
    d = ikili.read_bytes()
    sozler = [f"0x{s:08x}" for s in struct.unpack(f"<{len(d) // 4}I", d)]
    satirlar = "\n".join("    " + ", ".join(sozler[i:i + 9]) + "," for i in range(0, len(sozler), 9))
    return f"""// OTOMATİK ÜRETİLDİ: python araclar/riscv_derle.py - elle değiştirmeyin.
// firmware/riscv/yardimci.c dosyasının RISC-V makine kodu ({len(d)} bayt).
#pragma once
#include <stdint.h>

static const uint32_t RISCV_PROGRAMI[] = {{
{satirlar}
}};
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    klasor = derleyici()
    if not klasor:
        sys.exit("RISC-V derleyicisi bulunamadı: arduino-pico kart paketini kurun (README).")
    HEDEF.write_text(uret(klasor), encoding="utf-8", newline="\n")
    print(HEDEF.relative_to(KOK), "-", HEDEF.read_text(encoding="utf-8").splitlines()[1][3:])


if __name__ == "__main__":
    main()
