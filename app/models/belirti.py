from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


@dataclass
class Belirti(Varlik):
    """Belirti kataloğu öğesi (ör. 'Göğüs ağrısı')."""

    kod: str = ""
    ad: str = ""
    anahtar_kelimeler: list[str] = field(default_factory=list)
    kirmizi_bayrak: bool = False  # acil durum işareti


class YonlendirmeYontemi(str, Enum):
    KURAL = "kural"
    YAPAY_ZEKA = "yapay_zeka"


@dataclass
class YonlendirmeSonucu:
    """Bir yönlendiricinin (kural ya da yapay zekâ) ürettiği öneri.

    Bu bir TANI değildir; yalnızca hangi polikliniğe başvurulabileceğine dair önyönlendirmedir.
    """

    bolum_id: int | None
    bolum_adi: str
    guven: float                     # 0..1
    gerekce: str
    yontem: YonlendirmeYontemi
    acil_uyari: bool = False
    eslesen_belirtiler: list[str] = field(default_factory=list)
    alternatifler: list[tuple[str, float]] = field(default_factory=list)
    uyari_notu: str | None = None    # ör. "Yapay zekâ emin olamadı, kural tabanlı öneri gösteriliyor"


@dataclass
class BelirtiKaydi(Varlik):
    hasta_id: int = 0
    serbest_metin: str = ""
    siddet: int = 5          # 1..10
    sure_gun: int = 1
    secili_belirti_idleri: list[int] = field(default_factory=list)
    onerilen_bolum_id: int | None = None
    yontem: str = YonlendirmeYontemi.KURAL.value
    guven: float = 0.0
    gerekce: str = ""
    acil_uyari: bool = False
    olusturma: datetime | None = None
    onerilen_bolum_adi: str | None = None
    belirti_adlari: list[str] = field(default_factory=list)
