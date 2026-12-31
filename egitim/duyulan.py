#!/usr/bin/env python3
"""duyulan.py - Dil modeline, ses modelinin nasıl yanlış duyduğunu öğretecek satırları üretir.

Ses modeline çeşitlendirilmiş kayıtlar dinletilir, yazdığı harfler doğru cevapla yan yana konur:
    onigi=1100     yirmbeş=11001     merhava=?
Aynı harfler birden çok sayı için çıkmışsa ve hiçbiri ağır basmıyorsa doğru cevap "?" (anlaşılmadı) olur.

  python egitim/duyulan.py                              -> veri/duyulan.txt   (ardından veri.py ve dil_egit.py)
  python egitim/duyulan.py --ses modeller/ses_marksiz.npz   bir konuşmacıyı hiç duymamış modelin yanlışlarıyla
"""
import argparse
import collections
import pathlib
import sys

import nicemle
import ses_veri
from ses_modeli import SesModeli, coz

HEDEF = ses_veri.KOK / "veri" / "duyulan.txt"


def dinle(model, ornekler):
    """[(spektrogram, yazı)] -> [(yazı, duyulan harfler)]"""
    ornekler = sorted(ornekler, key=lambda o: len(o[0]))
    sonuc = []
    for i in range(0, len(ornekler), 100):
        x, _ = ses_veri.yigin(ornekler[i:i + 100])
        sonuc += [(yazi, coz(z)) for (_, yazi), z in zip(ornekler[i:i + 100], model.ileri(x).v)]
    return sonuc


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ses", default=str(nicemle.MODELLER / "ses_modeli.npz"))
    model = nicemle.Int8Ses(SesModeli.yukle(pathlib.Path(ap.parse_args().ses)))
    ornekler = ses_veri.havuz_uret(32000, ses_veri.SESLER, tohum=500)
    if any(ses_veri.KAYITLAR.glob("*.wav")):
        # Grubun kayıtlarında sayı olmayan sözcük az: bilgisayar seslerinin yerine değil, üstüne eklenir.
        # Yoksa dil modeli duyduğu her sözcüğü sayıya benzetmeye başlıyor.
        ornekler += ses_veri.havuz_uret(16000, [], "egitim", tohum=501)
    sayac = collections.defaultdict(collections.Counter)
    for yazi, duyulan in dinle(model, ornekler):
        if duyulan:
            sayac[duyulan][ses_veri.cevap(yazi)] += 1
    satirlar = []
    for duyulan, c in sorted(sayac.items()):
        cevap, adet = c.most_common(1)[0]
        satirlar += [f"{duyulan}={cevap if adet >= 0.6 * c.total() else '?'}"] * c.total()
    HEDEF.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
    print(f"{HEDEF.name}: {len(satirlar)} satır, {len(sayac)} farklı duyuş")


if __name__ == "__main__":
    main()
