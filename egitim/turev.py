"""turev.py - Küçük bir otomatik türev motoru (PyTorch'un yaptığı işin özeti, yalnızca numpy ile).

Bir modeli eğitmek, "şu ağırlığı biraz artırırsam hata ne kadar değişir?" sorusunu her ağırlık için
cevaplamaktır; bu sayıya türev denir. Buradaki her işlem sonucunu hesaplarken, türevin geriye nasıl
dağılacağını bilen küçük bir fonksiyon da saklar. Dizi.geriye() bu fonksiyonları sondan başa çalıştırır.

Doğruluğu testler/test_turev.py içinde sayısal türevle karşılaştırılarak sınanır.
"""
import numpy as np


class Dizi:
    """Türevi izlenen sayı dizisi. v: değerler, g: türev (hatanın bu değerlere göre eğimi)."""
    __slots__ = ("v", "g", "ebeveyn", "geri")

    def __init__(self, v, ebeveyn=(), geri=None):
        self.v, self.g, self.ebeveyn, self.geri = v, None, ebeveyn, geri

    def biriktir(self, g):
        self.g = g if self.g is None else self.g + g

    def geriye(self):
        """Hata değerinden başlayıp bütün ağırlıkların türevini hesaplar."""
        sira, gorulen, yigin = [], set(), [(self, False)]
        while yigin:  # önce ebeveynler: işlemleri yapılış sırasına dizer
            d, bitti = yigin.pop()
            if bitti:
                sira.append(d)
            elif id(d) not in gorulen:
                gorulen.add(id(d))
                yigin.append((d, True))
                yigin.extend((e, False) for e in d.ebeveyn)
        self.g = np.ones_like(self.v)
        for d in reversed(sira):
            if d.geri is not None:
                if d.g is not None:
                    d.geri(d.g)
                d.g = None  # ara sonuçların türevi artık gerekmez, bellek boşalsın

    def __add__(self, o):
        return topla(self, o)

    def __mul__(self, o):
        return carp(self, o)

    def __matmul__(self, o):
        return matris_carp(self, o)


# --- temel işlemler ---------------------------------------------------------------------------

def topla(a, b):
    def geri(g):
        a.biriktir(g)
        b.biriktir(g if b.v.shape == g.shape else g.reshape(-1, *b.v.shape).sum(0))  # b: bias olabilir
    return Dizi(a.v + b.v, (a, b), geri)


def carp(a, b):
    """Aynı boyutlu iki diziyi eleman eleman çarpar."""
    def geri(g):
        a.biriktir(g * b.v)
        b.biriktir(g * a.v)
    return Dizi(a.v * b.v, (a, b), geri)


def matris_carp(x, w):
    """x @ w. x çok boyutlu olabilir, w iki boyutlu bir ağırlık matrisidir."""
    x2 = x.v.reshape(-1, x.v.shape[-1])

    def geri(g):
        g2 = g.reshape(-1, g.shape[-1])
        x.biriktir((g2 @ w.v.T).reshape(x.v.shape))
        w.biriktir(x2.T @ g2)
    return Dizi((x2 @ w.v).reshape(*x.v.shape[:-1], w.v.shape[1]), (x, w), geri)


def devrik(w):
    return Dizi(w.v.T, (w,), lambda g: w.biriktir(g.T))


def sec(e, kimlik):
    """Gömme tablosundan satır seçer: her harf numarası için o harfin vektörü."""
    n = e.v.shape[0]

    def geri(g):
        tek = np.zeros((kimlik.size, n), g.dtype)
        tek[np.arange(kimlik.size), kimlik.ravel()] = 1
        e.biriktir(tek.T @ g.reshape(-1, g.shape[-1]))
    return Dizi(e.v[kimlik], (e,), geri)


def silu(x):
    """Yumuşak açma-kapama: x * sigmoid(x)."""
    s = 1 / (1 + np.exp(-x.v))
    return Dizi(x.v * s, (x,), lambda g: x.biriktir(g * s * (1 + x.v * (1 - s))))


def relu(x):
    acik = x.v > 0
    return Dizi(x.v * acik, (x,), lambda g: x.biriktir(g * acik))


def pencere(x, boy, adim=1, genisleme=1, dolgu=0.0):
    """Zaman ekseninde kayan pencere: her ana komşu anların değerlerini yan yana koyar (evrişim için).

    (B, T, C) -> (B, ceil(T/adim), boy*C). Ardından matris_carp yapılınca tek boyutlu evrişim olur.
    """
    B, T, C = x.v.shape
    yan, n = boy // 2 * genisleme, (T + adim - 1) // adim
    p = np.full((B, T + 2 * yan, C), dolgu, x.v.dtype)
    p[:, yan:yan + T] = x.v
    dilim = [slice(i * genisleme, i * genisleme + (n - 1) * adim + 1, adim) for i in range(boy)]

    def geri(g):
        gp = np.zeros_like(p)
        for i, d in enumerate(dilim):
            gp[:, d] += g[..., i * C:(i + 1) * C]
        x.biriktir(gp[:, yan:yan + T])
    return Dizi(np.concatenate([p[:, d] for d in dilim], -1), (x,), geri)


