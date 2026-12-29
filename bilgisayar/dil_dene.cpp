// dil_dene.cpp - Karttaki dil modeli kodunun aynısını bilgisayarda çalıştırır.
//   dil_dene            her satırda bir yazı okur, ikilik karşılığını yazar
//   dil_dene --puan     ayrıca ilk cevap harfi için modelin 47 puanını yazar (Python ile karşılaştırma)
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>

#include "../firmware/binary_led/src/dil_modeli.h"

static DilModeli model;

int main(int argc, char **argv) {
  const bool puanli = argc > 1 && !strcmp(argv[1], "--puan");
  std::string satir;
  while (std::getline(std::cin, satir)) {
    char cevap[EN_UZUN_CEVAP + 1];
    model.cevapla(satir.c_str(), cevap);
    std::printf("%s", cevap);
    if (puanli) {
      int harf[EN_UZUN_ISTEM], konum = 0;
      const int n = sadelestir(satir.c_str(), harf);
      model.ilerle(SATIR, konum++);
      for (int i = 0; i < n; i++) model.ilerle(harf[i], konum++);
      const float *p = model.ilerle(harfNumarasi('='), konum);
      for (int h = 0; h < DIL_HARF; h++) std::printf("\t%.6g", p[h]);
    }
    std::printf("\n");
    std::fflush(stdout);
  }
}
