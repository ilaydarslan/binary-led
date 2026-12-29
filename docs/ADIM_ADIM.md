# Adım adım kurulum

Kodla ilgili bir şey yapmanız gerekmiyor, siz yalnızca parçaları takacaksınız. Program kartta zaten yüklü;
hem yazdığınızı hem söylediğinizi anlar, mikrofon takılı olmasa da çalışır.
Bölümleri sırayla yapın. Takıldığınız adımın numarasını Claude'a yazmanız yeterli.

## A. Masada neler olmalı

| Parça | Adet | Hangi bölümde |
|---|---|---|
| Raspberry Pi Pico 2 (üstünde gümüş renkli metal kutu **yok**) | 1 | hepsinde |
| Micro-USB kablo | 1 | hepsinde |
| LED (kırmızı, sarı ya da yeşil) | 4 | C |
| 330 Ω direnç (renkleri: turuncu, turuncu, kahverengi, altın) | 4 | C |
| Breadboard (delikli plaka) | 1 | C |
| Dişi-erkek kablo | 5 | C |
| INMP441 mikrofon, pimleri **lehimlenmiş** | 1 | D |
| Dişi-dişi kablo | 6 | D |

Mavi ya da beyaz LED kullanmayın; bu devrede çok sönük yanarlar.
Direncin üstünde beş renk varsa sıra turuncu, turuncu, siyah, siyah, kahverengidir; o da 330 Ω'dur.

## B. İlk deneme: yalnızca kart ve kablo

1. Pico 2'yi USB kablosuyla bilgisayara takın.
2. Aşağıdaki komutu çalıştırın:

```powershell
python $HOME\Projeler\binary-led-model\araclar\konus.py
```

3. `on iki` yazıp Enter'a basın. Ekranda `on iki -> 1100` yazmalı.
4. Karttaki küçük ışığa bakın: uzun yanma 1, kısa yanma 0 demektir. 1100 için uzun, uzun, kısa, kısa yanar.
5. Başka sayılar deneyin: `yedi`, `onbeş`, `lambaları üç yap`.

Başka bir bilgisayarda: Python'u kurun, `python -m pip install numpy pyserial` yazın, depoyu indirin (yeşil **Code**
düğmesi → **Download ZIP**) ve komutlardaki klasör yolunu indirdiğiniz yere göre değiştirin.

## C. LED'leri bağlama

![LED şeması](sema_1_ledler.svg)

1. USB kablosunu Pico'dan çıkarın.
2. Breadboard'u, sütun numaraları soldan sağa artacak biçimde önünüze koyun.
3. İlk LED'i alın. Bacaklarından biri daha uzundur.
4. Uzun bacağı 10. sütunun **j** deliğine takın.
5. Kısa bacağı hemen yukarıdaki **mavi çizgili (−)** sıranın bir deliğine takın.
6. Aynısını kalan üç LED için 15, 20 ve 25. sütunlarda yapın.
7. Bir direnci alın, iki bacağını aşağı bükün. Yönü önemli değil.
8. Direncin bir bacağını 10. sütunun **g**, öbürünü yine 10. sütunun **d** deliğine takın. Ortadaki boşluğun üstünden geçer.
9. Aynısını 15, 20 ve 25. sütunlar için yapın.
10. Pico'yu ters çevirin: pimleri size baksın, USB girişi yukarıda olsun. Pim adları kartın arkasında yazar.
11. Beş dişi-erkek kabloyu alın. Dişi (delikli) uç Pico'nun pimine, erkek (iğneli) uç breadboard'a girer:

| Kablo | Pico'daki yazı | Breadboard |
|---|---|---|
| 1 | GP2 | 25. sütun, **a** |
| 2 | GP3 | 20. sütun, **a** |
| 3 | GP4 | 15. sütun, **a** |
| 4 | GP5 | 10. sütun, **a** |
| 5 | GP5'in hemen altındaki GND | mavi çizgili (−) sıra, LED'lerin kısa bacaklarıyla aynı sıra |

