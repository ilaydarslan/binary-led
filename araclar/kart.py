"""kart.py - Pico 2'yi bulan ve onunla USB üzerinden konuşan ortak yardımcılar."""
import ctypes
import pathlib
import string
import time

import serial
import serial.tools.list_ports

PICO2 = (0x2E8A, 0x000F)  # USB üretici ve ürün numarası. NDN'deki Pico WH'ler 000A/F00A, Pico 2 W F00F'dir.


def seri_kapi():
    """Çalışan Pico 2'nin COM kapısı ("COM7") ya da None."""
    for p in serial.tools.list_ports.comports():
        if (p.vid, p.pid) == PICO2:
            return p.device
    return None


def boot_surucusu():
    """Yüklemeye hazır (BOOTSEL) RP2350 sürücüsü ("D:\\") ya da None. RP2040 kartlarına (RPI-RP2) dokunmaz."""
    var = ctypes.windll.kernel32.GetLogicalDrives()
    for i, harf in enumerate(string.ascii_uppercase):
        if var >> i & 1:
            bilgi = pathlib.Path(f"{harf}:/INFO_UF2.TXT")
            try:
                if "RP2350" in bilgi.read_text(errors="replace"):
                    return pathlib.Path(f"{harf}:/")
            except OSError:
                pass
    return None


def ac(kapi):
    """Seri kapıyı açar; kart yeni takıldıysa kapı listede görünse de henüz açılmıyor olabilir: None."""
    try:
        return serial.Serial(kapi, 115200, timeout=0.2)
    except serial.SerialException:
        return None


def yukleme_moduna_al(kapi):
    """Çalışan kartı düğmeye basmadan yükleme (BOOTSEL) moduna geçirir: kapıyı 1200 hızında açıp kapatmak yeter."""
    try:
        s = serial.Serial(kapi, 1200)
        s.dtr = False
        s.close()
    except serial.SerialException:
        pass  # kart yeniden başlarken kapı kaybolur


def bekle(fonk, saniye):
    """fonk() bir şey döndürene kadar bekler; süre dolarsa None."""
    son = time.time() + saniye
    while time.time() < son:
        s = fonk()
        if s:
            return s
        time.sleep(0.3)
    return None


class Kart:
    """Kartla satır satır konuşur."""

    def __init__(self, saniye=8):
        self.s = bekle(lambda: (k := seri_kapi()) and ac(k), saniye)
        if not self.s:
            raise SystemExit("Karta bağlanılamadı. Kartla konuşan başka bir pencere açıksa kapatın." if seri_kapi()
                             else "Kart bulunamadı. USB kablosu takılı mı?")
        self.kapi = self.s.port
        self.s.dtr = True
        time.sleep(0.3)
        self.s.reset_input_buffer()

    def yaz(self, satir):
        self.s.write((satir + "\n").encode("utf-8"))

    def oku(self, saniye=3.0):
        """Bir satır okur; gelmezse None."""
        son, veri = time.time() + saniye, b""
        while time.time() < son:
            veri += self.s.readline()
            if veri.endswith(b"\n"):
                return veri.decode("utf-8", "replace").strip()
        return None

    def sor(self, satir, saniye=5.0):
        self.yaz(satir)
        return self.oku(saniye)
