#!/usr/bin/env python3
"""sema_ciz.py - Bağlantı şemalarını çizer: docs/sema_1_ledler.svg ve docs/sema_2_mikrofon.svg

Pin numaralarını kart programının ayarlar.h dosyasından okur; şema ile program farklı olamaz.
"""
import pathlib
import re
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
ADLAR = ("GP0 GP1 GND GP2 GP3 GP4 GP5 GND GP6 GP7 GP8 GP9 GND GP10 GP11 GP12 GP13 GND GP14 GP15 GP16 GP17 GND GP18 GP19 "
         "GP20 GP21 GND GP22 RUN GP26 GP27 GND GP28 VREF 3V3 3V3_EN GND VSYS VBUS").split()  # 1-40. bacak
RENK = ["#2e9e4f", "#e0a100", "#d9480f", "#1c6dd0", "#222222", "#8a3ffc", "#c2255c"]
KODLAR = {"&": "&amp;", "<": "&lt;", ">": "&gt;"}


def ayar(ad):
    """ayarlar.h içindeki sayı ya da sayı listesi."""
    s = (KOK / "firmware" / "binary_led" / "ayarlar.h").read_text(encoding="utf-8")
    m = re.search(rf"constexpr int {ad}(?:\[\d+\])? = ([^;]+);", s).group(1)
    return [int(x) for x in re.findall(r"\d+", m)] if "{" in m else int(m)


def bacak(ad):
    return ADLAR.index(ad) + 1


# --- çizim yardımcıları ---------------------------------------------------------------------

def yazi(x, y, s, boy=15, renk="#222", yer="start", kalin=False):
    s = "".join(KODLAR.get(c, c) for c in s)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{renk}" text-anchor="{yer}"'
            f'{" font-weight=\"700\"" if kalin else ""}>{s}</text>')


