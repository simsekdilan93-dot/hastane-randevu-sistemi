"""Generic repository temel sınıfı.

Repository deseni: SQL kodu yalnızca bu katmanda bulunur. Servisler tabloları
bilmez, yalnızca nesnelerle (Randevu, Hasta...) çalışır. Her repository
kendisine verilen bağlantı (transaction) üzerinde çalışır; böylece bir servis
birden çok repository'yi tek bir transaction içinde kullanabilir (Unit of Work).
"""
from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Generic, Iterable, TypeVar

T = TypeVar("T")

DT_BICIM = "%Y-%m-%d %H:%M"


def dt_yaz(deger: datetime | None) -> str | None:
    """Dakika hassasiyeti: randevu saatleri (slotlar) için. Biçim sabit olmalı, çünkü
    UNIQUE indeks ve aralık sorguları metin karşılaştırmasıyla çalışır."""
    return deger.strftime(DT_BICIM) if deger else None


def dt_yaz_sn(deger: datetime | None) -> str | None:
    """Saniye hassasiyeti: bildirim zamanlaması gibi saniyenin önemli olduğu alanlar için
    (Hata #1 — Retry-After: 30 sn dakikaya yuvarlanınca kayboluyordu)."""
    return deger.strftime("%Y-%m-%d %H:%M:%S") if deger else None


def dt_oku(deger: str | None) -> datetime | None:
    if not deger:
        return None
    for bicim in ("%Y-%m-%d %H:%M:%S", DT_BICIM):
        try:
            return datetime.strptime(deger, bicim)
        except ValueError:
            continue
    raise ValueError(f"Tarih çözümlenemedi: {deger}")


def tarih_oku(deger: str | None) -> date | None:
    return datetime.strptime(deger, "%Y-%m-%d").date() if deger else None


class BaseRepository(ABC, Generic[T]):
    tablo: str = ""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    # --- Alt sınıfların doldurması gereken kısım -------------------------
    @abstractmethod
    def _nesneye(self, satir: sqlite3.Row) -> T:
        """Veritabanı satırını model nesnesine dönüştürür."""

    def _secim_sql(self) -> str:
        """Varsayılan SELECT; JOIN gereken repository'ler bunu ezer (override)."""
        return f"SELECT * FROM {self.tablo}"

    # --- Ortak CRUD ------------------------------------------------------
    def _calistir(self, sql: str, parametreler: Iterable[Any] = ()) -> sqlite3.Cursor:
        # Parametreli sorgu (?): SQL enjeksiyonuna karşı koruma
        return self.bag.execute(sql, tuple(parametreler))

    def _liste(self, sql: str, parametreler: Iterable[Any] = ()) -> list[T]:
        return [self._nesneye(s) for s in self._calistir(sql, parametreler).fetchall()]

    def _tek(self, sql: str, parametreler: Iterable[Any] = ()) -> T | None:
        satir = self._calistir(sql, parametreler).fetchone()
        return self._nesneye(satir) if satir else None

    def getir(self, kimlik: int) -> T | None:
        return self._tek(f"{self._secim_sql()} WHERE {self.tablo}.id = ?", (kimlik,))

    def tumu(self) -> list[T]:
        return self._liste(f"{self._secim_sql()} ORDER BY {self.tablo}.id")

    def sil(self, kimlik: int) -> bool:
        return self._calistir(f"DELETE FROM {self.tablo} WHERE id = ?", (kimlik,)).rowcount > 0

    def sayi(self) -> int:
        return self._calistir(f"SELECT COUNT(*) FROM {self.tablo}").fetchone()[0]
