#!/usr/bin/env python3
"""nicemle.py - Eğitilmiş modelleri int8'e nicemler ve karta gömülecek C dizilerine çevirir.

Nicemleme: her ağırlık 4 baytlık ondalıklı sayı yerine 1 baytlık tam sayı (-127..127) olarak saklanır.
Matrisin her satırının en büyük sayısı 127'ye denk gelir; satır başına bir "ölçek" sayısı tutulur:
gerçek ağırlık = int8 * ölçek. Model 4 kat küçülür (1 MB -> 250 KB), çarpmalar tam sayıyla yapılır.

Int8Model ve Int8Ses, karttaki dil_modeli.cpp ve ses_modeli.cpp'nin Python'daki eşidir; aynı cevabı
verdikleri testler/test_esitlik.py ve testler/test_ses.py ile denetlenir.

  python egitim/nicemle.py      modeller/*.npz -> firmware/binary_led/src/*_agirliklari.cpp
"""
import pathlib
import sys

import numpy as np

import harfler
import turev as t
from dil_modeli import DilModeli
from ses_modeli import SesModeli

KOK = pathlib.Path(__file__).resolve().parent.parent
MODELLER, KAYNAK = KOK / "modeller", KOK / "firmware" / "binary_led" / "src"


def nicemle_matris(w):
    """w: (çıkış, giriş). Satır başına bir ölçek."""
    olcek = np.maximum(np.abs(w).max(1), 1e-12).astype(np.float32) / np.float32(127)
    return np.rint(w / olcek[:, None]).astype(np.int8), olcek


def nicemle_vektor(x):
    """Çalışırken üretilen vektör de aynı yolla int8 yapılır (matris.cpp, nicemle)."""
    enb = np.abs(x).max(-1, keepdims=True)
    enb = np.where(enb == 0, np.float32(1), enb)
    s = x * (np.float32(127) / enb)
    return np.trunc(s + np.copysign(np.float32(0.5), s)), enb / np.float32(127)


def rms(x, kazanc):
    return x * (1 / np.sqrt((x * x).mean(-1, keepdims=True) + np.float32(1e-5))) * kazanc


