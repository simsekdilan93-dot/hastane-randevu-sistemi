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
