"""dil_modeli.py - Harf harf çalışan küçük Türkçe dil modeli (transformer).

Mimari, hocanın örnek gösterdiği stories260K ile aynı ailedendir (Llama / llama2.c): RMSNorm, RoPE
konum bilgisi, çok başlı dikkat, SwiGLU ileri besleme. Hazır ağırlık KULLANILMAZ; ağırlıklar rastgele
sayılarla başlar ve dil_egit.py içinde bizim ürettiğimiz Türkçe veriyle öğrenilir.

Model tek bir şey yapar: o ana kadarki harflere bakıp sıradaki harfi tahmin eder. "on iki=" verilince
sıradaki harfler için "1", "1", "0", "0" ve satır sonu demesi, çevirinin kendisidir.
"""
import json

import numpy as np

import turev as t

AYAR = {"harf": 47, "boyut": 64, "katman": 5, "bas": 4, "gizli": 172, "baglam": 64}


class DilModeli:
    def __init__(self, ayar=AYAR, tohum=0):
        self.ayar = dict(ayar)
        rng = np.random.default_rng(tohum)
        d, h, L = ayar["boyut"], ayar["gizli"], ayar["katman"]

        def rastgele(n, m, olcek=0.02):
            return t.Dizi(rng.normal(0, olcek, (n, m)).astype(np.float32))
        cikis = 0.02 / np.sqrt(2 * L)
        self.w = {"gomme": rastgele(ayar["harf"], d)}
        for k in range(L):
            self.w |= {f"{k}.norm1": t.Dizi(np.ones(d, np.float32)),
                       f"{k}.q": rastgele(d, d), f"{k}.k": rastgele(d, d), f"{k}.v": rastgele(d, d),
                       f"{k}.o": rastgele(d, d, cikis),
                       f"{k}.norm2": t.Dizi(np.ones(d, np.float32)),
                       f"{k}.w1": rastgele(d, h), f"{k}.w3": rastgele(d, h),
                       f"{k}.w2": rastgele(h, d, cikis)}
        self.w["norm"] = t.Dizi(np.ones(d, np.float32))
        self.cos, self.sin = t.konum_tablosu(ayar["baglam"], d // ayar["bas"])

    def ileri(self, x):
        """x: (B, T) harf numaraları -> (B, T, harf) sıradaki harf için puanlar."""
        w, bas, T = self.w, self.ayar["bas"], x.shape[1]
        cos, sin = self.cos[:T], self.sin[:T]
        maske = np.triu(np.full((T, T), -np.inf, np.float32), 1)  # ileriye bakmak yasak
        h = t.sec(w["gomme"], x)
        for k in range(self.ayar["katman"]):
            n = t.rms_norm(h, w[f"{k}.norm1"])
            q, a, v = (t.baslara_bol(n @ w[f"{k}.{ad}"], bas) for ad in "qkv")
            y = t.dikkat(t.konumla(q, cos, sin), t.konumla(a, cos, sin), v, maske)
            h = h + t.baslari_birlestir(y) @ w[f"{k}.o"]
            n = t.rms_norm(h, w[f"{k}.norm2"])
            h = h + (t.silu(n @ w[f"{k}.w1"]) * (n @ w[f"{k}.w3"])) @ w[f"{k}.w2"]
        return t.rms_norm(h, w["norm"]) @ t.devrik(w["gomme"])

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

    def cevapla(self, istemler, en_cok=9):
        """Birden çok istemi ("...=") birlikte tamamlar; her adımda en olası harfi ekler."""
        import harfler
        diziler = [harfler.kodla("\n" + i) for i in istemler]
        bitti = [False] * len(diziler)
        ilk = [len(d) for d in diziler]
        for _ in range(en_cok):
            T = max(map(len, diziler))
            x = np.zeros((len(diziler), T), np.int64)
            for i, d in enumerate(diziler):
                x[i, :len(d)] = d
            z = self.ileri(x).v
            for i, d in enumerate(diziler):
                if not bitti[i]:
                    d.append(int(z[i, len(d) - 1].argmax()))
                    bitti[i] = d[-1] == harfler.SATIR or len(d) >= self.ayar["baglam"]
            if all(bitti):
                break
        return [harfler.cevap_ayikla(harfler.coz(d[n:])) for d, n in zip(diziler, ilk)]
