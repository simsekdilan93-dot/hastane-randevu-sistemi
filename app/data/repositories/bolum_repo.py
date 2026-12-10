from __future__ import annotations

import sqlite3

from app.data.repositories.base import BaseRepository
from app.core.metin import turkce_sirala_anahtari
from app.models import Bolum, CalismaPlani, Hastane, Sehir


class BolumRepository(BaseRepository[Bolum]):
    tablo = "bolum"

    def _nesneye(self, s: sqlite3.Row) -> Bolum:
        return Bolum(id=s["id"], kod=s["kod"], ad=s["ad"], aciklama=s["aciklama"], aktif=bool(s["aktif"]))

    def aktifler(self) -> list[Bolum]:
        return sorted(self._liste("SELECT * FROM bolum WHERE aktif = 1"), key=lambda b: turkce_sirala_anahtari(b.ad))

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

    def bolum_planlari(self, bolum_id: int, sehir_id: int | None = None) -> list[CalismaPlani]:
        """Bölümdeki aktif doktorların tüm planları (kapasite hesabı için tek sorgu)."""
        sql = ("SELECT cp.* FROM calisma_plani cp JOIN personel p ON p.id = cp.personel_id"
               " JOIN kullanici k ON k.id = p.kullanici_id LEFT JOIN hastane hs ON hs.id = p.hastane_id"
               " WHERE p.bolum_id = ? AND k.aktif = 1")
        params: list = [bolum_id]
        if sehir_id:
            sql += " AND hs.sehir_id = ?"
            params.append(sehir_id)
        return self._liste(sql, params)

    def ekle(self, p: CalismaPlani) -> CalismaPlani:
        p.id = self._calistir(
            "INSERT INTO calisma_plani (personel_id, haftanin_gunu, baslangic, bitis, slot_dakika)"
            " VALUES (?, ?, ?, ?, ?)",
            (p.personel_id, p.haftanin_gunu, p.baslangic, p.bitis, p.slot_dakika)).lastrowid
        return p

    def personel_planini_sil(self, personel_id: int) -> None:
        self._calistir("DELETE FROM calisma_plani WHERE personel_id = ?", (personel_id,))


class SehirRepository(BaseRepository[Sehir]):
    tablo = "sehir"

    def _nesneye(self, s: sqlite3.Row) -> Sehir:
        return Sehir(id=s["id"], ad=s["ad"])

    def tumu(self) -> list[Sehir]:
        return sorted(self._liste("SELECT * FROM sehir"), key=lambda s: turkce_sirala_anahtari(s.ad))

    def var_mi(self, sehir_id: int) -> bool:
        return self._calistir("SELECT 1 FROM sehir WHERE id = ?", (sehir_id,)).fetchone() is not None


class HastaneRepository(BaseRepository[Hastane]):
    tablo = "hastane"

    def _nesneye(self, s: sqlite3.Row) -> Hastane:
        return Hastane(id=s["id"], sehir_id=s["sehir_id"], ad=s["ad"], sehir_adi=s["sehir_adi"])

    def tumu(self) -> list[Hastane]:
        return self._liste("SELECT hastane.*, sehir.ad AS sehir_adi FROM hastane"
                           " JOIN sehir ON sehir.id = hastane.sehir_id ORDER BY hastane.sehir_id, hastane.ad")

    def sehrin(self, sehir_id: int) -> list[Hastane]:
        return self._liste("SELECT hastane.*, sehir.ad AS sehir_adi FROM hastane"
                           " JOIN sehir ON sehir.id = hastane.sehir_id WHERE hastane.sehir_id = ?"
                           " ORDER BY hastane.ad", (sehir_id,))

    def ekle(self, h: Hastane) -> Hastane:
        h.id = self._calistir("INSERT INTO hastane (sehir_id, ad) VALUES (?, ?)", (h.sehir_id, h.ad)).lastrowid
        return h
