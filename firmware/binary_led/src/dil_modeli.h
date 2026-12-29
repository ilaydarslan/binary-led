// dil_modeli.h - Sıfırdan eğitilen küçük Türkçe dil modelinin karttaki çıkarım kodu.
//
// Facade: dışarıya tek iş gösterir: cevapla("on iki") -> "1100". İçeride harfleri tek tek işler, her
// seferinde sıradaki harfin puanlarını hesaplar ve en yüksek puanlıyı seçer. egitim/nicemle.py
// içindeki Int8Model ile aynı hesabı yapar. Arduino'ya bağlı değildir, bilgisayarda da derlenir.
#pragma once
#include <stdint.h>

#include "harfler.h"
#include "matris.h"

// Eğitilen modelin boyutları (egitim/dil_modeli.py içindeki AYAR ile aynı olmalı)
constexpr int DIL_HARF = HARF_SAYISI;
constexpr int DIL_BOYUT = 64;    // her harf 64 sayılık bir vektörle anlatılır
constexpr int DIL_KATMAN = 5;
constexpr int DIL_BAS = 4;       // dikkat başı
constexpr int DIL_GIZLI = 172;   // ileri besleme genişliği
constexpr int DIL_BAGLAM = 64;   // en çok kaç harf birlikte görülür
constexpr int EN_UZUN_CEVAP = 9;

class DilModeli {
 public:
  DilModeli();

  // Türkçe yazıyı ikilik karşılığına çevirir: "on iki" -> "1100", sayı yoksa "?".
  // cikti en az EN_UZUN_CEVAP + 1 bayt olmalı. Cevabın harf sayısını döndürür.
  int cevapla(const char *yazi, char *cikti);

  // Model kendi başına bir satır yazar ("üç kedi gördüm=11"). cikti en az 2 * DIL_BAGLAM + 1 bayt.
  // sicaklik büyüdükçe daha az olası harfleri de seçer.
  void uret(char *cikti, float sicaklik, uint32_t (*rastgele)());

  // Bir harfi işler, sıradaki harf için DIL_HARF tane puan döndürür. konum 0'dan başlayıp birer artmalı.
  const float *ilerle(int harf, int konum);

 private:
  struct Katman {
    Matris q, k, v, o, w1, w3, w2;
    const float *norm1, *norm2;
  };
  void dikkat(int katman, int konum);
  void besleme(int katman);

  static constexpr int BD = DIL_BOYUT / DIL_BAS;
  Matris gomme_;
  Katman katman_[DIL_KATMAN];
  const float *normSon_;
  float x_[DIL_BOYUT];  // o anki harfin vektörü
  float puan_[DIL_HARF];
  // KV önbelleği: geçmiş harflerin k ve v vektörleri (int8) ve ölçekleri; her harf bir kez hesaplanır
  int8_t k_[DIL_KATMAN][DIL_BAGLAM][DIL_BOYUT], v_[DIL_KATMAN][DIL_BAGLAM][DIL_BOYUT];
  float kOlcek_[DIL_KATMAN][DIL_BAGLAM], vOlcek_[DIL_KATMAN][DIL_BAGLAM];
  float cos_[DIL_BAGLAM][BD / 2], sin_[DIL_BAGLAM][BD / 2];  // konum açıları (RoPE)
};