12. **USB'yi takmadan önce** devrenin fotoğrafını Claude'a gönderin; birlikte denetleyelim.
13. USB'yi takın. LED'ler sağdan sola birer birer, sonra hepsi birden yanıp sönmeli.
14. B bölümündeki komutu yeniden çalıştırıp `on iki` yazın. Soldaki iki LED yanmalı.

Yanmayan LED olursa o LED'i çıkarıp ters çevirerek takın. Yine yanmazsa LED'in, direncin ve kablonun aynı sütunda
olduğuna bakın.

| LED'lerde görünen | Anlamı |
|---|---|
| Yanık kalıyor | sonuç: yanan 1, sönük 0 |
| Hepsi 1 kez yanıp sönüyor | sayı anlaşılmadı; bir önceki sonuç durur |
| Hepsi 3 kez yanıp sönüyor | sayı 15'ten büyük, 4 LED'e sığmıyor |

## D. Mikrofonu bağlama

Mikrofonun 6 pimi lehimli olmalı; lehimsiz takılırsa ses gelmez ya da kesilir.
Lehim yapılırken kartın ortasındaki küçük deliğe (ses deliği) lehim ya da sıvı kaçmamalı.

![Mikrofon şeması](sema_2_mikrofon.svg)

1. USB kablosunu çıkarın. LED kabloları yerinde kalsın.
2. Altı dişi-dişi kabloyu takın. Mikrofonun üstünde yazan ada bakın:

| Kablo | Mikrofondaki yazı | Pico'daki yazı |
|---|---|---|
| 1 | VDD | 3V3 (OUT), USB'den aşağı 5. pim |
| 2 | GND | GP10'un hemen üstündeki GND |
| 3 | SCK | GP10 |
| 4 | WS | GP11 |
| 5 | SD | GP12 |
| 6 | L/R | GP13'ün hemen altındaki GND |

3. 1 numaralı kabloyu bir daha kontrol edin. **VBUS ya da VSYS yazan pime takılırsa mikrofon bozulur.**
4. **USB'yi takmadan önce** fotoğrafını Claude'a gönderin.
5. USB'yi takın, B bölümündeki komutu çalıştırıp `/ses` yazın.
6. Mikrofona konuşun. Konuştukça `#` işaretleri çoğalmalı. "ses gelmiyor" yazıyorsa bir kablo yanlış ya da gevşektir.
7. Mikrofona 20-30 santimetreden, normal sesle bir sayı söyleyin. "on iki" derken iki sözcük arasında
   durmayın. Yaklaşık bir saniye sonra LED'ler yanar.

## E. Sesinizi tanıtma (önerilir)

Ses modeli şimdilik yalnızca bilgisayar sesleriyle eğitildi. Sizin sesinizi iyi tanıması için gruptaki herkesin
sayıları okuması gerekir. Bir tur yaklaşık 2 dakika sürer. Kart ve mikrofon gerekmez, bilgisayarın mikrofonu yeter.

1. Sessiz bir odada aşağıdaki komutu çalıştırın:

```powershell
python $HOME\Projeler\binary-led-model\araclar\ses_kaydet.py
```

2. Kısa adınızı yazıp Enter'a basın.
3. Ekrana gelen her sözcüğü normal sesinizle söyleyin. Gerisi kendiliğinden ilerler.
4. Herkes iki tur yapsın.
5. Bitince Claude'a "ses kayıtları hazır" yazın. Modeli yeniden eğitip karta yükler.

Kayıtlar yalnızca bu bilgisayarda durur, GitHub'a gitmez.

## F. Programı yeniden yüklemek gerekirse

1. Kart takılıyken aşağıdaki komutu çalıştırın:

```powershell
python $HOME\Projeler\binary-led-model\araclar\yukle.py 2
```

2. "Kart bekleniyor" yazarsa USB'yi çıkarın, karttaki beyaz **BOOTSEL** düğmesine basılı tutarak yeniden takın,
   sonra düğmeyi bırakın. Gerisi kendiliğinden olur.
