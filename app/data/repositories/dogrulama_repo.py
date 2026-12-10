from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import dt_oku, dt_yaz_sn


class EpostaDogrulamaRepository:
    """Kayıt sonrası e-posta doğrulama kodları (009). Kodun kendisi değil özeti saklanır."""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, kullanici_id: int, kod_ozeti: str, simdi: datetime, son_gecerlilik: datetime) -> int:
        # Yeni kod istenince eski kodlar geçersiz olur (yalnızca en son kod çalışır)
        self.bag.execute("UPDATE eposta_dogrulama SET kullanildi = 1 WHERE kullanici_id = ? AND kullanildi = 0",
                         (kullanici_id,))
        return self.bag.execute(
            "INSERT INTO eposta_dogrulama (kullanici_id, kod_ozeti, olusturma, son_gecerlilik) VALUES (?, ?, ?, ?)",
            (kullanici_id, kod_ozeti, dt_yaz_sn(simdi), dt_yaz_sn(son_gecerlilik))).lastrowid

    def son_istek_zamani(self, kullanici_id: int) -> datetime | None:
        s = self.bag.execute("SELECT MAX(olusturma) FROM eposta_dogrulama WHERE kullanici_id = ?",
                             (kullanici_id,)).fetchone()
        return dt_oku(s[0]) if s and s[0] else None

    def gecerli(self, kullanici_id: int, simdi: datetime) -> sqlite3.Row | None:
        return self.bag.execute(
            "SELECT * FROM eposta_dogrulama WHERE kullanici_id = ? AND kullanildi = 0 AND son_gecerlilik > ?"
            " ORDER BY id DESC LIMIT 1", (kullanici_id, dt_yaz_sn(simdi))).fetchone()

    def deneme_artir(self, kayit_id: int) -> None:
        self.bag.execute("UPDATE eposta_dogrulama SET deneme = deneme + 1 WHERE id = ?", (kayit_id,))

    def kullanildi_isaretle(self, kullanici_id: int) -> None:
        self.bag.execute("UPDATE eposta_dogrulama SET kullanildi = 1 WHERE kullanici_id = ?", (kullanici_id,))
