"""Basit migration çalıştırıcısı.

`migrations/` klasöründeki `NNN_ad.sql` dosyaları numara sırasıyla çalıştırılır.
Hangi sürümlerin uygulandığı `sema_surumu` tablosunda tutulur; böylece
uygulama her açıldığında yalnızca yeni migration'lar uygulanır ve var olan
veri korunur. Şemayı elle değiştirmek yerine her değişiklik yeni bir dosya
olarak eklenir; bu da şema geçmişini sürüm kontrolünde izlenebilir kılar.
"""
from __future__ import annotations

import re
from pathlib import Path

from app.data.veritabani import Veritabani

MIGRATION_KLASORU = Path(__file__).parent / "migrations"
_DOSYA_DESENI = re.compile(r"^(\d{3})_(.+)\.sql$")


class Migrator:
    def __init__(self, db: Veritabani, klasor: Path = MIGRATION_KLASORU):
        self.db = db
        self.klasor = klasor

    def _dosyalar(self) -> list[tuple[int, str, Path]]:
        sonuc = []
        for yol in self.klasor.glob("*.sql"):
            eslesme = _DOSYA_DESENI.match(yol.name)
            if eslesme:
                sonuc.append((int(eslesme.group(1)), eslesme.group(2), yol))
        return sorted(sonuc)

    def uygulanan_surumler(self) -> set[int]:
        with self.db.baglanti() as bag:
            bag.execute(
                "CREATE TABLE IF NOT EXISTS sema_surumu ("
                " surum INTEGER PRIMARY KEY, ad TEXT NOT NULL,"
                " uygulanma TEXT NOT NULL DEFAULT (datetime('now','localtime')))"
            )
            return {r[0] for r in bag.execute("SELECT surum FROM sema_surumu")}

    def guncelle(self) -> list[str]:
        """Bekleyen migration'ları uygular, uygulananların adlarını döndürür."""
        uygulanan = self.uygulanan_surumler()
        yeni = []
        for surum, ad, yol in self._dosyalar():
            if surum in uygulanan:
                continue
            sql = yol.read_text(encoding="utf-8")
            with self.db.baglanti() as bag:
                # Her migration kendi transaction'ında: yarım kalan şema olmaz
                try:
                    bag.executescript(
                        f"BEGIN;\n{sql}\nINSERT INTO sema_surumu(surum, ad) VALUES ({surum}, '{ad}');\nCOMMIT;"
                    )
                except Exception:
                    if bag.in_transaction:
                        bag.execute("ROLLBACK")
                    raise
            yeni.append(yol.name)
        return yeni

    def mevcut_surum(self) -> int:
        return max(self.uygulanan_surumler(), default=0)
