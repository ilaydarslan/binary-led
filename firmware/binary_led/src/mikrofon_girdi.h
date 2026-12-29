// mikrofon_girdi.h - Strategy: yazının mikrofondan gelen biçimi.
//
//   ses kaynağı -> 10 ms'lik kareler -> konuşulan parça -> ses modeli -> "oniki"
//
// Sesin nereden geldiğini bilmez (ISesKaynagi): INMP441, sınamalarda USB'den yollanan ses ya da dosya.
#pragma once
#include "arayuzler.h"
#include "konusma_yakala.h"
#include "ses_modeli.h"
#include "ses_ozellik.h"

class MikrofonGirdi : public IGirdi {
 public:
  explicit MikrofonGirdi(ISesKaynagi &kaynak) : kaynak_(&kaynak) {}
  bool al(char *yazi, int boy) override;
  void kaynakDegistir(ISesKaynagi &kaynak);  // yeni kaynağın gürültüsünü baştan öğrenir

 private:
  ISesKaynagi *kaynak_;
  SesOzellik ozellik_;
  KonusmaYakala yakala_;
  SesModeli model_;
};
