"""Bekleme listesi (sürüm 1.2).

Boş saat bulamayan hasta bir bölüm (ve isterse belirli bir doktor) için listeye yazılır.
Kurallar:
  B1  Hasta aynı bölüm için listede en fazla bir kez bulunur.
  B2  O bölümde (aynı ilde) gelecekteki bir randevu iptal edilince ya da başka saate taşınınca,
      açılan saate uyan ve en uzun süredir bekleyen hasta bilgilendirilir (ilk gelen ilk bilgilendirilir).
      Saat ayrılmaz: hasta uygulamaya girip alır. Bu sırada saati başkası alırsa hasta sıradaki
      eski yerine geri döner.
  B3  Hasta o bölümden randevu alınca bekleme kaydı kapanır.
  B4  Bildirim mesajında bölüm adı yer almaz (KVKK; SMS'ler başkalarınca görülebilir).
RandevuDinleyici arayüzünü uygular: randevu modülü bu sınıfı tanımaz (gözlemci deseni).
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta
from typing import Callable

from app.core.hatalar import BulunamadiHatasi, DisServisHatasi, DogrulamaHatasi, IsKuraliHatasi
from app.data.repositories import BolumRepository, KullaniciRepository, RandevuRepository, SehirRepository
from app.data.repositories.bekleme_repo import BeklemeListesiRepository
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import BildirimSaglayici
from app.models import Hasta, Randevu, Rol
from app.models.bekleme import BeklemeDurumu, BeklemeKaydi
from app.services.yetki import yetki

log = logging.getLogger("hrys.bekleme")

MESAJ = ("Sayın {ad}, bekleme listesinde olduğunuz poliklinikte {tarih} saat {saat} için yer açıldı. "
         "Randevu almak için HRYS uygulamasına girin; saat ayrılmamıştır, ilk alan alır.")


class BeklemeListesiServisi:
    def __init__(self, db: Veritabani, saglayici: BildirimSaglayici, saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.saglayici = saglayici
        self.saat = saat

    # ------------------------------------------------------------ hasta işlemleri
    @yetki(Rol.HASTA)
    def ekle(self, aktor: Hasta, bolum_id: int, sehir_id: int | None, personel_id: int | None = None) -> BeklemeKaydi:
        if not sehir_id:
            raise DogrulamaHatasi("Bekleme listesi için önce il seçin.")
        with self.db.islem() as bag:
            if BolumRepository(bag).getir(bolum_id) is None:
                raise BulunamadiHatasi("Bölüm bulunamadı.")
            if not SehirRepository(bag).var_mi(sehir_id):
                raise DogrulamaHatasi("Geçersiz il.")
            if personel_id:
                doktor = KullaniciRepository(bag).personel_profili(personel_id)
                if doktor is None or doktor.bolum_id != bolum_id or doktor.sehir_id != sehir_id:
                    raise DogrulamaHatasi("Seçilen doktor bu bölümde ve ilde değil.")
            repo = BeklemeListesiRepository(bag)
            if repo.aktif_kayit(aktor.hasta_id, bolum_id):                                       # B1
                raise IsKuraliHatasi("Bu bölüm için zaten bekleme listesindesiniz.")
            return repo.ekle(BeklemeKaydi(hasta_id=aktor.hasta_id, bolum_id=bolum_id, sehir_id=sehir_id,
                                          personel_id=personel_id or None, olusturma=self.saat()))

    @yetki(Rol.HASTA)
    def listem(self, aktor: Hasta) -> list[BeklemeKaydi]:
        """Aktif kayıtlar. Bildirilen saat bu arada dolduysa ya da geçtiyse kayıt sıraya geri alınır (B2)."""
        with self.db.islem() as bag:
            repo = BeklemeListesiRepository(bag)
            for k in repo.hastanin(aktor.hasta_id):
                if k.durum is BeklemeDurumu.BILDIRILDI and not self._saat_bos_mu(bag, k):
                    repo.siraya_geri_al(k.id)
            return repo.hastanin(aktor.hasta_id)

    @yetki(Rol.HASTA)
    def cik(self, aktor: Hasta, kayit_id: int) -> None:
        with self.db.islem() as bag:
            repo = BeklemeListesiRepository(bag)
            k = repo.getir(kayit_id)
            if k is None or k.hasta_id != aktor.hasta_id:
                raise BulunamadiHatasi("Bekleme kaydı bulunamadı.")
            repo.durum_guncelle(k.id, BeklemeDurumu.CIKTI)

    def _saat_bos_mu(self, bag, k: BeklemeKaydi) -> bool:
        if not k.acilan_baslangic or k.acilan_baslangic <= self.saat():
            return False
        return not RandevuRepository(bag).doktor_aralik_aktif(
            k.acilan_personel_id, k.acilan_baslangic, k.acilan_baslangic + timedelta(minutes=1))

    # ------------------------------------------------------------ RandevuDinleyici
    def randevu_olusturuldu(self, bag: sqlite3.Connection, randevu: Randevu) -> None:
        BeklemeListesiRepository(bag).hasta_bolum_tamamla(randevu.hasta_id, randevu.bolum_id)   # B3

    def randevu_iptal_edildi(self, bag: sqlite3.Connection, randevu: Randevu) -> None:
        self._yer_acildi(bag, randevu)

    def randevu_tasindi(self, bag: sqlite3.Connection, eski: Randevu, yeni: Randevu) -> None:
        self._yer_acildi(bag, eski)
        self.randevu_olusturuldu(bag, yeni)

    def _yer_acildi(self, bag, randevu: Randevu) -> None:
        """B2: açılan saate uyan sıradaki hastayı 'bildirildi' yapar (mesaj zamanlayıcıyla gider)."""
        if randevu.baslangic <= self.saat() + timedelta(minutes=30):
            return                                    # çok yakın saat: kimse yetişemez
        doktor = KullaniciRepository(bag).personel_profili(randevu.personel_id)
        if doktor is None or not doktor.sehir_id:
            return
        repo = BeklemeListesiRepository(bag)
        sira = repo.siradaki(randevu.bolum_id, doktor.sehir_id, randevu.personel_id, randevu.hasta_id)
        if sira:
            repo.bildirildi_isaretle(sira.id, randevu.personel_id, randevu.baslangic, self.saat())
            log.info("Bekleme listesi: kayıt #%s için yer açıldı (%s)", sira.id, randevu.baslangic)

    # ------------------------------------------------------------ gönderim (zamanlayıcı)
    def bildirimleri_gonder(self) -> dict[str, int]:
        with self.db.islem(yazma=False) as bag:
            satirlar = BeklemeListesiRepository(bag).gonderilecekler()
        gonderildi = 0
        for s in satirlar:
            alici = s["telefon"] if self.saglayici.kanal == "sms" and s["telefon"] else s["eposta"]
            an = datetime.fromisoformat(s["acilan_baslangic"])
            try:   # ağ çağrısı işlem (transaction) dışında
                self.saglayici.gonder(alici, "Bekleme listesi: yer açıldı",
                                      MESAJ.format(ad=s["ad"], tarih=an.strftime("%d.%m.%Y"), saat=an.strftime("%H:%M")))
            except DisServisHatasi as e:
                log.warning("Bekleme bildirimi #%s gönderilemedi: %s", s["id"], e.mesaj)
                continue                              # bir sonraki turda yeniden denenir
            with self.db.islem() as bag:
                BeklemeListesiRepository(bag).gonderildi_isaretle(s["id"])
            gonderildi += 1
        return {"bekleme_bildirimi": gonderildi}
