#!/usr/bin/env python3
"""Karta gömülen C++ kodu ile Python'daki int8 model aynı cevabı veriyor mu?

Kart kodunu bilgisayarda derler, sınama yazılarını ikisine de verir ve hem cevapları hem de ilk
cevap harfinin puanlarını karşılaştırır.   python testler/test_esitlik.py
"""
import pathlib
import random
import subprocess
import sys
import time

import numpy as np

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KOK / "egitim"), str(KOK / "araclar")]
import bilgisayar_derle  # noqa: E402
import harfler  # noqa: E402
import nicemle  # noqa: E402
import veri  # noqa: E402
from dil_modeli import DilModeli  # noqa: E402

TUHAF = ["ON İKİ", "  on   iki ", "ÜÇ!", "on-iki", "DOKUZ?", "çok=garip\tyazı", "", "x" * 80, "yirmi " * 12, "ŞĞÖÇÜIİ â î û"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    model = DilModeli.yukle(KOK / "modeller" / "dil_modeli.npz")
    int8 = nicemle.Int8Model(model)
    if (nicemle.KAYNAK / "dil_agirliklari.cpp").read_text(encoding="utf-8") != nicemle.dil_dosyasi(int8):
        sys.exit("dil_agirliklari.cpp eski: önce python egitim/nicemle.py")
    r = random.Random(5)
    satirlar = [s.split("=")[0] for s in (KOK / "veri" / "sinama.txt").read_text(encoding="utf-8").splitlines()]
    yazilar = TUHAF + [g for g, _ in veri.elle_yazilmis()] + [veri.yaziyla(n) for n in range(100)] + r.sample(satirlar, 1200)

    program = bilgisayar_derle.derle("dil_dene", bilgisayar_derle.DIL)
    basla = time.time()
    cikti = subprocess.run([str(program), "--puan"], input="\n".join(yazilar) + "\n", capture_output=True,
                           encoding="utf-8", check=True).stdout.split("\n")[:len(yazilar)]
    sure = time.time() - basla
    puanlar = []
    python_cevap = int8.cevapla([harfler.sadelestir(y) + "=" for y in yazilar], puanlar=puanlar)
    puanlar = dict(puanlar)
    farkli, basabas, en_buyuk = 0, 0, 0.0
    for i, (y, c, p) in enumerate(zip(yazilar, cikti, python_cevap)):
        cpp_cevap, *cpp_puan = c.split("\t")
        fark = float(np.abs(np.array(cpp_puan, float) - puanlar[i]).max())
        en_buyuk = max(en_buyuk, fark)
        if cpp_cevap != p:
            ikinci, birinci = np.sort(puanlar[i])[-2:]
            # iki harfin puanı neredeyse eşitse yuvarlama seçimi değiştirir, bu bir hata değildir
            basa_bas = bool(birinci - ikinci < 2 * fark)
            basabas, farkli = basabas + basa_bas, farkli + (not basa_bas)
            print(f"  {'başa baş' if basa_bas else 'FARKLI'}  {y!r}: C++ {cpp_cevap!r}, Python {p!r}")
    print(f"{len(yazilar)} yazı, {farkli} farklı cevap, {basabas} başa baş, puanlardaki en büyük fark {en_buyuk:.4f} "
          f"(C++ yazı başına {1000 * sure / len(yazilar) / 2:.1f} ms)")
    sys.exit(farkli > 0 or basabas > 3)


if __name__ == "__main__":
    main()
