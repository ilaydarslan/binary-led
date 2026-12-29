#!/usr/bin/env python3
"""ses_uret.py - Ses tanıma için ilk eğitim seslerini Windows'un kendi konuşma sesleriyle üretir.

İnternet gerekmez. Türkçe ses "Microsoft Tolga"dır (Windows'ta yoksa: Ayarlar > Zaman ve dil > Konuşma >
Ses ekle > Türkçe). Ağ tek bir sese alışmasın diye İngilizce konuşan üç ses de (David, Zira, Mark) aynı
sözcükleri aksanıyla okur. Hepsi farklı hız ve perdelerde söyletilir; çeşitlilik ses_veri.py'de artırılır.

  python egitim/ses_uret.py         -> veri/ses/*.wav   (birkaç dakika, bir kez yeter)

Gerçek insan sesi en iyisidir: araclar/ses_kaydet.py ile kaydedilen sesler de eğitime katılır.
"""
import pathlib
import random
import subprocess
import sys

import veri

KOK = pathlib.Path(__file__).resolve().parent.parent
KLASOR = KOK / "veri" / "ses"

# Sayı olmayan sözcükler: model bunları da harf harf duymayı öğrenir, böylece sayıya benzetmez.
SOZCUKLER = """merhaba selam evet hayır tamam teşekkürler günaydın nasılsın lamba ışık yak kapat aç dur başla bitir
hocam ödev proje model kart kablo mikrofon sayı göster yaz lütfen şimdi sonra önce bugün yarın dün sabah akşam gece
ev okul sınıf masa sandalye kapı pencere kalem defter kitap silgi çanta telefon bilgisayar ekran klavye fare su çay
kahve ekmek peynir zeytin elma armut kiraz üzüm karpuz kedi köpek kuş balık inek tavuk horoz kırmızı mavi yeşil sarı
siyah beyaz büyük küçük uzun kısa güzel iyi kötü hızlı yavaş sıcak soğuk ben sen biz siz onlar bu şu ne kim nerede
nasıl neden çünkü ama fakat veya gel git al ver bak gör dinle konuş söyle sus otur kalk koş yürü iç uyu anne baba
kardeş abla abi dede öğretmen öğrenci doktor mühendis ankara istanbul izmir deniz göl dağ orman ağaç çiçek yaprak
yağmur kar güneş ay yıldız bulut para lira saat dakika saniye hafta yıl pazartesi salı çarşamba perşembe cuma ocak
şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık futbol müzik şarkı film oyun garaj plaj jeton
in un ona onu ikiz üçgen beşik kırık yedek altın alt dokun seki birlik biri elim yetiş yüz bin sekreter yirik doksu
altıgen onur otobüs dörtgen sıfat yedik bira kırmak elbise okuz sekme dokuma oğuz""".split()

# İngilizce sesler için Türkçe harflerin yaklaşık okunuşu (IPA; İngilizcede olmayan ı, ö, ü en yakınıyla)
OKUNUS = dict(zip("abcçdefgğhıijklmnoöprsştuüvyz",
                  "ɑ b dʒ tʃ d ɛ f ɡ _ h ə i ʒ k l m n ɔ ɝ p ɹ s ʃ t u u v j z".split()))

POWERSHELL = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]
$bekle = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and
  $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$bekle = $bekle.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$sesler = @{}