def dikdortgen(x, y, g, b, renk, r=4, ek=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{g:.1f}" height="{b:.1f}" rx="{r}" fill="{renk}" {ek}/>'


def daire(x, y, r, renk, ek=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{renk}" {ek}/>'


def kablo(noktalar, renk, no):
    """Köşeleri yuvarlatılmış kablo; ucunda numarası yazar. Beyaz kenar, üst üste geçenleri ayırır."""
    d, r = f"M{noktalar[0][0]:.1f},{noktalar[0][1]:.1f}", 12
    for (x0, y0), (x1, y1), (x2, y2) in zip(noktalar, noktalar[1:], noktalar[2:]):
        def kisalt(ax, ay):
            u = max(abs(ax - x1), abs(ay - y1)) or 1
            k = min(r, u / 2) / u
            return x1 + (ax - x1) * k, y1 + (ay - y1) * k
        (ax, ay), (bx, by) = kisalt(x0, y0), kisalt(x2, y2)
        d += f" L{ax:.1f},{ay:.1f} Q{x1:.1f},{y1:.1f} {bx:.1f},{by:.1f}"
    d += f" L{noktalar[-1][0]:.1f},{noktalar[-1][1]:.1f}"
    (x, y), son = noktalar[0], noktalar[-1]
    yon = 1 if noktalar[1][0] > x else -1
    return (f'<path d="{d}" fill="none" stroke="#fff" stroke-width="10"/>'
            f'<path d="{d}" fill="none" stroke="{renk}" stroke-width="5" stroke-linecap="round"/>'
            + daire(son[0], son[1], 5, renk)
            + daire(x + yon * 34, y, 11, renk) + yazi(x + yon * 34, y + 5, str(no), 14, "#fff", "middle", True))


def pico(x, y, kullanilan):
    """Pico 2'nin arka yüzü: pimler size bakar, USB yukarıda. kullanilan: {bacak: renk}"""
    G, ARA = 220, 27
    s = [dikdortgen(x + 70, y - 22, 80, 40, "#b8bec4", 5, 'stroke="#7d858c"'), yazi(x + 110, y - 5, "USB", 13, "#444", "middle", True),
         dikdortgen(x, y, G, ARA * 20 + 22, "#14633f", 12)]
    yer = {}
    for n in range(1, 41):
        sag = n <= 20  # arka yüzden bakınca 1. bacak sağ üsttedir
        px, py = x + (G - 14 if sag else 14), y + 25 + ARA * ((n - 1) if sag else (40 - n))
        renk = kullanilan.get(n)
        s.append(dikdortgen(px - 8, py - 8, 16, 16, renk or "#d8b24a", 3, 'stroke="#fff" stroke-width="1.5"' if renk else ""))
        ad, tx = ADLAR[n - 1], px + (-15 if sag else 15)
        s.append(yazi(tx, py + 5, ad, 16 if renk else 12, "#fff" if renk else "#9fd0b8", "end" if sag else "start", bool(renk)))
        yer[n] = (px, py)
    s.append(yazi(x + G / 2, y + ARA * 20 + 46, "Raspberry Pi Pico 2 (arka yüz)", 15, "#222", "middle", True))
    return "".join(s), yer


def dosya(ad, g, b, baslik, alt, govde):
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {g} {b}" font-family="Segoe UI, Arial, sans-serif">'
         f'<title>{baslik}</title>{dikdortgen(0, 0, g, b, "#ffffff", 0)}{yazi(30, 42, baslik, 25, "#111", kalin=True)}'
         f'{yazi(30, 68, alt, 15, "#555")}{"".join(govde)}</svg>\n')
    (KOK / "docs" / ad).write_text(s.replace("><", ">\n<"), encoding="utf-8", newline="\n")
    print("docs/" + ad)


# --- 1: LED'ler -------------------------------------------------------------------------------

def breadboard(x0, y0):
    """Grubun breadboard'unun sol yarısı: A üstte, en üstte mavi çizgi. (çizim, delik yeri işlevi) döndürür."""
    ARA = 28
    satir = {h: y0 + 122 + ARA * i + (34 if i > 4 else 0) for i, h in enumerate("ABCDEFGHIJ")}
    alt = satir["J"] + 42
    satir |= {"-": y0 + 26, "+": y0 + 54}

    def delik(k, sira):  # k: soldan kaçıncı sütun; breadboard'daki "0" yazısı 1. sütunun üstündedir
        return x0 + ARA * k, satir[sira]

    g = ARA * 31 + 34
    s = [dikdortgen(x0 - 34, y0 + 84, g, alt - y0 - 86, "#f1f0eb", 7, 'stroke="#cfcbc0"'),
         dikdortgen(x0 - 34, satir["E"] + 20, g, 22, "#d9d7cf", 0)]
    ray = [k - 0.2 for ilk in (2, 8, 14, 20, 26) for k in range(ilk, ilk + 5)]
    for y, soluk in (y0, 1), (alt, 0.4):  # alttaki − ve + sıraları kullanılmıyor
        s.append(f'<g opacity="{soluk}">' + dikdortgen(x0 - 34, y, g, 82, "#f6f5f1", 7, 'stroke="#cfcbc0"'))
        for dy, renk, isaret, ty in (9, "#2f80c9", "−", 32), (72, "#d6457a", "+", 63):
            s.append(f'<line x1="{x0 + ARA}" x2="{x0 + ARA * 30.6}" y1="{y + dy}" y2="{y + dy}" stroke="{renk}" stroke-width="4"/>')
            s.append(yazi(x0 - 12, y + ty, isaret, 25, renk, "middle", True))
        s += [dikdortgen(x0 + ARA * k - 4, y + dy - 4, 8, 8, "#8b877c", 1.5) for dy in (26, 54) for k in ray]
        s.append("</g>")
    for h in "ABCDEFGHIJ":
        s += [dikdortgen(x0 + ARA * k - 4, satir[h] - 4, 8, 8, "#8b877c", 1.5) for k in range(31)]
        s.append(yazi(x0 - 22, satir[h] + 6, h, 17, "#333", "middle", True))
    for n in range(0, 26, 5):
        s.append(yazi(x0 + ARA * (n + 1) - 7, satir["A"] - 14, str(n), 20 if n > 5 else 14, "#111" if n > 5 else "#888", "end", n > 5))
    return s, delik


def halka(x, y):
    return daire(x, y, 10, "none", 'stroke="#d6008f" stroke-width="3.5"')


def ledler():
    pinler = ayar("LED_PINLERI")[:4]
    sayi = [25 - 5 * i for i in range(4)]  # LED'in durduğu sütunun üstündeki sayı; 1'ler basamağı en sağda
    toprak = bacak(f"GP{pinler[3]}") + 1
    govde, pim = pico(40, 130, {bacak(f"GP{p}"): RENK[i] for i, p in enumerate(pinler)} | {toprak: RENK[4]})
    s, delik = breadboard(431, 205)
    s.append(govde)
    for i, n in enumerate(sayi):  # LED'ler ve dirençler
        (ux, uy), (kx, ky) = delik(n + 1, "A"), delik(n + 1.8, "-")
        for x, y in (ux, uy), (kx, ky):
            s.append(f'<path d="M{x},{y} L{x},150" stroke="#6d6d6d" stroke-width="4.5" stroke-linecap="round"/>')
        m = (ux + kx) / 2
        s.append(f'<path d="M{m - 22},154 L{m - 22},116 A22,22 0 0 1 {m + 22},116 L{m + 22},154 Z" fill="#ffd43b" stroke="#b38600" stroke-width="2"/>')
        s.append(yazi(m, 142, str(2 ** i), 21, "#5c4400", "middle", True))
        (x, y1), (_, y2) = delik(n + 1, "D"), delik(n + 1, "G")
        o = (y1 + y2) / 2
        s.append(f'<line x1="{x}" x2="{x}" y1="{y1}" y2="{y2}" stroke="#6d6d6d" stroke-width="4.5" stroke-linecap="round"/>')
        s.append(dikdortgen(x - 10, o - 32, 20, 64, "#e8cfa0", 7, 'stroke="#a98d55"'))
        s += [dikdortgen(x - 10, o - 24 + 14 * j, 20, 6, renk, 0) for j, renk in enumerate(("#e8590c", "#e8590c", "#7a4a1e", "#c9a227"))]
    x, y = delik(sayi[3] + 1, "-")
    s.append(yazi(x - 13, 186, "uzun bacak", 16, "#111", "end", True) + yazi(x + 34, 186, "kısa bacak", 16, "#111", kalin=True))
    s.append(yazi(delik(sayi[0] + 1, "E")[0] + 18, delik(0, "E")[1] + 36, "330 Ω", 16, "#444"))
    for i, n in enumerate(sayi):  # kablolar
        (x, y), (hx, hy) = pim[bacak(f"GP{pinler[i]}")], delik(n + 1, "J")
        dik, alt = 342 - 12 * i, hy + 118 - 24 * i
        s.append(kablo([(x, y), (dik, y), (dik, alt), (hx, alt), (hx, hy)], RENK[i], i + 1) + halka(hx, hy))
    (x, y), (hx, hy) = pim[toprak], delik(1.8, "-")
    s.append(kablo([(x, y), (362, y), (362, 176), (hx, 176), (hx, hy)], RENK[4], 5) + halka(hx, hy))
    y = delik(0, "J")[1] + 172
    s.append(yazi(385, y, "Kablolar: delikli ucu Pico'ya, iğneli ucu breadboard'a. Rengi önemli değil.", 17, "#111", kalin=True))
    satirlar = [f"GP{p}  →  {n} sayısının altındaki sütun, J sırası   ({2 ** i}'ler basamağı)" for i, (p, n) in enumerate(zip(pinler, sayi))]
    satirlar.append(f"GP{pinler[3]}'in hemen altındaki GND  →  en üstteki mavi çizginin altındaki − sırası")
    for i, t in enumerate(satirlar):
        s.append(daire(398, y + 24 + 27 * i, 11, RENK[i]) + yazi(398, y + 29 + 27 * i, str(i + 1), 14, "#fff", "middle", True))
        s.append(yazi(419, y + 30 + 27 * i, t, 17))
    dosya("sema_1_ledler.svg", 1345, int(y + 170), "1. şema: LED'ler",
          "Pico ters çevrilmiş, pimleri size bakıyor; adları kartın arkasında yazar. USB takılı DEĞİLKEN bağlayın.", s)


# --- 2: mikrofon ------------------------------------------------------------------------------

def mikrofon():
    sck, sd = ayar("MIK_SCK"), ayar("MIK_SD")
    # (mikrofondaki ad, Pico bacağı, açıklama)
    bag = [("VDD", bacak("3V3"), "3V3 (OUT)   USB'den aşağı 5. pim. VBUS ve VSYS'ye ASLA takmayın"),
           ("GND", bacak(f"GP{sck}") - 1, f"GP{sck}'un üstündeki GND"), ("SCK", bacak(f"GP{sck}"), f"GP{sck}"),
           ("WS", bacak(f"GP{sck + 1}"), f"GP{sck + 1}"), ("SD", bacak(f"GP{sd}"), f"GP{sd}"),
           ("L/R", bacak(f"GP{sd + 1}") + 1, f"GP{sd + 1}'ün altındaki GND")]
    renk = ["#d64545", "#222222", "#e0a100", "#2e9e4f", "#1c6dd0", "#8a3ffc"]
    govde, pim = pico(150, 130, {b: renk[i] for i, (_, b, _) in enumerate(bag)})
    s = [govde]
    mx, my, r = 800, 360, 112
    s.append(daire(mx, my, r, "#2b2b6b", 'stroke="#15153d" stroke-width="3"') + daire(mx, my, 9, "#111", 'stroke="#c9a227" stroke-width="3"'))
    s.append(yazi(mx, my - 24, "ses deliği", 12, "#cfd2ff", "middle") + yazi(mx, my - 78, "INMP441", 17, "#fff", "middle", True))
    yer = {"SCK": (mx - 62, my - 45), "WS": (mx - 62, my), "L/R": (mx - 62, my + 45),
           "GND": (mx + 62, my - 45), "VDD": (mx + 62, my), "SD": (mx + 62, my + 45)}
    for ad, (x, y) in yer.items():
        sol = x < mx
        s.append(yazi(x + (14 if sol else -14), y + 5, ad, 13, "#fff", "start" if sol else "end", True))
    for i, (ad, b, _) in enumerate(bag):
        (x, y), (hx, hy) = pim[b], yer[ad]
        s.append(dikdortgen(hx - 8, hy - 8, 16, 16, renk[i], 3, 'stroke="#fff" stroke-width="1.5"'))
        if ad == "VDD":
            yol = [(x, y), (90, y), (90, 96), (980, 96), (980, hy), (hx, hy)]
        elif ad == "GND":
            yol = [(x, y), (470, y), (470, 215), (940, 215), (940, hy), (hx, hy)]
        elif ad == "SD":
            yol = [(x, y), (940, y), (940, hy), (hx, hy)]
        else:
            orta = {"SCK": 560, "WS": 590, "L/R": 620}[ad]
            yol = [(x, y), (orta, y), (orta, hy), (hx, hy)]
        s.append(kablo(yol, renk[i], i + 1))
    s.append(yazi(mx - 95, 160, "Pimlerin yeri sizinkinde farklı olabilir: üstünde yazan ada bakın", 14, "#555", "middle"))
    y = 675
    s.append(yazi(420, y, "Kablolar (iki ucu da dişi; rengi önemli değil)", 16, "#111", kalin=True))
    for i, (ad, _, acik) in enumerate(bag):
        s.append(daire(432, y + 23 + 25 * i, 10, renk[i]) + yazi(432, y + 28 + 25 * i, str(i + 1), 13, "#fff", "middle", True))
        s.append(yazi(452, y + 28 + 25 * i, f"Mikrofon {ad}  →  Pico {acik}", 15))
    dosya("sema_2_mikrofon.svg", 1110, 850, "2. şema: mikrofon (INMP441)",
          "LED kabloları yerinde kalır, burada gösterilmedi. USB takılı DEĞİLKEN bağlayın.", s)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ledler()
    mikrofon()
