"""Randevu bildirim entegrasyonu (Hafta 9).

- Randevu oluşunca: hemen ONAY, randevudan 24 saat önce (olmuyorsa 2 saat önce) HATIRLATMA kuyruğa alınır.
- Randevu iptal edilince: bekleyen bildirimler iptal edilir, İPTAL bildirimi kuyruğa alınır.
- Zamanlayıcı (arka plan iş parçacığı) her N saniyede zamanı gelen bildirimleri gönderir.
- Hata yönetimi: geçici hatada üstel geri çekilme (1, 2, 4 dk ...) ile en fazla `max_deneme` kez
  yeniden denenir; 429'da sağlayıcının Retry-After değeri kullanılır; kalıcı hatada hemen BAŞARISIZ.
- KVKK: mesajda bölüm/şikâyet bilgisi yer almaz (SMS'ler başkaları tarafından görülebilir).
"""
from __future__ import annotations

import logging
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Callable

from app.config import Ayarlar
from app.core.hatalar import DisServisHatasi
from app.data.repositories import BildirimRepository, KullaniciRepository, RandevuRepository
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import BildirimSaglayici
from app.models import Bildirim, BildirimDurumu, BildirimTuru, Kullanici, Randevu, Rol
from app.services.yetki import yetki

log = logging.getLogger("hrys.bildirim")

SABLONLAR = {
    BildirimTuru.ONAY: ("Randevunuz oluşturuldu",
                        "Sayın {ad}, {tarih} saat {saat} için #{no} numaralı randevunuz oluşturuldu."),
    BildirimTuru.HATIRLATMA: ("Randevu hatırlatması",
                              "Sayın {ad}, {tarih} saat {saat} tarihli #{no} numaralı randevunuzu hatırlatırız. "
                              "Gelemeyecekseniz lütfen iptal edin."),
    BildirimTuru.IPTAL: ("Randevunuz iptal edildi",
                         "Sayın {ad}, {tarih} saat {saat} tarihli #{no} numaralı randevunuz iptal edilmiştir."),
}
# Saat değiştirmede (K11) yeni randevu ONAY türüyle, bu metinle bildirilir
TASIMA_SABLONU = "Sayın {ad}, randevunuz {tarih} saat {saat} olarak değiştirildi (yeni randevu no: #{no})."



