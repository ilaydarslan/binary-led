"""harfler.py - Modelin alfabesi ve yazıyı sadeleştirme.

Model harf harf çalışır, bu yüzden "tokenizer" dediğimiz şey 47 karakterlik bir tablodur.
Aynı kurallar kartta firmware/binary_led/src/harfler.cpp içinde C++ ile yeniden yazılmıştır;
testler ikisinin aynı sonucu verdiğini denetler.
"""
ALFABE = "\n '=?0123456789abcçdefgğhıijklmnoöpqrsştuüvwxyz"
NUMARA = {h: i for i, h in enumerate(ALFABE)}
SATIR = NUMARA["\n"]  # hem başlangıç hem bitiş işareti
EN_UZUN_ISTEM = 54    # daha uzun yazının fazlası atılır (bağlam 64 = 1 + 54 + "=" + 7 bit + satır sonu)

KUCUK = {"I": "ı", "İ": "i", "Â": "a", "â": "a", "Î": "i", "î": "i", "Û": "u", "û": "u", "’": "'", "`": "'"}


def sadelestir(yazi):
    """Küçük harfe çevirir, alfabede olmayan işaretleri boşluk yapar, boşlukları tekler."""
    s = "".join(KUCUK.get(h, h.lower()) for h in yazi)
    s = "".join(h if h in NUMARA and h not in "\n=?" else " " for h in s)
    return " ".join(s.split())[:EN_UZUN_ISTEM].rstrip()


def kodla(yazi):
    return [NUMARA[h] for h in yazi]


def coz(numaralar):
    return "".join(ALFABE[i] for i in numaralar)


def cevap_ayikla(yazi):
    """Modelin "=" sonrasında yazdığından cevabı alır: baştaki 0 ve 1'ler. Hiç yoksa "?"."""
    n = next((i for i, h in enumerate(yazi) if h not in "01"), len(yazi))
    return yazi[:n] or "?"
