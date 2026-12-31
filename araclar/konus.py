#!/usr/bin/env python3
"""konus.py - Klavyeden yazdığınızı karta gönderir, cevabını gösterir.

  python araclar/konus.py

"on iki" yazıp Enter'a basın. Çıkmak için boş satırda Enter. Kart komutları: /led /uret /cekirdek /mikrofon /ses /bilgi
"""
import os
import sys
import threading

import kart


def dinle(k):
    """Karttan gelen her satırı yazar; kart mikrofondan duyduklarını kendiliğinden de yollar."""
    try:
        while True:
            satir = k.oku(3600)
            if satir:
                print("   " + satir)
    except kart.serial.SerialException:
        print("Kart çıkarıldı. Yeniden taktığınızda bu komutu bir daha çalıştırın.", flush=True)
        os._exit(0)  # ana kısım klavyeyi beklediği için kendiliğinden kapanmaz


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.stdin.reconfigure(encoding="utf-8")
    k = kart.Kart()
    print(f"Kart {k.kapi} kapısında. Bir sayı yazıp Enter'a basın (çıkmak için boş bırakın).")
    threading.Thread(target=dinle, args=(k,), daemon=True).start()
    try:
        while yazi := input().strip():
            k.yaz(yazi)
    except (KeyboardInterrupt, EOFError):
        pass


if __name__ == "__main__":
    main()
