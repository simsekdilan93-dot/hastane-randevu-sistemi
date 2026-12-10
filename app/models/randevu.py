from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


class RandevuDurumu(str, Enum):
    """Randevu yaşam döngüsü. Geçişler bir durum makinesiyle sınırlandırılır."""

    PLANLANDI = "planlandi"
    ONAYLANDI = "onaylandi"
    GELDI = "geldi"          # hasta geldi, sırada bekliyor
    TAMAMLANDI = "tamamlandi"
    IPTAL = "iptal"
    GELMEDI = "gelmedi"

    @property
    def etiket(self) -> str:
        return {
            "planlandi": "Planlandı", "onaylandi": "Onaylandı", "geldi": "Geldi (Sırada)",
            "tamamlandi": "Tamamlandı", "iptal": "İptal", "gelmedi": "Gelmedi",
        }[self.value]

    @property
    def aktif_mi(self) -> bool:
        """Slotu meşgul eden durumlar."""
        return self in (RandevuDurumu.PLANLANDI, RandevuDurumu.ONAYLANDI, RandevuDurumu.GELDI)

    @property
    def son_durum_mu(self) -> bool:
        return not GECISLER[self]

    def gecebilir_mi(self, yeni: "RandevuDurumu") -> bool:
        return yeni in GECISLER[self]


GECISLER: dict[RandevuDurumu, set[RandevuDurumu]] = {
    RandevuDurumu.PLANLANDI: {RandevuDurumu.ONAYLANDI, RandevuDurumu.GELDI, RandevuDurumu.IPTAL, RandevuDurumu.GELMEDI},
    RandevuDurumu.ONAYLANDI: {RandevuDurumu.GELDI, RandevuDurumu.IPTAL, RandevuDurumu.GELMEDI},
    RandevuDurumu.GELDI: {RandevuDurumu.TAMAMLANDI},
    RandevuDurumu.TAMAMLANDI: set(),
    RandevuDurumu.IPTAL: set(),
    RandevuDurumu.GELMEDI: set(),
}


@dataclass
class Randevu(Varlik):
    hasta_id: int = 0
    personel_id: int = 0
    bolum_id: int = 0
    baslangic: datetime | None = None
    bitis: datetime | None = None
    durum: RandevuDurumu = RandevuDurumu.PLANLANDI
    notlar: str | None = None
    iptal_nedeni: str | None = None
    belirti_kaydi_id: int | None = None
    olusturma: datetime | None = None
    # Okuma kolaylığı için JOIN ile doldurulan alanlar (tabloda yok)
    hasta_adi: str | None = None
    personel_adi: str | None = None
    bolum_adi: str | None = None
    hastane_adi: str | None = None

    def cakisir_mi(self, bas: datetime, bit: datetime) -> bool:
        """[bas, bit) aralığı bu randevuyla kesişiyor mu?"""
        return self.baslangic < bit and bas < self.bitis


@dataclass
class DurumDegisikligi(Varlik):
    randevu_id: int = 0
    eski_durum: str | None = None
    yeni_durum: str = ""
    degistiren_id: int | None = None
    aciklama: str | None = None
    zaman: datetime | None = None


@dataclass
class Slot:
    """Takvimdeki tek bir zaman dilimi (veritabanında saklanmaz, plandan üretilir)."""

    personel_id: int
    baslangic: datetime
    bitis: datetime
    dolu: bool = False
