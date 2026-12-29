"""ses_ozellik.py - Sesi, ağın okuyacağı "resme" çevirir (log-mel spektrogram).

Her 10 ms için sesin 32 frekans bandındaki gücü hesaplanır; bantlar kulağın duyuşuna göre (mel) dizilir.
Karttaki eşi: firmware/binary_led/src/ses_ozellik.cpp. Sayılar değişirse ikisi birlikte değişmeli.
"""
import wave

import numpy as np

ORNEKLEME = 16000
PENCERE = 512   # 32 ms
ADIM = 160      # 10 ms
MEL = 32
ARALIK = 11.0   # en güçlü andan bu kadar (doğal log; ~48 dB) aşağısı sessizlik sayılır

_hann = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(PENCERE) / PENCERE)).astype(np.float32)


def mel_suzgeci(buk=1.0):
    """(257, MEL) üçgen süzgeçler. buk: frekans eksenini esnetir (başka boğaz boyu = başka konuşmacı)."""
    def mel(f):
        return 2595 * np.log10(1 + f / 700)
    kose = 700 * (10 ** (np.linspace(mel(80), mel(7600), MEL + 2) / 2595) - 1) * buk
    f = np.arange(PENCERE // 2 + 1)[:, None] * ORNEKLEME / PENCERE
    sol, orta, sag = kose[:-2], kose[1:-1], kose[2:]
    return np.clip(np.minimum((f - sol) / (orta - sol), (sag - f) / (sag - orta)), 0, None).astype(np.float32)


_suzgec = mel_suzgeci()


def log_mel(ses, suzgec=_suzgec):
    """ses: -1..1 arası örnekler -> (kare, MEL) ham log güç."""
    n = 1 + (len(ses) - PENCERE) // ADIM
    kareler = np.lib.stride_tricks.as_strided(ses, (n, PENCERE), (ses.strides[0] * ADIM, ses.strides[0]))
    guc = np.abs(np.fft.rfft(kareler * _hann)) ** 2
    return np.log(guc.astype(np.float32) @ suzgec + 1e-6)


def olcekle(m):
    """Ses yüksekliğinden bağımsız hale getirir: en güçlü nokta 3, sessizlik 0."""
    return np.maximum(m - m.max() + ARALIK, 0) * (3 / ARALIK)


def wav_oku(yol):
    with wave.open(str(yol)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (ORNEKLEME, 1, 2):
            raise ValueError(f"{yol}: 16 kHz, tek kanal, 16 bit olmalı")
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
