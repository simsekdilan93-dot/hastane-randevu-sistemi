"""Toplulaştırma (aggregation) sorguları: GROUP BY, COUNT, SUM, CASE."""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta


class IstatistikRepository:
    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    @staticmethod
    def _filtre(bas: date, bit: date, bolum_id: int | None, sehir_id: int | None = None) -> tuple[str, list]:
        kosul = "r.baslangic >= ? AND r.baslangic < ?"
        params: list = [bas.isoformat(), (bit + timedelta(days=1)).isoformat()]
        if bolum_id:
            kosul += " AND r.bolum_id = ?"
            params.append(bolum_id)
        if sehir_id:
            kosul += (" AND r.personel_id IN (SELECT p.id FROM personel p JOIN hastane hs ON hs.id = p.hastane_id"
                      " WHERE hs.sehir_id = ?)")
            params.append(sehir_id)
        return kosul, params

    def durum_dagilimi(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[str, int]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT r.durum, COUNT(*) FROM randevu r WHERE {kosul} GROUP BY r.durum", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def bolum_bazinda(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> list[sqlite3.Row]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        # LEFT JOIN: hiç randevusu olmayan bölüm de 0 ile listelensin (eksik veriyi gizleme)
        return self.bag.execute(
            f"""SELECT b.id AS bolum_id, b.ad AS bolum,
                       COUNT(r.id) AS toplam,
                       SUM(CASE WHEN r.durum <> 'iptal' THEN 1 ELSE 0 END) AS dolu,
                       SUM(CASE WHEN r.durum = 'iptal' THEN 1 ELSE 0 END) AS iptal,
                       SUM(CASE WHEN r.durum = 'gelmedi' THEN 1 ELSE 0 END) AS gelmedi,
                       SUM(CASE WHEN r.durum = 'tamamlandi' THEN 1 ELSE 0 END) AS tamamlandi
                FROM bolum b LEFT JOIN randevu r ON r.bolum_id = b.id AND {kosul}
                WHERE b.aktif = 1 {"AND b.id = ?" if bolum_id else ""}
                GROUP BY b.id, b.ad ORDER BY dolu DESC, b.ad""",
            params + ([bolum_id] if bolum_id else [])).fetchall()

    def saat_dagilimi(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[int, int]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT CAST(substr(r.baslangic, 12, 2) AS INTEGER) AS saat, COUNT(*) FROM randevu r"
            f" WHERE {kosul} AND r.durum <> 'iptal' GROUP BY saat ORDER BY saat", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def gun_dagilimi(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[int, int]:
        """Haftanın günü (0=Pazartesi). SQLite strftime('%w') Pazar=0 verdiği için dönüştürülür."""
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT (CAST(strftime('%w', r.baslangic) AS INTEGER) + 6) % 7 AS gun, COUNT(*) FROM randevu r"
            f" WHERE {kosul} AND r.durum <> 'iptal' GROUP BY gun", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def gunluk_trend(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[str, int]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT substr(r.baslangic, 1, 10) AS gun, COUNT(*) FROM randevu r"
            f" WHERE {kosul} AND r.durum <> 'iptal' GROUP BY gun ORDER BY gun", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def guncellenmemis_gecmis(self, simdi_str: str, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> int:
        """Saati geçtiği hâlde hâlâ 'planlandi/onaylandi' kalan randevular (veri kalitesi göstergesi)."""
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        return self.bag.execute(
            f"SELECT COUNT(*) FROM randevu r WHERE {kosul} AND r.durum IN ('planlandi','onaylandi')"
            f" AND r.bitis < ?", params + [simdi_str]).fetchone()[0]
