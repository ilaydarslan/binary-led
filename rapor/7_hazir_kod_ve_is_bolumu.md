# 7. Hazır kod, yapay zekâ kullanımı ve iş bölümü

## Hazır kod ve araçlar

| Ne | Ne için |
|---|---|
| arduino-pico 6.5.0 (Earle Philhower) ve içindeki pico-sdk ile I2S kütüphanesi | kart programı, mikrofondan ses alma |
| arduino-cli 1.6.1 ve paketteki Arm ve RISC-V derleyicileri | derleme |
| Python, numpy | iki modelin eğitimi |
| pyserial, matplotlib | kartla konuşma, grafikler |
| Windows'un konuşma sesleri (Tolga, David, Zira, Mark) | ses modelinin eğitim kayıtları |
| g++ ve GitHub Actions | testler |

Hazır model ve hazır veri kümesi kullanılmadı. Dil modelinin yapısı stories260K örnek alınarak kuruldu, ağırlıkları
kullanılmadı. Türev alan eğitim kodu, iki model ve kart programındaki model hesabı projede yazıldı.

## Yapay zekâ kullanımı

Eğitim kodu, kart programı, araçlar ve bu raporun 4, 6 ve 7. bölümleri Claude (Anthropic) ile yazıldı. Öbür bölümler,
testler ve grafikler, ilgili üyenin kullandığı yapay zekâ aracıyla hazırlandı; araçların adı commit mesajlarında yazar.

## İş bölümü

| Üye | Yaptığı iş | Kullandığı yapay zekâ |
|---|---|---|
| (depo sahibi) | LED'lerin ve mikrofonun bağlanması, ses kaydı, canlı denemeler, çekirdek kod; raporun 4, 6 ve 7. bölümleri | Claude |
| (1. görev) | dil modelinin veri testleri, 40 sınama cümlesi; raporun 1 ve 2. bölümleri | (araç) |
| (2. görev) | ölçüm grafikleri; raporun 3 ve 5. bölümleri | (araç) |
