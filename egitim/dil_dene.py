#!/usr/bin/env python3
"""dil_dene.py - Dil modelini eğitimde görmediği yazılarla sınar.

  python egitim/dil_dene.py                    bütün sınama setleri: int8 model ve nicemlenmemiş hali
  python egitim/dil_dene.py "on iki" "12 yak"  kendi yazdıklarınız
  python egitim/dil_dene.py --model x.npz      başka bir dil modeliyle
"""
import argparse
import concurrent.futures
import os
import pathlib
import random
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import harfler  # noqa: E402
import nicemle  # noqa: E402
import veri  # noqa: E402
from dil_modeli import DilModeli  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
MODEL = KOK / "modeller" / "dil_modeli.npz"


def cevapla(yazilar, int8=True, model=MODEL):
    m = DilModeli.yukle(model)
    return (nicemle.Int8Model(m) if int8 else m).cevapla([harfler.sadelestir(y) + "=" for y in yazilar])


def setler():
    """{ad: [(yazı, doğru cevap)]}. Düzgün yazım dışındakiler eğitimde geçmeyen yazılardır."""
    s = {"düzgün yazım, 0-15": [(veri.yaziyla(n), veri.ikilik(n)) for n in range(16)],
         "düzgün yazım, 0-99": [(veri.yaziyla(n), veri.ikilik(n)) for n in range(100)],
         "rakamla, 0-99": [(str(n), veri.ikilik(n)) for n in range(100)],
         "elle yazılmış": veri.elle_yazilmis()}
    for satir in (KOK / "veri" / "sinama.txt").read_text(encoding="utf-8").splitlines():
        ornek, tur = satir.split("\t")
        s.setdefault(tur, []).append(tuple(ornek.split("=")))
    return s


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("yazi", nargs="*")
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args()
    if a.yazi:
        for yazi, cevap in zip(a.yazi, cevapla(a.yazi, model=a.model)):
            print(f"{yazi} -> {cevap}" + (f"  ({int(cevap, 2)})" if set(cevap) <= set("01") and cevap else ""))
        return
    s = setler()
    isler = {ad: random.Random(0).sample(l, min(400, len(l))) for ad, l in s.items()}
    with concurrent.futures.ProcessPoolExecutor(4) as havuz:
        yazilar = [[y for y, _ in l] for l in isler.values()]
        ondalik = havuz.map(cevapla, yazilar, [False] * len(yazilar), [a.model] * len(yazilar))
        cevaplar = dict(zip(isler, havuz.map(cevapla, yazilar, [True] * len(yazilar), [a.model] * len(yazilar))))
        ondalik = dict(zip(isler, ondalik))
    print(f"{'sınama seti':34s} {'int8 doğru':>16s}   ondalıklı")
    hatalar = []
    for ad, l in isler.items():
        yanlis = [(y, d, c) for (y, d), c in zip(l, cevaplar[ad]) if c != d]
        o = sum(c == d for (_, d), c in zip(l, ondalik[ad]))
        print(f"{ad:34s} {len(l) - len(yanlis):5d}/{len(l):<5d} %{100 * (1 - len(yanlis) / len(l)):.1f}   %{100 * o / len(l):.1f}")
        hatalar += [(ad, *h) for h in yanlis[:200 if ad == "elle yazılmış" else 4]]
    print("\nyanlışlardan örnekler (yazı: doğrusu / modelin cevabı)")
    for ad, y, d, c in hatalar:
        print(f"  [{ad}] {y}: {d} / {c}")


if __name__ == "__main__":
    main()
