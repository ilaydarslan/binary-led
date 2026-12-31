# Demoda sorulabilecekler

Kısa cevaplar. Parantez içindeki dosya, cevabın kodda olduğu yerdir.

## Genel

**Proje ne yapıyor?**
Mikrofona "on iki" denince 12'nin ikilik karşılığı olan 1100 LED'lerde yanıyor. Çeviriyi, karta gömülü küçük bir
Türkçe dil modeli yapıyor. İnternet yok, her şey Pico 2'nin içinde.

**Ses nasıl LED'e dönüşüyor?**
1. Mikrofon sesi saniyede 16.000 sayı olarak karta yollar.
2. Ses modeli duyduğu harfleri yazar: `oniki`.
3. Dil modeli yazıyı ikiliğe çevirir: `1100`.
4. Her basamak bir LED'dir: 1 yanar, 0 söner.

**Neden iki model var?**
Biri kulak, öbürü beyin. Kulak harfleri bazen yanlış duyar ("onigi"). Dil modeli bunu "on iki" gibi anlayıp yine 1100 der.

## Dil modeli

**Bu iş bir tabloyla da yapılmaz mıydı?**
Yapılırdı, ama ödev dil modeliyle yapılmasını istiyor. Model ayrıca tablonun yapamadığını yapıyor: "onikı", "ON İKİ",
"lambaları on iki yap" gibi önceden yazılmamış girdileri de anlıyor.

**Gerçekten dil modeli mi?**
Evet. Tek yaptığı, sıradaki harfi tahmin etmek. `/uret` yazınca kendi cümlesini de kurar, örneğin
"bir gün defne doksan yedi kiraz yedi=1100001". (`egitim/dil_modeli.py`)

**"yedi" hem sayı hem fiil. Karıştırmıyor mu?**
"ali üç elma yedi" deyince 3'ü (11) gösterir, "yedi" deyince 7'yi (111). Cümlenin gelişinden anlar.

**Model hesap mı yapıyor, ezberliyor mu?**
0-99 arasındaki sayıların karşılığını örneklerden öğrendi, yani her sayıyı eğitimde gördü. Ezberlemediği şey yazılışlar:
hiç görmediği yazımları ve cümleleri de doğru anlıyor. 100 ve üstünü öğrenmedi, onlara `?` der.

**Sıfırdan mı eğittiniz?**
Evet. Ağırlıklar rastgele sayılarla başladı, hazır model indirilmedi. Eğitim verisindeki 500.000 satırı da kendimiz
ürettik. (`egitim/veri.py`, `egitim/dil_egit.py`)

**Kaç parametresi var?**
250.752. Hocanın örneği stories260K ile aynı boyda ve aynı mimaride (küçük bir Llama).

**Eğitim nasıl oluyor?**
Model bir satırın her harfini tahmin eder. Yanlışsa, her ağırlığın hataya katkısı (türev) hesaplanır ve ağırlık biraz
düzeltilir. Bu 7.000 kez tekrarlanır. Türevleri hesaplayan kısmı da kendimiz yazdık. (`egitim/turev.py`)

**Karta nasıl sığdı?**
Her ağırlığı 4 baytlık ondalıklı sayı yerine 1 baytlık tam sayı olarak sakladık (int8 nicemleme). 1 MB'lık model 250 KB
oldu. Doğruluğu değişmedi. (`egitim/nicemle.py`)

**Karttaki kodun doğru çalıştığını nereden biliyorsunuz?**
Aynı girdileri hem Python'daki modele hem karta verdik, cevaplar birebir aynı çıktı. (`testler/`)

## Ses modeli

**Sesi nasıl anlıyor?**
Ses önce "resme" çevrilir: her 10 milisaniyede hangi tondan ne kadar var (spektrogram). Ağ bu resme bakıp her an için bir
harf ya da "boş" der. Tekrarlar ve boşlar atılınca `o o _ n i i` yazısı `oni` olur. (`egitim/ses_modeli.py`)

**Hangi sesle eğitildi?**
Bilgisayarın dört konuşma sesi ve grubun kendi kayıtlarıyla (`araclar/ses_kaydet.py`). Kayıtlar hız, perde, yankı ve
gürültüyle çoğaltıldı. Kendi sesimiz eklenmeden önce 0-15 arası 64 kaydın 41'ini anlıyordu, eklenince hepsini anladı.

