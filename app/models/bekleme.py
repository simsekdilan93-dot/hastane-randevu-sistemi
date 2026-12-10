from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


class BeklemeDurumu(str, Enum):
    BEKLIYOR = "bekliyor"        # sırada
    BILDIRILDI = "bildirildi"    # bir saat açıldı, hastaya haber verildi
    TAMAMLANDI = "tamamlandi"    # hasta o bölümden randevu aldı
    CIKTI = "cikti"              # hasta listeden kendisi çıktı


@dataclass
class BeklemeKaydi(Varlik):
    """Bekleme listesi satırı: boş saat bulamayan hasta, o bölümde yer açılınca bilgilendirilir."""

    hasta_id: int = 0
    bolum_id: int = 0
    sehir_id: int = 0
    personel_id: int | None = None          # None: doktor fark etmez
    olusturma: datetime | None = None
    durum: BeklemeDurumu = BeklemeDurumu.BEKLIYOR
    acilan_personel_id: int | None = None
    acilan_baslangic: datetime | None = None
    bolum_adi: str | None = None
    sehir_adi: str | None = None
    doktor_adi: str | None = None
    acilan_doktor_adi: str | None = None
    sira: int | None = None                 # listede kaçıncı (yalnızca 'bekliyor' için)
