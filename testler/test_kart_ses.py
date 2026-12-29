#!/usr/bin/env python3
"""Ses tanımayı gerçek kartta, mikrofon olmadan sınar.   python testler/test_kart_ses.py [sayı adedi]

Bilgisayar, sayıların okunduğu uzun bir ses kaydını USB'den yollar; kart bunu mikrofondan geliyormuş gibi
dinler. Kartın duydukları, aynı kodun bilgisayardaki sonucuyla karşılaştırılır.
Kartta mikrofonlu sürüm yüklü olmalı: python araclar/yukle.py 2
"""
import re
import sys
import threading
import time

import numpy as np
import test_ses
from test_ses import bilgisayar_derle, ses_veri, veri

import kart


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    adet = int(sys.argv[1]) if len(sys.argv) > 1 else 32
    program = bilgisayar_derle.derle("ses_dene", [*bilgisayar_derle.DIL, *bilgisayar_derle.SES[1:]])
    ses, beklenen = test_ses.uzun_ses(np.random.default_rng(21), ses_veri.SESLER, 25, adet)
    bilgisayar = [(h, c) for _, h, c in test_ses.dinlet(program, ses)]
    k = kart.Kart()
    print(k.sor("/bilgi"))
    k.yaz(f"/dinlet {len(ses)}")
    basla = time.time()
    threading.Thread(target=k.s.write, args=(ses.tobytes(),), daemon=True).start()
    duyulan = []
    while True:
        satir = k.oku(20)
        if satir is None:
            sys.exit("Kart yanıt vermedi.")
        if satir.startswith("DİNLETME"):
            break
        m = re.match(r"(.*) -> ([01?]+)", satir)
        if m:
            duyulan.append(m.groups())
    sure = time.time() - basla
    farkli = sum(a != b for a, b in zip(duyulan, bilgisayar)) + abs(len(duyulan) - len(bilgisayar))
    sayilar = [veri.ikilik(n) for _, _, n in beklenen]
    dogru = sum(a == b for (_, a), b in zip(duyulan, sayilar)) if len(duyulan) == len(sayilar) else "?"
    print(f"{adet} sayı söylendi, kart {len(duyulan)} söz duydu, {dogru} tanesi doğru; "
          f"{farkli} tanesinde kart ile bilgisayar farklı")
    print(f"{len(ses) / 16000:.0f} saniyelik ses {sure:.1f} saniyede işlendi")
    sys.exit(farkli > 1)


if __name__ == "__main__":
    main()
