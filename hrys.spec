# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller yapılandırması — Windows masaüstü uygulaması (Hafta 14 dağıtım).

Doğrudan çağırmayın; derleme betiğini kullanın:
    python tools/exe_derle.py
Betik bu spec ile PyInstaller'ı çalıştırır, Flet istemcisini exe'nin yanına açar
ve dağıtım zip'ini (dist/HRYS-windows.zip) üretir.

Notlar
- Tek dosya (onefile) yerine klasör (onedir) seçildi:
  * onefile her açılışta ~65 MB'ı geçici klasöre açar (yavaş açılış);
  * Flet masaüstü istemcisi (flet.exe + DLL'ler) çalışma anında zip'ten çıkarılmak
    zorunda kalır. Bazı güvenlik politikaları imzasız bir exe'nin DLL yazmasını
    engellediği için bu, test makinesinde "Permission denied" hatasına yol açtı.
  Onedir'de istemci derleme sırasında exe'nin yanına açılır (tools/exe_derle.py);
  main.py dondurulmuş modda FLET_VIEW_PATH'i bu klasöre yönlendirir.
- SQL migration dosyaları Python modülü olmadığı için 'datas' ile ayrıca eklenir.
"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

KOK = Path(SPECPATH)
AD = "HRYS"

datas = [
    (str(KOK / "app" / "data" / "migrations"), "app/data/migrations"),
    (str(KOK / "assets"), "assets"),
]
datas += collect_data_files("flet")
hiddenimports = collect_submodules("flet") + collect_submodules("flet_desktop") + ["anthropic"]

a = Analysis(
    ["main.py"],
    pathex=[str(KOK)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["pytest", "tkinter", "tests", "tools"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=AD,
    console=False,          # pencereli uygulama: günlük ~/.hrys/hrys.log dosyasına yazılır
    icon=str(KOK / "assets" / "icon.ico"),
    upx=False,
)

coll = COLLECT(exe, a.binaries, a.datas, name=AD, upx=False)
