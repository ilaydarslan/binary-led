// harfler.h - Modelin alfabesi ve yazıyı sadeleştirme (egitim/harfler.py'nin C++ karşılığı).
#pragma once

constexpr int HARF_SAYISI = 47;
constexpr int SATIR = 0;            // "\n": hem başlangıç hem bitiş işareti
constexpr int EN_UZUN_ISTEM = 54;   // harf

// UTF-8 yazıyı harf numaralarına çevirir: "ON İKİ!" -> "on iki". Tanınmayan işaretler boşluk olur,
// boşluklar teklenir. Harf sayısını döndürür (en çok EN_UZUN_ISTEM).
int sadelestir(const char *utf8, int *numara);

int harfNumarasi(unsigned kod);          // Unicode kodu -> alfabedeki sıra, yoksa -1
const char *harfYazisi(int numara);      // numara -> UTF-8 yazı
