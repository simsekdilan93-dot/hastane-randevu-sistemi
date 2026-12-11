# Araçlar

Exe derleme, ekran görüntüsü, simge üretimi, OOP gösterimi.

6 dosya · 992 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`hrys.spec`](#hrysspec) — PyInstaller derleme ayarı: exe'ye hangi dosyaların gireceği.
- [`tools/ekran_goruntusu.py`](#toolsekran_goruntusupy) — Arayüz duman testi + ekran görüntüsü üretici.
- [`tools/exe_derle.py`](#toolsexe_derlepy) — Windows dağıtım paketini üretir: dist/HRYS-windows.zip (içinde HRYS/HRYS.exe).
- [`tools/ikon_uret.py`](#toolsikon_uretpy) — Uygulama simgesini üretir (assets/icon.png ve assets/icon.ico) — yalnızca standart kütüphane.
- [`tools/kodlari_topla.py`](#toolskodlari_toplapy) — Projenin tüm kodunu okunabilir belgelerde toplar: "ne nerede?"
- [`tools/nesne_ornekleri.py`](#toolsnesne_ornekleripy) — Nesne yönelimli programlama kavramlarını projenin GERÇEK sınıflarıyla gösterir.

---

## `hrys.spec`

**Ne işe yarar:** PyInstaller derleme ayarı: exe'ye hangi dosyaların gireceği.

**Dosya:** [`hrys.spec`](../../hrys.spec) · 61 satır

````python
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
datas += collect_data_files("flet") + collect_data_files("fpdf")
hiddenimports = collect_submodules("flet") + collect_submodules("flet_desktop") + ["anthropic"]
# PDF (KVKK veri dökümü): fontTools yazı tipi tablolarını çalışma anında adıyla içe aktarır
hiddenimports += collect_submodules("fpdf") + collect_submodules("fontTools.ttLib") + collect_submodules("fontTools.subset")

a = Analysis(
    ["main.py"],
    pathex=[str(KOK)],
    datas=datas,
    hiddenimports=hiddenimports,
    # resvg/tkinter/cookiecutter: flet-cli (APK aracı) bağımlılıkları; uygulama kullanmaz.
    # PIL artık dışlanmaz: fpdf2 (PDF) Pillow'u içe aktarır.
    excludes=["pytest", "tkinter", "_tkinter", "tests", "tools", "resvg_py", "cookiecutter", "flet_cli"],
    noarchive=False,
)
# flet-cli kuruluysa onun PyInstaller hook'u istemciyi bir de zip olarak pakete ekler (~44 MB).
# İstemci zaten exe'nin yanına açılmış olarak konuyor (tools/exe_derle.py), bu kopya gereksiz.
a.datas = [d for d in a.datas if not d[0].replace("\\", "/").endswith("flet_desktop/app/flet-windows.zip")]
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
````

---

## `tools/ekran_goruntusu.py`

**Ne işe yarar:** Arayüz duman testi + ekran görüntüsü üretici.

**İçinde:** Sınıflar: `HataToplayici`, `Olay` · Fonksiyonlar: `bul`, `main`

**Dosya:** [`tools/ekran_goruntusu.py`](../../tools/ekran_goruntusu.py) · 215 satır

````python
"""Arayüz duman testi + ekran görüntüsü üretici.

Gerçek Flet masaüstü istemcisini açar, her rolle giriş yapıp tüm sayfaları gezer,
bazı formları programla doldurur ve her adımın ekran görüntüsünü docs/ekranlar/
klasörüne kaydeder. Bir sayfa oluşturulurken hata çıkarsa raporlar ve 1 ile çıkar.

Kullanım:  python tools/ekran_goruntusu.py
(Ayrı, geçici bir veritabanı kullanır; asıl veritabanınıza dokunmaz.)
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
os.environ.setdefault("HRYS_DB", str(Path(tempfile.mkdtemp()) / "ekran.db"))
os.environ.setdefault("HRYS_PAROLA_ITERASYON", "1000")
os.environ.setdefault("HRYS_AI_ETKIN", "0")

import flet as ft  # noqa: E402

from app.data.seed import DEMO_HESAPLAR  # noqa: E402
from main import ROTALAR, konteyner_hazirla  # noqa: E402
from app.ui.uygulama import Uygulama  # noqa: E402

CIKTI = KOK / "docs" / "ekranlar"
HATALAR: list[str] = []


class HataToplayici(logging.Handler):
    def emit(self, kayit):
        if kayit.levelno >= logging.ERROR:
            HATALAR.append(self.format(kayit))


def bul(kok, kosul):
    """Kontrol ağacında koşula uyan ilk kontrolü bulur."""
    yigin = [kok]
    while yigin:
        c = yigin.pop(0)
        if c is None:
            continue
        if kosul(c):
            return c
        for alan in ("controls", "content", "destinations"):
            alt = getattr(c, alan, None)
            if isinstance(alt, list):
                yigin.extend(alt)
            elif isinstance(alt, ft.Control):
                yigin.append(alt)
    return None


class Olay:
    def __init__(self, control):
        self.control = control


async def main(page: ft.Page):
    CIKTI.mkdir(parents=True, exist_ok=True)
    # Görüntüler sırayla numaralanır; araya ekran eklenince eski numaralı dosyalar kalmasın.
    # Yalnızca bu aracın ürettiği "NN_ad.png" biçimindeki dosyalar silinir.
    for eski in CIKTI.glob("[0-9][0-9]_*.png"):
        eski.unlink()
    page.window.width, page.window.height = 1280, 860
    k = konteyner_hazirla()
    # Tek ve kalıcı bir Screenshot denetimi: her rota değişiminde yalnızca içindeki kök
    # değişir. (Her seferinde yeni Screenshot oluşturmak eski bir kareyi yakalatıyordu.)
    tasiyici = ft.Container(expand=True)
    kapsayici = {"ss": ft.Screenshot(tasiyici, expand=True)}
    asil_add = page.add

    def sarmalayarak_ekle(*kontroller):
        # Uygulama her rota değişiminde page.controls.clear() + page.add(kok) yapar
        tasiyici.content = kontroller[0]
        return asil_add(kapsayici["ss"], *kontroller[1:])

    page.add = sarmalayarak_ekle
    app = Uygulama(page, k, ROTALAR)
    sayac = {"n": 0}

    async def cek(ad: str, bekle: float = 1.2):
        await asyncio.sleep(bekle)
        try:
            # page.take_screenshot() masaüstü istemcisinde boş döndüğü için sayfanın kökü
            # ft.Screenshot ile sarmalanır (yalnızca uygulamanın kendi içeriği yakalanır).
            png = await asyncio.wait_for(kapsayici["ss"].capture(pixel_ratio=1), timeout=10)
            if not png:
                raise RuntimeError("boş görüntü")
            sayac["n"] += 1
            (CIKTI / f"{sayac['n']:02d}_{ad}.png").write_bytes(png)
            print("ekran:", ad, flush=True)
        except Exception as e:  # noqa: BLE001
            HATALAR.append(f"{ad}: ekran görüntüsü alınamadı: {e}")

    def git(rota, **p):
        try:
            app.git(rota, **p)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("hrys.test").exception("%s açılamadı", rota)
            HATALAR.append(f"{rota}: {e!r}")

    def giris(rol):
        token, kullanici = k.auth.giris(*DEMO_HESAPLAR[rol])
        app.giris_yapildi(token, kullanici)

    git("/giris"); await cek("giris")
    git("/kayit"); await cek("kayit")

    # --- Hasta ---------------------------------------------------------------
    giris("hasta"); await cek("hasta_ana")
    git("/belirti")
    alan = bul(page, lambda c: isinstance(c, ft.TextField) and "Şikâyet" in str(c.label or ""))
    alan.value = "İki gündür boğazım ağrıyor, yutkunurken zorlanıyorum ve ateşim var."
    dugme = bul(page, lambda c: isinstance(c, ft.FilledButton) and c.content == "Değerlendir")
    dugme.on_click(Olay(dugme)); await cek("hasta_belirti_sonuc", 1.5)
    alan.value = "Göğsümde sıkışma var, nefes alamıyorum"
    dugme.on_click(Olay(dugme)); await cek("hasta_belirti_acil", 1.5)
    kbb = next(b for b in k.randevu.bolumler() if b.kod == "KBB")
    git("/randevu-al", bolum_id=kbb.id); await cek("hasta_randevu_al")
    git("/randevularim"); await cek("hasta_randevularim")
    # Not: açılır pencereler (iptal onayı vb.) Screenshot kökünün dışında çizildiği için burada
    # yakalanamaz; kurulumları tests/test_arayuz_duman.py ile denetlenir.
    git("/gecmis"); await cek("hasta_gecmis")
    git("/istatistik"); await cek("hasta_yetkisiz_sayfa_engellendi", 0.8)
    git("/profil"); await cek("hasta_profil")

    page.window.width, page.window.height = 400, 820   # mobil görünüm
    page.window.update()
    await asyncio.sleep(1.5)                           # on_resize olayı gelsin
    print("mobil genislik:", page.width, flush=True)
    git("/ana"); await cek("mobil_hasta_ana", 1.5)
    git("/belirti"); await cek("mobil_belirti", 1.2)
    page.window.width, page.window.height = 1280, 860
    page.window.update()
    await asyncio.sleep(1.5)
    app.cikis()

    # --- Doktor --------------------------------------------------------------
    giris("personel"); await cek("doktor_ana")
    git("/personel"); await cek("doktor_gunluk")
    git("/sira"); await cek("doktor_sira")
    git("/istatistik"); await cek("doktor_istatistik", 1.5)
    hastalar = k.gecmis.hasta_listesi(app.aktor())
    git("/gecmis", hasta_id=hastalar[0].hasta_id if hastalar else None); await cek("doktor_hasta_gecmisi")
    app.cikis()

    # --- Yönetici ------------------------------------------------------------
    giris("yonetici"); await cek("yonetici_ana")
    git("/istatistik"); await cek("yonetici_istatistik", 1.5)
    git("/bildirimler"); await cek("yonetici_bildirimler")
    app.cikis()

    # --- Şifremi unuttum (sona eklendi: önceki dosya numaraları değişmesin) ----------
    git("/sifremi-unuttum", eposta=DEMO_HESAPLAR["hasta"][0])
    dugme = bul(page, lambda c: isinstance(c, ft.FilledButton) and c.content == "Kod gönder")
    dugme.on_click(None)
    await cek("sifremi_unuttum_kod_gonderildi")

    # --- Sürüm 1.2 ekranları (sona eklendi) -------------------------------------------
    from app.ui.gorunumler.giris import eposta_dogrulamaya_git
    k.auth.kayit_ol(eposta="ekran.kayit@ornek.test", parola="Ekran1234", parola_tekrar="Ekran1234", ad="Ekran",
                    soyad="Görüntüsü", dogum_tarihi="1995-05-05")
    eposta_dogrulamaya_git(app, "ekran.kayit@ornek.test"); await cek("eposta_dogrulama")

    giris("hasta")
    hasta = app.aktor()
    r = next((x for x in k.randevu.randevularim(hasta) if x.durum.aktif_mi
              and x.baslangic > k.randevu.saat() + timedelta(hours=3)), None)
    kard = next(b for b in k.randevu.bolumler() if b.kod != "KBB")
    try:
        k.bekleme.ekle(hasta, kard.id, hasta.sehir_id)
    except Exception as e:  # noqa: BLE001 - kayıt zaten varsa sorun değil
        print("bekleme:", e, flush=True)
    git("/randevularim"); await cek("hasta_randevularim_bekleme")
    if r:
        git("/randevu-al", tasinan_id=r.id, doktor_id=r.personel_id); await cek("hasta_saat_degistir")
    else:
        HATALAR.append("saat değiştirme: uygun randevu bulunamadı")
    git("/profil")
    app.tema_degistir(); await cek("koyu_hasta_profil", 1.5)
    git("/ana"); await cek("koyu_hasta_ana")
    git("/randevu-al", bolum_id=kbb.id); await cek("koyu_hasta_randevu_al")
    app.cikis(); await cek("koyu_giris")
    giris("yonetici")
    git("/doktorlar"); await cek("koyu_yonetici_doktorlar")
    app.tema_degistir()
    git("/doktorlar", yeni=True); await cek("yonetici_doktor_ekle")
    ilk = k.personel_yonetimi.doktorlar(app.aktor(), 6, kbb.id)
    if ilk:
        git("/doktorlar", sehir_id=6, bolum_id=kbb.id, duzenlenen=ilk[0].personel_id)
        await cek("yonetici_plan_duzenle")
    app.cikis()

    sonuc = KOK / "docs" / "ekranlar" / "_sonuc.txt"
    sonuc.write_text("\n".join(HATALAR) or "HATA YOK", encoding="utf-8")
    print("SONUC:", "HATA YOK" if not HATALAR else f"{len(HATALAR)} hata", flush=True)
    for h in HATALAR:
        print(h, flush=True)
    await asyncio.sleep(0.5)
    os._exit(1 if HATALAR else 0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, stream=sys.stdout)
    logging.getLogger().addHandler(HataToplayici())
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ft.run(main)
````

---

## `tools/exe_derle.py`

**Ne işe yarar:** Windows dağıtım paketini üretir: dist/HRYS-windows.zip (içinde HRYS/HRYS.exe).

**İçinde:** Fonksiyonlar: `istemci_bul`, `istemciyi_ac`, `main`

**Dosya:** [`tools/exe_derle.py`](../../tools/exe_derle.py) · 92 satır

````python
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
````

---

## `tools/ikon_uret.py`

**Ne işe yarar:** Uygulama simgesini üretir (assets/icon.png ve assets/icon.ico) — yalnızca standart kütüphane.

**İçinde:** Fonksiyonlar: `piksel`, `png`, `ico`

**Dosya:** [`tools/ikon_uret.py`](../../tools/ikon_uret.py) · 60 satır

````python
"""Uygulama simgesini üretir (assets/icon.png ve assets/icon.ico) — yalnızca standart kütüphane.

Yeşil yuvarlatılmış kare üzerinde beyaz artı (giriş ekranındaki logo ile aynı).
flet build (APK) assets/icon.png'yi, PyInstaller (exe) assets/icon.ico'yu kullanır.
Kullanım:  python tools/ikon_uret.py
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ANA = (0x00, 0x96, 0x88)  # teal (ANA_RENK ile uyumlu)


def piksel(x: float, y: float, n: int) -> tuple[int, int, int, int]:
    r = n * 0.18                       # köşe yarıçapı
    k = min(x, n - 1 - x), min(y, n - 1 - y)
    if k[0] < r and k[1] < r and (r - k[0]) ** 2 + (r - k[1]) ** 2 > r * r:
        return (0, 0, 0, 0)            # yuvarlatılmış köşe dışı: saydam
    kol, uzun = n * 0.14, n * 0.30     # artının kalınlığı (yarı) ve uzunluğu (yarı)
    m = (n - 1) / 2
    if (abs(x - m) <= kol and abs(y - m) <= uzun) or (abs(y - m) <= kol and abs(x - m) <= uzun):
        return (255, 255, 255, 255)
    return (*ANA, 255)


def png(n: int) -> bytes:
    satirlar = bytearray()
    for y in range(n):
        satirlar.append(0)
        for x in range(n):
            satirlar.extend(piksel(x, y, n))

    def parca(tur: bytes, veri: bytes) -> bytes:
        return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(bytes(satirlar), 9)) + parca(b"IEND", b""))


def ico(boyutlar=(16, 32, 48, 256)) -> bytes:
    """PNG gömülü ICO (Windows Vista+)."""
    resimler = [png(b) for b in boyutlar]
    basl = struct.pack("<HHH", 0, 1, len(boyutlar))
    ofset = 6 + 16 * len(boyutlar)
    dizin = b""
    for b, veri in zip(boyutlar, resimler):
        dizin += struct.pack("<BBBBHHII", b % 256, b % 256, 0, 0, 1, 32, len(veri), ofset)
        ofset += len(veri)
    return basl + dizin + b"".join(resimler)


if __name__ == "__main__":
    hedef = KOK / "assets"
    hedef.mkdir(exist_ok=True)
    (hedef / "icon.png").write_bytes(png(512))
    (hedef / "icon.ico").write_bytes(ico())
    print("assets/icon.png ve assets/icon.ico üretildi")
````

---

## `tools/kodlari_topla.py`

**Ne işe yarar:** Projenin tüm kodunu okunabilir belgelerde toplar: "ne nerede?"

**İçinde:** Fonksiyonlar: `_goreli`, `_dosyalar`, `_grup`, `_bilgi`, `_capa`, `_icindekiler`, `_kimlik`, `_renkli_kod`, `html_yaz`, `main`

**Dosya:** [`tools/kodlari_topla.py`](../../tools/kodlari_topla.py) · 487 satır

````python
"""Projenin tüm kodunu okunabilir belgelerde toplar: "ne nerede?"

Kullanım:  python tools/kodlari_topla.py              (docs/ altındaki belgeler)
           python tools/kodlari_topla.py --masaustu  (ayrıca masaüstüne "nesne kodlar" klasörü)

Üretilenler:
  docs/KOD_HARITASI.md   Tek sayfalık harita: her dosyanın katmanı, ne işe yaradığı, içindeki sınıf ve
                         fonksiyonlar, satır sayısı ve koduna bağlantı.
  docs/kodlar/NN_*.md    Katman başına bir belge: her dosyanın başlığı, açıklaması ve kodunun tamamı.
  --masaustu ile:        Masaüstü/nesne kodlar/KODLARIM.html (tarayıcıda açılan tek sayfa: soldaki listeden
                         tıklanan dosyanın koduna gidilir) ve kaynak/ (kod dosyalarının kopyası).

Açıklamalar dosyanın kendi başındaki açıklama metninden (docstring / SQL yorumu) alınır; olmayanlar için
aşağıdaki EK_ACIKLAMALAR kullanılır. Bir dosya hiçbir gruba girmezse program hata verir (hiçbir kod dışarıda
kalmasın diye). Kod değişince programı yeniden çalıştırmak yeterlidir.
"""
from __future__ import annotations

import ast
import html
import json
import shutil
import sys
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
DOCS = KOK / "docs"
CIKTI = DOCS / "kodlar"

# (dosya adı, başlık, kısa açıklama, kapsadığı yollar)
GRUPLAR = [
    ("01_giris_ve_ayarlar", "Giriş noktası ve ayarlar",
     "Uygulamanın başladığı yer ve ayarlar.", ["main.py", "app/config.py", "app/__init__.py"]),
    ("02_modeller", "Modeller (varlık sınıfları)",
     "Kullanıcı, randevu, bölüm gibi nesnelerin sınıfları. Kalıtım burada başlar.", ["app/models/"]),
    ("03_cekirdek", "Çekirdek yardımcılar",
     "Hata sınıfları, parola güvenliği, girdi doğrulama, Türkçe metin, resmî tatiller.", ["app/core/"]),
    ("04_veritabani", "Veritabanı",
     "SQLite bağlantısı, migration'lar (tablolar), repository'ler (SQL sorguları) ve örnek veri.", ["app/data/"]),
    ("05_servisler", "Servisler (iş kuralları)",
     "Randevu, giriş, bildirim, belirti yönlendirme, KVKK... Uygulamanın asıl mantığı.", ["app/services/"]),
    ("06_entegrasyonlar", "Dış servis bağlantıları",
     "SMS, e-posta ve yapay zekâ (Claude API) istemcileri.", ["app/integrations/"]),
    ("07_arayuz", "Arayüz (ekranlar)",
     "Flet ile yazılmış ekranlar ve ortak arayüz parçaları.", ["app/ui/"]),
    ("08_testler", "Testler", "pytest testleri.", ["tests/"]),
    ("09_araclar", "Araçlar", "Exe derleme, ekran görüntüsü, simge üretimi, OOP gösterimi.", ["tools/", "hrys.spec"]),
]

EK_ACIKLAMALAR = {
    "app/models/__init__.py": "Model sınıflarını tek yerden dışa açar (`from app.models import Hasta`).",
    "app/models/bekleme.py": "Bekleme listesi kaydı ve durumları (bekliyor, bildirildi, tamamlandı, çıktı).",
    "app/models/belirti.py": "Belirti, şikâyet kaydı ve yönlendirme sonucu sınıfları.",
    "app/models/bildirim.py": "Bildirim (onay, hatırlatma, iptal) ve gönderim durumları.",
    "app/models/bolum.py": "Bölüm (poliklinik), şehir, hastane ve doktor çalışma planı.",
    "app/models/randevu.py": "Randevu, randevu durumları ve durum makinesi (hangi durumdan hangisine geçilebilir).",
    "app/data/repositories/__init__.py": "Repository sınıflarını tek yerden dışa açar.",
    "app/data/repositories/bekleme_repo.py": "Bekleme listesi tablosunun SQL sorguları.",
    "app/data/repositories/belirti_repo.py": "Belirtiler, belirti-bölüm kuralları ve şikâyet kayıtlarının SQL sorguları.",
    "app/data/repositories/bolum_repo.py": "Bölüm, çalışma planı, şehir ve hastane tablolarının SQL sorguları.",
    "app/data/repositories/dogrulama_repo.py": "E-posta doğrulama kodlarının SQL sorguları.",
    "app/data/repositories/kullanici_repo.py": "Kullanıcı, hasta ve personel tablolarının SQL sorguları.",
    "app/data/repositories/randevu_repo.py": "Randevu ve randevu durum geçmişinin SQL sorguları.",
    "app/data/repositories/sifirlama_repo.py": "\"Şifremi unuttum\" kodlarının SQL sorguları.",
    "app/services/yonlendirme/__init__.py": "Yönlendirici sınıflarını tek yerden dışa açar.",
    "hrys.spec": "PyInstaller derleme ayarı: exe'ye hangi dosyaların gireceği.",
}


def _goreli(p: Path) -> str:
    return p.relative_to(KOK).as_posix()


def _dosyalar() -> list[Path]:
    adaylar = [KOK / "main.py", KOK / "hrys.spec"]
    for klasor in ("app", "tests", "tools"):
        adaylar += [p for p in (KOK / klasor).rglob("*") if p.suffix in (".py", ".sql") and "__pycache__" not in p.parts]
    # Boş __init__.py dosyaları (yalnızca klasörü paket yapar) listelenmez
    return sorted((p for p in adaylar if p.read_text(encoding="utf-8").strip()), key=_goreli)


def _grup(yol: str) -> str:
    for ad, _, _, yollar in GRUPLAR:
        if any(yol == y or (y.endswith("/") and yol.startswith(y)) for y in yollar):
            return ad
    raise SystemExit(f"HATA: {yol} hiçbir gruba girmiyor; GRUPLAR listesine ekleyin.")


def _bilgi(p: Path) -> dict:
    yol, metin = _goreli(p), p.read_text(encoding="utf-8")
    aciklama, siniflar, fonksiyonlar, tanimlar, metotlar = "", [], [], [], []
    if p.suffix == ".py" and p.name != "hrys.spec":
        agac = ast.parse(metin)
        doc = ast.get_docstring(agac)
        if doc:
            aciklama = doc.strip().split("\n\n")[0].replace("\n", " ")
        siniflar = [d.name for d in agac.body if isinstance(d, ast.ClassDef)]
        fonksiyonlar = [d.name for d in agac.body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))]
        # (tür, ad, satır): HTML'de ada tıklanınca tanımın satırına gidilir (dekoratör varsa onun satırı)
        tanimlar = [("sinif" if isinstance(d, ast.ClassDef) else "fonksiyon", d.name,
                     min([d.lineno] + [x.lineno for x in d.decorator_list]))
                    for d in agac.body if isinstance(d, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        # Sınıfların metotları (yalnızca aramada: "iptal_et" yazınca RandevuServisi.iptal_et bulunsun)
        metotlar = [("metot", f"{s.name}.{m.name}", min([m.lineno] + [x.lineno for x in m.decorator_list]))
                    for s in agac.body if isinstance(s, ast.ClassDef)
                    for m in s.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    elif p.suffix == ".sql":
        ilk = metin.splitlines()[0]
        aciklama = ilk.lstrip("- ").strip() if ilk.startswith("--") else ""
    return {"yol": yol, "metin": metin, "satir": len(metin.splitlines()), "aciklama": aciklama or EK_ACIKLAMALAR.get(yol, ""),
            "siniflar": siniflar, "fonksiyonlar": fonksiyonlar, "tanimlar": tanimlar, "metotlar": metotlar, "dil": "sql" if p.suffix == ".sql" else "python"}


def _capa(yol: str) -> str:
    """GitHub ve VS Code'un başlıktan ürettiği bağlantı adı: küçük harf, boşluk -> tire, noktalama silinir
    ("app/models/x.py" -> "appmodelsxpy", "Modeller (varlık sınıfları)" -> "modeller-varlık-sınıfları")."""
    return "".join(c for c in yol.lower().replace(" ", "-") if c.isalnum() or c in "-_")


def _icindekiler(b: dict) -> str:
    parcalar = []
    if b["siniflar"]:
        parcalar.append("Sınıflar: " + ", ".join(f"`{s}`" for s in b["siniflar"]))
    if b["fonksiyonlar"]:
        parcalar.append("Fonksiyonlar: " + ", ".join(f"`{f}`" for f in b["fonksiyonlar"]))
    return " · ".join(parcalar)


HTML_STIL = """
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", system-ui, sans-serif; color: #0f172a; background: #f8fafc; }
a { color: #0f766e; text-decoration: none; } a:hover { text-decoration: underline; }
#menu { position: fixed; top: 0; left: 0; bottom: 0; width: 330px; overflow-y: auto; background: #fff;
        border-right: 1px solid #e2e8f0; padding: 16px 14px 40px; }
#menu h1 { font-size: 18px; margin: 0 0 2px; color: #0f766e; }
#menu .alt { font-size: 12px; color: #64748b; margin-bottom: 10px; }
#ara { width: 100%; padding: 8px 10px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 14px; margin-bottom: 8px; }
#menu h3 { font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: #64748b; margin: 16px 0 4px; }
#menu a.dosya { display: block; padding: 4px 8px; border-radius: 6px; font-size: 13px; color: #0f172a; }
#menu a.dosya:hover { background: #ccfbf1; text-decoration: none; }
#menu a.dosya small { display: block; color: #64748b; font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
main { margin-left: 330px; padding: 28px 36px 80px; max-width: 1250px; }
main h1 { color: #0f766e; margin-top: 0; }
.kutu { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 18px 22px; margin: 18px 0; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
th { color: #64748b; font-weight: 600; }
td.sayi, th.sayi { text-align: right; white-space: nowrap; }
pre.sema { background: #f1f5f9; padding: 14px; border-radius: 10px; font-size: 13px; }
section.dosya { scroll-margin-top: 10px; }
section.dosya h2 { font-family: Consolas, monospace; font-size: 19px; margin: 0 0 8px; }
.bilgi { font-size: 14px; margin: 4px 0; } .bilgi b { color: #475569; }
.ust { float: right; font-size: 13px; }
.etiket { display: inline-block; background: #ccfbf1; color: #134e4a; border-radius: 12px; padding: 1px 9px; margin: 2px 2px 2px 0;
          font-family: Consolas, monospace; font-size: 12.5px; }
.etiket.f { background: #e0e7ff; color: #3730a3; }
.kod { overflow-x: auto; border: 1px solid #e2e8f0; border-radius: 10px; margin-top: 12px; font-size: 13px; background: #fff; }
.kod pre { margin: 0; padding: 12px 0; line-height: 1.45; font-family: Consolas, "Cascadia Mono", monospace; }
.kod .linenos { color: #94a3b8; padding: 0 12px 0 10px; user-select: none; }
.kod pre > span[id] { scroll-margin-top: 120px; }
.kod pre > span[id]:target, .kod pre > span.vurgu { background: #fde68a; box-shadow: -4px 0 0 #f59e0b; }
#arama { position: sticky; top: 0; z-index: 10; background: #f8fafc; padding: 12px 0 10px; margin: -28px 0 8px; }
#kodara { width: 100%; padding: 12px 16px; font-size: 16px; border: 2px solid #0f766e; border-radius: 12px; outline: none;
          background: #fff; }
#kodara:focus { box-shadow: 0 0 0 4px #ccfbf1; }
#sonuclar { display: none; position: absolute; left: 0; right: 0; top: 64px; max-height: 65vh; overflow-y: auto;
            background: #fff; border: 1px solid #cbd5e1; border-radius: 12px; box-shadow: 0 12px 30px rgba(15,23,42,.18); }
#sonuclar.acik { display: block; }
#sonuclar .baslik { padding: 8px 14px; font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase;
                    background: #f8fafc; border-bottom: 1px solid #e2e8f0; position: sticky; top: 0; }
#sonuclar a { display: block; padding: 7px 14px; border-bottom: 1px solid #f1f5f9; color: #0f172a; font-size: 13.5px; }
#sonuclar a:hover, #sonuclar a.secili { background: #ccfbf1; text-decoration: none; }
#sonuclar .yol { color: #0f766e; font-family: Consolas, monospace; font-size: 12.5px; }
#sonuclar code { font-family: Consolas, monospace; font-size: 12.5px; white-space: pre; color: #334155; }
#sonuclar mark { background: #fde68a; color: inherit; border-radius: 3px; }
#sonuclar .bos { padding: 14px; color: #64748b; }
.ipucu { font-size: 12.5px; color: #64748b; margin-top: 5px; }
"""

HTML_BETIK = r"""
// Türkçe harfleri sadeleştirir (her harf tek harfe döner, böylece eşleşme konumu korunur): "Şifre" -> "sifre"
var TR = {'ı':'i','ş':'s','ğ':'g','ü':'u','ö':'o','ç':'c','â':'a','î':'i','û':'u'};
function sade(s) { return s.toLocaleLowerCase('tr').replace(/[ışğüöçâîû]/g, function (c) { return TR[c]; }); }
function kac(s) { return s.replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function isaretle(metin, q) {
  var i = sade(metin).indexOf(q);
  return i < 0 ? kac(metin) : kac(metin.slice(0, i)) + '<mark>' + kac(metin.slice(i, i + q.length)) + '</mark>' + kac(metin.slice(i + q.length));
}
var VERI = JSON.parse(document.getElementById('veri').textContent);
VERI.forEach(function (d) { d.sade = d.satirlar.map(sade); d.yolSade = sade(d.yol + ' ' + d.aciklama); });

// Soldaki listeyi süzme
document.getElementById('ara').addEventListener('input', function () {
  var q = sade(this.value);
  document.querySelectorAll('#menu a.dosya').forEach(function (a) {
    a.style.display = sade(a.textContent).indexOf(q) >= 0 ? '' : 'none';
  });
});

// Satıra git ve sarıyla işaretle
function satiraGit(kimlik) {
  var el = document.getElementById(kimlik);
  if (!el) return;
  document.querySelectorAll('.vurgu').forEach(function (x) { x.classList.remove('vurgu'); });
  el.classList.add('vurgu');
  el.scrollIntoView({block: 'center'});
  history.replaceState(null, '', '#' + kimlik);
  kapat();
}

var kutu = document.getElementById('kodara'), panel = document.getElementById('sonuclar');
var sonuclar = [], secili = 0;
function kapat() { panel.classList.remove('acik'); }
function ara(metin) {
  var q = sade(metin.trim());
  sonuclar = []; secili = 0;
  if (q.length < 2) { panel.innerHTML = ''; kapat(); return; }
  var tanim = [], dosya = [], satir = [];
  var TUR = {sinif: 'Sınıf ', fonksiyon: 'Fonksiyon ', metot: 'Metot '};
  VERI.forEach(function (d) {
    d.tanimlar.forEach(function (t) {
      var ad = sade(t[0]), kisa = ad.slice(ad.lastIndexOf('.') + 1);
      if (ad.indexOf(q) < 0) return;
      // puan: 0 tam ad, 1 adla başlıyor, 2 içinde geçiyor; sınıf ve üst düzey fonksiyon metottan önce
      var puan = (kisa === q || ad === q ? 0 : kisa.indexOf(q) === 0 ? 1 : 2) * 2 + (t[2] === 'metot' ? 1 : 0);
      tanim.push({p: puan, k: d.k + '-L-' + t[1],
        h: '<span class="yol">' + kac(d.yol) + ':' + t[1] + '</span><br>' + TUR[t[2]] + '<b>' + isaretle(t[0], q) + '</b>'});
    });
    if (d.yolSade.indexOf(q) >= 0) dosya.push({p: 0, k: d.k, h: '<span class="yol">' + isaretle(d.yol, q) + '</span><br>' + kac(d.aciklama)});
    d.sade.forEach(function (s, i) {
      var j = s.indexOf(q);
      if (j < 0) return;
      // puan: aranan kelimenin hemen arkasında harf/rakam/_ yoksa (tam kelime) önce gelir
      var sonra = s.charAt(j + q.length), tam = !/[a-z0-9_]/.test(sonra) && !/[a-z0-9_]/.test(s.charAt(j - 1) || ' ');
      satir.push({p: tam ? 0 : 1, k: d.k + '-L-' + (i + 1),
        h: '<span class="yol">' + kac(d.yol) + ':' + (i + 1) + '</span><br><code>' + isaretle(d.satirlar[i].trim(), q) + '</code>'});
    });
  });
  function sirala(l) { return l.map(function (x, i) { x.i = i; return x; }).sort(function (a, b) { return a.p - b.p || a.i - b.i; }); }
  tanim = sirala(tanim); satir = sirala(satir);
  var fazla = Math.max(0, satir.length - 300); satir = satir.slice(0, 300);
  var h = '';
  function bolum(ad, liste) {
    if (!liste.length) return;
    h += '<div class="baslik">' + ad + ' (' + liste.length + ')</div>';
    liste.forEach(function (s) { h += '<a href="#' + s.k + '" data-i="' + sonuclar.length + '">' + s.h + '</a>'; sonuclar.push(s); });
  }
  bolum('Sınıf ve fonksiyon tanımları', tanim);
  bolum('Dosyalar', dosya);
  bolum('Kod satırları' + (fazla ? ' — ilk 300 gösteriliyor, ' + fazla + ' tane daha var; aramayı daraltın' : ''), satir);
  panel.innerHTML = h || '<div class="bos">"' + kac(metin) + '" hiçbir yerde bulunamadı.</div>';
  panel.classList.add('acik');
  isaretleSecili();
}
function isaretleSecili() {
  panel.querySelectorAll('a').forEach(function (a) { a.classList.toggle('secili', +a.dataset.i === secili); });
  var a = panel.querySelector('a.secili'); if (a) a.scrollIntoView({block: 'nearest'});
}
kutu.addEventListener('input', function () { ara(kutu.value); });
kutu.addEventListener('focus', function () { if (panel.innerHTML) panel.classList.add('acik'); });
kutu.addEventListener('keydown', function (e) {
  if (e.key === 'Enter' && sonuclar.length) { e.preventDefault(); satiraGit(sonuclar[secili].k); }
  else if (e.key === 'ArrowDown') { e.preventDefault(); secili = Math.min(secili + 1, sonuclar.length - 1); isaretleSecili(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); secili = Math.max(secili - 1, 0); isaretleSecili(); }
  else if (e.key === 'Escape') { kapat(); }
});
panel.addEventListener('click', function (e) {
  var a = e.target.closest('a'); if (!a) return;
  e.preventDefault(); satiraGit(sonuclar[+a.dataset.i].k);
});
document.addEventListener('click', function (e) { if (!e.target.closest('#arama')) kapat(); });
// Ctrl+K ya da "/" ile aramaya geç
document.addEventListener('keydown', function (e) {
  if ((e.ctrlKey && e.key.toLowerCase() === 'k') || (e.key === '/' && document.activeElement !== kutu && document.activeElement.tagName !== 'INPUT')) {
    e.preventDefault(); kutu.focus(); kutu.select();
  }
});
// Etiket ve satır bağlantılarına tıklanınca da satırı işaretle
document.addEventListener('click', function (e) {
  var a = e.target.closest('a[href*="-L-"]');
  if (a && !a.closest('#sonuclar')) { e.preventDefault(); satiraGit(a.getAttribute('href').slice(1)); }
});

// Adresle açılış: KODLARIM.html#ara=parola  -> aramayı yapar ve ilk sonuca gider
//                 KODLARIM.html#d-...-L-35   -> o satırı işaretler
function adrestenAc() {
  var h = decodeURIComponent(location.hash.slice(1));
  if (h.indexOf('ara=') === 0) {
    kutu.value = h.slice(4); ara(kutu.value);
    if (sonuclar.length) satiraGit(sonuclar[0].k);
    kutu.value = h.slice(4);
  } else if (h.indexOf('-L-') > 0) { satiraGit(h); }
}
window.addEventListener('hashchange', function () { if (location.hash.indexOf('#ara=') === 0) adrestenAc(); });
adrestenAc();
"""


def _kimlik(yol: str) -> str:
    return "d-" + "".join(c if c.isalnum() else "-" for c in yol)


def _renkli_kod(b: dict) -> str:
    """Kodu satır numaralı ve renkli HTML'e çevirir; her satırın bir çapası olur (#<kimlik>-L-<n>)."""
    try:
        from pygments import highlight
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import PythonLexer, SqlLexer
    except ImportError:                                  # Pygments yoksa düz metin
        satirlar = b["metin"].rstrip("\n").split("\n")
        return "<pre>" + "".join(f'<span id="{_kimlik(b["yol"])}-L-{i}"><span class="linenos">{i:4}</span>'
                                 f"{html.escape(s)}\n</span>" for i, s in enumerate(satirlar, 1)) + "</pre>"
    # Her satır <span id="<önek>-<n>"> içine alınır: önek "<kimlik>-L" olunca satır kimliği "<kimlik>-L-<n>" olur
    bicim = HtmlFormatter(linenos="inline", linespans=f"{_kimlik(b['yol'])}-L", style="friendly", nowrap=False)
    return highlight(b["metin"], SqlLexer() if b["dil"] == "sql" else PythonLexer(), bicim)


def html_yaz(gruplar: dict[str, list[dict]], hedef: Path, toplam_dosya: int, toplam_satir: int, bugun: str) -> Path:
    """Tek sayfalık KODLARIM.html ve kod dosyalarının kopyasını (kaynak/) `hedef` klasörüne yazar."""
    try:
        from pygments.formatters import HtmlFormatter
        renk_stili = HtmlFormatter(style="friendly").get_style_defs(".kod")
    except ImportError:
        renk_stili = ""
    e = html.escape
    menu, govde = [], []
    for ad, baslik, aciklama, _ in GRUPLAR:
        menu.append(f"<h3>{e(baslik)}</h3>")
        satirlar = []
        for b in gruplar[ad]:
            k = _kimlik(b["yol"])
            menu.append(f'<a class="dosya" href="#{k}" title="{e(b["aciklama"])}">{e(b["yol"])}'
                        f'<small>{e(b["aciklama"]) or "&nbsp;"}</small></a>')
            ic = "".join(f'<a class="etiket{" f" if t == "fonksiyon" else ""}" href="#{k}-L-{s}" '
                         f'title="{"Sınıf" if t == "sinif" else "Fonksiyon"} · satır {s}">{e(n)}</a>'
                         for t, n, s in b["tanimlar"])
            satirlar.append(f'<tr><td><a href="#{k}"><code>{e(b["yol"])}</code></a></td><td>{e(b["aciklama"]) or "—"}</td>'
                            f'<td>{ic or "—"}</td><td class="sayi">{b["satir"]}</td></tr>')
        govde.append(f'<div class="kutu" id="g-{ad}"><h2>{e(baslik)}</h2><p>{e(aciklama)}</p><table>'
                     f'<tr><th>Dosya</th><th>Ne işe yarar</th><th>İçinde (tıkla: satırına git)</th>'
                     f'<th class="sayi">Satır</th></tr>{"".join(satirlar)}</table></div>')
    for ad, baslik, _, _ in GRUPLAR:
        for b in gruplar[ad]:
            k = _kimlik(b["yol"])
            ic = "".join(f'<a class="etiket{" f" if t == "fonksiyon" else ""}" href="#{k}-L-{s}">{e(n)}</a>'
                         for t, n, s in b["tanimlar"])
            govde.append(
                f'<section class="dosya kutu" id="{k}"><a class="ust" href="#g-{ad}">↑ {e(baslik)} listesine dön</a>'
                f"<h2>{e(b['yol'])}</h2>"
                f'<p class="bilgi"><b>Bölüm:</b> {e(baslik)} · <b>Satır:</b> {b["satir"]} · '
                f'<b>Kopyası:</b> <code>kaynak/{e(b["yol"])}</code></p>'
                + (f'<p class="bilgi"><b>Ne işe yarar:</b> {e(b["aciklama"])}</p>' if b["aciklama"] else "")
                + (f'<p class="bilgi"><b>İçinde:</b> {ic}</p>' if ic else "")
                + f'<div class="kod">{_renkli_kod(b)}</div></section>')
    ozet = "".join(f'<tr><td><a href="#g-{ad}">{e(baslik)}</a></td><td class="sayi">{len(gruplar[ad])}</td>'
                   f'<td class="sayi">{sum(b["satir"] for b in gruplar[ad])}</td></tr>' for ad, baslik, *_ in GRUPLAR)
    veri = json.dumps([{"k": _kimlik(b["yol"]), "yol": b["yol"], "aciklama": b["aciklama"],
                        "tanimlar": [[n, s, t] for t, n, s in b["tanimlar"] + b["metotlar"]],
                        "satirlar": b["metin"].rstrip("\n").split("\n")}
                       for liste in gruplar.values() for b in liste], ensure_ascii=False)
    veri = veri.replace("</", "<\\/")         # kod içindeki "</script>" sayfayı bozmasın
    sayfa = f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><title>HRYS — Kodlarım</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{HTML_STIL}{renk_stili}</style></head><body>
<nav id="menu"><h1>HRYS — Kodlarım</h1><div class="alt">{toplam_dosya} dosya · {toplam_satir} satır · {bugun}</div>
<input id="ara" type="search" placeholder="Dosya listesini süz (ör. randevu)">
<a class="dosya" href="#bas"><b>Kod haritası (başa dön)</b></a>{"".join(menu)}</nav>
<main><div id="arama"><input id="kodara" type="search" autocomplete="off" autofocus
placeholder="Kodda ara: sınıf, fonksiyon ya da herhangi bir kelime (ör. Hasta, parola_hash, iptal_et)">
<div id="sonuclar"></div><div class="ipucu">Enter: ilk sonuca git · ↑↓: sonuçlar arasında gez · Esc: kapat ·
Ctrl+K: aramaya dön · Türkçe harf yazmasanız da bulur (sifre → şifre)</div></div>
<div id="bas"></div><h1>Kod Haritası — Ne Nerede?</h1>
<p>Soldaki listeden ya da aşağıdaki tablolardan bir dosyaya tıklayınca o dosyanın koduna gidilir.
Sınıf ve fonksiyon adlarına (renkli etiketler) tıklayınca tanımlandıkları satıra gidilir.</p>
<div class="kutu"><h2>Katmanlar</h2><pre class="sema">Arayüz (app/ui)            ekranlar: kullanıcı burada tıklar
   │ çağırır
   ▼
Servisler (app/services)   iş kuralları: randevu, giriş, bildirim, yönlendirme...
   │ çağırır                     │ kullanır
   ▼                             ▼
Veritabanı (app/data)      Dış servisler (app/integrations): SMS, e-posta, Claude API
   │
   ▼
SQLite dosyası (~/.hrys/hrys.db)

Modeller (app/models) ve Çekirdek (app/core) tüm katmanlarca kullanılır.</pre>
<table><tr><th>Bölüm</th><th class="sayi">Dosya</th><th class="sayi">Satır</th></tr>{ozet}</table></div>
{"".join(govde)}
<p class="bilgi">Bu sayfa <code>python tools/kodlari_topla.py --masaustu</code> ile üretildi.</p></main>
<script type="application/json" id="veri">{veri}</script>
<script>{HTML_BETIK}</script></body></html>
"""
    hedef.mkdir(parents=True, exist_ok=True)
    kaynak = hedef / "kaynak"
    if kaynak.exists():
        shutil.rmtree(kaynak)               # yalnızca bu programın ürettiği kopya klasörü yenilenir
    for liste in gruplar.values():
        for b in liste:
            (kaynak / b["yol"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(KOK / b["yol"], kaynak / b["yol"])
    sayfa_yolu = hedef / "KODLARIM.html"
    sayfa_yolu.write_text(sayfa, encoding="utf-8")
    return sayfa_yolu


def main() -> None:
    gruplar: dict[str, list[dict]] = {ad: [] for ad, *_ in GRUPLAR}
    for p in _dosyalar():
        b = _bilgi(p)
        gruplar[_grup(b["yol"])].append(b)
    CIKTI.mkdir(parents=True, exist_ok=True)
    for eski in CIKTI.glob("*.md"):
        eski.unlink()

    toplam_dosya = sum(len(v) for v in gruplar.values())
    toplam_satir = sum(b["satir"] for v in gruplar.values() for b in v)
    bugun = date.today().strftime("%d.%m.%Y")

    # ---------------------------------------------------------------- katman belgeleri
    for ad, baslik, aciklama, _ in GRUPLAR:
        dosyalar = gruplar[ad]
        s = [f"# {baslik}", "", aciklama, "",
             f"{len(dosyalar)} dosya · {sum(b['satir'] for b in dosyalar)} satır · "
             f"Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)", "",
             "## Bu belgedeki dosyalar", ""]
        s += [f"- [`{b['yol']}`](#{_capa(b['yol'])}) — {b['aciklama'] or '—'}" for b in dosyalar]
        for b in dosyalar:
            s += ["", "---", "", f"## `{b['yol']}`", ""]
            if b["aciklama"]:
                s += [f"**Ne işe yarar:** {b['aciklama']}", ""]
            ic = _icindekiler(b)
            if ic:
                s += [f"**İçinde:** {ic}", ""]
            s += [f"**Dosya:** [`{b['yol']}`](../../{b['yol']}) · {b['satir']} satır", "",
                  f"````{b['dil']}", b["metin"].rstrip("\n"), "````"]
        (CIKTI / f"{ad}.md").write_text("\n".join(s) + "\n", encoding="utf-8")

    # ---------------------------------------------------------------- harita
    s = ["# Kod Haritası — Ne Nerede?", "",
         f"HRYS projesinin **tüm kodu**: {toplam_dosya} dosya, {toplam_satir} satır ({bugun}).",
         "Her satırda dosyanın ne işe yaradığı ve içindeki sınıflar var; **Kodu** sütunundaki bağlantı, kodun "
         "tamamının açıklamasıyla birlikte durduğu belgeye gider.", "",
         "> Bu belge `python tools/kodlari_topla.py` ile üretilir; elle düzenlemeyin, kod değişince programı "
         "yeniden çalıştırın. OOP kavramlarının (kalıtım, kapsülleme...) yerleri: "
         "[NESNE_KAVRAMLARI.md](NESNE_KAVRAMLARI.md).", "",
         "## Katmanlar", "",
         "```", "Arayüz (app/ui)            ekranlar: kullanıcı burada tıklar",
         "   │ çağırır", "   ▼",
         "Servisler (app/services)   iş kuralları: randevu, giriş, bildirim, yönlendirme...",
         "   │ çağırır                     │ kullanır", "   ▼                             ▼",
         "Veritabanı (app/data)      Dış servisler (app/integrations): SMS, e-posta, Claude API",
         "   │", "   ▼", "SQLite dosyası (~/.hrys/hrys.db)", "",
         "Modeller (app/models) ve Çekirdek (app/core) tüm katmanlarca kullanılır.", "```", "",
         "## Özet", "", "| Bölüm | Dosya | Satır | Tüm kodu |", "|---|---:|---:|---|"]
    for ad, baslik, _, _ in GRUPLAR:
        d = gruplar[ad]
        s.append(f"| [{baslik}](#{_capa(baslik)}) | {len(d)} | {sum(b['satir'] for b in d)} | [kodlar/{ad}.md](kodlar/{ad}.md) |")
    for ad, baslik, aciklama, _ in GRUPLAR:
        s += ["", f"## {baslik}", "", aciklama, "", "| Dosya | Ne işe yarar | İçinde | Satır | Kodu |", "|---|---|---|---:|---|"]
        for b in gruplar[ad]:
            ic = _icindekiler(b).replace("|", "\\|")
            s.append(f"| [`{b['yol']}`](../{b['yol']}) | {b['aciklama'].replace('|', chr(92) + '|') or '—'} | {ic or '—'} "
                     f"| {b['satir']} | [göster](kodlar/{ad}.md#{_capa(b['yol'])}) |")
    (DOCS / "KOD_HARITASI.md").write_text("\n".join(s) + "\n", encoding="utf-8")

    print(f"{toplam_dosya} dosya, {toplam_satir} satır toplandı:")
    print(f"  {_goreli(DOCS / 'KOD_HARITASI.md')}")
    for ad, *_ in GRUPLAR:
        p = CIKTI / f"{ad}.md"
        print(f"  {_goreli(p)}  ({p.stat().st_size // 1024} KB)")

    if "--masaustu" in sys.argv:
        sys.path.insert(0, str(KOK))
        from app.services.kvkk_servisi import masaustu_klasoru   # OneDrive'a taşınmış masaüstünü de bulur
        masaustu = masaustu_klasoru()
        if masaustu is None:
            raise SystemExit("HATA: masaüstü klasörü bulunamadı.")
        yol = html_yaz(gruplar, masaustu / "nesne kodlar", toplam_dosya, toplam_satir, bugun)
        print(f"Masaüstü: {yol}  ({yol.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
````

---

## `tools/nesne_ornekleri.py`

**Ne işe yarar:** Nesne yönelimli programlama kavramlarını projenin GERÇEK sınıflarıyla gösterir.

**İçinde:** Fonksiyonlar: `baslik`

**Dosya:** [`tools/nesne_ornekleri.py`](../../tools/nesne_ornekleri.py) · 77 satır

````python
"""Nesne yönelimli programlama kavramlarını projenin GERÇEK sınıflarıyla gösterir.

Kullanım:  python tools/nesne_ornekleri.py
Veritabanına dokunmaz, pencere açmaz; yalnızca ekrana yazar.
Açıklamalar: docs/NESNE_KAVRAMLARI.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.core.hatalar import CakismaHatasi, DogrulamaHatasi, UygulamaHatasi, YetkisizErisimHatasi  # noqa: E402
from app.integrations.bildirim_saglayicilar import BildirimSaglayici, KonsolSaglayici  # noqa: E402
from app.models import Hasta, Kullanici, Personel, Yonetici  # noqa: E402
from app.models.varlik import Varlik  # noqa: E402
from app.services.yonlendirme.temel import Yonlendirici  # noqa: E402


def baslik(metin: str) -> None:
    print("\n" + "=" * 60 + f"\n{metin}\n" + "=" * 60)


hasta = Hasta(ad="Deniz", soyad="Örnek", eposta="hasta@ornek.test", dogum_tarihi=date(1990, 5, 1),
              _parola_hash="gizli-hash-degeri")
doktor = Personel(ad="Derya", soyad="Toprak", unvan="Prof. Dr.", eposta="doktor@ornek.test", bolum_adi="Kardiyoloji")
yonetici = Yonetici(ad="Sistem", soyad="Yöneticisi", eposta="yonetici@ornek.test")

# ---------------------------------------------------------------------------------
baslik("1) KALITIM: Hasta, Kullanici'dan; Kullanici, Varlik'tan türer")
print("Hasta sınıfının ataları (MRO):", " -> ".join(c.__name__ for c in Hasta.__mro__[:3]))
print("hasta bir Kullanici mi?", isinstance(hasta, Kullanici))
print("hasta bir Varlik mi?   ", isinstance(hasta, Varlik))
print("Hasta sınıfında 'eposta' yazılmadı ama var (Kullanici'dan miras):", hasta.eposta)
print("Varlik'tan miras gelen özellik -> kayitli_mi:", hasta.kayitli_mi, "(id henüz yok)")

# ---------------------------------------------------------------------------------
baslik("2) KAPSÜLLEME: parola hash'i gizli ve yalnızca okunur")
print("Okuma (property ile) serbest:", hasta.parola_hash)
try:
    hasta.parola_hash = "baskasi-degistirdi"
except AttributeError as e:
    print("Dışarıdan değiştirme ENGELLENDİ ->", e)
print("Nesne yazdırılınca hash görünmez (repr=False):")
print("  ", repr(hasta)[:110], "...")
print("Yaş saklanmaz, doğum tarihinden hesaplanır (property):", hasta.yas)

# ---------------------------------------------------------------------------------
baslik("3) ÇOK BİÇİMLİLİK: aynı çağrı, nesneye göre farklı sonuç")
for kullanici in (hasta, doktor, yonetici):          # if/elif YOK: her nesne kendi metodunu çalıştırır
    menu = [b for _, b in kullanici.menu_ogeleri()]
    print(f"{type(kullanici).__name__:9} | tam_ad = {kullanici.tam_ad!r:28} | menü: {', '.join(menu)}")

print("\nHata sınıfları da çok biçimli: hepsi tek bir 'except UygulamaHatasi' ile yakalanır")
for hata in (DogrulamaHatasi("E-posta geçersiz."), CakismaHatasi("Bu saat az önce doldu."),
             YetkisizErisimHatasi("Bu işlem için yetkiniz yok.")):
    try:
        raise hata
    except UygulamaHatasi as e:
        print(f"  yakalandı: {type(e).__name__:22} -> {e.mesaj}")

saglayici: BildirimSaglayici = KonsolSaglayici()      # SMS ya da e-posta sağlayıcısı da olabilirdi
kimlik = saglayici.gonder("hasta@ornek.test", "Randevu", "Randevunuz oluşturuldu.")
print(f"\nBildirimSaglayici.gonder() -> {type(saglayici).__name__} çalıştı, kanal={saglayici.kanal}, kimlik={kimlik[:14]}...")

# ---------------------------------------------------------------------------------
baslik("4) SOYUTLAMA: soyut sınıftan doğrudan nesne oluşturulamaz")
for soyut in (BildirimSaglayici, Yonlendirici):
    try:
        soyut()
    except TypeError as e:
        print(f"{soyut.__name__}() ->", e)
print("\nBitti. Açıklamalar: docs/NESNE_KAVRAMLARI.md")
````
