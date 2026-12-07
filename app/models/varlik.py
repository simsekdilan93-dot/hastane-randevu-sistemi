"""Tüm varlık (entity) sınıflarının ortak atası."""
from __future__ import annotations

from abc import ABC
from dataclasses import asdict, dataclass


@dataclass
class Varlik(ABC):
    """Veritabanında birincil anahtarı (id) olan her nesne bu sınıftan türer.

    id None ise nesne henüz veritabanına kaydedilmemiştir.
    """

    id: int | None = None

    @property
    def kayitli_mi(self) -> bool:
        return self.id is not None

    def sozluk(self) -> dict:
        return asdict(self)
