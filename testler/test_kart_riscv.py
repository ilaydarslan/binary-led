#!/usr/bin/env python3
"""Çipin iki farklı işlemcisi (Arm ve RISC-V) gerçekten birlikte mi çalışıyor?   python testler/test_kart_riscv.py

Karta /cekirdek komutunu yollar. 0. çekirdek Arm, 1. çekirdek RISC-V olmalı; aynı cümleye tek ve çift çekirdekle aynı
cevap gelmeli ve ikisi birlikte belirgin biçimde hızlı olmalı.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "araclar"))
import kart  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    k = kart.Kart()
    k.yaz("/cekirdek")
    satirlar = []
    while (s := k.oku(3)) and satirlar.append(s) is None and "RISC-V yaptı" not in s:
        pass
    metin = "\n".join(satirlar)
    print(metin + "\n")
    olcum = re.findall(r": ([01?]+)  \[(\d+) ms\]", metin)
    hiz = int(olcum[0][1]) / int(olcum[1][1]) if len(olcum) == 2 else 0
    sinamalar = {
        "0. çekirdek Arm": "0. çekirdek: Arm Cortex-M33" in metin,
        "1. çekirdek RISC-V": "1. çekirdek: RISC-V Hazard3" in metin,
        "çipin kendi yazmacı da RISC-V diyor": "durum yazmacı: RISC-V" in metin,
        "iki yolla da aynı ve doğru cevap": [c for c, _ in olcum] == ["1100", "1100"],
        f"birlikte daha hızlı ({hiz:.2f} kat)": hiz > 1.2}
    for ad, oldu in sinamalar.items():
        print("  tamam " if oldu else "  HATA  ", ad)
    sys.exit(not all(sinamalar.values()))


if __name__ == "__main__":
    main()
