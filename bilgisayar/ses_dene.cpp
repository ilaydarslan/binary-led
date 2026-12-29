// ses_dene.cpp - Karttaki ses tanıma kodunun aynısını bilgisayarda çalıştırır.
//   ses_dene --kayit   girdi: [int32 örnek sayısı][int16 örnekler]... Her kayıt için bir satır yazar:
//                      yazı ve her an için 30 puan (Python ile karşılaştırma)
//   ses_dene --akis    girdi: tek uzun ses (int16). Mikrofondan geliyormuş gibi dinler; duyduğu her
//                      sayı için bir satır: bittiği an (saniye), yazı, dil modelinin cevabı
#include <fcntl.h>
#include <io.h>

#include <cstdio>
#include <cstring>
#include <vector>

#include "../firmware/binary_led/src/dil_modeli.h"
#include "../firmware/binary_led/src/mikrofon_girdi.h"

// Adapter: standart girdiden gelen sesi mikrofon yerine koyar
class DosyaKaynagi : public ISesKaynagi {
 public:
  int oku(int16_t *ornek, int adet) override {
    const int n = (int)std::fread(ornek, sizeof *ornek, adet, stdin);
    okunan += n;
    return n;
  }
  long okunan = 0;
};

static void kayitlar() {
  static SesOzellik ozellik;
  static SesModeli model;
  static float mel[EN_COK_KARE * SES_MEL], puan[(EN_COK_KARE + 1) / 2 * SES_HARF];
  int32_t adet;
  while (std::fread(&adet, sizeof adet, 1, stdin) == 1) {
    std::vector<int16_t> ses(adet);
    if ((int32_t)std::fread(ses.data(), sizeof ses[0], adet, stdin) != adet) break;
    int kare = 0;
    ozellik.basaDon();
    for (int16_t o : ses)
      if (kare < EN_COK_KARE) kare += ozellik.ekle(o, mel + kare * SES_MEL);
    char yazi[100];
    model.dinle(mel, kare, yazi, sizeof yazi, puan);
    std::printf("%s", yazi);
    for (int i = 0; i < (kare + 1) / 2 * SES_HARF; i++) std::printf("\t%.5g", puan[i]);
    std::printf("\n");
  }
}

static void akis() {
  static DosyaKaynagi kaynak;
  static MikrofonGirdi mikrofon(kaynak);
  static DilModeli dil;
  char yazi[100], ikilik[EN_UZUN_CEVAP + 1];
  while (mikrofon.al(yazi, sizeof yazi)) {
    dil.cevapla(yazi, ikilik);
    std::printf("%.2f\t%s\t%s\n", (double)kaynak.okunan / SES_HIZI, yazi, ikilik);
  }
}

int main(int argc, char **argv) {
  _setmode(0, _O_BINARY);  // 0: standart girdi; ses bayt bayt, değiştirilmeden okunsun
  if (argc > 1 && !std::strcmp(argv[1], "--akis")) akis();
  else kayitlar();
}
