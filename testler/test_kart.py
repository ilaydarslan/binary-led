#!/usr/bin/env python3
"""Gerçek kart, bilgisayardaki modelle aynı cevapları veriyor mu? Kart USB ile takılı olmalı.

  python testler/test_kart.py [adet]     elle yazılmış sınama + 0-15 (adet: en çok kaç yazı, boşsa hepsi)
"""
import pathlib
import re
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KOK / "egitim"), str(KOK / "araclar")]
import harfler  # noqa: E402
import kart  # noqa: E402
import nicemle  # noqa: E402
import veri  # noqa: E402
from dil_modeli import DilModeli  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ornekler = [(veri.yaziyla(n), veri.ikilik(n)) for n in range(16)] + veri.elle_yazilmis()
    ornekler = ornekler[:int(sys.argv[1]) if len(sys.argv) > 1 else None]
    int8 = nicemle.Int8Model(DilModeli.yukle(KOK / "modeller" / "dil_modeli.npz"))
    beklenen = int8.cevapla([harfler.sadelestir(y) + "=" for y, _ in ornekler])
    k = kart.Kart()
    print(k.sor("/bilgi"))
    farkli = dogru = 0
    sureler = []
    for (yazi, cevap), b in zip(ornekler, beklenen):
        satir = k.sor(yazi, 8) or ""
        m = re.match(r"(.*) -> ([01?]+).*\[(\d+) ms\]$", satir)
        kart_cevabi = m.group(2) if m and m.group(1) == yazi else None
        if kart_cevabi != b:
            farkli += 1
            print(f"  FARKLI  {yazi!r}: kart {satir!r}, bilgisayar {b!r}")
        dogru += kart_cevabi == cevap
        if m:
            sureler.append((int(m.group(3)), len(harfler.sadelestir(yazi))))
    harf_ms = sum(s for s, _ in sureler) / sum(n + 2 for _, n in sureler)
    print(f"{len(ornekler)} yazı: {farkli} tanesinde kart ile bilgisayar farklı; kartın doğru cevabı {dogru}/{len(ornekler)}")
    print(f"süre: ortalama {sum(s for s, _ in sureler) / len(sureler):.0f} ms, en uzun {max(s for s, _ in sureler)} ms, "
          f"girdi harfi başına yaklaşık {harf_ms:.0f} ms")
    sys.exit(farkli > 0)


if __name__ == "__main__":
    main()