def rms_norm(x, kazanc, eps=1e-5):
    """Vektörü ortalama büyüklüğü 1 olacak biçimde ölçekler; sayılar katmandan katmana patlamaz."""
    r = 1 / np.sqrt((x.v * x.v).mean(-1, keepdims=True) + eps)
    b = x.v * r

    def geri(g):
        gk = g * kazanc.v
        x.biriktir((gk - b * (gk * b).mean(-1, keepdims=True)) * r)
        kazanc.biriktir((g * b).reshape(-1, g.shape[-1]).sum(0))
    return Dizi(b * kazanc.v, (x, kazanc), geri)


# --- dikkat (attention) -----------------------------------------------------------------------

def baslara_bol(x, bas):
    """(B, T, d) -> (B, bas, T, d/bas)"""
    B, T, d = x.v.shape
    return Dizi(x.v.reshape(B, T, bas, d // bas).transpose(0, 2, 1, 3), (x,),
                lambda g: x.biriktir(g.transpose(0, 2, 1, 3).reshape(B, T, d)))


def baslari_birlestir(x):
    B, bas, T, d = x.v.shape
    return Dizi(x.v.transpose(0, 2, 1, 3).reshape(B, T, bas * d), (x,),
                lambda g: x.biriktir(g.reshape(B, T, bas, d).transpose(0, 2, 1, 3)))


def konum_tablosu(uzunluk, d, taban=10000.0):
    """RoPE açıları: (uzunluk, d/2) boyutunda cos ve sin."""
    aci = np.arange(uzunluk)[:, None] / taban ** (np.arange(0, d, 2) / d)
    return np.cos(aci).astype(np.float32), np.sin(aci).astype(np.float32)


def konumla(x, cos, sin):
    """RoPE: harfin sırasını, vektörünü sıraya bağlı bir açıyla döndürerek modele bildirir."""
    def dondur(z, isaret):
        a, b = z[..., 0::2], z[..., 1::2]
        y = np.empty_like(z)
        y[..., 0::2] = a * cos - isaret * b * sin
        y[..., 1::2] = b * cos + isaret * a * sin
        return y
    return Dizi(dondur(x.v, 1), (x,), lambda g: x.biriktir(dondur(g, -1)))  # tersi: geriye döndür


def dikkat(q, k, v, maske=None):
    """Her konum (q) öbür konumlardan (k) hangilerine bakacağını seçer, bilgilerini (v) toplar."""
    olcek = np.float32(1 / np.sqrt(q.v.shape[-1]))
    s = (q.v @ k.v.swapaxes(-1, -2)) * olcek
    if maske is not None:
        s += maske
    s -= s.max(-1, keepdims=True)
    np.exp(s, out=s)
    s /= s.sum(-1, keepdims=True)  # softmax: bakış oranları, toplamı 1

    def geri(g):
        v.biriktir(s.swapaxes(-1, -2) @ g)
        gs = g @ v.v.swapaxes(-1, -2)
        gs = s * (gs - (s * gs).sum(-1, keepdims=True)) * olcek
        q.biriktir(gs @ k.v)
        k.biriktir(gs.swapaxes(-1, -2) @ q.v)
    return Dizi(s @ v.v, (q, k, v), geri)


# --- hata (loss) ------------------------------------------------------------------------------

def softmax(z):
    z = np.exp(z - z.max(-1, keepdims=True))
    return z / z.sum(-1, keepdims=True)


def capraz_entropi(z, hedef, agirlik, toplam=None):
    """Doğru harfe verilen olasılık düşükse hata büyür. agirlik: hangi konum ne kadar önemli."""
    p = softmax(z.v)
    toplam = agirlik.sum() if toplam is None else toplam
    dogru = np.take_along_axis(p, hedef[..., None], -1)[..., 0]
    hata = -(np.log(dogru + 1e-12) * agirlik).sum() / toplam

    def geri(g):
        d = p.copy()
        np.put_along_axis(d, hedef[..., None], (dogru - 1)[..., None], -1)
        z.biriktir(d * (agirlik / toplam)[..., None].astype(z.v.dtype) * g)
    return Dizi(np.asarray(hata, z.v.dtype), (z,), geri)


def ctc(z, hedefler, toplam=None):
    """Ses tanıma hatası: sesin hangi anında hangi harfin söylendiğini bilmeden öğrenir.

    z: (B, T, harf) puanlar, 0. sütun "boş". hedefler: harf numarası listeleri. Harflerin zamana
    yerleştirilebileceği bütün yolların olasılığı toplanır (ileri-geri algoritması).
    """
    B, T, C = z.v.shape
    p = softmax(z.v.astype(np.float64))
    uz = np.array([2 * len(h) + 1 for h in hedefler])
    S = uz.max()
    e = np.zeros((B, S), np.int64)  # boş, harf, boş, harf, ..., boş
    for i, h in enumerate(hedefler):
        e[i, 1:2 * len(h):2] = h
    var = np.arange(S) < uz[:, None]
    y = np.take_along_axis(p, np.broadcast_to(e[:, None], (B, T, S)), 2) * var[:, None] + 1e-30
    atla = (e[:, 2:] != 0) & (e[:, 2:] != e[:, :-2])  # farklı iki harf arasında boş geçilebilir
    ileri, log_p = np.zeros((B, T, S)), np.zeros(B)
    ileri[:, 0, :2] = y[:, 0, :2] * var[:, :2]
    for a in range(T):
        if a:
            o = ileri[:, a - 1]
            n = o.copy()
            n[:, 1:] += o[:, :-1]
            n[:, 2:] += o[:, :-2] * atla
            ileri[:, a] = n * y[:, a]
        c = ileri[:, a].sum(1, keepdims=True)  # sayılar sıfıra inmesin diye her an ölçeklenir
        ileri[:, a] /= c
        log_p += np.log(c[:, 0])
    son = np.zeros((B, S))
    son[np.arange(B), uz - 1] = 1
    son[np.arange(B), np.maximum(uz - 2, 0)] = 1
    log_p += np.log((ileri[:, -1] * son).sum(1) + 1e-300)
    oran, g_ = np.zeros((B, T, S)), son
    for a in range(T - 1, -1, -1):
        if a < T - 1:
            o = g_ * y[:, a + 1]
            n = o.copy()
            n[:, :-1] += o[:, 1:]
            n[:, :-2] += o[:, 2:] * atla
            g_ = n / (n.sum(1, keepdims=True) + 1e-300)
        oran[:, a] = ileri[:, a] * g_
    oran /= oran.sum(2, keepdims=True) + 1e-300
    toplam = B if toplam is None else toplam

    def geri(g):
        d = p.copy()
        satir, an = np.arange(B)[:, None], np.arange(T)[None]
        for s in range(S):
            np.subtract.at(d, (satir, an, e[:, s:s + 1]), oran[:, :, s])
        z.biriktir((d / toplam * g).astype(z.v.dtype))
    return Dizi(np.asarray(-log_p.sum() / toplam, z.v.dtype), (z,), geri)


# --- öğrenme adımı ----------------------------------------------------------------------------

def paralel_turev(havuz, model, hata_fonk, parcalar):
    """Yığını parçalara bölüp çekirdeklere dağıtır, türevleri toplar. hata_fonk(model, parca) -> Dizi."""
    def isle(parca):
        kopya = object.__new__(type(model))      # aynı ağırlıklar, ayrı türev defteri
        kopya.__dict__.update(model.__dict__, w={a: Dizi(d.v) for a, d in model.w.items()})
        hata = hata_fonk(kopya, parca)
        hata.geriye()
        return float(hata.v), {a: d.g for a, d in kopya.w.items()}
    sonuclar = list(havuz.map(isle, parcalar))
    for a, d in model.w.items():
        d.g = sum(g[a] for _, g in sonuclar)
    return sum(h for h, _ in sonuclar)


class Adam:
    """Ağırlıkları türevin tersi yönünde azar azar değiştirir (AdamW)."""

    def __init__(self, agirliklar, b1=0.9, b2=0.99, sonum=0.01, kirp=1.0):
        self.w = agirliklar
        self.m = {a: np.zeros_like(d.v) for a, d in agirliklar.items()}
        self.s = {a: np.zeros_like(d.v) for a, d in agirliklar.items()}
        self.b1, self.b2, self.sonum, self.kirp, self.t = b1, b2, sonum, kirp, 0

    def adim(self, hiz):
        self.t += 1
        boy = np.sqrt(sum(float((d.g * d.g).sum()) for d in self.w.values()))
        kat = min(1.0, self.kirp / (boy + 1e-6))  # ani sıçramaları önle
        c1, c2 = 1 - self.b1 ** self.t, 1 - self.b2 ** self.t
        for a, d in self.w.items():
            g = d.g * np.float32(kat)
            self.m[a] += (1 - self.b1) * (g - self.m[a])
            self.s[a] += (1 - self.b2) * (g * g - self.s[a])
            if d.v.ndim > 1:
                d.v -= np.float32(hiz * self.sonum) * d.v
            d.v -= np.float32(hiz / c1) * self.m[a] / (np.sqrt(self.s[a] / np.float32(c2)) + 1e-8)
            d.g = None
        return boy
