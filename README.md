# Söylenen sayıyı ikilik olarak yakan küçük dil modeli

Mikrofona "on iki" denince Raspberry Pi Pico 2'ye bağlı LED'lerde **1100** yanar. Yazıdan ikiliğe çeviriyi, sıfırdan
eğitilmiş 250 KB'lık bir Türkçe dil modeli yapar. Hesabı, çipin iki farklı işlemcisi (Arm ve RISC-V) aynı anda, paylaşarak
yapar. Her şey kartın içinde çalışır, internet gerekmez.

```
mikrofon ──► ses modeli ──► "oniki" ──► dil modeli ──► "1100" ──► LED'ler
klavye (USB) ─────────────► "on iki" ──►
```

- Parçaları takmak için: [docs/ADIM_ADIM.md](docs/ADIM_ADIM.md)
- Demoya hazırlık: [docs/DEMO_SORULARI.md](docs/DEMO_SORULARI.md)

## Durum

31 Aralık 2026 itibarıyla:

| Parça | Durum |
|---|---|
| Dil modeli ve ses modeli | eğitildi, bilgisayarda sınandı |
| Kart programı, yazıyla | gerçek Pico 2'de denendi |
| Kart programı, sesle | gerçek Pico 2 ve INMP441 mikrofonla, canlı insan sesiyle denendi (gruptan bir kişi) |
| 4 LED'li devre (0-15) | takıldı, denendi |
| Arm ve RISC-V çekirdeklerini aynı anda kullanma | gerçek Pico 2'de denendi |
| 7 LED'li kurulum (0-99) | derlendi, kartta denenmedi |

## Sonuçlar

**Yazıdan ikiliğe** (`python egitim/dil_dene.py`; düzgün yazımlar dışındakiler eğitimde geçmeyen yazılardır):

| Sınama | Doğru |
|---|---|
| Düzgün yazım ve rakamla, 0-99 | 200/200 |
| Elle yazılmış 145 sınama: yanlış yazımlar, komutlar, hikâyeler | 142/145 |
| Eğitimde hiç geçmeyen sözcüklerle kurulmuş cümleler | %97,2 |
| Eğitimde hiç geçmeyen cümle kalıpları | %98,5 |
| Sayı içermeyen yazılar (`?` demesi gerekenler) | %96,5 |

int8'e çevirmek doğruluğu değiştirmedi: setlerde en çok 0,7 puan fark var.

**Sesten ikiliğe, gerçek insan sesiyle** (gruptan bir kişinin INMP441 mikrofonla, sessiz odada alınmış 100 kaydı):

| | 0-15 | Bütün sayılar | Sayı olmayan sözcükler |
|---|---|---|---|
| Kayıtlar eğitime katılmadan önce | 41/64 | 56/88 | 10/12 |
| Kayıtlar eğitime katıldıktan sonra | 64/64 | 88/88 | 12/12 |
| Bunlardan eğitimde kullanılmayan kayıtlar | 16/16 | | |

İlk satır, modelin hiç duymadığı bir insanda ne beklenebileceğini de gösterir. Bu yüzden kartı kullanacak herkesin
[sesini kaydetmesi](docs/ADIM_ADIM.md) önerilir.

**Sesten ikiliğe, değiştirilmiş kayıtlarla** (`python egitim/ses_dene.py --adet 400`; hızı, perdesi, yankısı ve
gürültüsü rastgele değiştirilir):

| Konuşan | Ortam | 0-15 doğru | 0-99 doğru |
|---|---|---|---|
| Gruptan bir kişi (eğitimde kullanılmayan kayıtları) | sessiz oda | %98 | %98 |
| Aynı kişi | gürültülü | %89 | %89 |
| Dört bilgisayar sesi | sessiz oda | %88-94 | %88-92 |
| Aynı sesler | gürültülü | %75-87 | %73-83 |

**Gerçek Pico 2'de** (`testler/test_kart.py`, `testler/test_kart_ses.py`):

| Sınama | Sonuç |
|---|---|
| 161 yazı | 158 doğru; hepsinde bilgisayardaki modelle aynı cevap |
| USB'den yollanan kayıtta 32 sayı (sessiz oda) | 32 doğru; hepsinde bilgisayarla aynı cevap |
| Mikrofona canlı söylenen 20 sayı (sessiz oda, kayıtları eğitime katılan kişi) | 20 doğru |

## Nasıl çalışıyor

**Dil modeli** (`egitim/dil_modeli.py`): stories260K ile aynı mimaride (Llama tarzı) harf harf çalışan bir transformer.
5 katman, 64 boyut, 4 dikkat başı, 250.752 parametre. Tek işi sıradaki harfi tahmin etmektir: `on iki=` verilince `1100`
yazar. Sayı bulamazsa `?` yazar.

