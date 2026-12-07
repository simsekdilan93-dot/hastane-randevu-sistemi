from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


class BildirimTuru(str, Enum):
    ONAY = "onay"
    HATIRLATMA = "hatirlatma"
    IPTAL = "iptal"


class BildirimDurumu(str, Enum):
    BEKLIYOR = "bekliyor"
    GONDERILDI = "gonderildi"
    BASARISIZ = "basarisiz"
    IPTAL = "iptal"


@dataclass
class Bildirim(Varlik):
    randevu_id: int = 0
    tur: BildirimTuru = BildirimTuru.ONAY
    kanal: str = "konsol"
    alici: str = ""
    mesaj: str = ""
    planlanan_zaman: datetime | None = None
    durum: BildirimDurumu = BildirimDurumu.BEKLIYOR
    deneme_sayisi: int = 0
    son_hata: str | None = None
    gonderim_zamani: datetime | None = None
    dis_kimlik: str | None = None  # sağlayıcının döndürdüğü mesaj id'si
