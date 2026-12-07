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
