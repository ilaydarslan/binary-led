#!/usr/bin/env python3
"""derle.py - Kart programını derler, karta yüklenecek .uf2 dosyalarını dist/ klasörüne koyar.

  python araclar/derle.py              iki sürüm: dist/1_yazidan_led.uf2 ve dist/2_mikrofondan_led.uf2
  python araclar/derle.py 1            yalnızca mikrofonsuz sürüm
  python araclar/derle.py --led 7      7 LED'li kurulum (0-99)

Gerekenler: arduino-cli ve "rp2040:rp2040" kart paketi. Dosyalar yalnızca Pico 2 (RP2350) içindir.
"""
import argparse
import pathlib
import shutil
import subprocess
import sys

import riscv_derle

KOK = pathlib.Path(__file__).resolve().parent.parent
CIZIM = KOK / "firmware" / "binary_led"
KART = "rp2040:rp2040:rpipico2:opt=Optimize2"  # Pico 2, Arm çekirdekler, 150 MHz, -O2
# Kütüphanelerin hata iletileri dosya yollarını içerir; .uf2'ye bilgisayardaki kullanıcı adı yazılmasın
YOLU_GIZLE = f'"-fmacro-prefix-map={pathlib.Path.home()}=~"'
SURUM = {"1": ("1_yazidan_led", 0), "2": ("2_mikrofondan_led", 1)}


def arduino_cli():
    for a in (shutil.which("arduino-cli"), pathlib.Path.home() / "arduino-cli" / "arduino-cli.exe",
              r"C:\Program Files\Arduino CLI\arduino-cli.exe"):
        if a and pathlib.Path(a).is_file():
            return str(a)
    sys.exit("arduino-cli bulunamadı. Kurulum README'de.")


def derle(cli, surum, led):
    ad, mikrofon = SURUM[surum]
    ad += f"_{led}led" if led != 4 else ""
    ara = KOK / "build" / ad
    print(f"{ad} derleniyor...", flush=True)
    s = subprocess.run([cli, "compile", "--fqbn", KART, "--build-path", str(ara), "--warnings", "more",
                        "--build-property", f"compiler.c.extra_flags={YOLU_GIZLE}",
                        "--build-property",
                        f"compiler.cpp.extra_flags=-DMIKROFON={mikrofon} -DLED_SAYISI={led} {YOLU_GIZLE}",
                        str(CIZIM)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if s.returncode:
        sys.exit(f"{s.stdout}\n{s.stderr}\n{ad} DERLENEMEDİ.")
    if "binary_led" in s.stderr:  # kendi kodumuzdaki uyarılar
        print(s.stderr)
    hedef = KOK / "dist" / f"{ad}.uf2"
    hedef.parent.mkdir(exist_ok=True)
    shutil.copyfile(ara / "binary_led.ino.uf2", hedef)
    for satir in s.stdout.splitlines():
        if satir.startswith(("Sketch uses", "Global variables")):
            print("  " + satir)
    print(f"  -> {hedef.relative_to(KOK)}", flush=True)


def main():
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surum", nargs="*", choices=[[], *SURUM], help="1: mikrofonsuz, 2: mikrofonlu (boşsa ikisi)")
    ap.add_argument("--led", type=int, default=4, choices=(4, 7))
    a = ap.parse_args()
    cli = arduino_cli()
    if riscv_derle.derleyici():  # yoksa depodaki hazır makine kodu kullanılır
        riscv_derle.main()
    for s in a.surum or SURUM:
        derle(cli, s, a.led)


if __name__ == "__main__":
    main()
