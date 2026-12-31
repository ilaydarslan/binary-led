# Ölçümler

31 Aralık 2026'da alınan sonuçlar. Raporun grafikleri bu dosyalardan çizilir.

| Dosya | İçinde ne var | Nasıl ölçüldü |
|---|---|---|
| `egitim.csv` | iki modelin eğitim boyunca hatası ve doğruluğu | `egitim/dil_egit.py` ve `egitim/ses_egit.py` çıktıları |
| `gercek_kayitlar.csv` | gruptan bir kişinin 100 kaydının her birinde modellerin ne duyduğu ve ne cevap verdiği | INMP441 mikrofonla, sessiz odada alınan kayıtlar; kayıtların kendisi depoda yoktur |
| `ses_dogrulugu.csv` | hızı, perdesi, yankısı ve gürültüsü değiştirilmiş kayıtlarda doğruluk | `egitim/ses_dene.py --adet 400` |
| `arm_riscv.csv` | gerçek kartta süreler: yalnız Arm, Arm + RISC-V birlikte | `testler/test_kart.py`, `test_kart_ses.py`, `test_kart_riscv.py` |
| `canli_deneme.csv` | mikrofona canlı söylenen 20 sayıda kartın duydukları (20'si de doğru) | `araclar/konus.py` |

`ilk`: ses modeli yalnızca bilgisayar sesleriyle eğitilmişken. `son`: gruptan bir kişinin kayıtları da eğitime katıldıktan
sonra. `egitimde_kullanildi` sütununda `hayır` yazan 16 kayıt eğitimden ayrı tutuldu.

`egitim.csv` içindeki `dogruluk_yuzde`, dil modelinde eğitimde geçmeyen yazıların, ses modelinde gruptan bir kişinin
eğitimde kullanılmayan kayıtlarının doğru oranıdır. Her adımda ölçülmediği için çoğu satırda boştur.
