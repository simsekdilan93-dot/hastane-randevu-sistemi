"""Kullanıcı hiyerarşisi: Kullanici -> Hasta / Personel / Yonetici.

Veritabanında 'tablo-başına-alt-tip' modeli kullanılır: ortak alanlar
`kullanici` tablosunda, role özgü alanlar `hasta` ve `personel` tablolarında
(1-1 ilişki) tutulur.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from app.models.varlik import Varlik


class Rol(str, Enum):
    HASTA = "hasta"
    PERSONEL = "personel"
    YONETICI = "yonetici"

    @property
    def etiket(self) -> str:
        return {"hasta": "Hasta", "personel": "Sağlık Personeli", "yonetici": "Yönetici"}[self.value]


@dataclass
class Kullanici(Varlik):
    eposta: str = ""
    ad: str = ""
    soyad: str = ""
    telefon: str | None = None
    aktif: bool = True
    eposta_dogrulandi: bool = True   # yeni hasta kaydı kod girilene kadar False (009)
    # Kapsülleme: parola hash'i dışarıya açık bir alan değildir, repr'de görünmez.
    _parola_hash: str = field(default="", repr=False)

    rol: Rol = field(init=False, default=Rol.HASTA)

    @property
    def tam_ad(self) -> str:
        return f"{self.ad} {self.soyad}".strip()

    @property
    def parola_hash(self) -> str:
        return self._parola_hash

    def yetkili_mi(self, *roller: Rol) -> bool:
        return self.rol in roller

    def menu_ogeleri(self) -> list[tuple[str, str]]:
        """(rota, başlık) listesi. Alt sınıflar kendi menüsünü döndürür (çok biçimlilik)."""
        return [("/ana", "Ana Sayfa")]


@dataclass
class Hasta(Kullanici):
    hasta_id: int | None = None
    dogum_tarihi: date | None = None
    cinsiyet: str | None = None  # K / E / D (belirtmek istemiyor)
    sehir_id: int | None = None   # randevu ekranında varsayılan il
    sehir_adi: str | None = None

    def __post_init__(self):
        self.rol = Rol.HASTA

    @property
    def yas(self) -> int | None:
        if not self.dogum_tarihi:
            return None
        bugun = date.today()
        return bugun.year - self.dogum_tarihi.year - (
            (bugun.month, bugun.day) < (self.dogum_tarihi.month, self.dogum_tarihi.day)
        )

    def menu_ogeleri(self):
        return super().menu_ogeleri() + [
            ("/belirti", "Şikâyetimi Yaz"),
            ("/randevu-al", "Randevu Al"),
            ("/randevularim", "Randevularım"),
            ("/gecmis", "Geçmişim"),
        ]


@dataclass
class Personel(Kullanici):
    personel_id: int | None = None
    bolum_id: int | None = None
    unvan: str = ""
    bolum_adi: str | None = None
    hastane_id: int | None = None
    hastane_adi: str | None = None
    sehir_id: int | None = None   # hastanenin ili (JOIN ile)

    def __post_init__(self):
        self.rol = Rol.PERSONEL

    @property
    def tam_ad(self) -> str:
        return f"{self.unvan} {self.ad} {self.soyad}".strip()

    def menu_ogeleri(self):
        return super().menu_ogeleri() + [
            ("/personel", "Günlük Randevular"),
            ("/sira", "Sıra Panosu"),
            ("/gecmis", "Hasta Geçmişi"),
            ("/istatistik", "İstatistikler"),
        ]


@dataclass
class Yonetici(Kullanici):
    def __post_init__(self):
        self.rol = Rol.YONETICI

    def menu_ogeleri(self):
        return super().menu_ogeleri() + [
            ("/personel", "Tüm Randevular"),
            ("/sira", "Sıra Panosu"),
            ("/gecmis", "Hasta Geçmişi"),
            ("/istatistik", "İstatistikler"),
            ("/doktorlar", "Doktorlar"),
            ("/bildirimler", "Bildirimler"),
        ]
