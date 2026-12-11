# Giriş noktası ve ayarlar

Uygulamanın başladığı yer ve ayarlar.

2 dosya · 216 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`app/config.py`](#appconfigpy) — Uygulama ayarları.
- [`main.py`](#mainpy) — Hastane Randevu ve Yönlendirme Sistemi (HRYS) — giriş noktası.

---

## `app/config.py`

**Ne işe yarar:** Uygulama ayarları.

**İçinde:** Sınıflar: `Ayarlar` · Fonksiyonlar: `env_dosyasi_yukle`, `_veri_klasoru`

**Dosya:** [`app/config.py`](../../app/config.py) · 82 satır

````python
"""Uygulama ayarları.

Gizli bilgiler (API anahtarları, SMTP parolası) koda yazılmaz; ortam
değişkenlerinden ya da depoya eklenmeyen `.env` dosyasından okunur.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJE_KOKU = Path(__file__).resolve().parent.parent


def env_dosyasi_yukle(yol: Path | None = None) -> None:
    """Basit .env okuyucu: `ANAHTAR=deger` satırlarını ortama ekler.

    Ortamda zaten tanımlı olan değişkenin üzerine yazmaz.
    """
    yol = yol or PROJE_KOKU / ".env"
    if not yol.exists():
        return
    for satir in yol.read_text(encoding="utf-8").splitlines():
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        anahtar, deger = satir.split("=", 1)
        os.environ.setdefault(anahtar.strip(), deger.strip().strip('"').strip("'"))


def _veri_klasoru() -> Path:
    """Veritabanının yazılacağı klasör.

    Exe ya da mobil pakette kaynak klasör salt okunur olabilir; bu yüzden
    HRYS_VERI_KLASORU ya da (Flet mobilde verdiği) FLET_APP_STORAGE_DATA kullanılır.
    """
    for anahtar in ("HRYS_VERI_KLASORU", "FLET_APP_STORAGE_DATA"):
        deger = os.environ.get(anahtar)
        if deger:
            return Path(deger)
    return Path.home() / ".hrys"


@dataclass
class Ayarlar:
    veritabani_yolu: Path = field(default_factory=lambda: _veri_klasoru() / "hrys.db")
    # Parola hash ayarları (OWASP 2023: PBKDF2-SHA256 için >= 600.000 tur)
    parola_iterasyon: int = 600_000
    # Oturum yönetimi
    oturum_bosta_dakika: int = 30
    oturum_mutlak_saat: int = 8
    max_basarisiz_giris: int = 5
    kilit_dakika: int = 5
    # Şifremi unuttum: tek kullanımlık kod
    sifirlama_kod_dakika: int = 15        # kodun geçerlilik süresi
    sifirlama_max_deneme: int = 5         # bir koda en fazla hatalı deneme
    sifirlama_bekleme_sn: int = 60        # aynı e-postaya yeni kod için bekleme
    # Randevu iş kuralları
    randevu_ileri_gun: int = 60
    hasta_max_aktif_randevu: int = 5
    hasta_iptal_min_saat: int = 2
    # Bildirim
    bildirim_kanali: str = "konsol"  # konsol | eposta | sms
    bildirim_max_deneme: int = 3
    bildirim_zaman_asimi_sn: float = 10.0
    # Yapay zekâ
    ai_etkin: bool = True
    ai_model: str = "claude-opus-5-5"
    ai_min_guven: float = 0.5

    @classmethod
    def ortamdan(cls) -> "Ayarlar":
        env_dosyasi_yukle()
        a = cls()
        if os.environ.get("HRYS_DB"):
            a.veritabani_yolu = Path(os.environ["HRYS_DB"])
        if os.environ.get("HRYS_PAROLA_ITERASYON"):
            a.parola_iterasyon = int(os.environ["HRYS_PAROLA_ITERASYON"])
        a.bildirim_kanali = os.environ.get("HRYS_BILDIRIM_KANALI", a.bildirim_kanali)
        a.ai_etkin = os.environ.get("HRYS_AI_ETKIN", "1") not in ("0", "false", "hayir")
        a.ai_model = os.environ.get("HRYS_AI_MODEL", a.ai_model)
        return a
````

---

## `main.py`

**Ne işe yarar:** Hastane Randevu ve Yönlendirme Sistemi (HRYS) — giriş noktası.

**İçinde:** Fonksiyonlar: `konteyner_hazirla`, `main`, `gunluk_kur`, `paketli_istemciyi_kullan`, `hata_goster`

**Dosya:** [`main.py`](../../main.py) · 134 satır

````python
"""Hastane Randevu ve Yönlendirme Sistemi (HRYS) — giriş noktası.

Çalıştırma:   python main.py
Masaüstü exe: pyinstaller hrys.spec   (bkz. README)
Android APK:  flet build apk          (bkz. README)
"""
from __future__ import annotations

import logging
import os
import sys

import flet as ft

from app.config import Ayarlar
from app.data.seed import doldur, tamamla
from app.services.konteyner import Konteyner
from app.ui.gorunumler.ana import AnaSayfaGorunumu, ProfilGorunumu
from app.ui.gorunumler.belirti import BelirtiGorunumu
from app.ui.gorunumler.doktorlar import DoktorYonetimiGorunumu
from app.ui.gorunumler.gecmis import GecmisGorunumu
from app.ui.gorunumler.giris import EpostaDogrulaGorunumu, GirisGorunumu, KayitGorunumu, SifremiUnuttumGorunumu
from app.ui.gorunumler.personel import PersonelGorunumu, SiraPanosuGorunumu
from app.ui.gorunumler.randevu import RandevuAlGorunumu, RandevularimGorunumu
from app.ui.gorunumler.yonetim import BildirimlerGorunumu, IstatistikGorunumu
from app.ui.uygulama import Uygulama

ROTALAR = {
    "/giris": GirisGorunumu, "/kayit": KayitGorunumu, "/sifremi-unuttum": SifremiUnuttumGorunumu,
    "/eposta-dogrula": EpostaDogrulaGorunumu, "/ana": AnaSayfaGorunumu, "/profil": ProfilGorunumu,
    "/belirti": BelirtiGorunumu, "/randevu-al": RandevuAlGorunumu, "/randevularim": RandevularimGorunumu,
    "/gecmis": GecmisGorunumu, "/personel": PersonelGorunumu, "/sira": SiraPanosuGorunumu,
    "/istatistik": IstatistikGorunumu, "/bildirimler": BildirimlerGorunumu, "/doktorlar": DoktorYonetimiGorunumu,
}

_konteyner: Konteyner | None = None


def konteyner_hazirla() -> Konteyner:
    """Uygulama başına tek konteyner: migration'lar uygulanır, ilk açılışta örnek veri yüklenir."""
    global _konteyner
    if _konteyner is None:
        ayarlar = Ayarlar.ortamdan()
        _konteyner = Konteyner(ayarlar)
        if os.environ.get("HRYS_ORNEK_VERI", "1") == "1":
            sonuc = doldur(_konteyner.db, ayarlar)
            if "atlandi" not in sonuc:
                logging.getLogger("hrys").info("İlk açılış: sentetik örnek veri yüklendi %s", sonuc)
            eklenen = tamamla(_konteyner.db, ayarlar)
            if any(eklenen.get(k) for k in ("bolum", "belirti", "hastane", "doktor")):
                logging.getLogger("hrys").info("Örnek veri tamamlandı %s", eklenen)
        _konteyner.zamanlayici.baslat()
        logging.getLogger("hrys").info("Veritabanı: %s", ayarlar.veritabani_yolu)
    return _konteyner


def main(page: ft.Page) -> None:
    if page.window is not None and page.platform in (ft.PagePlatform.WINDOWS, ft.PagePlatform.MACOS,
                                                     ft.PagePlatform.LINUX):
        page.window.width, page.window.height = 1180, 800
        page.window.min_width, page.window.min_height = 380, 600
    uygulama = Uygulama(page, konteyner_hazirla(), ROTALAR)
    uygulama.git("/giris")


def gunluk_kur() -> None:
    """Günlüğü veri klasöründeki hrys.log dosyasına (ve varsa konsola) yazar.

    PyInstaller '--windowed' exe'sinde konsol yoktur: sys.stdout None olur ve
    stdout'a yazan bir işleyici uygulamayı çökertir. Bu yüzden konsol işleyicisi
    yalnızca stdout varsa eklenir.
    """
    bicim = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    kok = logging.getLogger()
    kok.setLevel(logging.INFO)
    try:
        klasor = Ayarlar.ortamdan().veritabani_yolu
        klasor = os.path.dirname(os.path.abspath(klasor)) if klasor != ":memory:" else os.getcwd()
        os.makedirs(klasor, exist_ok=True)
        dosya = logging.FileHandler(os.path.join(klasor, "hrys.log"), encoding="utf-8")
        dosya.setFormatter(bicim)
        kok.addHandler(dosya)
    except OSError:
        pass
    if sys.stdout is not None:
        if hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8")
            except Exception:
                pass
        konsol = logging.StreamHandler(sys.stdout)
        konsol.setFormatter(bicim)
        kok.addHandler(konsol)


def paketli_istemciyi_kullan() -> None:
    """PyInstaller ile derlenmiş exe'de Flet istemcisini exe'nin yanındaki klasörden açar.

    Böylece istemci çalışma anında zip'ten çıkarılmaz (ilk açılış hızlanır; DLL yazmayı
    engelleyen güvenlik politikalarına takılmaz). Bkz. hrys.spec.
    """
    if not getattr(sys, "frozen", False):
        return
    klasor = os.path.join(os.path.dirname(sys.executable), "flet-istemci", "flet")
    if os.path.isfile(os.path.join(klasor, "flet.exe")):
        os.environ.setdefault("FLET_VIEW_PATH", klasor)


def hata_goster(mesaj: str) -> None:
    """Konsolsuz exe'de kullanıcıya hatayı gösterir (yoksa hiçbir şey görmezdi)."""
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, mesaj, "HRYS", 0x10)


if __name__ == "__main__":
    gunluk_kur()
    paketli_istemciyi_kullan()
    kod = 0
    try:
        ft.run(main)
    except Exception:  # noqa: BLE001 - başlatma hatası: günlüğe yaz, kullanıcıya göster
        logging.getLogger("hrys").exception("Uygulama başlatılamadı")
        hata_goster("Uygulama başlatılamadı. Ayrıntılar veri klasöründeki hrys.log dosyasında.")
        kod = 1
    finally:
        if _konteyner is not None:
            try:
                _konteyner.kapat()
            except Exception:  # noqa: BLE001
                logging.getLogger("hrys").exception("Kapatma sırasında hata")
    # Flet'in arka plan iş parçacıkları süreci açık tutabilir: pencere kapanınca kesin çık
    logging.shutdown()
    os._exit(kod)
````