**Eğitim verisi** (`egitim/veri.py`): 500.000 satır, hepsi kurallarla üretildi; örnekler [veri/ornek.txt](veri/ornek.txt)
içinde. Düzgün yazım, yazım yanlışları, komutlar, küçük hikâyeler, sayı içermeyen cümleler ve ses modelinin yanlış
duyuşları var.

**Ses modeli** (`egitim/ses_modeli.py`): sesi 10 ms'lik karelere böler, her karede 32 frekans bandının gücüne bakar ve
duyduğu harfleri yazar (evrişimli ağ + CTC, 185.502 parametre). Yanlış duyulan harfleri dil modeli düzeltir.

**Eğitim** (`egitim/turev.py`): PyTorch gibi bir kütüphane kullanılmadı. Türev alma ve eğitim yalnızca numpy ile yazıldı;
doğruluğu sayısal türevle sınandı.

**Kart kodu** (`firmware/binary_led`): iki modelin ağırlıkları int8'e çevrilip C dizisi olarak programa gömülür. Aynı C++
kodu bilgisayarda da derlenir ve Python ile aynı cevabı verdiği testlerle denetlenir.

**Karttaki yük** (mikrofonlu sürüm, Pico 2, 150 MHz): programın flash'taki yeri 297 KB (4 MB'ın %7'si), RAM 433 KB
(512 KB'ın %83'ü; 250 KB'ı hız için RAM'e alınan dil modeli). 10 ms'lik ses parçasını işlemek 2,7 ms sürer.

## Arm ve RISC-V aynı anda

Pico 2'nin çipinde (RP2350) iki çekirdek yuvası vardır. Her yuvada hem bir Arm Cortex-M33 hem bir RISC-V Hazard3 hazır
bekler, ama normal programlar iki yuvada da aynı türü kullanır. Bu proje ikisini birlikte çalıştırır:

1. Kart Arm olarak açılır, ana program 0. çekirdekte başlar.
2. Program 1. çekirdeği durdurur, çipin `ARCHSEL` yazmacına "1. yuva RISC-V olsun" yazar ve çekirdeği yeniden başlatır
   (`src/riscv_cekirdek.cpp`).
3. İki işlemcinin makine dili farklıdır. RISC-V için ayrı bir program derlenir (`firmware/riscv/yardimci.c`, 296 bayt) ve
   ana programın içinde bir dizi olarak taşınır.
4. Modellerin ağır hesabı binlerce küçük çarpımdır. İki çekirdek ortak bir sayaçtan sıradaki çarpımı alır, boşta kalan
   beklemez (`src/carpim_isi.h`). Dil modelinde çarpımların yaklaşık %45'ini RISC-V yapar.
5. RISC-V cevap vermezse Arm işi baştan yapar ve tek başına sürdürür. Bu durum RISC-V bilerek durdurularak denendi.

| Gerçek kartta ölçülen süre | Yalnız Arm | Arm + RISC-V |
|---|---|---|
| "on iki" yazısını çevirme | 122 ms | 79 ms |
| "lambaları on iki yap" cümlesini çevirme | 276 ms | 182 ms |
| Söylenen bir sayının harflerini yazma (ses modeli, ortalama) | 254 ms | 159 ms |

Cevaplar değişmez: çarpımların sonucu tam sayıdır, hangi çekirdeğin yaptığı fark etmez. Ayar kalıcı değildir, kart
yeniden başlayınca iki yuva da Arm olur. Kart, `/cekirdek` komutuyla iki işlemcinin kimliğini ve hız farkını gösterir.

## Klasörler

| Klasör | İçinde ne var |
|---|---|
| `egitim/` | veri üretimi, iki modelin eğitimi, int8'e çevirme |
| `modeller/` | eğitilmiş ağırlıklar |
| `firmware/binary_led/` | Pico 2 programı (Arduino), Arm çekirdeğinde çalışır |
| `firmware/riscv/` | RISC-V çekirdeğinde çalışan küçük program |
| `bilgisayar/` | kart kodunu bilgisayarda çalıştıran küçük programlar |
| `testler/` | sınamalar; `elle_yazilmis.tsv` elle yazılmış 145 sınama yazısı |
| `araclar/` | derleme, karta yükleme, kartla konuşma, ses kaydı, şema çizimi |
| `dist/` | derlenmiş, karta yüklenmeye hazır programlar (`.uf2`, yalnızca Pico 2 için) |
| `docs/` | bağlantı şemaları, kurulum adımları, demo soruları, grup üyelerinin görev tarifleri |
| `olcumler/` | raporda kullanılan ölçüm sonuçları |
| `rapor/` | proje raporunun bölümleri |

