from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import dt_oku, dt_yaz_sn


class ParolaSifirlamaRepository:
    """'Şifremi unuttum' kodları (008). Kodun kendisi değil özeti saklanır."""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, eposta: str, kullanici_id: int | None, kod_ozeti: str, simdi: datetime,
             son_gecerlilik: datetime) -> int:
        # Aynı adrese yeni kod istenince eski kodlar geçersiz olur (yalnızca en son kod çalışır)
        self.bag.execute("UPDATE parola_sifirlama SET kullanildi = 1 WHERE eposta = ? AND kullanildi = 0", (eposta,))
        return self.bag.execute(
            "INSERT INTO parola_sifirlama (eposta, kullanici_id, kod_ozeti, olusturma, son_gecerlilik)"
            " VALUES (?, ?, ?, ?, ?)",
            (eposta, kullanici_id, kod_ozeti, dt_yaz_sn(simdi), dt_yaz_sn(son_gecerlilik))).lastrowid

    def son_istek_zamani(self, eposta: str) -> datetime | None:
        s = self.bag.execute("SELECT MAX(olusturma) FROM parola_sifirlama WHERE eposta = ?", (eposta,)).fetchone()
        return dt_oku(s[0]) if s and s[0] else None

    def gecerli(self, eposta: str, simdi: datetime) -> sqlite3.Row | None:
        """Kullanılmamış ve süresi dolmamış en son kod."""
        return self.bag.execute(
            "SELECT * FROM parola_sifirlama WHERE eposta = ? AND kullanildi = 0 AND son_gecerlilik > ?"
            " ORDER BY id DESC LIMIT 1", (eposta, dt_yaz_sn(simdi))).fetchone()

    def deneme_artir(self, kayit_id: int) -> None:
        self.bag.execute("UPDATE parola_sifirlama SET deneme = deneme + 1 WHERE id = ?", (kayit_id,))

    def kullanildi_isaretle(self, eposta: str) -> None:
        self.bag.execute("UPDATE parola_sifirlama SET kullanildi = 1 WHERE eposta = ?", (eposta,))
