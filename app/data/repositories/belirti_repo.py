from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz_sn
from app.models import Belirti, BelirtiKaydi


class BelirtiRepository(BaseRepository[Belirti]):
    tablo = "belirti"

    def _nesneye(self, s: sqlite3.Row) -> Belirti:
        kelimeler = [k.strip() for k in s["anahtar_kelimeler"].split(",") if k.strip()]
        return Belirti(id=s["id"], kod=s["kod"], ad=s["ad"], anahtar_kelimeler=kelimeler,
                       kirmizi_bayrak=bool(s["kirmizi_bayrak"]))

    def tumu(self) -> list[Belirti]:
        return self._liste("SELECT * FROM belirti ORDER BY ad")

    def ekle(self, b: Belirti) -> Belirti:
        b.id = self._calistir(
            "INSERT INTO belirti (kod, ad, anahtar_kelimeler, kirmizi_bayrak) VALUES (?, ?, ?, ?)",
            (b.kod, b.ad, ",".join(b.anahtar_kelimeler), int(b.kirmizi_bayrak))).lastrowid
        return b

    def kural_ekle(self, bolum_id: int, belirti_id: int, agirlik: int) -> None:
        self._calistir("INSERT INTO bolum_belirti (bolum_id, belirti_id, agirlik) VALUES (?, ?, ?)",
                       (bolum_id, belirti_id, agirlik))

    def kurallar(self) -> list[tuple[int, int, int]]:
        """(belirti_id, bolum_id, agirlik) üçlüleri — yönlendirme motorunun kural tablosu."""
        return [(s[0], s[1], s[2]) for s in
                self._calistir("SELECT belirti_id, bolum_id, agirlik FROM bolum_belirti").fetchall()]


class BelirtiKaydiRepository(BaseRepository[BelirtiKaydi]):
    tablo = "belirti_kaydi"

    def _secim_sql(self) -> str:
        return (
            "SELECT belirti_kaydi.*, b.ad AS onerilen_bolum_adi,"
            " (SELECT group_concat(bl.ad, ', ') FROM belirti_kaydi_belirti kb"
            "   JOIN belirti bl ON bl.id = kb.belirti_id WHERE kb.belirti_kaydi_id = belirti_kaydi.id) AS belirtiler,"
            " (SELECT group_concat(kb.belirti_id) FROM belirti_kaydi_belirti kb"
            "   WHERE kb.belirti_kaydi_id = belirti_kaydi.id) AS belirti_idleri"
            " FROM belirti_kaydi LEFT JOIN bolum b ON b.id = belirti_kaydi.onerilen_bolum_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> BelirtiKaydi:
        return BelirtiKaydi(
            id=s["id"], hasta_id=s["hasta_id"], serbest_metin=s["serbest_metin"], siddet=s["siddet"],
            sure_gun=s["sure_gun"], onerilen_bolum_id=s["onerilen_bolum_id"], yontem=s["yontem"],
            guven=s["guven"], gerekce=s["gerekce"], acil_uyari=bool(s["acil_uyari"]),
            olusturma=dt_oku(s["olusturma"]), onerilen_bolum_adi=s["onerilen_bolum_adi"],
            belirti_adlari=s["belirtiler"].split(", ") if s["belirtiler"] else [],
            secili_belirti_idleri=[int(x) for x in s["belirti_idleri"].split(",")] if s["belirti_idleri"] else [])

    def ekle(self, k: BelirtiKaydi) -> BelirtiKaydi:
        k.id = self._calistir(
            # olusturma verilmezse veritabanının varsayılanı (yerel saat) kullanılır
            "INSERT INTO belirti_kaydi (hasta_id, serbest_metin, siddet, sure_gun, onerilen_bolum_id,"
            " yontem, guven, gerekce, acil_uyari, olusturma)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime')))",
            (k.hasta_id, k.serbest_metin, k.siddet, k.sure_gun, k.onerilen_bolum_id, k.yontem,
             round(k.guven, 3), k.gerekce, int(k.acil_uyari), dt_yaz_sn(k.olusturma))).lastrowid
        for belirti_id in dict.fromkeys(k.secili_belirti_idleri):  # tekrarları at, sırayı koru
            self._calistir("INSERT INTO belirti_kaydi_belirti (belirti_kaydi_id, belirti_id) VALUES (?, ?)",
                           (k.id, belirti_id))
        return k

    def hastanin(self, hasta_id: int, bas: date | None = None, bit: date | None = None,
                 bolum_id: int | None = None) -> list[BelirtiKaydi]:
        kosullar, params = ["belirti_kaydi.hasta_id = ?"], [hasta_id]
        if bas:
            kosullar.append("belirti_kaydi.olusturma >= ?"); params.append(bas.isoformat())
        if bit:
            kosullar.append("belirti_kaydi.olusturma < ?"); params.append((bit + timedelta(days=1)).isoformat())
        if bolum_id:
            kosullar.append("belirti_kaydi.onerilen_bolum_id = ?"); params.append(bolum_id)
        return self._liste(f"{self._secim_sql()} WHERE {' AND '.join(kosullar)}"
                           " ORDER BY belirti_kaydi.olusturma DESC", params)
