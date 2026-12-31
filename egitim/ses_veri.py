"""ses_veri.py - Az sayıdaki kayıttan çok sayıda farklı eğitim örneği türetir.

Aynı kayıt her seferinde başka bir insan, oda ve mikrofonmuş gibi değiştirilir:
  boğaz boyu ve perde (hafif hızlandırma, mel süzgecini esnetme), oda yankısı, mikrofonun tınısı,
  arka plan gürültüsü (uğultu, hışırtı, kalabalık), ses yüksekliği, baştaki ve sondaki sessizlik.
Üretilen spektrogramlar bir kez hazırlanır (havuz), eğitim sırasında ayrıca küçük parçaları silinir.
"""
import concurrent.futures
import pathlib

import numpy as np

import veri
from ses_modeli import hedef
from ses_ozellik import ORNEKLEME, log_mel, mel_suzgeci, olcekle, wav_oku

KOK = pathlib.Path(__file__).resolve().parent.parent
KAYITLAR = KOK / "kayitlar"  # araclar/ses_kaydet.py ile kaydedilen gerçek sesler
SESLER = ("Tolga", "David", "Zira", "Mark")  # egitim/ses_uret.py
SAYILAR = {veri.yaziyla(n): veri.ikilik(n) for n in range(100)}
SAYI_SOZCUKLERI = {s for y in SAYILAR for s in y.split()}
EN_UZUN = int(2.6 * ORNEKLEME)
SUZGECLER = [mel_suzgeci(b) for b in np.linspace(0.86, 1.16, 13)]


def kirp(s):
    """Baştaki ve sondaki sessizliği atar: en sessiz anların 3 katını aşmayan yerler sessizliktir.
    Arada 0,4 saniyeden uzun sessizlik varsa en güçlü parça alınır (gerisi fare sesi ya da nefestir)."""
    n = len(s) // 160
    guc = np.sqrt((s[:n * 160].reshape(n, 160) ** 2).mean(1))
    dolu = np.flatnonzero(guc > max(0.03 * guc.max(), 3 * np.percentile(guc, 10)))
    if not len(dolu):
        return s
    parca = max(np.split(dolu, np.flatnonzero(np.diff(dolu) > 40) + 1), key=lambda p: (guc[p] ** 2).sum())
    return s[max(0, parca[0] - 2) * 160:(parca[-1] + 4) * 160]


def kayitlari_oku(konusmacilar=None, klasor=KOK / "veri" / "ses", sec=lambda n: True):
    """{konuşmacı: {yazı: [ses, ...]}}. Dosya adı: <konuşmacı>__<yazı>__<sıra>.wav; sec(sıra) seçer."""
    k = {}
    for yol in sorted(klasor.glob("*.wav")):
        kisi, yazi, n = yol.stem.split("__")
        if (konusmacilar is None or kisi in konusmacilar) and sec(int(n)):
            k.setdefault(kisi, {}).setdefault(yazi.replace("_", " "), []).append(kirp(wav_oku(yol)))
    return k


def gurultu(n, r, kalabalik):
    """Rastgele türde arka plan sesi, gücü 1."""
    tur = r.integers(5)
    if tur == 4 and kalabalik:  # arkada konuşanlar
        s = np.zeros(n)
        for _ in range(r.integers(3, 7)):
            k = kalabalik[r.integers(len(kalabalik))]
            b = r.integers(-len(k) + 1, n)
            s[max(0, b):b + len(k)] += k[max(0, -b):n - b] * r.uniform(0.3, 1)
    else:  # beyaz, pembe, kahverengi gürültü; bazen şebeke uğultusu
        f = np.fft.rfftfreq(n, 1 / ORNEKLEME)
        renk = np.maximum(f, 30) ** -(0, 0.5, 1, 0.75)[tur % 4]
        s = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * renk, n)
        if tur == 3:
            s = s / s.std() + sum(np.sin(2 * np.pi * 50 * h * np.arange(n) / ORNEKLEME + r.uniform(0, 6)) / h for h in (1, 2, 3, 5))
    return s / (s.std() + 1e-9)


