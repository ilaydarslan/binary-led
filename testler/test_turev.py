"""Türev motorunu sınar: hesapladığı her türevi, ağırlığı azıcık oynatıp ölçülen türevle karşılaştırır.

  python testler/test_turev.py
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "egitim"))
import turev as t  # noqa: E402
from dil_modeli import DilModeli  # noqa: E402
from ses_modeli import SesModeli  # noqa: E402

rng = np.random.default_rng(0)


def karsilastir(ad, hata_fonk, diziler, adim=1e-5, esik=1e-6):
    """hata_fonk() -> Dizi (tek sayı). diziler: türevi denetlenecek Dizi'ler (float64)."""
    for d in diziler.values():
        d.g = None
    hata_fonk().geriye()
    en_kotu = 0.0
    for dizi_adi, d in diziler.items():
        for _ in range(6):
            i = tuple(rng.integers(0, n) for n in d.v.shape)
            eski = d.v[i]
            d.v[i] = eski + adim
            arti = float(hata_fonk().v)
            d.v[i] = eski - adim
            eksi = float(hata_fonk().v)
            d.v[i] = eski
            olculen, bulunan = (arti - eksi) / (2 * adim), float(d.g[i])
            fark = abs(olculen - bulunan) / max(1e-4, abs(olculen) + abs(bulunan))
            en_kotu = max(en_kotu, fark)
            assert fark < esik * 1e3, f"{ad}/{dizi_adi}{i}: ölçülen {olculen:.6g}, bulunan {bulunan:.6g}"
    print(f"  tamam  {ad} (en büyük bağıl fark {en_kotu:.1e})")


def dil_modeli_turevi():
    m = DilModeli({"harf": 11, "boyut": 8, "katman": 2, "bas": 2, "gizli": 12, "baglam": 9}, tohum=1)
    for d in m.w.values():
        d.v = d.v.astype(np.float64) * (1 if d.v.ndim == 1 else 10)
    x, y = rng.integers(0, 11, (3, 9)), rng.integers(0, 11, (3, 9))
    agirlik = rng.random((3, 9))
    karsilastir("dil modelinin tamamı", lambda: t.capraz_entropi(m.ileri(x), y, agirlik), m.w)


def ses_modeli_turevi():
    m = SesModeli({"mel": 4, "ilk": 5, "kanal": 6, "genisleme": [1, 2], "harf": 5}, tohum=2)
    for d in m.w.values():
        d.v = d.v.astype(np.float64)
    x = rng.normal(size=(3, 23, 4))
    karsilastir("ses modelinin tamamı (CTC ile)", lambda: t.ctc(m.ileri(x), [[1, 2, 2], [3], []]), m.w)


def ctc_kaba_kuvvet():
    """Kısa bir örnekte bütün hizalamaları tek tek sayıp CTC sonucuyla karşılaştırır."""
    import itertools
    z = rng.normal(size=(1, 5, 3))
    p, hedef, toplam = t.softmax(z)[0], [1, 2], 0.0
    for yol in itertools.product(range(3), repeat=5):
        if [h for h, _ in itertools.groupby(yol) if h] == hedef:
            toplam += np.prod([p[a, h] for a, h in enumerate(yol)])
    fark = abs(float(t.ctc(t.Dizi(z), [hedef]).v) + np.log(toplam))
    assert fark < 1e-9, fark
    print(f"  tamam  CTC, kaba kuvvetle aynı (fark {fark:.0e})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    dil_modeli_turevi()
    ses_modeli_turevi()
    ctc_kaba_kuvvet()
