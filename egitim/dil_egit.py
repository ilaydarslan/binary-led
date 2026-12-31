#!/usr/bin/env python3
"""dil_egit.py - Dil modelini rastgele ağırlıklardan başlayarak, sıfırdan eğitir.

  python egitim/dil_egit.py                 -> modeller/dil_modeli.npz
  python egitim/dil_egit.py --adim 200      kısa deneme
  python egitim/dil_egit.py --sakla 13 47   bu sayıları eğitimden tamamen çıkarır ("hesaplıyor mu,
                                            ezberliyor mu?" deneyi)
Yalnızca numpy gerekir.
"""
import argparse
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # çekirdekleri yığının parçalarına biz dağıtıyoruz

import concurrent.futures  # noqa: E402
import pathlib  # noqa: E402
import random  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

import harfler  # noqa: E402
import turev as t  # noqa: E402
import veri  # noqa: E402
from dil_modeli import AYAR, DilModeli  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
YIGIN = 256          # her adımda bakılan satır sayısı
GIRDI_ONEMI = 0.15   # asıl iş cevabı bulmak; düzgün cümleleri de az ağırlıkla öğrenir (dil modeli)


def paketle(satirlar):
    """Satırları sayı tablosuna çevirir: harf numaraları, uzunluklar ve her harfin önemi."""
    harf = np.zeros((len(satirlar), AYAR["baglam"] + 1), np.uint8)
    onem = np.zeros((len(satirlar), AYAR["baglam"] + 1), np.float32)
    boy = np.zeros(len(satirlar), np.int32)
    for i, s in enumerate(satirlar):
        d = harfler.kodla(f"\n{s.girdi}={s.cevap}\n")
        c = len(s.girdi) + 2  # cevabın başladığı yer
        harf[i, :len(d)], boy[i] = d, len(d)
        onem[i, c:len(d)] = 1
        if s.duzgun:
            onem[i, 1:c] = GIRDI_ONEMI
    return harf, onem, boy


def yiginlar(boy, rng):
    """Benzer uzunluktaki satırları yan yana getirir ki boşa hesap yapılmasın."""
    while True:
        sira = rng.permutation(len(boy))
        for i in range(0, len(sira) - YIGIN * 40 + 1, YIGIN * 40):
            blok = sira[i:i + YIGIN * 40]
            blok = blok[np.argsort(boy[blok], kind="stable")].reshape(40, YIGIN)
            yield from blok[rng.permutation(40)]


def basari(model, satirlar):
    satirlar = sorted(satirlar, key=lambda s: len(s.girdi))
    dogru = 0
    for i in range(0, len(satirlar), 256):
        grup = satirlar[i:i + 256]
        dogru += sum(c == s.cevap for c, s in zip(model.cevapla([s.girdi + "=" for s in grup]), grup))
    return dogru / len(satirlar)


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adim", type=int, default=7000)
    ap.add_argument("--hiz", type=float, default=3e-3)
    ap.add_argument("--is-parcacigi", type=int, default=4)
    ap.add_argument("--sakla", type=int, nargs="*", default=[])
    ap.add_argument("--cikti", default=str(KOK / "modeller" / "dil_modeli.npz"))
    a = ap.parse_args()

    egitim, sinama = veri.hazirla()
    if a.sakla:
        gizli = {veri.ikilik(n) for n in a.sakla}
        egitim = [s for s in egitim if s.cevap not in gizli]
    kucuk_sinama = [s for l in sinama.values() for s in random.Random(0).sample(l, min(80, len(l)))]
    harf, onem, boy = paketle(egitim)
    model = DilModeli(tohum=327)
    print(f"{len(egitim)} satır, {model.parametre_sayisi()} parametre, {a.adim} adım")

    rng = np.random.default_rng(327)
    kaynak, adam, basla, ort = yiginlar(boy, rng), t.Adam(model.w), time.time(), None
    pathlib.Path(a.cikti).parent.mkdir(exist_ok=True)

    def hata_fonk(m, parca):
        satir, T, toplam = parca
        return t.capraz_entropi(m.ileri(harf[satir, :T - 1].astype(np.int64)), harf[satir, 1:T].astype(np.int64),
                                onem[satir, 1:T], toplam)

    with concurrent.futures.ThreadPoolExecutor(a.is_parcacigi) as havuz:
        for adim in range(1, a.adim + 1):
            hiz = a.hiz * min(1, adim / 200) * (0.03 + 0.97 * 0.5 * (1 + np.cos(np.pi * adim / a.adim)))
            y = next(kaynak)
            T, toplam = int(boy[y].max()), onem[y].sum()
            parcalar = [(p, T, toplam) for p in np.array_split(y, a.is_parcacigi)]
            hata = t.paralel_turev(havuz, model, hata_fonk, parcalar)
            adam.adim(hiz)
            ort = hata if ort is None else 0.98 * ort + 0.02 * hata
            if adim % 100 == 0:
                print(f"adım {adim:5d}  hata {ort:.4f}  süre {time.time() - basla:.0f} sn")
            if adim % 500 == 0 or adim == a.adim:
                model.kaydet(a.cikti)
                print(f"   görmediği yazılarda doğru: %{100 * basari(model, kucuk_sinama):.1f}")
    print(f"kaydedildi: {a.cikti}")


if __name__ == "__main__":
    main()