**Konuşmanın bittiğini nasıl anlıyor?**
Ortamın gürültüsünü sürekli ölçer. Ses bunun belirgin üstüne çıkınca dinlemeye başlar, 0,4 saniye sessizlik olunca bitti
sayar. (`konusma_yakala.cpp`)

**Gürültülü yerde çalışır mı?**
Fan, uğultu gibi düzgün gürültülerde yanlışlıkla tetiklenmiyor. Yakında başkaları konuşuyorsa onların sözünü de sayı
sanabilir. Demoda mikrofonu ağza yakın (20-30 cm) tutun ve o sırada kimse konuşmasın.

## Devre

**Dirençler ne işe yarıyor?**
LED'den geçen akımı sınırlar. Direnç olmazsa LED ya da kartın pini bozulabilir.

**Neden 4 LED?**
4 basamakla 0-15 arası gösterilir. `ayarlar.h` içinde `LED_SAYISI` 7 yapılırsa 0-99 gösterilir.

**LED'ler neden soldan sağa 8, 4, 2, 1?**
İkilik sayılar da kâğıda yazdığımız sayılar gibi okunur: en küçük basamak en sağdadır. "on iki" deyince soldaki iki LED
yanar: 8 + 4 = 12, yani 1100.

**Mikrofonda neden üç sinyal kablosu var?**
SCK saat vuruşudur, WS "şimdi sol kanal" der, SD sesin kendisidir. Bu yönteme I2S denir.

## Arm ve RISC-V

**İki işlemciyi aynı anda kullandınız mı?**
Evet. Arm ana programı çalıştırıyor, RISC-V modelin çarpımlarını onunla paylaşıyor. `konus.py` içinde `/cekirdek`
yazınca kart ikisinin de kimliğini ve hız farkını gösteriyor.

**"Hack" tam olarak ne?**
Çipte iki çekirdek yuvası var, normalde ikisinde de aynı tür çalışıyor. Program çalışırken ikinci yuvayı kapatıyoruz,
çipin ARCHSEL yazmacına "RISC-V" yazıyoruz ve yuvayı yeniden açıyoruz. Sonra ona ayrı derlenmiş RISC-V programını
veriyoruz. (`riscv_cekirdek.cpp`)

**Neden iki ayrı program gerekti?**
Arm ile RISC-V'nin makine dili farklı, birinin programı öbüründe çalışmaz. Aynı C kodunu (`carpim_isi.h`) iki derleyiciyle
ayrı ayrı çevirdik.

**İşi nasıl paylaşıyorlar?**
Modelin hesabı binlerce küçük çarpım. İki çekirdek ortak bir sayaçtan "sıradaki" çarpımı alıyor. Sayaç bölünemez biçimde
artıyor, yani ikisi aynı anda istese bile aynı çarpım iki kez verilmiyor.

**Ne kazandırdı?**
"on iki" 122 ms yerine 79 ms'de çevriliyor, cevap aynı. Çarpımların yaklaşık %45'ini RISC-V yapıyor.

**RISC-V takılırsa ne olur?**
Arm 20 ms bekler, cevap gelmezse işi baştan kendisi yapar ve tek başına sürdürür.

**Kart bozulur mu?**
Hayır. Ayar kalıcı değil, kart yeniden başlayınca siliniyor.

## Tasarım

**Hangi tasarım desenleri var?**

| Desen | Nerede | Ne sağlıyor |
|---|---|---|
| Strategy | `IGirdi`: `SeriGirdi`, `MikrofonGirdi` | Yazı klavyeden de mikrofondan da gelebilir, ana program değişmez |
| Strategy | `IYardimci`: `RiscvCekirdek` | Çarpımlar tek çekirdekle de iki çekirdekle de yapılabilir |
| Observer | `IGosterge`: `LedGosterge`, `KartIsigi`, `SeriGosterge` | Sonuç bütün göstergelere aynı anda bildirilir |
| Adapter | `ISesKaynagi`: `I2sMikrofon`, `SeriSes` | Mikrofon kütüphanesi bizim arayüzümüze uydurulur; testte yerine başka kaynak konur |
| Facade | `DilModeli::cevapla`, `SesModeli::dinle` | Koca model tek bir fonksiyonla kullanılır |
| DIP (SOLID) | `arayuzler.h` | Ana program somut sınıflara değil arayüzlere bağlıdır |

**Kodu kim yazdı?**
Kod Claude (yapay zekâ) ile yazıldı. Ders zaten LLM kullanmayı şart koşuyor. Raporda da belirtiliyor.