foreach ($v in [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices) { $sesler[$v.DisplayName] = $v }
$nokta = [Globalization.CultureInfo]::InvariantCulture
while (($satir = [Console]::In.ReadLine()) -ne $null) {
  $p = $satir.Split("`t")   # ses, hız, perde, dosya, yazı
  if (-not $sesler[$p[0]]) { throw "Bu bilgisayarda '$($p[0])' sesi yok" }
  $s.Voice = $sesler[$p[0]]
  $s.Options.SpeakingRate = [double]::Parse($p[1], $nokta)
  $s.Options.AudioPitch = [double]::Parse($p[2], $nokta)
  if ($p[4].StartsWith('<speak')) { $is = $s.SynthesizeSsmlToStreamAsync($p[4]) }
  else { $is = $s.SynthesizeTextToStreamAsync($p[4]) }
  $g = $bekle.Invoke($null, @($is)); $g.Wait()
  $kaynak = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($g.Result)
  $dosya = [IO.File]::Create($p[3]); $kaynak.CopyTo($dosya); $dosya.Close(); $kaynak.Dispose()
}
"""


def ipa(sozcuk):
    """"yedi" -> "jɛˈdi": Türkçe yazıldığı gibi okunur, vurgu genelde son hecededir."""
    s = [OKUNUS[h] for h in sozcuk]
    unlu = [i for i, h in enumerate(sozcuk) if h in "aeıioöuü"]
    if len(unlu) > 1:
        s.insert(unlu[-1] - (sozcuk[unlu[-1] - 1] not in "aeıioöuü"), "ˈ")
    return "".join(s).replace("_", "").replace("ɝɹ", "ɝ")


def dosya_adi(ses, yazi, i):
    return f"{ses}__{yazi.replace(' ', '_')}__{i}.wav"


def isler():
    r = random.Random(16)
    tolga = "Microsoft Tolga"
    for n in range(100):
        for i in range(24 if n <= 15 else 9):
            nokta = r.choice(("", ".", "?", "!", ","))  # vurgu değişsin
            yield tolga, r.uniform(0.5, 1.4), r.uniform(0.6, 1.8), veri.yaziyla(n), veri.yaziyla(n) + nokta, i
    for s in SOZCUKLER:
        for i in range(3):
            yield tolga, r.uniform(0.5, 1.4), r.uniform(0.6, 1.8), s, s, i
    for _ in range(300):  # iki sözcük art arda
        s = f"{r.choice(SOZCUKLER)} {r.choice(SOZCUKLER)}"
        yield tolga, r.uniform(0.6, 1.4), r.uniform(0.6, 1.8), s, s, 0
    for ses in ("David", "Zira", "Mark"):
        for yazi, adet in [(veri.yaziyla(n), 8 if n <= 15 else 2) for n in range(100)] + [(s, 1) for s in SOZCUKLER]:
            ph = "".join(f'<phoneme alphabet="ipa" ph="{ipa(s)}">{s}</phoneme> ' for s in yazi.split())
            ssml = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>" + ph + "</speak>")
            for i in range(adet):
                yield f"Microsoft {ses}", r.uniform(0.6, 1.3), r.uniform(0.6, 1.7), yazi, ssml, i


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    KLASOR.mkdir(parents=True, exist_ok=True)
    liste = [(ses, hiz, perde, KLASOR / dosya_adi(ses.split()[-1], yazi, i), metin)
             for ses, hiz, perde, yazi, metin, i in isler()]
    liste = [x for x in liste if not x[3].exists()]
    print(f"{len(liste)} ses üretilecek...", flush=True)
    betik = KOK / "build" / "konustur.ps1"
    betik.parent.mkdir(exist_ok=True)
    betik.write_text(POWERSHELL, encoding="utf-8-sig")
    parcalar = [liste[i::4] for i in range(4)]
    surecler = []
    for p in parcalar:
        s = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(betik)],
                             stdin=subprocess.PIPE, encoding="utf-8")
        s.stdin.write("".join(f"{ses}\t{hiz:.3f}\t{perde:.3f}\t{d}\t{metin}\n" for ses, hiz, perde, d, metin in p))
        s.stdin.close()
        surecler.append(s)
    if any([s.wait() for s in surecler]):
        sys.exit("Ses üretimi yarım kaldı (yukarıdaki hataya bakın).")
    print(f"{len(list(KLASOR.glob('*.wav')))} dosya: {KLASOR.relative_to(KOK)}")


if __name__ == "__main__":
    main()
