// binary_led.ino - Türkçe söylenen ya da yazılan sayıyı ikilik olarak LED'lerde gösterir.
//
//   girdi (mikrofon / seri port) -> "on iki" -> dil modeli -> "1100" -> göstergeler (LED'ler, seri port)
//
// Çeviriyi if/else ya da tablo değil, sıfırdan eğitilen küçük bir Türkçe dil modeli yapar.
// Modelin ağır çarpımlarını çipin iki farklı işlemcisi aynı anda, paylaşarak yapar: Arm ve RISC-V.
// Kod Claude (yapay zekâ) ile yazıldı.
#include "ayarlar.h"
#include "src/dil_modeli.h"
#include "src/gostergeler.h"
#include "src/matris.h"
#include "src/riscv_cekirdek.h"
#include "src/seri_girdi.h"
#if MIKROFON
#include "src/i2s_mikrofon.h"
#include "src/mikrofon_girdi.h"
#include "src/seri_ses.h"
#endif

static DilModeli model;
static RiscvCekirdek riscv;

static SeriGirdi seriGirdi;
#if MIKROFON
static I2sMikrofon mikrofon(MIK_SCK, MIK_SD);
static MikrofonGirdi sesliGirdi(mikrofon);
static IGirdi *const girdiler[] = {&seriGirdi, &sesliGirdi};
#else
static IGirdi *const girdiler[] = {&seriGirdi};
#endif

static LedGosterge ledler(LED_PINLERI, LED_SAYISI);
static KartIsigi kartIsigi(LED_BUILTIN);
static SeriGosterge seriGosterge(LED_SAYISI);
static IGosterge *const gostergeler[] = {&seriGosterge, &ledler, &kartIsigi};
static const char *mikrofonDurumu = "yok";

// Bir yazıyı dil modeline verir, sonucu bütün göstergelere bildirir.
static void cevapla(const char *yazi) {
  char ikilik[EN_UZUN_CEVAP + 1];
  const uint32_t basla = millis();
  model.cevapla(yazi, ikilik);
  const Sonuc sonuc{yazi, ikilik, millis() - basla};
  for (IGosterge *o : gostergeler) o->goster(sonuc);
}

// Aynı cümleyi verilen yardımcıyla (nullptr: yalnız Arm) çevirir, süresini yazar.
static void sureOlc(const char *ad, IYardimci *yardimci) {
  char ikilik[EN_UZUN_CEVAP + 1];
  yardimciAta(yardimci);
  const uint32_t basla = micros();
  model.cevapla("lambaları on iki yap", ikilik);
  Serial.printf("  %s: %s  [%lu ms]\n", ad, ikilik, (unsigned long)((micros() - basla + 500) / 1000));
}

// Çekirdeklerin türünü ve işi paylaşmanın ne kazandırdığını gösterir.
static void cekirdekler() {
  riscv.tanit();
  Serial.println("\"lambaları on iki yap\" cümlesini çevirme süresi:");
  sureOlc("yalnız Arm  ", nullptr);
  if (!riscv.acik()) return;
  riscv.payiSifirla();
  sureOlc("Arm + RISC-V", &riscv);
  Serial.printf("  çarpımların %%%d kadarını RISC-V yaptı\n", riscv.payi());
}

static uint32_t rastgele() { return rp2040.hwrand32(); }

// Pico 2'de GP24, USB'nin 5 voltunu görür; Pico 2 W'de aynı pin Wi-Fi çipine gider ve boştur.
static const char *kartTuru() {
  pinMode(24, INPUT_PULLDOWN);
  delay(2);
  return digitalRead(24) ? "Pico 2" : "Pico 2 W (yanlış kart!)";
}

#if MIKROFON
static bool mikrofonAcik = false;

// Mikrofonu açar ya da kapatır. Kapalıyken kart hiçbir şey duymaz, yazıyla çalışmaya devam eder.
static void mikrofonuAyarla(bool acik) {
  if (mikrofonAcik) mikrofon.kapat();
  mikrofonAcik = acik && mikrofon.basla();
  sesliGirdi.kaynakDegistir(mikrofon);  // ortamın gürültüsünü baştan öğrensin
  mikrofonDurumu = mikrofonAcik ? "açık" : acik ? "BAŞLATILAMADI" : "kapalı";
}

