#!/usr/bin/env python3
"""ses_kaydet.py - Grubun kendi sesini kaydeder; ses modeli bu kayıtlarla eğitilince çok daha iyi tanır.

  python araclar/ses_kaydet.py           bilgisayarın mikrofonuyla
  python araclar/ses_kaydet.py --kart    karta bağlı INMP441 ile (kartta mikrofonlu sürüm yüklü olmalı)

Ekrana gelen sözcüğü normal sesinizle söyleyin; gerisi kendiliğinden ilerler. Bir tur 2-3 dakika.
Duyulmayan ya da yarım kalan sözcük yeniden sorulur. Yanlış söylerseniz boşluk tuşuna basın.
Kayıtlar yalnızca bu bilgisayarda, kayitlar/ klasöründe durur; git deposuna girmez.
"""
import argparse
import ctypes
import msvcrt
import pathlib
import random
import re
import sys
import time
import wave

import numpy as np

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "egitim"))
import kart  # noqa: E402
import veri  # noqa: E402
from ses_ozellik import log_mel  # noqa: E402

KLASOR = KOK / "kayitlar"
HIZ, SURE = 16000, 2.2
DIGER = ["merhaba", "tamam", "evet", "hayır", "lamba", "teşekkürler", "ona", "ikiz", "bitir", "yedek", "altın", "sekme"]


class BilgisayarMikrofonu:
    """Windows'un kendi ses kaydedicisi (MCI); ek kütüphane gerektirmez."""

    def _mci(self, komut):
        yanit = ctypes.create_unicode_buffer(256)
        hata = ctypes.windll.winmm.mciSendStringW(komut, yanit, 256, None)
        if hata:
            ctypes.windll.winmm.mciGetErrorStringW(hata, yanit, 256)
            raise SystemExit(f"Mikrofon açılamadı: {yanit.value}\nAyarlar > Gizlilik ve güvenlik > Mikrofon izinlerine bakın.")

    def kaydet(self, saniye, basladi):
        gecici = KLASOR / "gecici.wav"
        self._mci("open new type waveaudio alias kayit")
        try:
            self._mci(f"set kayit bitspersample 16 channels 1 samplespersec {HIZ} bytespersec {2 * HIZ} alignment 2")
            self._mci("record kayit")
            time.sleep(0.15)
            basladi()
            time.sleep(saniye)
            self._mci("stop kayit")
            self._mci(f'save kayit "{gecici}"')
        finally:
            self._mci("close kayit")
        with wave.open(str(gecici)) as w:
            ses = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        gecici.unlink()
        return ses


class KartMikrofonu:
    """Karttaki INMP441: "/kayit 2" komutuna kart ham ses yollar."""

    def __init__(self):
        self.k = kart.Kart()

    def kaydet(self, saniye, basladi):
        saniye = int(np.ceil(saniye))
        self.k.s.reset_input_buffer()
        self.k.yaz(f"/kayit {saniye}")
        son = time.time() + 3
        while not (baslik := self.k.oku(0.5) or "").startswith("KAYIT "):  # arada duyduğu sözü de yazmış olabilir
            if time.time() > son:
                raise SystemExit("Kart kayıt yapamadı. Mikrofonlu sürümü yükleyin: python araclar/yukle.py 2")
        basladi()
        veri_, son = b"", time.time() + saniye + 2
        while len(veri_) < 2 * int(baslik.split()[1]) and time.time() < son:
            veri_ += self.k.s.read(4096)
        return np.frombuffer(veri_[:len(veri_) // 2 * 2], np.int16)


def liste(r):
    """Bir turda söylenecekler: 0-15 iki kez, onluklar, birkaç büyük sayı, sayı olmayan sözcükler."""
    s = [veri.yaziyla(n) for n in range(16)] * 2 + [veri.yaziyla(n) for n in range(20, 100, 10)]
    s += [veri.yaziyla(r.randrange(21, 100)) for _ in range(4)] + r.sample(DIGER, 6)
    r.shuffle(s)
    return s


def yaz(yol, ses):
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(HIZ)
        w.writeframes(ses.astype(np.int16).tobytes())


def denetle(ses):
    """Kayıtta eksik olan şey; iyiyse "". Karttaki KonusmaYakala gibi, gürültünün üstüne çıkan bantları sayar."""
    if len(ses) < HIZ or np.ptp(ses.astype(int)) < 4:
        return "mikrofondan ses gelmedi, bir daha:"
    m = log_mel(ses.astype(np.float32) / 32768)
    sesli = (m > np.percentile(m, 20, axis=0) + 3).sum(1) >= 5
    if sesli.sum() < 10:
        return "duyamadım, bir daha:"
    return "sonu kesildi, bir daha:" if sesli[-10:].sum() > 5 else ""


def tusa_basildi():
    """Konuşan kişi "yanlış söyledim" demek için bir tuşa bastı mı?"""
    n = 0
    while msvcrt.kbhit():
        msvcrt.getwch()
        n += 1
    return n > 0


def tur(kisi, mikrofon, sozcukler, klasor=KLASOR):
    klasor.mkdir(exist_ok=True)
    for i, yazi in enumerate(sozcukler, 1):
        for _ in range(4):
            tusa_basildi()  # eski basışları unut
            ses = mikrofon.kaydet(SURE, lambda: print(f"  {i:2d}/{len(sozcukler)}   {yazi}", flush=True))
            sorun = "peki, bir daha:" if tusa_basildi() else denetle(ses)
            if not sorun:
                n = len(list(klasor.glob(f"{kisi}__{yazi.replace(' ', '_')}__*.wav")))
                yaz(klasor / f"{kisi}__{yazi.replace(' ', '_')}__{n}.wav", ses)
                break
            print(f"        {sorun}")
        else:
            if sorun.startswith("mikrofon"):
                raise SystemExit("Mikrofondan ses gelmiyor. Kabloları ya da ses ayarlarını denetleyin.")
            print("        bunu geçiyorum")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kart", action="store_true", help="karta bağlı INMP441 ile kaydet")
    a = ap.parse_args()
    kisi = re.sub(r"[^0-9a-zçğıöşü]", "", input("Kim konuşuyor (kısa ad): ").strip().lower()) or "kisi"
    mikrofon = KartMikrofonu() if a.kart else BilgisayarMikrofonu()
    while True:
        print("Ekrana gelen her sözcüğü bir kez söyleyin. Yanlış söylerseniz boşluk tuşuna basın, yeniden gelir.")
        input("Hazır olunca Enter'a basın: ")
        tur(kisi, mikrofon, liste(random.Random()))
        print(f"Tur bitti. {kisi} için {len(list(KLASOR.glob(f'{kisi}__*.wav')))} kayıt var.")
        if input("Bir tur daha? (e/h): ").strip().lower() != "e":
            break


if __name__ == "__main__":
    main()