class BildirimServisi:
    """RandevuDinleyici arayüzünü uygular; RandevuServisi'ne gözlemci olarak eklenir."""

    def __init__(self, db: Veritabani, ayarlar: Ayarlar, saglayici: BildirimSaglayici,
                 saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.saglayici = saglayici
        self.saat = saat

    # ------------------------------------------------------------ kuyruğa alma
    def _alici(self, bag, randevu: Randevu) -> tuple[str, str]:
        hasta = KullaniciRepository(bag).hasta_profili(randevu.hasta_id)
        alici = hasta.telefon if self.saglayici.kanal == "sms" else hasta.eposta
        return (alici or hasta.eposta), hasta.ad

    def _olustur(self, bag, randevu: Randevu, tur: BildirimTuru, zaman: datetime,
                 sablon: str | None = None) -> Bildirim:
        alici, ad = self._alici(bag, randevu)
        sablon = sablon or SABLONLAR[tur][1]
        mesaj = sablon.format(ad=ad, tarih=randevu.baslangic.strftime("%d.%m.%Y"),
                              saat=randevu.baslangic.strftime("%H:%M"), no=randevu.id)
        return BildirimRepository(bag).ekle(Bildirim(randevu_id=randevu.id, tur=tur, kanal=self.saglayici.kanal,
                                                      alici=alici, mesaj=mesaj, planlanan_zaman=zaman))

    def hatirlatma_zamani(self, baslangic: datetime) -> datetime | None:
        simdi = self.saat()
        for once in (timedelta(hours=24), timedelta(hours=2)):
            if baslangic - once > simdi:
                return baslangic - once
        return None  # randevuya 2 saatten az kaldıysa hatırlatma gereksiz

    def randevu_olusturuldu(self, bag: sqlite3.Connection, randevu: Randevu) -> None:
        self._olustur(bag, randevu, BildirimTuru.ONAY, self.saat())
        zaman = self.hatirlatma_zamani(randevu.baslangic)
        if zaman:
            self._olustur(bag, randevu, BildirimTuru.HATIRLATMA, zaman)

    def randevu_iptal_edildi(self, bag: sqlite3.Connection, randevu: Randevu) -> None:
        BildirimRepository(bag).randevu_bekleyenlerini_iptal_et(randevu.id)
        self._olustur(bag, randevu, BildirimTuru.IPTAL, self.saat())

    def randevu_tasindi(self, bag: sqlite3.Connection, eski: Randevu, yeni: Randevu) -> None:
        # Eski randevunun hatırlatması iptal edilir; hastaya "iptal" değil "değiştirildi" mesajı gider
        BildirimRepository(bag).randevu_bekleyenlerini_iptal_et(eski.id)
        self._olustur(bag, yeni, BildirimTuru.ONAY, self.saat(), TASIMA_SABLONU)
        zaman = self.hatirlatma_zamani(yeni.baslangic)
        if zaman:
            self._olustur(bag, yeni, BildirimTuru.HATIRLATMA, zaman)

    # ------------------------------------------------------------ gönderim
    def _geri_cekilme(self, deneme: int, bekle_sn: float | None) -> timedelta:
        if bekle_sn:
            return timedelta(seconds=bekle_sn)
        return timedelta(minutes=2 ** (deneme - 1))  # 1, 2, 4 dakika

    def bekleyenleri_isle(self) -> dict[str, int]:
        """Zamanı gelen bildirimleri gönderir. Sonuç sayaçlarını döndürür."""
        sayac = {"gonderildi": 0, "yeniden": 0, "basarisiz": 0, "atlandi": 0}
        with self.db.islem(yazma=False) as bag:
            bekleyenler = BildirimRepository(bag).zamani_gelenler(self.saat())
        for b in bekleyenler:
            with self.db.islem(yazma=False) as bag:
                randevu = RandevuRepository(bag).getir(b.randevu_id)
            if b.tur is BildirimTuru.HATIRLATMA and (randevu is None or not randevu.durum.aktif_mi):
                b.durum = BildirimDurumu.IPTAL
                sayac["atlandi"] += 1
            else:
                konu, _ = SABLONLAR[b.tur]
                b.deneme_sayisi += 1
                try:
                    # Ağ çağrısı transaction dışında: veritabanı kilidi beklemez
                    b.dis_kimlik = self.saglayici.gonder(b.alici, konu, b.mesaj)
                    b.durum, b.gonderim_zamani, b.son_hata = BildirimDurumu.GONDERILDI, self.saat(), None
                    sayac["gonderildi"] += 1
                except DisServisHatasi as e:
                    b.son_hata = e.mesaj
                    if e.tekrar_denenebilir and b.deneme_sayisi < self.ayarlar.bildirim_max_deneme:
                        b.planlanan_zaman = self.saat() + self._geri_cekilme(b.deneme_sayisi, e.bekle_sn)
                        sayac["yeniden"] += 1
                    else:
                        b.durum = BildirimDurumu.BASARISIZ
                        sayac["basarisiz"] += 1
                    log.warning("Bildirim #%s gönderilemedi (%s. deneme): %s", b.id, b.deneme_sayisi, e.mesaj)
                except Exception as e:  # beklenmeyen hata zamanlayıcıyı durdurmamalı
                    b.son_hata, b.durum = f"Beklenmeyen hata: {e}", BildirimDurumu.BASARISIZ
                    sayac["basarisiz"] += 1
                    log.exception("Bildirim #%s beklenmeyen hata", b.id)
            with self.db.islem() as bag:
                BildirimRepository(bag).sonuc_kaydet(b)
        return sayac

    # ------------------------------------------------------------ sorgular
    @yetki(Rol.YONETICI)
    def son_bildirimler(self, aktor: Kullanici, limit: int = 100) -> list[Bildirim]:
        with self.db.islem(yazma=False) as bag:
            return BildirimRepository(bag).son_kayitlar(limit)

    def randevu_bildirimleri(self, randevu_id: int) -> list[Bildirim]:
        with self.db.islem(yazma=False) as bag:
            return BildirimRepository(bag).randevunun(randevu_id)


class BildirimZamanlayici:
    """Arka planda periyodik olarak `bekleyenleri_isle()` çağıran iş parçacığı."""

    def __init__(self, servis: BildirimServisi, aralik_sn: float = 30.0):
        self.servis = servis
        # Her turda bildirim kuyruğundan sonra çalışan ek işler (ör. bekleme listesi bildirimleri)
        self.ek_isler: list[Callable[[], dict[str, int]]] = []
        self.aralik_sn = aralik_sn
        self._dur = threading.Event()
        self._is_parcacigi: threading.Thread | None = None

    def baslat(self) -> None:
        if self._is_parcacigi and self._is_parcacigi.is_alive():
            return
        self._dur.clear()
        self._is_parcacigi = threading.Thread(target=self._dongu, name="bildirim-zamanlayici", daemon=True)
        self._is_parcacigi.start()

    def _dongu(self) -> None:
        while not self._dur.is_set():
            try:
                sonuc = self.servis.bekleyenleri_isle()
                for is_ in self.ek_isler:
                    sonuc.update(is_())
                if any(sonuc.values()):
                    log.info("Bildirim turu: %s", sonuc)
            except Exception:
                log.exception("Bildirim zamanlayıcısında hata")
            self._dur.wait(self.aralik_sn)

    def durdur(self) -> None:
        self._dur.set()
