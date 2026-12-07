"""Oturum, bildirim ve yapay zekâ günlüğü repository'leri."""
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz, dt_yaz_sn
from app.models import Bildirim, BildirimDurumu, BildirimTuru


class OturumRepository:
    """Oturum tablosunun birincil anahtarı token özeti olduğu için generic tabandan türetilmedi."""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, token_ozeti: str, kullanici_id: int, simdi: datetime, bitis: datetime) -> None:
        self.bag.execute(
            "INSERT INTO oturum (token_ozeti, kullanici_id, olusturma, son_etkinlik, bitis) VALUES (?, ?, ?, ?, ?)",
            (token_ozeti, kullanici_id, dt_yaz(simdi), dt_yaz(simdi), dt_yaz(bitis)))

    def getir(self, token_ozeti: str) -> sqlite3.Row | None:
        return self.bag.execute("SELECT * FROM oturum WHERE token_ozeti = ?", (token_ozeti,)).fetchone()

    def etkinlik_guncelle(self, token_ozeti: str, simdi: datetime) -> None:
        self.bag.execute("UPDATE oturum SET son_etkinlik = ? WHERE token_ozeti = ?", (dt_yaz(simdi), token_ozeti))

    def sil(self, token_ozeti: str) -> None:
        self.bag.execute("DELETE FROM oturum WHERE token_ozeti = ?", (token_ozeti,))

    def kullanici_oturumlarini_sil(self, kullanici_id: int) -> None:
        self.bag.execute("DELETE FROM oturum WHERE kullanici_id = ?", (kullanici_id,))

    def suresi_dolanlari_sil(self, simdi: datetime) -> int:
        return self.bag.execute("DELETE FROM oturum WHERE bitis <= ?", (dt_yaz(simdi),)).rowcount


class BildirimRepository(BaseRepository[Bildirim]):
    tablo = "bildirim"

    def _nesneye(self, s: sqlite3.Row) -> Bildirim:
        return Bildirim(
            id=s["id"], randevu_id=s["randevu_id"], tur=BildirimTuru(s["tur"]), kanal=s["kanal"],
            alici=s["alici"], mesaj=s["mesaj"], planlanan_zaman=dt_oku(s["planlanan_zaman"]),
            durum=BildirimDurumu(s["durum"]), deneme_sayisi=s["deneme_sayisi"], son_hata=s["son_hata"],
            gonderim_zamani=dt_oku(s["gonderim_zamani"]), dis_kimlik=s["dis_kimlik"])

    def ekle(self, b: Bildirim) -> Bildirim:
        b.id = self._calistir(
            "INSERT INTO bildirim (randevu_id, tur, kanal, alici, mesaj, planlanan_zaman, durum)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (b.randevu_id, b.tur.value, b.kanal, b.alici, b.mesaj, dt_yaz_sn(b.planlanan_zaman), b.durum.value)
        ).lastrowid
        return b

    def zamani_gelenler(self, simdi: datetime, limit: int = 20) -> list[Bildirim]:
        return self._liste("SELECT * FROM bildirim WHERE durum = 'bekliyor' AND planlanan_zaman <= ?"
                           " ORDER BY planlanan_zaman LIMIT ?", (dt_yaz_sn(simdi), limit))

    def sonuc_kaydet(self, b: Bildirim) -> None:
        self._calistir(
            "UPDATE bildirim SET durum = ?, deneme_sayisi = ?, son_hata = ?, gonderim_zamani = ?,"
            " dis_kimlik = ?, planlanan_zaman = ? WHERE id = ?",
            (b.durum.value, b.deneme_sayisi, b.son_hata, dt_yaz_sn(b.gonderim_zamani), b.dis_kimlik,
             dt_yaz_sn(b.planlanan_zaman), b.id))

    def randevu_bekleyenlerini_iptal_et(self, randevu_id: int) -> int:
        return self._calistir("UPDATE bildirim SET durum = 'iptal' WHERE randevu_id = ? AND durum = 'bekliyor'",
                              (randevu_id,)).rowcount

    def randevunun(self, randevu_id: int) -> list[Bildirim]:
        return self._liste("SELECT * FROM bildirim WHERE randevu_id = ? ORDER BY planlanan_zaman", (randevu_id,))

    def son_kayitlar(self, limit: int = 100) -> list[Bildirim]:
        return self._liste("SELECT * FROM bildirim ORDER BY planlanan_zaman DESC LIMIT ?", (limit,))


class AiGunluguRepository:
    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, *, model: str, istem_surumu: str, girdi_ozeti: str, ham_cikti: str | None,
             gecerli: bool, hata: str | None, sure_ms: int | None, belirti_kaydi_id: int | None = None) -> int:
        return self.bag.execute(
            "INSERT INTO ai_gunlugu (belirti_kaydi_id, model, istem_surumu, girdi_ozeti, ham_cikti, gecerli,"
            " hata, sure_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (belirti_kaydi_id, model, istem_surumu, girdi_ozeti, ham_cikti, int(gecerli), hata, sure_ms)
        ).lastrowid

    def kayda_bagla(self, gunluk_id: int, belirti_kaydi_id: int) -> None:
        self.bag.execute("UPDATE ai_gunlugu SET belirti_kaydi_id = ? WHERE id = ?", (belirti_kaydi_id, gunluk_id))

    def son_kayitlar(self, limit: int = 50) -> list[sqlite3.Row]:
        return self.bag.execute("SELECT * FROM ai_gunlugu ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
