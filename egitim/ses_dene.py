#!/usr/bin/env python3
"""ses_dene.py - Sesten ikiliğe bütün zinciri sınar: ses modeli (int8) -> harfler -> dil modeli (int8) -> ikilik.

  python egitim/ses_dene.py                        bilgisayar sesleri ve varsa grubun kayıtları
  python egitim/ses_dene.py --ses modeller/x.npz   başka bir ses modeliyle
"""
import argparse
import os
import pathlib
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import numpy as np  # noqa: E402

import nicemle  # noqa: E402
import ses_veri  # noqa: E402
from dil_modeli import DilModeli  # noqa: E402
from duyulan import dinle  # noqa: E402
from ses_modeli import SesModeli  # noqa: E402


def olc(ses, dil, ornekler, ornek_yaz=0):
    """(0-15 doğru %, bütün sayılar doğru %, sayı olmayanı doğru anlama %)"""
    duyulan = [(y, d) for y, d in dinle(ses, ornekler) if y]
    cevaplar = dil.cevapla([d + "=" for _, d in duyulan])
    dogru = {"kucuk": [], "sayi": [], "diger": []}
    yanlis = []
    for (yazi, d), c in zip(duyulan, cevaplar):
        beklenen = ses_veri.cevap(yazi)
        dogru["diger" if beklenen == "?" else "sayi"].append(c == beklenen)
        if beklenen != "?" and len(beklenen) <= 4:
            dogru["kucuk"].append(c == beklenen)
        if c != beklenen:
            yanlis.append(f"{yazi} → {d} → {c}")
    for s in yanlis[::max(1, len(yanlis) // max(1, ornek_yaz))][:ornek_yaz]:
        print("      yanlış:", s)
    return [100 * np.mean(v) if v else np.nan for v in dogru.values()]


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ses", default=str(nicemle.MODELLER / "ses_modeli.npz"))
    ap.add_argument("--dil", default=str(nicemle.MODELLER / "dil_modeli.npz"))
    ap.add_argument("--adet", type=int, default=600)
    a = ap.parse_args()
    ses = nicemle.Int8Ses(SesModeli.yukle(pathlib.Path(a.ses)))
    dil = nicemle.Int8Model(DilModeli.yukle(pathlib.Path(a.dil)))
    setler = [(s, [s], None) for s in ses_veri.SESLER]
    if any(ses_veri.KAYITLAR.glob("*.wav")):
        setler.append(("grubun sesi", [], "sinama"))
    print(f"{'konuşan':14s}{'ortam':16s}{'0-15':>8s}{'0-99':>8s}{'sayı değil':>12s}")
    for ad, sesler, insan in setler:
        for ortam, snr in ("sessiz oda", (25, 45)), ("gürültülü", (8, 16)):
            k, s, d = olc(ses, dil, ses_veri.havuz_uret(a.adet, sesler, insan, snr, tohum=900), 3)
            print(f"{ad:14s}{ortam:16s}{'%' + format(k, '.1f'):>8s}{'%' + format(s, '.1f'):>8s}{'%' + format(d, '.1f'):>12s}")


if __name__ == "__main__":
    main()
