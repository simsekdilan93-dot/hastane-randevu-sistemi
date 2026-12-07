"""Yönlendirici soyut sınıfı ve ortak veri yapıları (Strateji deseni)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.models import Belirti, Bolum, YonlendirmeSonucu

BILGILENDIRME_METNI = (
    "Bu öneri bir tıbbi TANI değildir. Yalnızca belirttiğiniz şikâyetlere göre hangi "
    "polikliniğe başvurabileceğiniz konusunda yol gösterir. Kesin değerlendirme "
    "hekim muayenesiyle yapılır. Şikâyetleriniz ağırlaşırsa beklemeden sağlık "
    "kuruluşuna başvurun."
)

ACIL_METNI = (
    "ACİL UYARI: Belirttiğiniz şikâyetler acil değerlendirme gerektirebilir. "
    "Randevu beklemeden en yakın ACİL SERVİSE başvurun ya da 112'yi arayın."
)


@dataclass
class YonlendirmeGirdisi:
    metin: str = ""
    secili_belirti_idleri: list[int] = field(default_factory=list)
    siddet: int = 5
    sure_gun: int = 1
    yas: int | None = None


@dataclass
class YonlendirmeBaglami:
    """Yönlendiricinin ihtiyaç duyduğu katalog verisi (veritabanından okunur)."""

    bolumler: list[Bolum]
    belirtiler: list[Belirti]
    kurallar: list[tuple[int, int, int]]  # (belirti_id, bolum_id, agirlik)

    def bolum_kod_ile(self, kod: str) -> Bolum | None:
        return next((b for b in self.bolumler if b.kod == kod), None)

    def bolum_id_ile(self, bolum_id: int) -> Bolum | None:
        return next((b for b in self.bolumler if b.id == bolum_id), None)


class Yonlendirici(ABC):
    """Tüm yönlendiricilerin uyduğu ortak arayüz.

    Kural tabanlı, yapay zekâ ve hibrit yönlendiriciler bu sınıftan türer;
    BelirtiServisi hangisinin kullanıldığını bilmeden `yonlendir()` çağırır.
    """

    ad: str = "soyut"

    @abstractmethod
    def yonlendir(self, girdi: YonlendirmeGirdisi, baglam: YonlendirmeBaglami) -> YonlendirmeSonucu:
        ...
