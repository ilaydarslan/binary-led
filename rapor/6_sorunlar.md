# 6. Karşılaşılan sorunlar

**Model insan sesini anlamadı.** İlk ses modeli yalnızca bilgisayarın konuşma sesleriyle eğitilmişti ve onları iyi
anlıyordu. Gruptan bir kişinin 0-15 arası 64 kaydında ise yalnızca 41'ini doğru anladı. Konuşan kişi "bir"in r'sini hışırtılı
söylüyor, model bunu "biç" ya da "biz" diye yazıyordu. Aynı kişinin 100 kaydı eğitime katılınca 64 kaydın hepsi doğru çıktı,
eğitimde kullanılmayan 16 kayıt da bunların içinde.

**"on bir" denince 15 yandı.** İlk canlı denemede ses modeli "onbiş" yazdı, dil modeli bunu "on beş"e benzetti. Dil
modeline, insan sesinde çıkan yanlış duyuşlar da öğretildi. İlk denemenin yan etkisi oldu: model sayı olmayan sözcükleri de
daha sık sayı sandı (bu sözcüklerde doğruluk %88'den %82'ye indi), çünkü eklenen kayıtlarda sayı olmayan sözcük azdı ve
onlar eski örneklerin yerine geçmişti. Kayıtlar eskilerin üstüne eklenince oran %85'e çıktı, "on bir" hatası da düzeldi.
Son canlı denemede 20 sayının 20'si doğru yandı; "on bir" bunların içinde altı kez söylendi.

**Mikrofonda alçak bir uğultu vardı.** Nefes ve hava akımı, kulakla duyulmayan ama güçlü bir dalgalanma yapıyordu. Yüksek
sesle birleşince kayıt sınırına dayanabilirdi. Kart programına 50 Hz'in altını kesen bir süzgeç eklendi, mikrofon kazancı
yarıya indirildi.

**Arm, RISC-V'yi beklerken uyku durumunda kaldı.** Hazır kütüphanenin bekleme işlevi Arm çekirdeğini uyutuyor, RISC-V'nin
yolladığı haber onu uyandırmıyordu. Her iş yaklaşık 1 ms geç bitiyordu. Bekleme döngüsü elle yazıldı, gecikme kalktı.

**Derleyici RISC-V programını Arm programı sandı.** Arduino, proje klasöründeki her C dosyasını Arm için derliyor. RISC-V
kaynağı ayrı bir klasöre alındı, ayrı bir derleyiciyle makine koduna çevrilip ana programa dizi olarak konuyor.

**Dil modeli flash'tan yavaş çalıştı.** Ağırlıklar RAM'e alınınca hesap yaklaşık 3 kat hızlandı. Karşılığında programın
tamamı RAM'in %82'sini kullanıyor.

**Kart kodu ile Python bir yazıda farklı cevap verdi.** Seksen tane "x" harfinden oluşan anlamsız yazıda "0" ile "?"
neredeyse eşit puan almıştı, küçük bir yuvarlama farkı seçimi değiştirdi. Testler artık böyle başa baş durumları ayrı sayıyor.

**Breadboard'daki harfler şemaya uymadı.** Bizim breadboard'da A sırası üstte, şemada altta çiziliydi. Şema ve kurulum
adımları elimizdeki breadboard'a göre yeniden çizildi.

## Bilinen sınırlar

- Gerçek insan sesi yalnızca bir kişiyle denendi. Hiç duymadığı birini daha az anlaması beklenir.
- Yakında başkaları konuşursa kart onların sözünü de sayı sanabilir.
- "on" ile "iki" arasında 0,4 saniyeden uzun durulursa iki ayrı sayı duyar.
- 4 LED ile 0-15 gösterilir. Model 99'a kadar bilir, 100 ve üstüne "?" der.
