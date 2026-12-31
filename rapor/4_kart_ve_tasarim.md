# 4. Kart programı ve tasarım

Kart programı C++ ile yazıldı ve Raspberry Pi Pico 2 üzerinde çalışıyor (`firmware/binary_led/`).

## Programın akışı

Program açılınca RISC-V çekirdeğini başlatır, LED'leri sırayla yakıp dener ve mikrofonu açar. Sonra durmadan aynı döngüyü
çalıştırır. Kısaltılmış hâli:

```cpp
void loop() {
  for (IGirdi *g : girdiler)                    // klavye (USB) ve mikrofon
    if (g->al(yazi, sizeof yazi)) cevapla(yazi);
  for (IGosterge *o : gostergeler) o->guncelle();  // LED'ler, karttaki ışık, seri port
}
```

`cevapla`, yazıyı dil modeline verir ve sonucu bütün göstergelere bildirir. Bir girdide hazır yazı yoksa `al` beklemeden
döner, böylece klavye ile mikrofon birbirini durdurmaz.

## Modellerin karta konması

- `egitim/nicemle.py`, iki modelin ağırlıklarını 1 baytlık tam sayılara (int8) çevirip C dizisi olarak programa gömer.
- Dil modelinin 250 KB'lık ağırlıkları RAM'de durur. Aynı hesap, ağırlıklar flash'tan okununca yaklaşık 3 kat yavaş
  çalışıyordu. Ses modelinin ağırlıkları flash'ta kalır.
- Dil modeli yazıyı harf harf işler ve her harfin ara sonuçlarını saklar. Bu yüzden her harf bir kez hesaplanır, harf
  başına yaklaşık 9 ms sürer.
- Aynı C++ kodu bilgisayarda da derlenir. 1.455 yazıda Python'daki modelle karşılaştırıldı: anlamsız bir yazı dışında
  hepsinde aynı cevap çıktı. Gerçek kartta denenen 161 yazının hepsinde de cevap aynıydı.

## Arm ve RISC-V aynı anda

Pico 2'nin çipinde (RP2350) iki çekirdek yuvası vardır. Her yuvada hem bir Arm Cortex-M33 hem bir RISC-V Hazard3 bulunur,
ama normal programlar iki yuvada da aynı türü kullanır. Bu projede ikisi birlikte çalışır:

1. Ana program 0. yuvada Arm olarak başlar, 1. yuvayı kapatır.
2. Çipin `ARCHSEL` yazmacına "1. yuva RISC-V olsun" yazar ve yuvayı yeniden açar.
3. Ayrı derlenmiş 296 baytlık RISC-V programını belleğe koyup o çekirdekte başlatır. İki işlemcinin makine dili farklı
   olduğu için aynı C kodu (`carpim_isi.h`) iki kez derlenir.
4. Modellerin ağır hesabı çok sayıda küçük çarpımdır. İki çekirdek sıradaki çarpımı ortak bir sayaçtan alır. Sayaç bölünemez
   biçimde artar, bu yüzden aynı çarpım iki kez yapılmaz ve boşta kalan çekirdek beklemez.
5. RISC-V 20 ms içinde cevap vermezse Arm işi baştan yapar ve tek başına sürdürür. Bu durum RISC-V bilerek durdurularak
   denendi.

| Gerçek kartta ölçülen süre | Yalnız Arm | Arm + RISC-V |
|---|---|---|
| "on iki" yazısını çevirme | 122 ms | 79 ms |
| "lambaları on iki yap" yazısını çevirme | 275 ms | 180 ms |
| Söylenen bir sözün harflerini yazma (ortalama) | 254 ms | 159 ms |

Çarpımların sonucu tam sayı olduğu için hangi çekirdeğin yaptığı cevabı değiştirmez. Ayar kalıcı değildir, kart yeniden
başlayınca silinir. `/cekirdek` komutu iki işlemcinin kimliğini ve hız farkını gösterir.

## Tasarım desenleri

| Desen | Nerede | Ne sağlıyor |
|---|---|---|
| Strategy | `IGirdi`: `SeriGirdi`, `MikrofonGirdi` | Yazı klavyeden de mikrofondan da gelebilir, ana döngü değişmez |
| Strategy | `IYardimci`: `RiscvCekirdek` | Çarpımlar tek çekirdekle de iki çekirdekle de yapılabilir |
| Observer | `IGosterge`: `LedGosterge`, `KartIsigi`, `SeriGosterge` | Sonuç bir kez bildirilir, her gösterge kendi yoluyla gösterir |
| Adapter | `ISesKaynagi`: `I2sMikrofon`, `SeriSes` | Mikrofon kütüphanesi bizim arayüzümüze uydurulur; sınamada yerine USB'den gelen ses konur |
| Facade | `DilModeli::cevapla`, `SesModeli::dinle` | Koca model tek bir fonksiyonla kullanılır |

```mermaid
flowchart LR
  K[SeriGirdi] -- IGirdi --> D["ana döngü"]
  M[MikrofonGirdi] -- IGirdi --> D
  I[I2sMikrofon] -- ISesKaynagi --> M
  S[SeriSes] -- ISesKaynagi --> M
  D --> C[DilModeli]
  R[RiscvCekirdek] -- IYardimci --> C
  D -- IGosterge --> L[LedGosterge]
  D -- IGosterge --> A[KartIsigi]
  D -- IGosterge --> P[SeriGosterge]
```

## SOLID

- **Tek sorumluluk:** Her sınıf tek iş yapar. Örneğin `SesOzellik` sesi spektrograma çevirir, `KonusmaYakala` konuşmanın
  başını ve sonunu bulur, `SesModeli` harfleri yazar.
- **Açık/kapalı:** Karta bir ekran eklemek için `IGosterge`'den yeni bir sınıf yazıp listeye koymak yeter, var olan kod
  değişmez.
- **Yerine geçme:** Mikrofon yerine `SeriSes` konunca program farkı bilmez. Ses tanıma gerçek kartta böyle sınandı.
- **Arayüz ayrımı:** Arayüzler küçüktür, her birinde bir ya da iki işlev vardır.
- **Bağımlılığı tersine çevirme:** Ana döngü somut sınıfları değil `arayuzler.h` içindeki arayüzleri kullanır.
