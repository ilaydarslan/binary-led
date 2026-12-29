#!/usr/bin/env python3
"""ses_egit.py - Sesi harflere çeviren ağı sıfırdan eğitir.

  python egitim/ses_uret.py      (bir kez: bilgisayar sesleri)
  python araclar/ses_kaydet.py   (isteğe bağlı ama önemli: grubun kendi sesleri -> kayitlar/)
  python egitim/ses_egit.py      -> modeller/ses_modeli.npz

kayitlar/ klasöründe ses varsa eğitim örneklerinin yarısı oradan gelir.
"""
import argparse
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import concurrent.futures  # noqa: E402
import pathlib  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

import ses_veri  # noqa: E402
import turev as t  # noqa: E402
from ses_modeli import HARFLER, SesModeli, coz  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
YIGIN = 64


def harf_hatasi(a, b):
    """İki yazı arasındaki en az harf değişikliği (Levenshtein)."""
    o = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        n = [i]
        for j, y in enumerate(b, 1):
            n.append(min(o[j] + 1, n[-1] + 1, o[j - 1] + (x != y)))
        o = n
    return o[-1]


def dogruluk(model, ornekler):
    """(tamamı doğru yazılan oranı, harf hata oranı)"""
    dogru = hata = harf = 0
    ornekler = sorted(ornekler, key=lambda o: len(o[0]))
    for i in range(0, len(ornekler), 100):
        x, hedefler = ses_veri.yigin(ornekler[i:i + 100])
        for z, h in zip(model.ileri(x).v, hedefler):
            d, c = "".join(HARFLER[k] for k in h), coz(z)
            dogru, hata, harf = dogru + (d == c), hata + harf_hatasi(d, c), harf + len(d)
    return dogru / len(ornekler), hata / harf


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adim", type=int, default=6000)
    ap.add_argument("--havuz", type=int, default=32000)
    ap.add_argument("--hiz", type=float, default=3e-3)
    ap.add_argument("--haric", default="", help="eğitime katılmayacak ses (hiç duymadığı sesle sınamak için)")
    ap.add_argument("--cikti", default=str(KOK / "modeller" / "ses_modeli.npz"))
    a = ap.parse_args()
    basla = time.time()
    sesler = [s for s in ses_veri.SESLER if s not in a.haric]
    insan = any(ses_veri.KAYITLAR.glob("*.wav"))
    havuz = ses_veri.havuz_uret(a.havuz, sesler, "egitim" if insan else None)
    sinama = {"bilgisayar sesleri": ses_veri.havuz_uret(400, sesler, tohum=77)}
    if a.haric:
        sinama[f"hiç duymadığı ses ({a.haric})"] = ses_veri.havuz_uret(400, a.haric.split(","), tohum=78)
    if insan:
        sinama["grubun sesi (eğitimde kullanılmayan kayıtlar)"] = ses_veri.havuz_uret(400, [], "sinama", tohum=79)
    print(f"{len(havuz)} örnek hazır ({time.time() - basla:.0f} sn), insan kaydı: {'var' if insan else 'yok'}")

    model, r = SesModeli(tohum=327), np.random.default_rng(327)
    print(f"{model.parametre_sayisi()} parametre")
    adam, basla, ort = t.Adam(model.w), time.time(), None
    boy = np.array([len(m) for m, _ in havuz])

    def yiginlar():
        while True:
            sira = r.permutation(len(havuz))
            for i in range(0, len(sira) - YIGIN * 20 + 1, YIGIN * 20):
                blok = sira[i:i + YIGIN * 20]
                yield from blok[np.argsort(boy[blok])].reshape(20, YIGIN)[r.permutation(20)]

    def hata_fonk(m, parca):
        x, h = parca
        return t.ctc(m.ileri(x), h, YIGIN)

    kaynak = yiginlar()
    pathlib.Path(a.cikti).parent.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as is_havuzu:
        for adim in range(1, a.adim + 1):
            hiz = a.hiz * min(1, adim / 200) * (0.02 + 0.98 * 0.5 * (1 + np.cos(np.pi * adim / a.adim)))
            x, h = ses_veri.yigin([havuz[i] for i in next(kaynak)], r)
            parcalar = [(x[i::4], h[i::4]) for i in range(4)]
            hata = t.paralel_turev(is_havuzu, model, hata_fonk, parcalar)
            adam.adim(hiz)
            ort = hata if ort is None else 0.98 * ort + 0.02 * hata
            if adim % 200 == 0:
                print(f"adım {adim:5d}  hata {ort:.3f}  süre {time.time() - basla:.0f} sn")
            if adim % 1000 == 0 or adim == a.adim:
                model.kaydet(a.cikti)
                for ad, l in sinama.items():
                    d, hh = dogruluk(model, l)
                    print(f"   {ad}: tamamı doğru %{100 * d:.1f}, harf hatası %{100 * hh:.1f}")
    print(f"kaydedildi: {a.cikti}")


if __name__ == "__main__":
    main()
