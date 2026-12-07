"""Windows dağıtım paketini üretir: dist/HRYS-windows.zip (içinde HRYS/HRYS.exe).

Adımlar
1. PyInstaller'ı hrys.spec ile AYRI bir süreçte çalıştırır (klasör / onedir derlemesi).
2. Flet masaüstü istemcisini (flet-windows.zip) exe'nin yanına, HRYS/flet-istemci/ altına açar.
   main.py, dondurulmuş modda FLET_VIEW_PATH'i bu klasöre yönlendirir; böylece uygulama
   istemciyi çalışma anında indirmez ya da açmaz.
3. HRYS klasörünü zip'leyip proje içindeki dist/ klasörüne koyar (dist/ .gitignore'dadır).

Derleme klasörü varsayılan olarak OneDrive DIŞINDADIR (~/.hrys-derleme): OneDrive senkronizasyonu
derleme sırasında dosyaları kilitleyip PyInstaller'ın eski çıktıyı silmesini engelleyebiliyor.

Kullanım:
    python tools/exe_derle.py
    python tools/exe_derle.py --istemci C:/yol/flet-windows.zip

İstemci zip'i sırayla şuralarda aranır: --istemci, FLET_ISTEMCI_ZIP ortam değişkeni,
~/.flet-istemci/flet-windows.zip. Bulunamazsa indirme adresi yazdırılır.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
FLET_SURUM = "1.1.4"
ISTEMCI_URL = f"https://github.com/flet-dev/flet/releases/download/v{FLET_SURUM}/flet-windows.zip"


def istemci_bul(arguman: str | None) -> Path:
    adaylar = [arguman, os.environ.get("FLET_ISTEMCI_ZIP"), str(Path.home() / ".flet-istemci" / "flet-windows.zip")]
    for aday in filter(None, adaylar):
        if Path(aday).is_file():
            return Path(aday)
    sys.exit(f"flet-windows.zip bulunamadı. İndirip ~/.flet-istemci/ altına koyun:\n  {ISTEMCI_URL}")


def istemciyi_ac(zip_yolu: Path, hedef: Path) -> None:
    with zipfile.ZipFile(zip_yolu) as z:
        bozuk = z.testzip()
        if bozuk:
            sys.exit(f"İstemci zip'i bozuk ({bozuk}); yeniden indirin.")
        for deneme in range(1, 6):
            # Virüs tarayıcısı yeni yazılan DLL'leri tararken dosyayı kısa süre kilitleyebilir
            try:
                shutil.rmtree(hedef, ignore_errors=True)
                z.extractall(hedef)
                return
            except PermissionError as e:
                print(f"  açma denemesi {deneme} başarısız ({e}); yeniden denenecek...")
                time.sleep(3 * deneme)
    sys.exit("Flet istemcisi açılamadı.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--istemci", help="flet-windows.zip yolu")
    ap.add_argument("--derleme", default=str(Path.home() / ".hrys-derleme"), help="geçici derleme klasörü")
    a = ap.parse_args()

    istemci = istemci_bul(a.istemci)
    derleme = Path(a.derleme)
    dist = derleme / "dist"

    print("1/3 PyInstaller çalışıyor (birkaç dakika sürebilir)...")
    subprocess.run([sys.executable, "-m", "PyInstaller", str(KOK / "hrys.spec"), "--noconfirm",
                    "--workpath", str(derleme / "build"), "--distpath", str(dist)], check=True, cwd=KOK)

    uygulama = dist / "HRYS"
    print(f"2/3 Flet istemcisi açılıyor: {istemci}")
    istemciyi_ac(istemci, uygulama / "flet-istemci")
    if not (uygulama / "flet-istemci" / "flet" / "flet.exe").is_file():
        sys.exit("flet.exe beklenen yerde değil (flet-istemci/flet/flet.exe).")

    hedef_zip = KOK / "dist" / "HRYS-windows.zip"
    hedef_zip.parent.mkdir(exist_ok=True)
    print(f"3/3 Dağıtım zip'i: {hedef_zip}")
    with zipfile.ZipFile(hedef_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for dosya in sorted(uygulama.rglob("*")):
            if dosya.is_file():
                z.write(dosya, Path("HRYS") / dosya.relative_to(uygulama))
    print(f"Tamam. Exe: {uygulama / 'HRYS.exe'}  ({hedef_zip.stat().st_size / 1e6:.0f} MB zip)")


if __name__ == "__main__":
    main()
