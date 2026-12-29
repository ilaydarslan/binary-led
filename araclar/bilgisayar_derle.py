"""bilgisayar_derle.py - Kart kodunun bilgisayarda da çalışan kısmını g++ ile derler (build/*.exe).

Başka betikler kullanır; tek başına çalıştırmak gerekmez.
"""
import pathlib
import shutil
import subprocess
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
KAYNAK = KOK / "firmware" / "binary_led" / "src"


def derle(ad, kaynaklar):
    """bilgisayar/<ad>.cpp ile verilen kart kaynaklarını derler, programın yolunu döndürür."""
    gxx = shutil.which("g++") or r"C:\MinGW\bin\g++.exe"
    if not pathlib.Path(gxx).is_file():
        sys.exit("g++ bulunamadı (MinGW gerekir).")
    girdiler = [KOK / "bilgisayar" / f"{ad}.cpp"] + [KAYNAK / k for k in kaynaklar]
    hedef = KOK / "build" / f"{ad}.exe"
    if hedef.exists() and hedef.stat().st_mtime > max(p.stat().st_mtime for p in [*girdiler, *KAYNAK.glob("*.h")]):
        return hedef  # kaynaklar değişmemiş
    hedef.parent.mkdir(exist_ok=True)
    # -msse2 -mfpmath=sse: ondalıklı hesap karttaki gibi 32 bit yapılsın (eski x87 birimi 80 bit kullanır)
    subprocess.run([gxx, "-std=c++14", "-O2", "-msse2", "-mfpmath=sse", "-Wall", "-Wextra", "-static",
                    *map(str, girdiler), "-o", str(hedef)], check=True)
    return hedef


DIL = ["matris.cpp", "harfler.cpp", "dil_modeli.cpp", "dil_agirliklari.cpp"]
SES = ["matris.cpp", "ses_ozellik.cpp", "konusma_yakala.cpp", "ses_modeli.cpp", "ses_agirliklari.cpp", "mikrofon_girdi.cpp"]
