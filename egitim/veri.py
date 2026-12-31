#!/usr/bin/env python3
"""veri.py - Dil modelinin eğitim ve sınama satırlarını üretir.

Her satır "Türkçe yazı=ikilik karşılığı" biçimindedir:

    on iki=1100
    oniki=1100                     bitişik yazım
    on ikı=1100                    yazım yanlışı
    lambaları on iki yap=1100      komut
    onigi=1100                     ses modelinin duyduğu (veri/duyulan.txt, egitim/duyulan.py üretir)
    bir gün ali üç elma yedi=11    küçük hikâye ("yedi" burada fiil, sayı değil)
    merhaba=?                      sayı yok ya da 0-99 dışında

Hazır veri kümesi kullanılmaz; satırların hepsi aşağıdaki listelerden ve kurallardan üretilir.
Sınama satırları eğitimde hiç geçmeyen yazılardan seçilir. "GIZLI_" ile başlayan sözcük ve kalıplar
eğitime hiç konmaz; model onları ilk kez sınamada görür.

  python egitim/veri.py          veri/ klasörüne yazar (veri/ornek.txt'yi açıp okuyabilirsiniz)
"""
import collections
import pathlib
import random
import sys

from harfler import EN_UZUN_ISTEM, sadelestir

KOK = pathlib.Path(__file__).resolve().parent.parent
EN_BUYUK = 99  # 7 bit; 4 LED'li kurulumda 0-15 gösterilir

