# Çekirdek yardımcılar

Hata sınıfları, parola güvenliği, girdi doğrulama, Türkçe metin, resmî tatiller.

5 dosya · 277 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`app/core/dogrulama.py`](#appcoredogrulamapy) — Girdi doğrulama yardımcıları (iş katmanında kullanılır).
- [`app/core/guvenlik.py`](#appcoreguvenlikpy) — Parola hash'leme ve token üretimi.
- [`app/core/hatalar.py`](#appcorehatalarpy) — Uygulamaya özgü hata sınıfları.
- [`app/core/metin.py`](#appcoremetinpy) — Türkçe metin normalleştirme (belirti eşleştirmesi için).
- [`app/core/tatiller.py`](#appcoretatillerpy) — Türkiye resmi tatilleri (2394 sayılı Kanun). Tatil günlerinde poliklinik randevusu verilmez; arife ve 28 Ekim öğleden sonra (13:00'ten sonra) yarım gün tatildir.

---

## `app/core/dogrulama.py`

**Ne işe yarar:** Girdi doğrulama yardımcıları (iş katmanında kullanılır).

**İçinde:** Fonksiyonlar: `zorunlu`, `eposta`, `telefon`, `parola_politikasi`, `tarih`, `tarih_saat`, `aralik`

**Dosya:** [`app/core/dogrulama.py`](../../app/core/dogrulama.py) · 67 satır

````python
"""Girdi doğrulama yardımcıları (iş katmanında kullanılır)."""
from __future__ import annotations

import re
from datetime import date, datetime

from app.core.hatalar import DogrulamaHatasi

# Yerel kısım ve alan adı noktayla başlayamaz/bitemez, art arda nokta içeremez
# ("ali.@gmail.com" gibi yazım hataları kayıt ve şifre yenilemede hemen yakalanır)
EPOSTA_DESENI = re.compile(r"^[^@\s.]+(\.[^@\s.]+)*@([^@\s.]+\.)+[A-Za-z]{2,}$")
TELEFON_DESENI = re.compile(r"^\+?[0-9 ]{10,16}$")
TARIH_BICIMI = "%Y-%m-%d"
TARIH_SAAT_BICIMI = "%Y-%m-%d %H:%M"


def zorunlu(deger: str | None, alan: str) -> str:
    if deger is None or not str(deger).strip():
        raise DogrulamaHatasi(f"{alan} boş bırakılamaz.")
    return str(deger).strip()


def eposta(deger: str | None) -> str:
    deger = zorunlu(deger, "E-posta").lower()
    if not EPOSTA_DESENI.match(deger):
        raise DogrulamaHatasi("Geçerli bir e-posta adresi girin.")
    return deger


def telefon(deger: str | None) -> str | None:
    if not deger or not deger.strip():
        return None
    deger = deger.strip()
    if not TELEFON_DESENI.match(deger):
        raise DogrulamaHatasi("Telefon numarası 10-16 rakamdan oluşmalıdır.")
    return deger


def parola_politikasi(parola: str | None) -> str:
    """En az 8 karakter, en az bir harf ve bir rakam."""
    if not parola or len(parola) < 8:
        raise DogrulamaHatasi("Şifre en az 8 karakter olmalıdır.")
    if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]", parola) or not re.search(r"\d", parola):
        raise DogrulamaHatasi("Şifre en az bir harf ve bir rakam içermelidir.")
    return parola


def tarih(deger: str | None, alan: str = "Tarih") -> date:
    deger = zorunlu(deger, alan)
    try:
        return datetime.strptime(deger, TARIH_BICIMI).date()
    except ValueError:
        raise DogrulamaHatasi(f"{alan} YYYY-AA-GG biçiminde olmalıdır.") from None


def tarih_saat(deger: str | None, alan: str = "Tarih/saat") -> datetime:
    deger = zorunlu(deger, alan)
    try:
        return datetime.strptime(deger, TARIH_SAAT_BICIMI)
    except ValueError:
        raise DogrulamaHatasi(f"{alan} YYYY-AA-GG SS:DD biçiminde olmalıdır.") from None


def aralik(deger: int | float, alt: float, ust: float, alan: str) -> int | float:
    if deger is None or not (alt <= deger <= ust):
        raise DogrulamaHatasi(f"{alan} {alt} ile {ust} arasında olmalıdır.")
    return deger
````

---

## `app/core/guvenlik.py`

**Ne işe yarar:** Parola hash'leme ve token üretimi.

**İçinde:** Fonksiyonlar: `parola_hashle`, `parola_dogrula`, `yeniden_hashlenmeli`, `token_uret`, `token_ozeti`

**Dosya:** [`app/core/guvenlik.py`](../../app/core/guvenlik.py) · 64 satır

````python
"""Parola hash'leme ve token üretimi.

Neden PBKDF2 (hashlib)? Python'un standart kütüphanesinde gelir; bcrypt gibi
derlenmiş (native) bir bağımlılık gerektirmediği için exe ve Android
paketlemesinde sorun çıkarmaz. Yavaş (iteratif) ve tuzlu olduğu için
parola saklamada güvenli kabul edilir (OWASP Password Storage Cheat Sheet).

Saklama biçimi:  pbkdf2_sha256$<iterasyon>$<tuz_hex>$<hash_hex>
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

ALGORITMA = "pbkdf2_sha256"


def parola_hashle(parola: str, iterasyon: int = 600_000) -> str:
    tuz = secrets.token_bytes(16)  # her parolaya özgü rastgele tuz (salt)
    ozet = hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, iterasyon)
    return f"{ALGORITMA}${iterasyon}${tuz.hex()}${ozet.hex()}"


def parola_dogrula(parola: str, saklanan: str) -> bool:
    try:
        algoritma, iterasyon, tuz_hex, ozet_hex = saklanan.split("$")
        if algoritma != ALGORITMA:
            return False
        hesaplanan = hashlib.pbkdf2_hmac(
            "sha256", parola.encode("utf-8"), bytes.fromhex(tuz_hex), int(iterasyon)
        )
    except (ValueError, AttributeError):
        # Bozuk/eksik kayıt: istisna fırlatıp girişi çökertmek yerine "doğrulanamadı" de
        # (Hata #2 — test_bozuk_hash_dogrulanmaz ile bulundu)
        return False
    # Sabit zamanlı karşılaştırma: zamanlama saldırısını engeller
    return hmac.compare_digest(hesaplanan.hex(), ozet_hex)


def yeniden_hashlenmeli(saklanan: str, iterasyon: int) -> bool:
    """Kayıtlı hash güncel tur sayısından zayıfsa True (girişte yükseltilir; OWASP önerisi).

    Hash biçimi tur sayısını içerdiği için tur sayısı artırıldığında eski kayıtlar
    çalışmaya devam eder; kullanıcı doğru parolayla giriş yaptığında yeniden hash'lenir.
    """
    try:
        algoritma, tur, _, _ = saklanan.split("$")
        return algoritma == ALGORITMA and int(tur) < iterasyon
    except (ValueError, AttributeError):
        return False


def token_uret() -> str:
    """Oturum için tahmin edilemez rastgele token (256 bit)."""
    return secrets.token_urlsafe(32)


def token_ozeti(token: str) -> str:
    """Veritabanında token'ın kendisi değil SHA-256 özeti saklanır.

    Veritabanı sızsa bile geçerli oturum token'ları ele geçirilemez.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
````

---

## `app/core/hatalar.py`

**Ne işe yarar:** Uygulamaya özgü hata sınıfları.

**İçinde:** Sınıflar: `UygulamaHatasi`, `DogrulamaHatasi`, `KimlikDogrulamaHatasi`, `YetkisizErisimHatasi`, `BulunamadiHatasi`, `CakismaHatasi`, `IsKuraliHatasi`, `DisServisHatasi`, `EpostaDogrulanmamisHatasi`

**Dosya:** [`app/core/hatalar.py`](../../app/core/hatalar.py) · 54 satır

````python
"""Uygulamaya özgü hata sınıfları.

Hepsi `UygulamaHatasi`ndan türer; arayüz katmanı bu tek tipi yakalayıp
kullanıcıya anlaşılır mesaj gösterir.
"""


class UygulamaHatasi(Exception):
    """Tüm iş kuralı hatalarının temel sınıfı."""

    def __init__(self, mesaj: str):
        super().__init__(mesaj)
        self.mesaj = mesaj


class DogrulamaHatasi(UygulamaHatasi):
    """Girdi geçersiz (boş alan, hatalı biçim vb.)."""


class KimlikDogrulamaHatasi(UygulamaHatasi):
    """Giriş başarısız ya da oturum geçersiz/süresi dolmuş."""


class YetkisizErisimHatasi(UygulamaHatasi):
    """Kullanıcının rolü/sahipliği bu işleme izin vermiyor."""


class BulunamadiHatasi(UygulamaHatasi):
    """İstenen kayıt yok."""


class CakismaHatasi(UygulamaHatasi):
    """Randevu çakışması gibi tutarlılık ihlali."""


class IsKuraliHatasi(UygulamaHatasi):
    """Genel iş kuralı ihlali (geçersiz durum geçişi, limit aşımı...)."""


class DisServisHatasi(UygulamaHatasi):
    """SMS/e-posta/LLM gibi harici servis hatası."""

    def __init__(self, mesaj: str, tekrar_denenebilir: bool = True, bekle_sn: float | None = None):
        super().__init__(mesaj)
        self.tekrar_denenebilir = tekrar_denenebilir
        self.bekle_sn = bekle_sn


class EpostaDogrulanmamisHatasi(KimlikDogrulamaHatasi):
    """Şifre doğru ama e-posta adresi henüz doğrulanmamış (yalnızca doğru şifreden sonra söylenir)."""

    def __init__(self, mesaj: str, eposta: str):
        super().__init__(mesaj)
        self.eposta = eposta
````

---

## `app/core/metin.py`

**Ne işe yarar:** Türkçe metin normalleştirme (belirti eşleştirmesi için).

**İçinde:** Fonksiyonlar: `turkce_sirala_anahtari`, `normallestir`

**Dosya:** [`app/core/metin.py`](../../app/core/metin.py) · 25 satır

````python
"""Türkçe metin normalleştirme (belirti eşleştirmesi için)."""
from __future__ import annotations

import re

_TR_KUCUK = str.maketrans({"I": "ı", "İ": "i"})
_ASCII = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "â": "a", "î": "i", "û": "u"})


_ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"
_SIRA = {h: i for i, h in enumerate(_ALFABE)}


def turkce_sirala_anahtari(metin: str) -> tuple:
    """Türkçe alfabe sırası (SQLite ORDER BY baytlara göre sıralar: 'Çocuk' ve 'Üroloji' en sona düşer)."""
    kucuk = metin.translate(_TR_KUCUK).lower()
    return tuple(_SIRA.get(h, 100 + ord(h)) for h in kucuk)


def normallestir(metin: str) -> str:
    """Küçük harfe çevirir (Türkçe I/İ kuralıyla), Türkçe karakterleri sadeleştirir,
    noktalama işaretlerini atar. 'Göğüs Ağrısı!' -> 'gogus agrisi'"""
    metin = metin.translate(_TR_KUCUK).lower().translate(_ASCII)
    metin = re.sub(r"[^a-z0-9\s]", " ", metin)
    return re.sub(r"\s+", " ", metin).strip()
````

---

## `app/core/tatiller.py`

**Ne işe yarar:** Türkiye resmi tatilleri (2394 sayılı Kanun). Tatil günlerinde poliklinik randevusu verilmez; arife ve 28 Ekim öğleden sonra (13:00'ten sonra) yarım gün tatildir.

**İçinde:** Fonksiyonlar: `_dini`, `tatil_adi`, `yarim_gun_adi`, `calisilir_mi`

**Dosya:** [`app/core/tatiller.py`](../../app/core/tatiller.py) · 67 satır

````python
"""Türkiye resmi tatilleri (2394 sayılı Kanun). Tatil günlerinde poliklinik randevusu verilmez;
arife ve 28 Ekim öğleden sonra (13:00'ten sonra) yarım gün tatildir.

Dini bayramlar ay takvimine göre her yıl kayar: tarihler Diyanet takviminden alınmıştır.
Yeni yılın tarihleri açıklanınca DINI_BAYRAMLAR'a eklenmelidir (tabloda olmayan yıl için
yalnızca sabit tatiller uygulanır ve günlüğe uyarı yazılır).
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta

log = logging.getLogger("hrys.tatil")

SABIT_TATILLER = {
    (1, 1): "Yılbaşı",
    (4, 23): "Ulusal Egemenlik ve Çocuk Bayramı",
    (5, 1): "Emek ve Dayanışma Günü",
    (5, 19): "Atatürk'ü Anma, Gençlik ve Spor Bayramı",
    (7, 15): "Demokrasi ve Millî Birlik Günü",
    (8, 30): "Zafer Bayramı",
    (10, 29): "Cumhuriyet Bayramı",
}
SABIT_YARIM_GUNLER = {(10, 28): "Cumhuriyet Bayramı arifesi"}

# yıl -> [(bayram adı, 1. gün, gün sayısı)]; arife = 1. günden önceki gün (yarım gün)
DINI_BAYRAMLAR: dict[int, list[tuple[str, date, int]]] = {
    2025: [("Ramazan Bayramı", date(2025, 3, 30), 3), ("Kurban Bayramı", date(2025, 6, 6), 4)],
    2026: [("Ramazan Bayramı", date(2026, 3, 20), 3), ("Kurban Bayramı", date(2026, 5, 27), 4)],
    2027: [("Ramazan Bayramı", date(2027, 3, 9), 3), ("Kurban Bayramı", date(2027, 5, 16), 4)],
}
YARIM_GUN_SAATI = time(13, 0)
_uyarilan_yillar: set[int] = set()


def _dini(yil: int) -> list[tuple[str, date, int]]:
    if yil not in DINI_BAYRAMLAR and yil not in _uyarilan_yillar:
        _uyarilan_yillar.add(yil)
        log.warning("%s yılının dini bayram tarihleri tanımlı değil (app/core/tatiller.py)", yil)
    return DINI_BAYRAMLAR.get(yil, [])


def tatil_adi(gun: date) -> str | None:
    """Tam gün resmi tatilse adını döner."""
    if (gun.month, gun.day) in SABIT_TATILLER:
        return SABIT_TATILLER[(gun.month, gun.day)]
    for ad, ilk, sure in _dini(gun.year):
        if ilk <= gun < ilk + timedelta(days=sure):
            return ad
    return None


def yarim_gun_adi(gun: date) -> str | None:
    """Öğleden sonrası tatil olan gün (arife) ise adını döner."""
    if (gun.month, gun.day) in SABIT_YARIM_GUNLER:
        return SABIT_YARIM_GUNLER[(gun.month, gun.day)]
    for ad, ilk, _ in _dini(gun.year):
        if gun == ilk - timedelta(days=1):
            return f"{ad} arifesi"
    return None


def calisilir_mi(an: datetime) -> bool:
    """Bu saatte poliklinik açık mı (tatil ve arife öğleden sonrası hariç)?"""
    if tatil_adi(an.date()):
        return False
    return not (yarim_gun_adi(an.date()) and an.time() >= YARIM_GUN_SAATI)
````