// Kablo denetimi: 5 saniye boyunca mikrofondan gelen sesin yüksekliğini yazar.
static void sesDuzeyi() {
  int16_t ornek[SES_ADIM];
  for (int i = 0; i < 20; i++) {
    int alt = 32767, ust = -32768;
    for (int n = 0; n < SES_HIZI / 4;) {
      const int k = mikrofon.oku(ornek, SES_ADIM);
      for (int j = 0; j < k; j++) alt = min(alt, (int)ornek[j]), ust = max(ust, (int)ornek[j]);
      n += k;
    }
    if (alt == ust) {
      Serial.println("ses gelmiyor: mikrofonun kablolarını denetleyin");
      continue;
    }
    const int db = (int)(20 * log10f((ust - alt) / 65536.0f));
    Serial.printf("ses düzeyi %d dB ", db);
    for (int j = -72; j < db; j += 3) Serial.print('#');
    Serial.println();
  }
}

// Bilgisayara ham ses yollar (16 bit, 16 kHz). araclar/ses_kaydet.py --kart kullanır.
static void kayit(int saniye) {
  int16_t ornek[SES_ADIM];
  int kalan = saniye * SES_HIZI;
  Serial.printf("KAYIT %d\n", kalan);
  while (kalan > 0) {
    const int n = mikrofon.oku(ornek, min(kalan, SES_ADIM));
    Serial.write((const uint8_t *)ornek, n * sizeof ornek[0]);
    kalan -= n;
  }
}

// Sınama: bilgisayarın yolladığı sesi mikrofondan geliyormuş gibi dinler (testler/test_kart_ses.py).
static void dinlet(int32_t adet) {
  static SeriSes ses;
  char yazi[100];
  ses.basla(adet);
  sesliGirdi.kaynakDegistir(ses);
  while (!ses.bitti())
    if (sesliGirdi.al(yazi, sizeof yazi)) cevapla(yazi);
  sesliGirdi.kaynakDegistir(mikrofon);
  Serial.println("DİNLETME BİTTİ");
}
#endif

static void komut(const char *k) {
  if (!strcmp(k, "/led")) {
    ledler.deneme();
  } else if (!strcmp(k, "/uret")) {  // modelin kendi kurduğu cümle: dil modeli olduğunun kanıtı
    char cumle[2 * DIL_BAGLAM + 1];
    model.uret(cumle, 0.8f, rastgele);
    Serial.printf("model yazdı: %s\n", cumle);
  } else if (!strcmp(k, "/bilgi")) {
    Serial.printf("binary_led  kart:%s  çekirdekler:%s  mikrofon:%s  LED pinleri:%s  işlemci:%lu MHz  boş bellek:%d KB\n",
                  kartTuru(), riscv.acik() ? "Arm + RISC-V" : "Arm", mikrofonDurumu, ledler.pinler(),
                  (unsigned long)(rp2040.f_cpu() / 1000000), rp2040.getFreeHeap() / 1024);
  } else if (!strcmp(k, "/cekirdek")) {
    cekirdekler();
#if MIKROFON
  } else if (!strcmp(k, "/mikrofon")) {
    mikrofonuAyarla(!mikrofonAcik);
    Serial.printf("mikrofon %s\n", mikrofonDurumu);
  } else if (!mikrofonAcik && (!strcmp(k, "/ses") || !strncmp(k, "/kayit ", 7))) {
    Serial.println("mikrofon kapalı, açmak için: /mikrofon");
  } else if (!strcmp(k, "/ses")) {
    sesDuzeyi();
  } else if (!strncmp(k, "/kayit ", 7)) {
    kayit(constrain(atoi(k + 7), 1, 10));
  } else if (!strncmp(k, "/dinlet ", 8)) {
    dinlet(atol(k + 8));
#endif
  } else {
    Serial.println("komutlar: /led (LED denemesi)  /uret (model cümle yazsın)  /cekirdek (Arm ve RISC-V)  "
                   "/mikrofon (aç ya da kapat)  /ses (mikrofon denemesi)  /bilgi");
  }
}

void setup() {
  Serial.begin(115200);
  if (RISCV_YARDIM && riscv.ac()) yardimciAta(&riscv);
  kartIsigi.basla();
  ledler.basla();
#if MIKROFON
  mikrofonuAyarla(true);
#endif
}

void loop() {
  static char yazi[160];
  for (IGirdi *g : girdiler) {
    if (!g->al(yazi, sizeof yazi)) continue;
    if (yazi[0] == '/') komut(yazi);
    else cevapla(yazi);
  }
  for (IGosterge *o : gostergeler) o->guncelle();
}