BIRLER = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def yaziyla(n):
    if n < 10:
        return BIRLER[n]
    return ONLAR[n // 10] + (" " + BIRLER[n % 10] if n % 10 else "")


def ikilik(n):
    return format(n, "b")


# --- sayının ekli biçimleri: on ikiyi, on ikinin, on ikiye ------------------------------------
EKLI = {s: b.split() for s, b in {
    "sıfır": "sıfırı sıfırın sıfıra", "bir": "biri birin bire", "iki": "ikiyi ikinin ikiye",
    "üç": "üçü üçün üçe", "dört": "dördü dördün dörde", "beş": "beşi beşin beşe",
    "altı": "altıyı altının altıya", "yedi": "yediyi yedinin yediye", "sekiz": "sekizi sekizin sekize",
    "dokuz": "dokuzu dokuzun dokuza", "on": "onu onun ona", "yirmi": "yirmiyi yirminin yirmiye",
    "otuz": "otuzu otuzun otuza", "kırk": "kırkı kırkın kırka", "elli": "elliyi ellinin elliye",
    "altmış": "altmışı altmışın altmışa", "yetmiş": "yetmişi yetmişin yetmişe",
    "seksen": "sekseni seksenin seksene", "doksan": "doksanı doksanın doksana"}.items()}
HAL = {"i": 0, "in": 1, "e": 2}


def ekle(n, hal, rakam, r):
    """hal: 'i' (on ikiyi), 'in' (on ikinin), 'e' (on ikiye)."""
    bas, _, son = yaziyla(n).rpartition(" ")
    ekli = EKLI[son][HAL[hal]]
    if rakam:
        return f"{n}{r.choice(chr(39) + ' ')}{ekli[len(son):]}" if r.random() < 0.7 else f"{n}{ekli[len(son):]}"
    return f"{bas} {ekli}".strip()


# --- yazım biçimleri --------------------------------------------------------------------------
ASCII = str.maketrans("çğıöşü", "cgiosu")  # Türkçe harfsiz klavye: "uc", "dort"
AGIZ = {"bir": "bi", "iki": "ikki", "üç": "üş", "dört": "dörd", "beş": "bej", "altı": "alti", "yedi": "yeddi",
        "sekiz": "sekis", "dokuz": "dokus", "yirmi": "yirmı", "otuz": "otus", "elli": "eli", "altmış": "atmış",
        "yetmiş": "yetmış", "seksen": "seksan", "doksan": "doksen", "sıfır": "sıfir", "on": "onn", "kırk": "kırg"}
BENZER = {"b": "p", "p": "b", "d": "t", "t": "d", "s": "zş", "z": "s", "ş": "sj", "ç": "cş", "ı": "iu", "i": "ıe",
          "ü": "uö", "u": "üo", "ö": "oü", "o": "öu", "e": "ia", "a": "ae", "k": "gh", "f": "v", "m": "n", "n": "m",
          "l": "r", "r": "l"}
KLAVYE = ["qwertyuıopğü", "asdfghjklşi", "zxcvbnmöç"]


def _komsu_tuslar():
    yer = {h: (s, k + 0.4 * s) for s, sira in enumerate(KLAVYE) for k, h in enumerate(sira)}
    return {h: "".join(d for d, (s2, k2) in yer.items() if d != h and abs(s - s2) <= 1 and abs(k - k2) < 1.1)
            for h, (s, k) in yer.items()}


KOMSU = _komsu_tuslar()


def boz(s, r):
    """Yazıda tek bir yazım yanlışı yapar."""
    harfler = [i for i, h in enumerate(s) if h.isalpha()]
    if not harfler:
        return s
    i, tur = r.choice(harfler), r.random()
    h = s[i]
    if tur < 0.22:                                   # harf unut
        return s[:i] + s[i + 1:] if len(harfler) > 2 else s + h
    if tur < 0.42:                                   # yandaki tuşa bas
        return s[:i] + r.choice(KOMSU.get(h, h)) + s[i + 1:]
    if tur < 0.67:                                   # benzer sesli harf (kulaktan yanlış duyma)
        return s[:i] + r.choice(BENZER.get(h, h)) + s[i + 1:]
    if tur < 0.79 and i + 1 < len(s):                # iki harfin yerini değiştir
        return s[:i] + s[i + 1] + h + s[i + 2:]
    if tur < 0.92:                                   # harfi iki kez yaz
        return s[:i] + h + s[i:]
    return s[:i] + " " + s[i:] if i else s + h       # araya boşluk koy


def yazim(n, r):
    """Sayının rastgele bir yazılışı: (yazı, tür)."""
    s, p = yaziyla(n), r.random()
    if p < 0.18:
        return s, "temiz"
    if p < 0.26:
        return s.replace(" ", ""), "bitişik"
    if p < 0.35:
        return str(n), "rakam"
    if p < 0.45:
        s = s.translate(ASCII)
        return (s.replace(" ", "") if r.random() < 0.4 else s), "Türkçe harfsiz"
    if p < 0.49:
        return s.translate(ASCII).replace("i", "ı"), "büyük harfli ASCII"  # "ON IKI" küçültülünce
    if p < 0.55:
        sozcuk = s.split()
        k = r.randrange(len(sozcuk))
        sozcuk[k] = AGIZ[sozcuk[k]]
        return r.choice((" ", "")).join(sozcuk), "konuşma ağzı"
    if p < 0.61:
        i = r.choice([i for i, h in enumerate(s) if h != " "])
        return s[:i] + s[i] * r.randint(2, 4) + s[i + 1:], "uzatma"
    if r.random() < 0.3:
        s = s.replace(" ", "")
    if r.random() < 0.25:
        s = s.translate(ASCII)
    if p < 0.86 or len(s) < 5:
        return boz(s, r), "bir yanlış"
    return boz(boz(s, r), r), "iki yanlış"


# --- komutlar ve küçük hikâyeler --------------------------------------------------------------
KOMUTLAR = """{n} yak|{n} yaz|{n} göster|{n} de|{n} olsun|{n} sayısı|{n} sayısını yak|{n} sayısını göster
{n} sayısını yaz|{n} sayısını ikiliğe çevir|{n} ikilikte kaç|{n} ikilik tabanda nedir|{n} kaç eder|{n} kaçtır
{n} nasıl yazılır|{n} lütfen|lütfen {n}|lütfen {n} yak|ikilik olarak {n}|bana {n} göster|bana {n} yaz
lambaları {n} yap|ledleri {n} yap|şimdi {n}|şimdi {n} olsun|sayı {n}|sayımız {n}|sıradaki sayı {n}|bir de {n}
benim sayım {n}|hadi {n}|peki {n}|tamam {n}|cevap {n} olsun|bir kere {n} yaz|{i} göster|{i} yak|{i} yaz
{i} ikiliğe çevir|{i} ikilik tabana çevir|lütfen {i} göster|şimdi {i} yak|{in} ikilik karşılığı
{in} karşılığı ne|{in} ikiliği|{in} ikilik hali|{e} geç|{e} ayarla|lambaları {e} ayarla|şimdi {e} geç"""
GIZLI_KOMUTLAR = """{n} sayısını lambalarda göster|bir de {n} dene|ledlerde {n} görmek istiyorum|haydi {n} yakalım
{i} ikilik yazar mısın|{in} ikilik yazılışı nedir|acaba {n} nasıl görünür|{e} göre yak"""

HIKAYELER = """{isim} {n} {nesne} {fiil}|{isim} {n} {nesne} {fiil}|bir gün {isim} {n} {nesne} {fiil}
{yer} {n} {nesne} var|{yer} {n} {nesne} vardı|{isim} {yer} {n} {nesne} {fiil}|bir çocuk {n} {nesne} {fiil}
{isim} {n} {yiyecek} yedi|{isim} {n} {yiyecek} yedi|bir gün {isim} {n} {yiyecek} yedi|{yer} {n} {yiyecek} yedi
bugün {n} {nesne} {fiil}m|{n} {nesne} {fiil}m|{n} {nesne} istiyorum|{n} tane {nesne}|{n} {nesne}
{n} {nesne} nerede|masanın altında {n} {nesne} var|{isim} {n} yaşında|saat {n}|{isim} {n} kere zıpladı"""
GIZLI_HIKAYELER = """dün {isim} {yer} {n} {nesne} {fiil}|{isim} ile {isim} {n} {nesne} {fiil}|kapıda {n} {nesne} duruyor
küçük {isim} {n} {yiyecek} yedi|burada {n} {nesne} kaldı"""

SOZCUK = {
    "isim": "ali ayşe mehmet zeynep elif can deniz ece ömer fatma mert defne emre naz kerem ela arda nil hasan buse",
    "nesne": "elma kalem kitap top çiçek balon araba yumurta bardak kutu ağaç yıldız lamba defter silgi şeker taş kuş "
             "kedi köpek balık çanta anahtar düğme kaşık",
    "yiyecek": "elma armut kiraz muz kurabiye üzüm çilek simit ceviz",
    "fiil": "aldı buldu gördü saydı verdi getirdi topladı çizdi sattı istedi taşıdı yıkadı sakladı",
    "yer": "masada bahçede kutuda evde sınıfta rafta çantada sokakta gökte parkta"}
GIZLI_SOZCUK = {
    "isim": "selin burak yusuf ceren", "nesne": "uçurtma sandalye kelebek gemi limon", "yiyecek": "incir erik poğaça",
    "fiil": "boyadı dizdi kaldırdı", "yer": "dolapta kümeste bavulda"}
SOZCUK = {a: s.split() for a, s in SOZCUK.items()}
GIZLI_SOZCUK = {a: s.split() for a, s in GIZLI_SOZCUK.items()}


def kaliplar(s):
    return [k for satir in s.split("\n") for k in satir.split("|")]


KOMUTLAR, GIZLI_KOMUTLAR = kaliplar(KOMUTLAR), kaliplar(GIZLI_KOMUTLAR)
HIKAYELER, GIZLI_HIKAYELER = kaliplar(HIKAYELER), kaliplar(GIZLI_HIKAYELER)


UNSUZ, UNLU = "bcçdfghjklmnprsştvyz", "aeıioöuü"
SAYI_BASLARI = tuple({y for s in BIRLER + ONLAR[1:] for y in (s[:3], s[:3].translate(ASCII))})
EKLER = {"fiil": "dı di du dü tı ti", "yer": "da de ta te"}


def uydurma(r, tur=""):
    """Türkçeye benzeyen, anlamsız sözcük. Model bilmediği sözcükleri atlayıp sayıyı bulmayı böyle öğrenir."""
    while True:
        s = "".join(r.choice(UNSUZ) + r.choice(UNLU) + (r.choice("klmnrsştyz") if r.random() < 0.4 else "")
                    for _ in range(r.randint(1, 3)))[r.random() < 0.25:]
        if len(s) > 2 and not s.startswith(SAYI_BASLARI):
            return s + (r.choice(EKLER[tur].split()) if tur in EKLER else "")


def doldur(kalip, n, r, sozcuk=SOZCUK, yanlisli=False):
    """Kalıptaki boşlukları doldurur. n None ise sayı yerine hiçbir şey konmaz."""
    parcalar = []
    for p in kalip.split():
        ad = p.strip("{}").split("}")[0]
        if ad == "n":
            if n is None:
                continue
            p = yazim(n, r)[0] if yanlisli else (str(n) if r.random() < 0.12 else yaziyla(n))
        elif ad in HAL:
            if n is None:
                continue
            p = ekle(n, ad, r.random() < 0.15, r)
            if yanlisli:
                p = r.choice((p.translate(ASCII), p.replace(" ", ""), boz(p, r)))
        elif ad in sozcuk:
            yeni = uydurma(r, ad) if sozcuk is SOZCUK and r.random() < 0.4 else r.choice(sozcuk[ad])
            p = p.replace("{" + ad + "}", yeni)
            if yanlisli and r.random() < 0.15:
                p = r.choice((p.translate(ASCII), boz(p, r)))
        elif yanlisli and r.random() < 0.15:
            p = r.choice((p.translate(ASCII), boz(p, r)))
        parcalar.append(p)
    if sozcuk is SOZCUK and r.random() < 0.15:  # cümlenin bir yerinde bilinmeyen bir sözcük daha
        parcalar.insert(r.randint(0, len(parcalar)), uydurma(r))
    return " ".join(parcalar)


# --- cevabı "?" olanlar -----------------------------------------------------------------------
SAYISIZ = """merhaba|selam|nasılsın|iyi misin|günaydın|iyi geceler|iyi akşamlar|teşekkürler|teşekkür ederim|hoşça kal
görüşürüz|evet|hayır|tamam|olur|bilmiyorum|bekle|dur|lambaları yak|lambaları kapat|ledleri söndür|sayı söyle
bir sayı söyle|bir şey yaz|hava çok güzel|bugün hava soğuk|okula gittim|ders bitti|ben geldim|sen kimsin|adın ne
bu ne|neden|nerede|ne zaman|nasıl|mikrofon çalışıyor mu|ses geliyor mu|deneme|lütfen|şimdi|yarın gelirim|çay içelim
kahve var mı|kapıyı aç|pencereyi kapat|su ver|müzik çal|sessiz ol|hocam merhaba|ödev bitti|çok teşekkürler
{isim} okula gitti|{isim} nerede|{isim} geldi|{isim} {nesne} {fiil}|{yer} {nesne} var|{nesne} nerede|{nesne}
{isim} {yiyecek} yedi|{isim} uyudu|{isim} ile {isim} geldi|{yer} kimse yok|{nesne} istiyorum|{isim}|onlar geldi"""
SAYISIZ = kaliplar(SAYISIZ)


def sayisiz(r, sozcuk=SOZCUK):
    """Sayı içermeyen ya da 0-99 dışında kalan bir yazı."""
    p, n = r.random(), r.randint(0, EN_BUYUK)
    if p < 0.55:
        s = doldur(r.choice(SAYISIZ), None, r, sozcuk)
        return boz(s, r) if r.random() < 0.2 else s
    if p < 0.63:  # anlamsız harfler
        return "".join(r.choice(UNSUZ + UNLU) for _ in range(r.randint(1, 8)))
    if p < 0.70:  # anlamsız ama okunabilir sözcük
        return " ".join(uydurma(r) for _ in range(r.randint(1, 3)))
    if p < 0.85:  # yüz ve üstü
        yuz = r.randint(1, 9)
        s = ("" if yuz == 1 else BIRLER[yuz] + " ") + "yüz" + (" " + yaziyla(n) if n else "")
        if r.random() < 0.25:
            s = ("" if yuz == 1 else yaziyla(r.randint(2, 99)) + " ") + "bin" + (" " + s if r.random() < 0.5 else "")
        s = str(r.randint(100, 9999)) if r.random() < 0.3 else s
        s = s.translate(ASCII) if r.random() < 0.2 else s
        return r.choice(KOMUTLAR[:12]).replace("{n}", s) if r.random() < 0.3 else s
    if p < 0.93:  # tam sayı değil ya da eksi
        return r.choice((f"{yaziyla(n)} buçuk", f"eksi {yaziyla(n)}", f"{yaziyla(n)} virgül {BIRLER[r.randint(1, 9)]}",
                         "yarım", "çeyrek", f"{n} buçuk", f"eksi {n}"))
    return ""


# --- satır üretimi ----------------------------------------------------------------------------
Satir = collections.namedtuple("Satir", "girdi cevap tur duzgun")  # duzgun: yazım yanlışı yok


def sayi_sec(r):
    return r.randint(0, 15) if r.random() < 0.45 else r.randint(0, EN_BUYUK)


def duyulanlar():
    """Ses modelinin deneme kayıtlarında yazdıkları: [(duyulan harfler, doğru cevap)]. Dosya yoksa boş."""
    yol = KOK / "veri" / "duyulan.txt"
    return [tuple(s.split("=")) for s in yol.read_text(encoding="utf-8").splitlines()] if yol.exists() else []


def satir_uret(r, gizli=None):
    """gizli: None (eğitim) | 'sozcuk' | 'kalip' (yalnızca sınama)."""
    n = sayi_sec(r)
    if gizli == "sozcuk":
        s, tur, duzgun = doldur(r.choice(HIKAYELER[:13]), n, r, GIZLI_SOZCUK), "hiç görmediği sözcükler", True
    elif gizli == "kalip":
        k = r.choice(GIZLI_KOMUTLAR + GIZLI_HIKAYELER)
        s, tur, duzgun = doldur(k, n, r), "hiç görmediği cümle kalıbı", True
    else:
        p = r.random()
        if p < 0.45:
            s, tur = yazim(n, r)
            duzgun = tur == "temiz"
        elif p < 0.88:
            duzgun = r.random() < 0.6
            k, tur = (r.choice(KOMUTLAR), "komut") if p < 0.68 else (r.choice(HIKAYELER), "hikâye")
            s = doldur(k, n, r, yanlisli=not duzgun)
            tur += "" if duzgun else ", yanlışlı"
        else:
            s, n, tur, duzgun = sayisiz(r), None, "sayı değil", False
    return Satir(sadelestir(s), "?" if n is None else ikilik(n), tur, duzgun)


def elle_yazilmis():
    """testler/elle_yazilmis*: üreticiden bağımsız, insanların yazdığı sınama satırları: [(girdi, cevap)].
    Satır biçimi "yazı <TAB> sayı" ya da "yazı = sayı"; sayı yoksa "?"."""
    satirlar = []
    for dosya in sorted((KOK / "testler").glob("elle_yazilmis*")):
        for s in dosya.read_text(encoding="utf-8").splitlines():
            if s.strip() and not s.startswith("#"):
                girdi, sayi = s.rsplit("\t" if "\t" in s else "=", 1)
                satirlar.append((girdi.strip(), "?" if sayi.strip() == "?" else ikilik(int(sayi))))
    return satirlar


def hazirla(egitim_adet=500_000, sinama_adet=2_000, tohum=327):
    """(eğitim satırları, {sınama adı: satırlar}). Sınama yazıları eğitimde kesinlikle geçmez."""
    r = random.Random(tohum)
    yasak = {sadelestir(g) for g, _ in elle_yazilmis()}
    cevap_of = {y: ikilik(n) for n in range(EN_BUYUK + 1) for y in (yaziyla(n), str(n))}
    yasak -= set(cevap_of)  # "on iki" ve "12" gibi düzgün yazımlar eğitimde olmalı
    egitim = [Satir(y, c, "temiz", True) for y, c in cevap_of.items()]
    duyulan = duyulanlar()
    r.shuffle(duyulan)
    ayrilan, duyulan = duyulan[:3000], duyulan[3000:]  # bir kısmı yalnızca sınama için
    while len(egitim) < egitim_adet:
        s = Satir(*r.choice(duyulan), "sesten duyulan", False) if duyulan and r.random() < 0.12 else satir_uret(r)
        if s.girdi in yasak or cevap_of.setdefault(s.girdi, s.cevap) != s.cevap:
            continue  # aynı yazının iki farklı cevabı olamaz
        egitim.append(s)
    gorulen = {s.girdi for s in egitim}
    sinama = collections.defaultdict(dict)
    for gizli in (None, "sozcuk", "kalip"):
        hedef = sinama_adet if gizli else sinama_adet * 6
        for _ in range(hedef):
            s = satir_uret(r, gizli)
            if s.girdi not in gorulen and len(s.girdi) <= EN_UZUN_ISTEM:
                sinama[s.tur][s.girdi] = s
    for girdi, cevap in ayrilan:
        if girdi not in gorulen:
            sinama["sesten duyulan"][girdi] = Satir(girdi, cevap, "sesten duyulan", False)
    return egitim, {t: list(d.values()) for t, d in sinama.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    egitim, sinama = hazirla()
    klasor = KOK / "veri"
    klasor.mkdir(exist_ok=True)
    dosyalar = {"egitim.txt": [f"{s.girdi}={s.cevap}" for s in egitim],
                "sinama.txt": [f"{s.girdi}={s.cevap}\t{t}" for t, l in sinama.items() for s in l],
                "ornek.txt": [f"{s.girdi}={s.cevap}" for s in random.Random(1).sample(egitim, 300)]}
    for ad, satirlar in dosyalar.items():
        (klasor / ad).write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
    print(f"eğitim: {len(egitim)} satır ({len({s.girdi for s in egitim})} farklı yazı)")
    for tur, adet in collections.Counter(s.tur for s in egitim).most_common():
        print(f"  {adet:7d}  {tur}")
    print("sınama (eğitimde geçmeyen yazılar):")
    for tur, l in sinama.items():
        print(f"  {len(l):7d}  {tur}")


if __name__ == "__main__":
    main()
