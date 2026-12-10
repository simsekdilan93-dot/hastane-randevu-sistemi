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
