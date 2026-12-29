#!/usr/bin/env python3
"""yukle.py - Programı Pico 2'ye yükler ve çalıştığını denetler.

  python araclar/yukle.py       mikrofonsuz sürüm (dist/1_yazidan_led.uf2)
  python araclar/yukle.py 2     mikrofonlu sürüm (dist/2_mikrofondan_led.uf2)

Kartta programımız zaten çalışıyorsa düğmeye basmak gerekmez. İlk yüklemede: komutu verin, karttaki
BOOTSEL düğmesine basılı tutup USB kablosunu takın, bırakın.
Üstünde gümüş renkli metal kutu olan kartı TAKMAYIN; o arkadaşınızın Pico 2 W'sidir.
"""
import shutil
import sys

import kart
from derle import KOK, SURUM


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    dosya = KOK / "dist" / f"{SURUM[sys.argv[1] if len(sys.argv) > 1 else '1'][0]}.uf2"
    if not dosya.is_file():
        sys.exit(f"{dosya.name} yok: önce python araclar/derle.py")
    if kart.seri_kapi() and not kart.boot_surucusu():
        print("Çalışan kart bulundu, yükleme moduna alınıyor (düğmeye basmak gerekmez)...")
        kart.yukleme_moduna_al(kart.seri_kapi())
    else:
        print("Kart bekleniyor: BOOTSEL düğmesine basılı tutup USB'yi takın...")
    surucu = kart.bekle(kart.boot_surucusu, 600)
    if not surucu:
        sys.exit("Kart takılmadı.")
    print(f"{surucu} bulundu, {dosya.name} yükleniyor...")
    shutil.copyfile(dosya, surucu / dosya.name)
    kart.bekle(lambda: not surucu.exists(), 10)  # kart yeniden başlıyor
    if not kart.bekle(kart.seri_kapi, 20):
        sys.exit("Program yüklendi ama kart görünmedi. USB'yi çıkarıp (düğmeye basmadan) yeniden takın.")
    k = kart.Kart()
    print(f"{k.kapi}: {k.sor('/bilgi')}")
    print(f"deneme: {k.sor('on iki')}")


if __name__ == "__main__":
    main()
