from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz
from app.models import DurumDegisikligi, Randevu, RandevuDurumu

AKTIF_DURUMLAR = ("planlandi", "onaylandi", "geldi")


class RandevuRepository(BaseRepository[Randevu]):
    tablo = "randevu"

    def _secim_sql(self) -> str:
        return (
            "SELECT randevu.*, hk.ad || ' ' || hk.soyad AS hasta_adi,"
            " p.unvan || ' ' || pk.ad || ' ' || pk.soyad AS personel_adi, b.ad AS bolum_adi, hs.ad AS hastane_adi"
            " FROM randevu"
            " JOIN hasta h ON h.id = randevu.hasta_id JOIN kullanici hk ON hk.id = h.kullanici_id"
            " JOIN personel p ON p.id = randevu.personel_id JOIN kullanici pk ON pk.id = p.kullanici_id"
            " JOIN bolum b ON b.id = randevu.bolum_id"
            " LEFT JOIN hastane hs ON hs.id = p.hastane_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> Randevu:
        return Randevu(
            id=s["id"], hasta_id=s["hasta_id"], personel_id=s["personel_id"], bolum_id=s["bolum_id"],
            baslangic=dt_oku(s["baslangic"]), bitis=dt_oku(s["bitis"]), durum=RandevuDurumu(s["durum"]),
            notlar=s["notlar"], iptal_nedeni=s["iptal_nedeni"], belirti_kaydi_id=s["belirti_kaydi_id"],
            olusturma=dt_oku(s["olusturma"]), hasta_adi=s["hasta_adi"], personel_adi=s["personel_adi"],
            bolum_adi=s["bolum_adi"], hastane_adi=s["hastane_adi"])

    # --- CREATE ------------------------------------------------------------
    def ekle(self, r: Randevu) -> Randevu:
        r.id = self._calistir(
            "INSERT INTO randevu (hasta_id, personel_id, bolum_id, baslangic, bitis, durum, notlar, belirti_kaydi_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (r.hasta_id, r.personel_id, r.bolum_id, dt_yaz(r.baslangic), dt_yaz(r.bitis),
             r.durum.value, r.notlar, r.belirti_kaydi_id)).lastrowid
        return r

    # --- UPDATE ------------------------------------------------------------
    def durum_guncelle(self, randevu_id: int, durum: RandevuDurumu, zaman: datetime,
                       iptal_nedeni: str | None = None) -> None:
        self._calistir(
            "UPDATE randevu SET durum = ?, guncelleme = ?, iptal_nedeni = COALESCE(?, iptal_nedeni) WHERE id = ?",
            (durum.value, dt_yaz(zaman), iptal_nedeni, randevu_id))

    def not_guncelle(self, randevu_id: int, notlar: str) -> None:
        self._calistir("UPDATE randevu SET notlar = ? WHERE id = ?", (notlar, randevu_id))

    # --- READ (iş kuralları için sorgular) ---------------------------------
    def doktor_aralik_aktif(self, personel_id: int, bas: datetime, bit: datetime) -> list[Randevu]:
        """Doktorun [bas, bit) ile kesişen aktif randevuları (çakışma kontrolü)."""
        return self._liste(
            # 'durum <> iptal' terimi kısmi UNIQUE indeksin (ux_randevu_doktor_slot) kullanılabilmesi içindir
            f"{self._secim_sql()} WHERE randevu.personel_id = ? AND randevu.durum <> 'iptal'"
            f" AND randevu.durum IN {AKTIF_DURUMLAR} AND randevu.baslangic < ? AND randevu.bitis > ?",
            (personel_id, dt_yaz(bit), dt_yaz(bas)))

    def hasta_aralik_aktif(self, hasta_id: int, bas: datetime, bit: datetime) -> list[Randevu]:
        return self._liste(
            f"{self._secim_sql()} WHERE randevu.hasta_id = ? AND randevu.durum IN {AKTIF_DURUMLAR}"
            " AND randevu.baslangic < ? AND randevu.bitis > ?",
            (hasta_id, dt_yaz(bit), dt_yaz(bas)))

    def hasta_gelecek_aktif_sayisi(self, hasta_id: int, simdi: datetime) -> int:
        return self._calistir(
            f"SELECT COUNT(*) FROM randevu WHERE hasta_id = ? AND durum IN {AKTIF_DURUMLAR} AND baslangic >= ?",
            (hasta_id, dt_yaz(simdi))).fetchone()[0]

    def hasta_gun_bolum_aktif(self, hasta_id: int, bolum_id: int, gun: date) -> int:
        return self._calistir(
            f"SELECT COUNT(*) FROM randevu WHERE hasta_id = ? AND bolum_id = ? AND durum IN {AKTIF_DURUMLAR}"
            " AND substr(baslangic, 1, 10) = ?",
            (hasta_id, bolum_id, gun.isoformat())).fetchone()[0]

    def doktor_gunu(self, personel_id: int, gun: date) -> list[Randevu]:
        return self._liste(
            f"{self._secim_sql()} WHERE randevu.personel_id = ? AND substr(randevu.baslangic, 1, 10) = ?"
            " ORDER BY randevu.baslangic", (personel_id, gun.isoformat()))

    def hastanin(self, hasta_id: int) -> list[Randevu]:
        return self._liste(f"{self._secim_sql()} WHERE randevu.hasta_id = ? ORDER BY randevu.baslangic DESC",
                           (hasta_id,))

    def filtrele(self, *, bolum_id: int | None = None, personel_id: int | None = None,
                 hasta_id: int | None = None, bas: date | None = None, bit: date | None = None,
                 durumlar: list[str] | None = None) -> list[Randevu]:
        """Dinamik filtreleme: yalnızca verilen koşullar WHERE'e eklenir."""
        kosullar, params = [], []
        if bolum_id:
            kosullar.append("randevu.bolum_id = ?"); params.append(bolum_id)
        if personel_id:
            kosullar.append("randevu.personel_id = ?"); params.append(personel_id)
        if hasta_id:
            kosullar.append("randevu.hasta_id = ?"); params.append(hasta_id)
        if bas:
            kosullar.append("randevu.baslangic >= ?"); params.append(bas.isoformat())
        if bit:
            kosullar.append("randevu.baslangic < ?"); params.append((bit + timedelta(days=1)).isoformat())
        if durumlar:
            kosullar.append(f"randevu.durum IN ({','.join('?' * len(durumlar))})"); params.extend(durumlar)
        where = f" WHERE {' AND '.join(kosullar)}" if kosullar else ""
        return self._liste(f"{self._secim_sql()}{where} ORDER BY randevu.baslangic", params)

    # --- Durum geçmişi -------------------------------------------------------
    def durum_gecmisi_ekle(self, d: DurumDegisikligi) -> None:
        self._calistir(
            "INSERT INTO randevu_durum_gecmisi (randevu_id, eski_durum, yeni_durum, degistiren_id, aciklama, zaman)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (d.randevu_id, d.eski_durum, d.yeni_durum, d.degistiren_id, d.aciklama,
             d.zaman.strftime("%Y-%m-%d %H:%M:%S")))

    def durum_gecmisi(self, randevu_id: int) -> list[DurumDegisikligi]:
        satirlar = self._calistir(
            "SELECT * FROM randevu_durum_gecmisi WHERE randevu_id = ? ORDER BY zaman, id", (randevu_id,)).fetchall()
        return [DurumDegisikligi(id=s["id"], randevu_id=s["randevu_id"], eski_durum=s["eski_durum"],
                                 yeni_durum=s["yeni_durum"], degistiren_id=s["degistiren_id"],
                                 aciklama=s["aciklama"], zaman=dt_oku(s["zaman"])) for s in satirlar]
