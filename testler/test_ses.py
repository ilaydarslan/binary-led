#!/usr/bin/env python3
"""Karttaki ses tanıma kodunu bilgisayarda sınar.   python testler/test_ses.py

  1. Aynı kayıtlarda C++ ile Python aynı harfleri ve aynı puanları veriyor mu?
  2. Kesintisiz, gürültülü bir ses akışında sayıları tek tek yakalayıp doğru ikiliğe çeviriyor mu?
"""
import pathlib
import subprocess
import sys

import numpy as np

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KOK / "egitim"), str(KOK / "araclar")]
import bilgisayar_derle  # noqa: E402
import nicemle  # noqa: E402
import ses_ozellik  # noqa: E402
import ses_veri  # noqa: E402
import veri  # noqa: E402
from ses_modeli import SesModeli, coz  # noqa: E402


def pcm(s):
    return np.clip(np.rint(s * 32768), -32768, 32767).astype(np.int16)


def esitlik(program, int8, r):
    """Kayıtları (yarısına gürültü ekleyerek) iki koda da verir."""
    yollar = sorted((KOK / "veri" / "ses").glob("*.wav"))
    kayitlar = []
    for i in r.choice(len(yollar), 150, replace=False):
        s = ses_ozellik.wav_oku(yollar[i])[:int(2.5 * 16000)]
        if i % 2:
            s = s * 0.1 + ses_veri.gurultu(len(s), r, []) * 0.003
        kayitlar.append(pcm(s))
    girdi = b"".join(np.int32(len(k)).tobytes() + k.tobytes() for k in kayitlar)
    cikti = subprocess.run([str(program), "--kayit"], input=girdi, capture_output=True, check=True).stdout
    satirlar = cikti.decode("utf-8").replace("\r", "").split("\n")[:len(kayitlar)]
    farkli, en_buyuk, basabas = 0, 0.0, 0
    for k, satir in zip(kayitlar, satirlar):
        yazi, *puan = satir.split("\t")
        z = int8.ileri(ses_ozellik.olcekle(ses_ozellik.log_mel(k.astype(np.float32) / 32768))[None]).v[0]
        fark = float(np.abs(np.array(puan, float).reshape(z.shape) - z).max())
        en_buyuk = max(en_buyuk, fark)
        if yazi != coz(z):
            ikinci, birinci = np.sort(z, -1)[:, -2:].T
            if (birinci - ikinci).min() < 2 * fark:  # iki harfin puanı neredeyse eşit: yuvarlama seçimi değiştirir
                basabas += 1
            else:
                farkli += 1
                print(f"  FARKLI: C++ {yazi!r}, Python {coz(z)!r}")
    print(f"eşitlik: {len(kayitlar)} kayıt, {farkli} farklı yazı ({basabas} tanesinde iki harf başa baş), "
          f"puanlardaki en büyük fark {en_buyuk:.4f}")
    return farkli == 0 and en_buyuk < 0.3


def uzun_ses(r, sesler, snr, adet):
    """Sayıları aralarında boşlukla tek uzun kayda dizer: (örnekler, [(başı, sonu, sayı)])."""
    kayitlar = list(ses_veri.kayitlari_oku(sesler).values())
    parcalar, beklenen, yer = [np.zeros(16000)], [], 16000
    for i in range(adet):
        n = i % 16 if i < 32 else int(r.integers(16, 100))
        s = kayitlar[i % len(kayitlar)][veri.yaziyla(n)]
        s = s[r.integers(len(s))]
        s = s / np.sqrt((s ** 2).mean()) * r.uniform(0.02, 0.06)
        ara = np.zeros(int(r.uniform(0.9, 1.6) * 16000))
        beklenen.append((yer / 16000, (yer + len(s)) / 16000, n))
        parcalar += [s, ara]
        yer += len(s) + len(ara)
    ses = np.concatenate(parcalar)
    return pcm(ses + ses_veri.gurultu(len(ses), r, []) * 0.04 * 10 ** (-snr / 20)), beklenen


def dinlet(program, ses):
    """Kart kodunun bilgisayarda duydukları: [(bittiği an, harfler, cevap)]"""
    cikti = subprocess.run([str(program), "--akis"], input=ses.tobytes(), capture_output=True, check=True).stdout
    return [s.split("\t") for s in cikti.decode("utf-8").replace("\r", "").splitlines()]


def akis(program, r, sesler, snr, adet=48):
    ses, beklenen = uzun_ses(r, sesler, snr, adet)
    duyulan = dinlet(program, ses)
    dogru = kucuk = 0
    for bas, son, n in beklenen:
        cevap = [c for z, _, c in duyulan if bas < float(z) < son + 0.9]
        dogru += cevap == [veri.ikilik(n)]
        kucuk += n < 16 and cevap == [veri.ikilik(n)]
    print(f"akış, {'+'.join(sesler)}, gürültü {-snr} dB: 0-15 {kucuk}/32, hepsi {dogru}/{adet}, "
          f"{len(duyulan)} kez cevap verdi")
    return dogru / adet


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    for yol, icerik in nicemle.dosyalar().items():
        if yol.read_text(encoding="utf-8") != icerik:
            sys.exit(f"{yol.name} eski: önce python egitim/nicemle.py")
    int8 = nicemle.Int8Ses(SesModeli.yukle(nicemle.MODELLER / "ses_modeli.npz"))
    program = bilgisayar_derle.derle("ses_dene", [*bilgisayar_derle.DIL, *bilgisayar_derle.SES[1:]])
    r = np.random.default_rng(12)
    tamam = esitlik(program, int8, r)
    tamam &= akis(program, r, ["Tolga"], 25) > 0.85
    akis(program, r, ["Tolga"], 12)
    akis(program, r, ["David", "Zira", "Mark"], 25)
    # Yalnızca gürültü: 60 saniyede hiç sayı duymamalı
    print(f"60 saniye boş gürültü: {len(dinlet(program, pcm(ses_veri.gurultu(60 * 16000, r, []) * 0.02)))} yanlış alarm")
    sys.exit(not tamam)


if __name__ == "__main__":
    main()
