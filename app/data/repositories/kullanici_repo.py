from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz, dt_yaz_sn, tarih_oku
from app.models import Hasta, Kullanici, Personel, Rol, Yonetici


class KullaniciRepository(BaseRepository[Kullanici]):
    """kullanici + hasta/personel tablolarını birleştirip doğru alt sınıfı üretir."""

    tablo = "kullanici"

    def _secim_sql(self) -> str:
        return (
            "SELECT kullanici.*, h.id AS hasta_id, h.dogum_tarihi, h.cinsiyet,"
            " h.sehir_id AS hasta_sehir_id, hsh.ad AS hasta_sehir_adi,"
            " p.id AS personel_id, p.bolum_id, p.unvan, b.ad AS bolum_adi,"
            " p.hastane_id, hs.ad AS hastane_adi, hs.sehir_id AS personel_sehir_id"
            " FROM kullanici"
            " LEFT JOIN hasta h ON h.kullanici_id = kullanici.id"
            " LEFT JOIN sehir hsh ON hsh.id = h.sehir_id"
            " LEFT JOIN personel p ON p.kullanici_id = kullanici.id"
            " LEFT JOIN bolum b ON b.id = p.bolum_id"
            " LEFT JOIN hastane hs ON hs.id = p.hastane_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> Kullanici:
        ortak = dict(id=s["id"], eposta=s["eposta"], ad=s["ad"], soyad=s["soyad"],
                     telefon=s["telefon"], aktif=bool(s["aktif"]), _parola_hash=s["parola_hash"],
                     eposta_dogrulandi=bool(s["eposta_dogrulandi"]))
        rol = Rol(s["rol"])
        if rol is Rol.HASTA:
            return Hasta(**ortak, hasta_id=s["hasta_id"], dogum_tarihi=tarih_oku(s["dogum_tarihi"]),
                         cinsiyet=s["cinsiyet"], sehir_id=s["hasta_sehir_id"], sehir_adi=s["hasta_sehir_adi"])
        if rol is Rol.PERSONEL:
            return Personel(**ortak, personel_id=s["personel_id"], bolum_id=s["bolum_id"],
                            unvan=s["unvan"] or "", bolum_adi=s["bolum_adi"], hastane_id=s["hastane_id"],
                            hastane_adi=s["hastane_adi"], sehir_id=s["personel_sehir_id"])
        return Yonetici(**ortak)

    # --- Okuma -----------------------------------------------------------
    def eposta_ile(self, eposta: str) -> Kullanici | None:
        return self._tek(f"{self._secim_sql()} WHERE kullanici.eposta = ?", (eposta,))

    def hasta_profili(self, hasta_id: int) -> Hasta | None:
        return self._tek(f"{self._secim_sql()} WHERE h.id = ?", (hasta_id,))

    def personel_profili(self, personel_id: int) -> Personel | None:
        return self._tek(f"{self._secim_sql()} WHERE p.id = ?", (personel_id,))

    def bolum_personeli(self, bolum_id: int, sehir_id: int | None = None) -> list[Personel]:
        """Bölümün aktif doktorları; sehir_id verilirse yalnızca o ildeki hastanelerinkiler."""
        kosul, params = "p.bolum_id = ? AND kullanici.aktif = 1", [bolum_id]
        if sehir_id:
            kosul += " AND hs.sehir_id = ?"
            params.append(sehir_id)
        return self._liste(f"{self._secim_sql()} WHERE {kosul} ORDER BY kullanici.ad", params)

    def personel_listesi(self, sehir_id: int | None = None, bolum_id: int | None = None) -> list[Personel]:
        """Yönetici ekranı: pasif doktorlar dahil."""
        kosul, params = ["kullanici.rol = 'personel'"], []
        if sehir_id:
            kosul.append("hs.sehir_id = ?")
            params.append(sehir_id)
        if bolum_id:
            kosul.append("p.bolum_id = ?")
            params.append(bolum_id)
        return self._liste(f"{self._secim_sql()} WHERE {' AND '.join(kosul)}"
                           " ORDER BY kullanici.aktif DESC, kullanici.ad, kullanici.soyad", params)

    def hasta_ara(self, metin: str = "", limit: int = 50) -> list[Hasta]:
        desen = f"%{metin}%"
        return self._liste(
            f"{self._secim_sql()} WHERE kullanici.rol = 'hasta'"
            " AND (kullanici.ad || ' ' || kullanici.soyad LIKE ? OR kullanici.eposta LIKE ?)"
            " ORDER BY kullanici.ad, kullanici.soyad LIMIT ?", (desen, desen, limit))

    def giris_bilgisi(self, kullanici_id: int) -> sqlite3.Row:
        return self._calistir(
            "SELECT basarisiz_giris, kilit_bitis FROM kullanici WHERE id = ?", (kullanici_id,)
        ).fetchone()

    # --- Yazma -----------------------------------------------------------
    def _kullanici_ekle(self, k: Kullanici, parola_hash: str, olusturma: datetime | None = None) -> int:
        imlec = self._calistir(
            "INSERT INTO kullanici (eposta, parola_hash, rol, ad, soyad, telefon, eposta_dogrulandi, olusturma)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, COALESCE(?, strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime')))",
            (k.eposta, parola_hash, k.rol.value, k.ad, k.soyad, k.telefon, int(k.eposta_dogrulandi),
             dt_yaz_sn(olusturma)))
        return imlec.lastrowid

    def olusturma_zamani(self, kullanici_id: int) -> datetime | None:
        s = self._calistir("SELECT olusturma FROM kullanici WHERE id = ?", (kullanici_id,)).fetchone()
        return dt_oku(s[0]) if s else None

    def hasta_ekle(self, h: Hasta, parola_hash: str, olusturma: datetime | None = None) -> Hasta:
        h.id = self._kullanici_ekle(h, parola_hash, olusturma)
        h.hasta_id = self._calistir(
            "INSERT INTO hasta (kullanici_id, dogum_tarihi, cinsiyet, sehir_id) VALUES (?, ?, ?, ?)",
            (h.id, h.dogum_tarihi.isoformat(), h.cinsiyet, h.sehir_id)).lastrowid
        h._parola_hash = parola_hash
        return h

    def personel_ekle(self, p: Personel, parola_hash: str) -> Personel:
        p.id = self._kullanici_ekle(p, parola_hash)
        p.personel_id = self._calistir(
            "INSERT INTO personel (kullanici_id, bolum_id, unvan, hastane_id) VALUES (?, ?, ?, ?)",
            (p.id, p.bolum_id, p.unvan, p.hastane_id)).lastrowid
        p._parola_hash = parola_hash
        return p

    def yonetici_ekle(self, y: Yonetici, parola_hash: str) -> Yonetici:
        y.id = self._kullanici_ekle(y, parola_hash)
        y._parola_hash = parola_hash
        return y

    def iletisim_guncelle(self, kullanici_id: int, ad: str, soyad: str, telefon: str | None) -> None:
        self._calistir("UPDATE kullanici SET ad = ?, soyad = ?, telefon = ? WHERE id = ?",
                       (ad, soyad, telefon, kullanici_id))

    def hasta_sehri_guncelle(self, hasta_id: int, sehir_id: int | None) -> None:
        self._calistir("UPDATE hasta SET sehir_id = ? WHERE id = ?", (sehir_id, hasta_id))

    def eposta_dogrulandi_isaretle(self, kullanici_id: int) -> None:
        self._calistir("UPDATE kullanici SET eposta_dogrulandi = 1 WHERE id = ?", (kullanici_id,))

    def aktiflik_guncelle(self, kullanici_id: int, aktif: bool) -> None:
        self._calistir("UPDATE kullanici SET aktif = ? WHERE id = ?", (int(aktif), kullanici_id))

    def kullanici_sil(self, kullanici_id: int) -> None:
        """Yalnızca hiç kullanılmamış (e-postası doğrulanmamış) hesaplar için: satır tamamen silinir."""
        self._calistir("DELETE FROM kullanici WHERE id = ?", (kullanici_id,))

    def anonimlestir(self, kullanici_id: int, parola_hash: str, zaman: datetime) -> None:
        """KVKK: kimlik bilgileri silinir, satır (randevu/istatistik bütünlüğü için) kalır."""
        self._calistir(
            "UPDATE kullanici SET eposta = ?, ad = 'Silinmiş', soyad = 'Hesap', telefon = NULL, aktif = 0,"
            " parola_hash = ?, silinme = ?, son_giris = NULL WHERE id = ?",
            (f"silindi-{kullanici_id}@silindi.invalid", parola_hash, dt_yaz(zaman), kullanici_id))
        # Doğum tarihinden yalnızca yıl kalır (yaş grubu istatistiği için), cinsiyet silinir
        self._calistir("UPDATE hasta SET dogum_tarihi = substr(dogum_tarihi, 1, 4) || '-01-01', cinsiyet = NULL,"
                       " sehir_id = NULL WHERE kullanici_id = ?", (kullanici_id,))

    def parola_guncelle(self, kullanici_id: int, parola_hash: str) -> None:
        self._calistir("UPDATE kullanici SET parola_hash = ? WHERE id = ?", (parola_hash, kullanici_id))

    def basarisiz_giris_kaydet(self, kullanici_id: int, sayi: int, kilit_bitis: datetime | None) -> None:
        self._calistir("UPDATE kullanici SET basarisiz_giris = ?, kilit_bitis = ? WHERE id = ?",
                       (sayi, dt_yaz(kilit_bitis), kullanici_id))

    def basarili_giris_kaydet(self, kullanici_id: int, zaman: datetime) -> None:
        self._calistir("UPDATE kullanici SET basarisiz_giris = 0, kilit_bitis = NULL, son_giris = ? WHERE id = ?",
                       (dt_yaz(zaman), kullanici_id))