def yanki(s, r):
    """Oda yankısı: giderek sönen rastgele yansımalar."""
    t60 = r.uniform(0.08, 0.45)
    n = int(t60 * ORNEKLEME)
    h = r.normal(size=n) * 10 ** (-3 * np.arange(n) / n) * r.uniform(0.02, 0.12)
    h[0] = 1
    boy = len(s) + n
    return np.fft.irfft(np.fft.rfft(s, boy) * np.fft.rfft(h, boy), boy)[:len(s) + n // 3]


def tini(s, r):
    """Mikrofon ve uzaklık farkı: frekanslara yumuşak, rastgele bir kazanç eğrisi uygular."""
    f = np.fft.rfftfreq(len(s), 1 / ORNEKLEME)
    nokta = np.array([0, 150, 400, 1000, 2500, 5000, 8000])
    db = r.normal(0, 4, len(nokta)) + np.linspace(-1, 1, len(nokta)) * r.normal(0, 4)
    return np.fft.irfft(np.fft.rfft(s) * 10 ** (np.interp(f, nokta, db) / 20), len(s))


def cesitlendir(s, r, kalabalik, snr, insan=False):
    """Bir kaydı rastgele değiştirip log-mel spektrogramını döndürür.
    insan: gerçek kayıt; yarısı kişinin kendi sesine yakın kalır, yarısı başka bir insana dönüştürülür."""
    insan = insan and r.random() < 0.5
    yay = 0.05 if insan else 0.11
    kat = np.clip(np.exp(r.normal(0, yay)), 0.76, 1.3)
    s = np.interp(np.arange(0, len(s) - 1, kat), np.arange(len(s)), s)
    if r.random() < 0.5:
        s = yanki(s, r)
    s = tini(s, r)
    on, arka = r.integers(800, 6500), r.integers(1600, 8500)
    s = np.concatenate([np.zeros(on), s, np.zeros(arka)])[:EN_UZUN]
    guc = np.sqrt((s ** 2).sum() / max(1, len(s) - on - arka)) + 1e-9
    s = s / guc + gurultu(len(s), r, kalabalik) * 10 ** (-r.uniform(*snr) / 20)
    s *= 10 ** (r.uniform(-45, -12) / 20)               # yakın/uzak konuşma
    s = np.rint(np.clip(s, -1, 1) * 32767) / 32768       # 16 bitlik kayıt
    return log_mel(s.astype(np.float32), SUZGECLER[r.integers(3, 10) if insan else r.integers(len(SUZGECLER))])


def cevap(yazi):
    """"lütfen on iki" -> "1100", sayı yoksa "?"."""
    return SAYILAR.get(" ".join(s for s in yazi.split() if s in SAYI_SOZCUKLERI), "?")


def soz_sec(kayit, r):
    """Bir konuşmacının kayıtlarından rastgele bir söz: (yazı, ses). Üçte ikisi sayı, onların yarısı 0-15."""
    def al(y):
        return kayit[y][r.integers(len(kayit[y]))]

    def birlestir(a, b):
        return np.concatenate([a, np.zeros(r.integers(0, 4500)), b * r.uniform(0.6, 1.4)])
    diger = [y for y in kayit if y not in SAYILAR]
    if diger and r.random() < 0.33:
        yazi = diger[r.integers(len(diger))]
        return yazi, al(yazi)
    yazi = veri.yaziyla(int(r.integers(16) if r.random() < 0.55 else r.integers(100)))
    parca = yazi.split()
    if all(p in kayit for p in parca) and (yazi not in kayit or len(parca) == 2 and r.random() < 0.3):
        s = al(parca[0]) if len(parca) == 1 else birlestir(al(parca[0]), al(parca[1]))  # "on ... iki"
    else:
        yazi = yazi if yazi in kayit else next(y for y in kayit if y in SAYILAR)
        s = al(yazi)
    if diger and r.random() < 0.2:  # "lütfen on iki", "on iki yak"
        ek = diger[r.integers(len(diger))]
        cift = [(ek, al(ek)), (yazi, s)][::1 if r.random() < 0.5 else -1]
        uzun = birlestir(cift[0][1], cift[1][1])
        if len(uzun) < EN_UZUN - 3000:
            return f"{cift[0][0]} {cift[1][0]}", uzun
    return yazi, s


def tikirti(r):
    """Konuşma olmayan ses: gürültü, kapı ya da masa tıkırtısı."""
    n = r.integers(4000, 16000)
    s = gurultu(n, r, []) * 1e-3
    for _ in range(r.integers(0, 4)):
        b, u = r.integers(n - 700), r.integers(30, 600)
        s[b:b + u] += r.normal(size=u) * np.exp(-np.arange(u) / u * 5) * r.uniform(0.1, 1)
    return s


def _uret(is_):
    tohum, adet, sesler, insan, snr = is_
    r = np.random.default_rng(tohum)
    kayit = kayitlari_oku(sesler) if sesler else {}
    gercek = kayitlari_oku(klasor=KAYITLAR, sec=lambda n: (n % 4 == 3) == (insan == "sinama")) if insan else {}
    # Tek gerçek Türkçe ses Tolga: diğer bilgisayar seslerinin üç katı kadar seçilir
    kisiler = [(k, 3 if k == "Tolga" else 1, False) for k in kayit]
    kisiler += [(k, sum(a for _, a, _ in kisiler) / len(gercek) or 1, True) for k in gercek]  # örneklerin yarısı gruptan
    oran = np.array([a for _, a, _ in kisiler]) / sum(a for _, a, _ in kisiler)
    kalabalik = [y[0] for k in kayit.values() for ad, y in k.items() if ad not in SAYILAR][:150]
    ornekler = []
    for _ in range(adet):
        kisi, _, gercek_mi = kisiler[r.choice(len(kisiler), p=oran)]
        yazi, s = ("", tikirti(r)) if r.random() < 0.05 else soz_sec((gercek if gercek_mi else kayit)[kisi], r)
        m = olcekle(cesitlendir(s, r, kalabalik, snr, gercek_mi))
        ornekler.append((m.astype(np.float16), yazi))
    return ornekler


def havuz_uret(adet, sesler=("Tolga",), insan=None, snr=(4, 45), tohum=1, surec=4):
    """[(spektrogram, yazı)]: adet tane çeşitlendirilmiş örnek, birkaç işlemde paralel üretilir.

    insan: "egitim" ya da "sinama" ise kayitlar/ klasöründeki gerçek sesler de katılır (dörtte biri sınama için ayrı).
    snr: sesin gürültüden kaç dB yüksek olacağı (en az, en çok)."""
    with concurrent.futures.ProcessPoolExecutor(surec) as h:
        isler = [(tohum * 1000 + i, adet // surec, list(sesler), insan, snr) for i in range(surec)]
        return [o for parca in h.map(_uret, isler) for o in parca]


def yigin(ornekler, r=None):
    """Örnekleri tek tabloya dizer. r verilirse rastgele zaman ve frekans parçalarını siler (SpecAugment)."""
    T = max(len(m) for m, _ in ornekler)
    x = np.zeros((len(ornekler), T, ornekler[0][0].shape[1]), np.float32)
    for i, (m, _) in enumerate(ornekler):
        if r is not None:
            hiz = r.uniform(0.85, 1.2)                   # konuşma hızı: kareler arası ara değer
            yer = np.linspace(0, len(m) - 1, min(T, max(10, int(len(m) * hiz))))
            alt = yer.astype(int)
            pay = (yer - alt)[:, None].astype(np.float32)
            m = m[alt] * (1 - pay) + m[np.minimum(alt + 1, len(m) - 1)] * pay
        x[i, :len(m)] = m
        if r is not None:
            for _ in range(2):
                b, u = r.integers(T), r.integers(0, 7)
                x[i, b:b + u] = 0
                b, u = r.integers(x.shape[2]), r.integers(0, 5)
                x[i, :, b:b + u] = 0
    return x, [hedef(y) for _, y in ornekler]