## Tasarım

| Desen | Nerede | Neden |
|---|---|---|
| Strategy | `IGirdi` → `SeriGirdi`, `MikrofonGirdi` | yazının nereden geldiği değişebilir |
| Strategy | `IYardimci` → `RiscvCekirdek` | çarpımlar tek çekirdekle de iki çekirdekle de yapılabilir |
| Observer | `IGosterge` → `LedGosterge`, `KartIsigi`, `SeriGosterge` | sonuç bütün göstergelere bildirilir |
| Adapter | `ISesKaynagi` → `I2sMikrofon`, `SeriSes` | mikrofon kütüphanesi değişse de program değişmez; testte başka kaynak takılır |
| Facade | `DilModeli::cevapla`, `SesModeli::dinle` | model tek fonksiyonla kullanılır |
| DIP | `arayuzler.h` | ana program somut sınıflara değil arayüzlere bağlıdır |

## Komutlar

Gerekenler: Python 3 (`numpy`, `pyserial`), bilgisayardaki testler için `g++` (denenen: MinGW 6.3) ve
[arduino-cli](https://arduino.github.io/arduino-cli/) (denenen: 1.6.1). Pico kart paketi bir kez kurulur:

```powershell
arduino-cli config init --additional-urls https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
arduino-cli core update-index
arduino-cli core install rp2040:rp2040@6.5.0
```

Kart paketi yalnızca derlemek için gerekir; hazır programlar `dist/` içindedir. Komutlar:

```powershell
python araclar/derle.py          # iki sürümü derler: dist/1_yazidan_led.uf2 ve dist/2_mikrofondan_led.uf2
python araclar/yukle.py 1        # mikrofonsuz sürümü karta yükler (2: mikrofonlu)
python araclar/konus.py          # yazdığınızı karta gönderir
python testler/test_esitlik.py   # dil modeli: C++ ile Python aynı mı
python testler/test_ses.py       # ses tanıma: C++ ile Python aynı mı, uzun ses akışında ne duyuyor
python testler/test_kart.py      # gerçek kart, yazıyla
python testler/test_kart_ses.py  # gerçek kart, USB'den yollanan sesle (mikrofonlu sürüm yüklü olmalı)
python testler/test_kart_riscv.py  # gerçek kart, Arm ve RISC-V gerçekten birlikte mi çalışıyor
```

Kart gerektirmeyen testler her commit'te GitHub'da da kendiliğinden çalışır (deponun **Actions** sekmesi).

Testlerin bir kısmı, depoya girmeyen büyük dosyaları ister. Onlar bir kez üretilir: `test_esitlik.py` için
`python egitim/veri.py`, ses testleri için `python egitim/ses_uret.py` (Windows gerekir).

Kartın kendi komutları (`konus.py` içinde yazılır): `/led` LED'leri sırayla yakar, `/mikrofon` mikrofonu kapatır ya da
açar, `/ses` ses düzeyini gösterir, `/uret` modele cümle yazdırır, `/cekirdek` Arm ve RISC-V'yi karşılaştırır, `/bilgi`
kartın durumunu yazar.

Modelleri baştan eğitmek için sırayla:

```powershell
python egitim/ses_uret.py        # bilgisayar sesleriyle kayıt üretir (Windows)
python egitim/ses_egit.py --adim 4000 --havuz 24000 --haric Mark --cikti modeller/ses_marksiz.npz
python egitim/duyulan.py --ses modeller/ses_marksiz.npz   # ses modelinin yanlış duyuşları -> veri/duyulan.txt
python egitim/veri.py
python egitim/dil_egit.py        # dil modeli
python egitim/ses_egit.py        # ses modeli, dört sesle; kayitlar/ klasöründe ses varsa onlar da katılır
python egitim/nicemle.py         # int8 -> firmware/binary_led/src/*_agirliklari.cpp
```

`ses_marksiz.npz`, dört sesten birini (Mark) hiç duymamış modeldir. Dil modeli onun yanlışlarıyla eğitilir; böylece yeni
bir konuşmacıda çıkacak harf hatalarına alışır. `kayitlar/` klasöründe ses varsa onların yanlış duyuluşları da eklenir.

## Yapay zekâ ve hazır kod

Kodun tamamı Claude (Anthropic, yapay zekâ) ile yazıldı. Hazır model ya da hazır veri kümesi kullanılmadı.
Kullanılan hazır yazılımlar: arduino-pico 6.5.0 ve içindeki I2S kütüphanesi, numpy, pyserial. Ses eğitiminde Windows'un
konuşma sesleri (Tolga, David, Zira, Mark) ve grubun kendi kayıtları kullanıldı. Kayıtlar kişisel veri olduğu için depoda
yoktur.
