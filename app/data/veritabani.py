"""SQLite bağlantı yönetimi ve işlem (transaction) desteği."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class Veritabani:
    """Veritabanı dosyasına erişimi tek noktadan yönetir.

    Her `islem()` çağrısı yeni bir bağlantı açar ve işi tek bir transaction
    içinde yapar: blok hatasız biterse COMMIT, hata olursa ROLLBACK.
    Böylece arayüz iş parçacığı ile bildirim zamanlayıcı iş parçacığı
    aynı bağlantıyı paylaşmaz (SQLite bağlantıları thread-safe değildir).
    """

    def __init__(self, yol: str | Path):
        self.yol = str(yol)
        if self.yol != ":memory:":
            Path(self.yol).parent.mkdir(parents=True, exist_ok=True)
        self._bellek_baglantisi: sqlite3.Connection | None = None

    def _baglan(self) -> sqlite3.Connection:
        if self.yol == ":memory:":
            # Testler için: bellek içi veritabanı tek bağlantıda yaşar
            if self._bellek_baglantisi is None:
                self._bellek_baglantisi = self._yeni_baglanti()
            return self._bellek_baglantisi
        return self._yeni_baglanti()

    def _yeni_baglanti(self) -> sqlite3.Connection:
        bag = sqlite3.connect(self.yol, timeout=10, isolation_level=None, check_same_thread=False)
        bag.row_factory = sqlite3.Row
        bag.execute("PRAGMA foreign_keys = ON")   # SQLite'ta FK kısıtları varsayılan kapalıdır!
        if self.yol != ":memory:":
            bag.execute("PRAGMA journal_mode = WAL")  # okuma/yazma eşzamanlılığı
        return bag

    @contextmanager
    def islem(self, yazma: bool = True) -> Iterator[sqlite3.Connection]:
        """Transaction bloğu. yazma=True ise BEGIN IMMEDIATE ile yazma kilidi
        baştan alınır; böylece "kontrol et, sonra ekle" adımları arasında başka
        bir yazıcı araya giremez (randevu çakışma kontrolü için önemli)."""
        bag = self._baglan()
        bag.execute("BEGIN IMMEDIATE" if yazma else "BEGIN")
        try:
            yield bag
            bag.execute("COMMIT")
        except BaseException:
            bag.execute("ROLLBACK")
            raise
        finally:
            if bag is not self._bellek_baglantisi:
                bag.close()

    @contextmanager
    def baglanti(self) -> Iterator[sqlite3.Connection]:
        """Transaction'sız bağlantı (migration betikleri için)."""
        bag = self._baglan()
        try:
            yield bag
        finally:
            if bag is not self._bellek_baglantisi:
                bag.close()

    def kapat(self) -> None:
        if self._bellek_baglantisi is not None:
            self._bellek_baglantisi.close()
            self._bellek_baglantisi = None
