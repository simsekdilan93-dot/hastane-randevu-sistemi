from __future__ import annotations

import sqlite3

from app.data.repositories.base import BaseRepository
from app.models import Bolum, CalismaPlani


class BolumRepository(BaseRepository[Bolum]):
    tablo = "bolum"

    def _nesneye(self, s: sqlite3.Row) -> Bolum:
        return Bolum(id=s["id"], kod=s["kod"], ad=s["ad"], aciklama=s["aciklama"], aktif=bool(s["aktif"]))

    def aktifler(self) -> list[Bolum]:
        return self._liste("SELECT * FROM bolum WHERE aktif = 1 ORDER BY ad")

    def kod_ile(self, kod: str) -> Bolum | None:
        return self._tek("SELECT * FROM bolum WHERE kod = ?", (kod,))

    def ekle(self, b: Bolum) -> Bolum:
        b.id = self._calistir("INSERT INTO bolum (kod, ad, aciklama, aktif) VALUES (?, ?, ?, ?)",
                              (b.kod, b.ad, b.aciklama, int(b.aktif))).lastrowid
        return b

    def guncelle(self, b: Bolum) -> None:
        self._calistir("UPDATE bolum SET kod = ?, ad = ?, aciklama = ?, aktif = ? WHERE id = ?",
                       (b.kod, b.ad, b.aciklama, int(b.aktif), b.id))


class CalismaPlaniRepository(BaseRepository[CalismaPlani]):
    tablo = "calisma_plani"

    def _nesneye(self, s: sqlite3.Row) -> CalismaPlani:
        return CalismaPlani(id=s["id"], personel_id=s["personel_id"], haftanin_gunu=s["haftanin_gunu"],
                            baslangic=s["baslangic"], bitis=s["bitis"], slot_dakika=s["slot_dakika"])

    def personel_gunu(self, personel_id: int, gun: int) -> CalismaPlani | None:
        return self._tek("SELECT * FROM calisma_plani WHERE personel_id = ? AND haftanin_gunu = ?",
                         (personel_id, gun))

    def personel_plani(self, personel_id: int) -> list[CalismaPlani]:
        return self._liste("SELECT * FROM calisma_plani WHERE personel_id = ? ORDER BY haftanin_gunu",
                           (personel_id,))

    def ekle(self, p: CalismaPlani) -> CalismaPlani:
        p.id = self._calistir(
            "INSERT INTO calisma_plani (personel_id, haftanin_gunu, baslangic, bitis, slot_dakika)"
            " VALUES (?, ?, ?, ?, ?)",
            (p.personel_id, p.haftanin_gunu, p.baslangic, p.bitis, p.slot_dakika)).lastrowid
        return p
