"""ses_modeli.py - Sesi harflere çeviren küçük ağ (zaman ekseninde evrişim + CTC).

Girdi: ses_ozellik.py'nin ürettiği (kare, 32) spektrogram, 10 ms'de bir kare.
Çıktı: her 20 ms için 29 Türkçe harfin ve "boş"un (_) puanı. Art arda gelen aynı harfler teklenir,
boşlar atılır:   o o _ n n _ i i _ k k i i   ->   "oniki"
Ağ sözcük listesi bilmez, duyduğu harfleri yazar. Yanlış duyulan harfleri dil modeli düzeltir.
Ağırlıklar rastgele başlar, ses_egit.py ile sıfırdan eğitilir.
"""
import json

import numpy as np

import turev as t
from ses_ozellik import MEL

HARFLER = "_abcçdefgğhıijklmnoöprsştuüvyz"  # 0: boş
AYAR = {"mel": MEL, "ilk": 5, "kanal": 96, "genisleme": [1, 2, 4, 1, 2, 4], "harf": len(HARFLER)}


def hedef(yazi):
    """"on iki" -> harf numaraları. Boşluk yok sayılır, çift harf teklenir (elli -> eli)."""
    d = [HARFLER.index(h) for h in yazi if h in HARFLER[1:]]
    return [h for i, h in enumerate(d) if i == 0 or h != d[i - 1]]


def coz(puan):
    """(T, harf) puanlar -> yazı."""
    d = puan.argmax(-1)
    return "".join(HARFLER[h] for i, h in enumerate(d) if h and (i == 0 or h != d[i - 1]))


class SesModeli:
    def __init__(self, ayar=AYAR, tohum=0):
        self.ayar = dict(ayar)
        rng = np.random.default_rng(tohum)
        c = ayar["kanal"]

        def rastgele(n, m):
            return t.Dizi(rng.normal(0, 1 / np.sqrt(n), (n, m)).astype(np.float32))

        def sifir(n):
            return t.Dizi(np.zeros(n, np.float32))
        self.w = {"giris": rastgele(ayar["ilk"] * ayar["mel"], c), "giris_b": sifir(c)}
        for k in range(len(ayar["genisleme"])):
            self.w |= {f"{k}.norm": t.Dizi(np.ones(c, np.float32)), f"{k}.b": sifir(c), f"{k}.w": rastgele(3 * c, c)}
        self.w |= {"norm": t.Dizi(np.ones(c, np.float32)), "cikis": rastgele(c, ayar["harf"]),
                   "cikis_b": sifir(ayar["harf"])}

    def ileri(self, x):
        """x: (B, T, mel) -> (B, T/2, harf)"""
        w = self.w
        h = t.pencere(t.Dizi(x), self.ayar["ilk"], adim=2) @ w["giris"] + w["giris_b"]
        for k, g in enumerate(self.ayar["genisleme"]):
            a = t.relu(t.rms_norm(h, w[f"{k}.norm"]) + w[f"{k}.b"])
            h = h + t.pencere(a, 3, genisleme=g) @ w[f"{k}.w"]
        return t.relu(t.rms_norm(h, w["norm"])) @ w["cikis"] + w["cikis_b"]

    def parametre_sayisi(self):
        return sum(d.v.size for d in self.w.values())

    def kaydet(self, yol):
        np.savez(yol, ayar=json.dumps(self.ayar), **{a: d.v for a, d in self.w.items()})

    @classmethod
    def yukle(cls, yol):
        with np.load(yol) as f:
            m = cls(json.loads(str(f["ayar"])))
            for a in m.w:
                m.w[a].v = f[a].astype(np.float32)
        return m
