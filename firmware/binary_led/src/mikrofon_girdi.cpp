#include "mikrofon_girdi.h"

void MikrofonGirdi::kaynakDegistir(ISesKaynagi &kaynak) {
  kaynak_ = &kaynak;
  ozellik_.basaDon();
  yakala_.sifirla();
}

bool MikrofonGirdi::al(char *yazi, int boy) {
  int16_t ornek[SES_ADIM];
  float mel[SES_MEL];
  while (const int n = kaynak_->oku(ornek, SES_ADIM)) {
    for (int i = 0; i < n; i++) {
      if (!ozellik_.ekle(ornek[i], mel) || !yakala_.ekle(mel)) continue;
      model_.dinle(yakala_.kareler(), yakala_.kareSayisi(), yazi, boy);
      yakala_.basaDon();
      if (yazi[0]) return true;
    }
  }
  return false;
}