class Int8Model:
    """Harfleri tek tek işler; geçmiş harflerin k ve v vektörlerini saklar (KV önbelleği)."""

    def __init__(self, model):
        self.ayar, self.cos, self.sin = model.ayar, model.cos, model.sin
        self.norm = {a: d.v for a, d in model.w.items() if d.v.ndim == 1}
        self.m = {a: nicemle_matris(d.v if a == "gomme" else d.v.T) for a, d in model.w.items() if d.v.ndim == 2}

    def carp(self, ad, x):
        w, olcek = self.m[ad]
        q, s = nicemle_vektor(x)
        return (q @ w.T.astype(np.float32)) * (olcek * s)  # toplam < 2^24: float32 burada tam sonuç verir

    def dondur(self, z, p):
        y, c, s = np.empty_like(z), self.cos[p], self.sin[p]
        y[..., 0::2] = z[..., 0::2] * c - z[..., 1::2] * s
        y[..., 1::2] = z[..., 1::2] * c + z[..., 0::2] * s
        return y

    def basla(self, B):
        a = self.ayar
        boy = (a["katman"], B, a["bas"], a["baglam"], a["boyut"] // a["bas"])
        self.kk, self.vv = np.zeros(boy, np.float32), np.zeros(boy, np.float32)

    def ilerle(self, harf, p):
        """p. konumdaki harfleri (B,) işler, sıradaki harfin puanlarını (B, harf) döndürür."""
        a, B = self.ayar, len(harf)
        bas, dh = a["bas"], a["boyut"] // a["bas"]
        w, olcek = self.m["gomme"]
        x = w[harf].astype(np.float32) * olcek[harf][:, None]
        for k in range(a["katman"]):
            n = rms(x, self.norm[f"{k}.norm1"])
            q, kk, v = (self.carp(f"{k}.{ad}", n).reshape(B, bas, dh) for ad in "qkv")
            q = self.dondur(q, p)
            for bellek, z in (self.kk, self.dondur(kk, p)), (self.vv, v):  # önbellekte de int8 durur
                z8, olcek8 = nicemle_vektor(z.reshape(B, -1))
                bellek[k, :, :, p] = (z8 * olcek8).reshape(B, bas, dh)
            s = np.einsum("bhd,bhtd->bht", q, self.kk[k, :, :, :p + 1]) * np.float32(1 / np.sqrt(dh))
            s = np.exp(s - s.max(-1, keepdims=True))
            s /= s.sum(-1, keepdims=True)
            y = np.einsum("bht,bhtd->bhd", s, self.vv[k, :, :, :p + 1])
            x = x + self.carp(f"{k}.o", y.reshape(B, -1))
            n = rms(x, self.norm[f"{k}.norm2"])
            g = self.carp(f"{k}.w1", n)
            x = x + self.carp(f"{k}.w2", g / (1 + np.exp(-g)) * self.carp(f"{k}.w3", n))
        return self.carp("gomme", rms(x, self.norm["norm"]))

    def cevapla(self, istemler, en_cok=9, puanlar=None):
        """["on iki=", ...] -> ["1100", ...]. puanlar listesi verilirse ilk cevap harfinin puanları eklenir."""
        diziler = [harfler.kodla("\n" + i) for i in istemler]
        ilk, bitti = [len(d) for d in diziler], [False] * len(diziler)
        self.basla(len(diziler))
        for p in range(min(self.ayar["baglam"], max(ilk) + en_cok)):
            z = self.ilerle(np.array([d[p] if p < len(d) else 0 for d in diziler]), p)
            for i, d in enumerate(diziler):
                if p == len(d) - 1 and not bitti[i]:
                    if puanlar is not None and len(d) == ilk[i]:
                        puanlar.append((i, z[i].copy()))
                    d.append(int(z[i].argmax()))
                    bitti[i] = d[-1] == harfler.SATIR or len(d) - ilk[i] >= en_cok
            if all(bitti):
                break
        return [harfler.cevap_ayikla(harfler.coz(d[n:])) for d, n in zip(diziler, ilk)]


class Int8Ses:
    """Ses ağı. Ağırlıklar satır başına, ara sonuçlar an başına bir ölçekle int8'dir."""

    def __init__(self, model):
        self.ayar = model.ayar
        self.v = {a: d.v for a, d in model.w.items() if d.v.ndim == 1}
        self.m = {a: nicemle_matris(d.v.T) for a, d in model.w.items() if d.v.ndim == 2}

    def evrisim(self, ad, x, boy, adim=1, genisleme=1):
        w, olcek = self.m[ad]
        return t.pencere(t.Dizi(x), boy, adim, genisleme).v @ (w * olcek[:, None]).T

    def ileri(self, x):
        """x: (B, T, mel) -> (B, T/2, harf)"""
        v = self.v
        h = self.evrisim("giris", np.trunc(x * np.float32(127 / 3) + np.float32(0.5)) * np.float32(3 / 127),
                         self.ayar["ilk"], adim=2) + v["giris_b"]
        for k, g in enumerate(self.ayar["genisleme"]):
            a, olcek = nicemle_vektor(np.maximum(rms(h, v[f"{k}.norm"]) + v[f"{k}.b"], 0))
            h = h + self.evrisim(f"{k}.w", a * olcek, 3, genisleme=g)
        a, olcek = nicemle_vektor(np.maximum(rms(h, v["norm"]), 0))
        return t.Dizi(self.evrisim("cikis", a * olcek, 1) + v["cikis_b"])


# --- C dizisi ---------------------------------------------------------------------------------

def c_sayilari(dizi, bicim, satirda):
    s = [bicim(x) for x in dizi]
    return ",\n".join(",".join(s[i:i + satirda]) for i in range(0, len(s), satirda))


def ondalik(x):
    y = f"{float(x):.9g}"
    return y + ("f" if "." in y or "e" in y else ".0f")


def c_dosyasi(ad, aciklama, baslik, kosul, matrisler, vektorler, bellek=""):
    """Bütün katmanları C++ kodunun okuyacağı sırayla üç diziye dizer: ağırlıklar, ölçekler, vektörler."""
    agirlik = np.concatenate([w.ravel() for w, _ in matrisler])
    olcek, kazanc = np.concatenate([o for _, o in matrisler]), np.concatenate(vektorler)
    return f"""// OTOMATİK ÜRETİLDİ: python egitim/nicemle.py - elle değiştirmeyin.
// {aciklama} ({agirlik.size} bayt).
#include "{baslik}"

static_assert({kosul}, "{baslik} ile eğitilen modelin boyutları farklı");

extern const int8_t {ad}_AGIRLIK[{agirlik.size}]{bellek} = {{
{c_sayilari(agirlik, str, 40)}}};

extern const float {ad}_OLCEK[{olcek.size}] = {{
{c_sayilari(olcek, ondalik, 10)}}};

extern const float {ad}_KAZANC[{kazanc.size}] = {{
{c_sayilari(kazanc, ondalik, 10)}}};
"""


def dil_dosyasi(m):
    a = m.ayar
    sira = ["gomme"] + [f"{k}.{ad}" for k in range(a["katman"]) for ad in ("q", "k", "v", "o", "w1", "w3", "w2")]
    norm = [f"{k}.{ad}" for k in range(a["katman"]) for ad in ("norm1", "norm2")] + ["norm"]
    kosul = " && ".join(f"DIL_{ad.upper()} == {n}" for ad, n in a.items())
    # Dil modeli kart açılırken RAM'e kopyalanır: her harfte bütün ağırlıklar okunur, flash 3 kat yavaştır
    return c_dosyasi("DIL", "Sıfırdan eğitilen Türkçe dil modelinin int8 ağırlıkları", "dil_modeli.h", kosul,
                     [m.m[s] for s in sira], [m.norm[s] for s in norm], " HIZLI_BELLEK")


def ses_dosyasi(m):
    a, katman = m.ayar, range(len(m.ayar["genisleme"]))
    kosul = (f"SES_MEL == {a['mel']} && SES_ILK == {a['ilk']} && SES_KANAL == {a['kanal']} && "
             f"SES_HARF == {a['harf']} && SES_KATMAN == {len(katman)}"
             + "".join(f" && SES_GENISLEME[{k}] == {a['genisleme'][k]}" for k in katman))
    return c_dosyasi("SES", "Sıfırdan eğitilen ses modelinin int8 ağırlıkları", "ses_modeli.h", kosul,
                     [m.m[s] for s in ("giris", *(f"{k}.w" for k in katman), "cikis")],
                     [m.v[s] for s in ("giris_b", *(f"{k}.{ad}" for k in katman for ad in ("norm", "b")), "norm", "cikis_b")])


def dosyalar():
    """{kart kaynağı: olması gereken içerik}. Testler, dosyaların güncel olduğunu bununla denetler."""
    return {KAYNAK / "dil_agirliklari.cpp": dil_dosyasi(Int8Model(DilModeli.yukle(MODELLER / "dil_modeli.npz"))),
            KAYNAK / "ses_agirliklari.cpp": ses_dosyasi(Int8Ses(SesModeli.yukle(MODELLER / "ses_modeli.npz")))}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for yol, icerik in dosyalar().items():
        yol.write_text(icerik, encoding="utf-8", newline="\n")
        print(yol.relative_to(KOK), "-", icerik.splitlines()[1][3:])


if __name__ == "__main__":
    main()
