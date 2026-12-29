// seri_girdi.h - Bilgisayardan USB ile gelen yazıyı satır satır okur (Strategy: IGirdi).
#pragma once
#include "arayuzler.h"

class SeriGirdi : public IGirdi {
 public:
  bool al(char *yazi, int boy) override;

 private:
  char satir_[160];
  int n_ = 0;
};
