from __future__ import annotations

from dataclasses import dataclass

from app.models.varlik import Varlik


@dataclass
class Bolum(Varlik):
    """Hastane polikliniği (Kardiyoloji, Dahiliye ...)."""

    kod: str = ""
    ad: str = ""
    aciklama: str = ""
    aktif: bool = True


@dataclass
class CalismaPlani(Varlik):
    """Bir personelin haftanın belirli bir günündeki çalışma saatleri.

    Randevu slotları bu plandan üretilir (ör. 09:00-12:00, 15 dk -> 12 slot).
    """

    personel_id: int = 0
    haftanin_gunu: int = 0  # 0 = Pazartesi ... 6 = Pazar
    baslangic: str = "09:00"
    bitis: str = "17:00"
    slot_dakika: int = 15
