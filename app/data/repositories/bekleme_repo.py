from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz_sn
from app.models.bekleme import BeklemeDurumu, BeklemeKaydi

AKTIF = ("bekliyor", "bildirildi")


class BeklemeListesiRepository(BaseRepository[BeklemeKaydi]):
    tablo = "bekleme_listesi"

    def _secim_sql(self) -> str:
        return (
            "SELECT bl.*, b.ad AS bolum_adi, s.ad AS sehir_adi,"
            " (SELECT k.ad || ' ' || k.soyad FROM personel p JOIN kullanici k ON k.id = p.kullanici_id"
            "   WHERE p.id = bl.personel_id) AS doktor_adi,"
            " (SELECT p.unvan || ' ' || k.ad || ' ' || k.soyad FROM personel p"
            "   JOIN kullanici k ON k.id = p.kullanici_id WHERE p.id = bl.acilan_personel_id) AS acilan_doktor_adi,"
            " CASE WHEN bl.durum = 'bekliyor' THEN (SELECT COUNT(*) FROM bekleme_listesi o"
            "   WHERE o.bolum_id = bl.bolum_id AND o.sehir_id = bl.sehir_id AND o.durum = 'bekliyor'"
            "   AND (o.olusturma < bl.olusturma OR (o.olusturma = bl.olusturma AND o.id <= bl.id))) END AS sira"
            " FROM bekleme_listesi bl JOIN bolum b ON b.id = bl.bolum_id JOIN sehir s ON s.id = bl.sehir_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> BeklemeKaydi:
        return BeklemeKaydi(
            id=s["id"], hasta_id=s["hasta_id"], bolum_id=s["bolum_id"], sehir_id=s["sehir_id"],
            personel_id=s["personel_id"], olusturma=dt_oku(s["olusturma"]), durum=BeklemeDurumu(s["durum"]),
            acilan_personel_id=s["acilan_personel_id"], acilan_baslangic=dt_oku(s["acilan_baslangic"]),
            bolum_adi=s["bolum_adi"], sehir_adi=s["sehir_adi"], doktor_adi=s["doktor_adi"],
            acilan_doktor_adi=s["acilan_doktor_adi"], sira=s["sira"])

    def getir(self, kimlik: int) -> BeklemeKaydi | None:   # tablo takma adı (bl) kullanıldığı için
        return self._tek(f"{self._secim_sql()} WHERE bl.id = ?", (kimlik,))

    def ekle(self, k: BeklemeKaydi) -> BeklemeKaydi:
        k.id = self._calistir(
            "INSERT INTO bekleme_listesi (hasta_id, bolum_id, sehir_id, personel_id, olusturma) VALUES (?, ?, ?, ?, ?)",
            (k.hasta_id, k.bolum_id, k.sehir_id, k.personel_id, dt_yaz_sn(k.olusturma))).lastrowid
        return self.getir(k.id)

    def hastanin(self, hasta_id: int, yalnizca_aktif: bool = True) -> list[BeklemeKaydi]:
        kosul = " AND bl.durum IN ('bekliyor', 'bildirildi')" if yalnizca_aktif else ""
        return self._liste(f"{self._secim_sql()} WHERE bl.hasta_id = ?{kosul} ORDER BY bl.olusturma", (hasta_id,))

    def aktif_kayit(self, hasta_id: int, bolum_id: int) -> BeklemeKaydi | None:
        return self._tek(f"{self._secim_sql()} WHERE bl.hasta_id = ? AND bl.bolum_id = ?"
                         " AND bl.durum IN ('bekliyor', 'bildirildi')", (hasta_id, bolum_id))

    def siradaki(self, bolum_id: int, sehir_id: int, personel_id: int, haric_hasta_id: int) -> BeklemeKaydi | None:
        """Açılan saate uyan, en uzun süredir bekleyen hasta (doktor tercihi yoksa ya da aynı doktorsa)."""
        return self._tek(
            f"{self._secim_sql()} WHERE bl.bolum_id = ? AND bl.sehir_id = ? AND bl.durum = 'bekliyor'"
            " AND (bl.personel_id IS NULL OR bl.personel_id = ?) AND bl.hasta_id <> ?"
            " ORDER BY bl.olusturma, bl.id LIMIT 1", (bolum_id, sehir_id, personel_id, haric_hasta_id))

    def bildirildi_isaretle(self, kayit_id: int, personel_id: int, baslangic: datetime, zaman: datetime) -> None:
        self._calistir("UPDATE bekleme_listesi SET durum = 'bildirildi', acilan_personel_id = ?, acilan_baslangic = ?,"
                       " bildirim_zamani = ?, gonderildi = 0 WHERE id = ?",
                       (personel_id, dt_yaz_sn(baslangic), dt_yaz_sn(zaman), kayit_id))

    def siraya_geri_al(self, kayit_id: int) -> None:
        """Açılan saati başkası aldıysa hasta, ilk yazıldığı sıradaki yerine geri döner."""
        self._calistir("UPDATE bekleme_listesi SET durum = 'bekliyor', acilan_personel_id = NULL,"
                       " acilan_baslangic = NULL WHERE id = ?", (kayit_id,))

    def durum_guncelle(self, kayit_id: int, durum: BeklemeDurumu) -> None:
        self._calistir("UPDATE bekleme_listesi SET durum = ? WHERE id = ?", (durum.value, kayit_id))

    def hasta_bolum_tamamla(self, hasta_id: int, bolum_id: int) -> None:
        self._calistir("UPDATE bekleme_listesi SET durum = 'tamamlandi' WHERE hasta_id = ? AND bolum_id = ?"
                       " AND durum IN ('bekliyor', 'bildirildi')", (hasta_id, bolum_id))

    def gonderilecekler(self) -> list[sqlite3.Row]:
        return self._calistir(
            "SELECT bl.id, bl.acilan_baslangic, k.ad, k.eposta, k.telefon FROM bekleme_listesi bl"
            " JOIN hasta h ON h.id = bl.hasta_id JOIN kullanici k ON k.id = h.kullanici_id"
            " WHERE bl.durum = 'bildirildi' AND bl.gonderildi = 0").fetchall()

    def gonderildi_isaretle(self, kayit_id: int) -> None:
        self._calistir("UPDATE bekleme_listesi SET gonderildi = 1 WHERE id = ?", (kayit_id,))
