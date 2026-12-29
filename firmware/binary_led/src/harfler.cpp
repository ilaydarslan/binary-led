#include "harfler.h"

// Sıra egitim/harfler.py içindeki ALFABE ile aynı olmalı.
static const unsigned ALFABE[HARF_SAYISI] = {
    '\n', ' ', '\'', '=', '?', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 0xE7 /*ç*/, 'd',
    'e', 'f', 'g', 0x11F /*ğ*/, 'h', 0x131 /*ı*/, 'i', 'j', 'k', 'l', 'm', 'n', 'o', 0xF6 /*ö*/, 'p', 'q', 'r', 's',
    0x15F /*ş*/, 't', 'u', 0xFC /*ü*/, 'v', 'w', 'x', 'y', 'z'};

int harfNumarasi(unsigned kod) {
  for (int i = 0; i < HARF_SAYISI; i++)
    if (ALFABE[i] == kod) return i;
  return -1;
}

const char *harfYazisi(int numara) {
  static char yazi[3];
  unsigned k = ALFABE[numara];
  if (k < 0x80) {
    yazi[0] = (char)k;
    yazi[1] = 0;
  } else {  // Türkçe harfler UTF-8'de iki bayttır
    yazi[0] = (char)(0xC0 | (k >> 6));
    yazi[1] = (char)(0x80 | (k & 0x3F));
    yazi[2] = 0;
  }
  return yazi;
}

static unsigned kucult(unsigned k) {
  switch (k) {
    case 'I': return 0x131;                     // I -> ı (Türkçe kural)
    case 0x130: return 'i';                     // İ -> i
    case 0x11E: return 0x11F;                   // Ğ
    case 0x15E: return 0x15F;                   // Ş
    case 0xC2: case 0xE2: return 'a';           // Â â
    case 0xCE: case 0xEE: return 'i';           // Î î
    case 0xDB: case 0xFB: return 'u';           // Û û
    case 0x2019: case '`': return '\'';         // ’
  }
  if ((k >= 'A' && k <= 'Z') || k == 0xC7 || k == 0xD6 || k == 0xDC) return k + 32;  // A-Z, Ç, Ö, Ü
  return k;
}

// Sıradaki Unicode kodunu okur; bozuk baytları boşluk sayar.
static unsigned oku(const unsigned char *&p) {
  unsigned b = *p++;
  if (b < 0x80) return b;
  int ek = b >= 0xF0 ? 3 : b >= 0xE0 ? 2 : b >= 0xC0 ? 1 : 0;
  unsigned k = b & (0x3F >> ek);
  if (!ek) return ' ';
  while (ek-- > 0) {
    if ((*p & 0xC0) != 0x80) return ' ';
    k = (k << 6) | (*p++ & 0x3F);
  }
  return k;
}

int sadelestir(const char *utf8, int *numara) {
  const int BOSLUK = harfNumarasi(' ');
  const unsigned char *p = (const unsigned char *)utf8;
  int n = 0;
  bool bosluk = false;
  while (*p && n < EN_UZUN_ISTEM) {
    unsigned k = kucult(oku(p));
    int h = (k == '\n' || k == '=' || k == '?') ? -1 : harfNumarasi(k);
    if (h < 0 || h == BOSLUK) {
      bosluk = n > 0;
      continue;
    }
    if (bosluk && n + 1 < EN_UZUN_ISTEM) numara[n++] = BOSLUK;
    else if (bosluk) break;
    bosluk = false;
    numara[n++] = h;
  }
  return n;
}
