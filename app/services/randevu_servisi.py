"""Randevu Takvimi ve Yönetimi (Çekirdek Modül A).

İş kuralları:
  K1  Randevu yalnızca doktorun çalışma planındaki bir slota alınabilir.
  K2  Geçmiş bir saate randevu alınamaz; en fazla `randevu_ileri_gun` gün sonrasına alınabilir.
  K3  Doktorun aynı slotta iptal edilmemiş ikinci randevusu olamaz (servis kontrolü + UNIQUE indeks).
  K4  Hasta aynı saat aralığında iki farklı randevuya sahip olamaz.
  K5  Hasta aynı gün aynı bölümden en fazla bir aktif randevu alabilir.
  K6  Hastanın gelecekteki aktif randevu sayısı `hasta_max_aktif_randevu`yu aşamaz.
  K7  Hasta kendi randevusunu başlangıçtan en az `hasta_iptal_min_saat` saat önce iptal edebilir.
  K8  Durum geçişleri RandevuDurumu durum makinesine uymak zorundadır; her geçiş geçmişe yazılır.
  K9  Sahiplik: hasta yalnızca kendi, personel yalnızca kendi bölümünün randevularını görür/yönetir.
  K10 Resmi tatillerde randevu verilmez; arife ve 28 Ekim'de 13:00'ten sonra randevu verilmez.
  K11 Saat değiştirme (taşıma) tek işlemdir: yeni randevu alınamazsa eski randevu aynen kalır.
      Yalnızca aynı bölümdeki bir doktora taşınabilir; hasta için K7 süresi geçerlidir.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, time, timedelta
from typing import Callable, Protocol

from app.config import Ayarlar
from app.core.tatiller import calisilir_mi, tatil_adi, yarim_gun_adi
from app.core.hatalar import (BulunamadiHatasi, CakismaHatasi, DogrulamaHatasi, IsKuraliHatasi,
                              YetkisizErisimHatasi)
from app.data.repositories import (BolumRepository, CalismaPlaniRepository, KullaniciRepository, SehirRepository,
                                   RandevuRepository)
from app.data.veritabani import Veritabani
from app.models import (Bolum, CalismaPlani, Sehir, DurumDegisikligi, Hasta, Kullanici, Personel, Randevu,
                        RandevuDurumu, Rol, Slot)
from app.services.yetki import rol_kontrol, yetki


class RandevuDinleyici(Protocol):
    """Gözlemci (Observer) arayüzü: randevu olaylarıyla ilgilenen modüller (ör. bildirim) bunu uygular.
    Randevu modülü bildirim modülünü tanımaz; yalnızca bu arayüzü çağırır (gevşek bağlılık)."""

    def randevu_olusturuldu(self, bag: sqlite3.Connection, randevu: Randevu) -> None: ...
    def randevu_iptal_edildi(self, bag: sqlite3.Connection, randevu: Randevu) -> None: ...
    def randevu_tasindi(self, bag: sqlite3.Connection, eski: Randevu, yeni: Randevu) -> None: ...


def slotlari_uret(plan: CalismaPlani, gun: date) -> list[tuple[datetime, datetime]]:
    """Çalışma planından o günün slotlarını üretir. Örn. 09:00-10:00, 20 dk -> 09:00, 09:20, 09:40."""
    bas = datetime.combine(gun, time.fromisoformat(plan.baslangic))
    son = datetime.combine(gun, time.fromisoformat(plan.bitis))
    adim = timedelta(minutes=plan.slot_dakika)
    slotlar = []
    while bas + adim <= son:
        slotlar.append((bas, bas + adim))
        bas += adim
    return slotlar


class RandevuServisi:
    def __init__(self, db: Veritabani, ayarlar: Ayarlar, saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.saat = saat
        self._dinleyiciler: list[RandevuDinleyici] = []

    def dinleyici_ekle(self, dinleyici: RandevuDinleyici) -> None:
        self._dinleyiciler.append(dinleyici)

    # ------------------------------------------------------------ katalog
    def bolumler(self) -> list[Bolum]:
        with self.db.islem(yazma=False) as bag:
            return BolumRepository(bag).aktifler()

    def sehirler(self) -> list[Sehir]:
        with self.db.islem(yazma=False) as bag:
            return SehirRepository(bag).tumu()

    def bolum_doktorlari(self, bolum_id: int, sehir_id: int | None = None) -> list[Personel]:
        with self.db.islem(yazma=False) as bag:
            return KullaniciRepository(bag).bolum_personeli(bolum_id, sehir_id)

    def calisma_plani(self, personel_id: int) -> list[CalismaPlani]:
        """Doktorun haftalık çalışma günleri ve saatleri (doktor seçiminde gösterilir)."""
        with self.db.islem(yazma=False) as bag:
            return CalismaPlaniRepository(bag).personel_plani(personel_id)

    # ------------------------------------------------------------ takvim
    def _gun_slotlari(self, bag, personel_id: int, gun: date) -> list[Slot]:
        plan = CalismaPlaniRepository(bag).personel_gunu(personel_id, gun.weekday())
        if plan is None:
            return []
        dolu = {r.baslangic for r in RandevuRepository(bag).doktor_gunu(personel_id, gun) if r.durum.aktif_mi}
        simdi = self.saat()
        return [Slot(personel_id, b, e, dolu=b in dolu) for b, e in slotlari_uret(plan, gun)
                if b > simdi and calisilir_mi(b)]                                               # K10

    def musait_slotlar(self, personel_id: int, gun: date) -> list[Slot]:
        with self.db.islem(yazma=False) as bag:
            return self._gun_slotlari(bag, personel_id, gun)

    def ilk_musait_slot(self, bolum_id: int, gun_sayisi: int = 14, sehir_id: int | None = None) -> Slot | None:
        """Bölümdeki en erken boş slot (belirti yönlendirmesinden 'hemen randevu al' için).
        sehir_id verilirse yalnızca o ildeki doktorlara bakılır."""
        bugun = self.saat().date()
        with self.db.islem(yazma=False) as bag:
            doktorlar = KullaniciRepository(bag).bolum_personeli(bolum_id, sehir_id)
            for i in range(gun_sayisi):
                gun = bugun + timedelta(days=i)
                adaylar = [s for p in doktorlar for s in self._gun_slotlari(bag, p.personel_id, gun) if not s.dolu]
                if adaylar:
                    return min(adaylar, key=lambda s: s.baslangic)
        return None

    # ------------------------------------------------------------ randevu alma
    def _hasta_belirle(self, aktor: Kullanici, hasta_id: int | None) -> int:
        if isinstance(aktor, Hasta):
            if hasta_id not in (None, aktor.hasta_id):
                raise YetkisizErisimHatasi("Başka bir hasta adına randevu alamazsınız.")
            return aktor.hasta_id
        if hasta_id is None:
            raise DogrulamaHatasi("Randevu alınacak hastayı seçin.")
        return hasta_id

    def _zaman_kontrol(self, baslangic: datetime) -> None:
        simdi = self.saat()
        if baslangic <= simdi:                                                     # K2
            raise IsKuraliHatasi("Geçmiş bir saate randevu alınamaz.")
        if baslangic.date() > simdi.date() + timedelta(days=self.ayarlar.randevu_ileri_gun):
            raise IsKuraliHatasi(f"En fazla {self.ayarlar.randevu_ileri_gun} gün sonrasına randevu alınabilir.")
        tatil = tatil_adi(baslangic.date())
        if tatil:                                                                  # K10
            raise IsKuraliHatasi(f"{baslangic:%d.%m.%Y} resmi tatil ({tatil}); randevu verilmez.")
        if not calisilir_mi(baslangic):
            raise IsKuraliHatasi(f"{yarim_gun_adi(baslangic.date())}: öğleden sonra randevu verilmez.")

    def _olustur(self, bag, aktor: Kullanici, *, hasta_id: int, personel_id: int, baslangic: datetime,
                 belirti_kaydi_id: int | None, notlar: str | None, aciklama: str) -> Randevu:
        """Kuralları (K1, K3-K6, K9) denetleyip randevuyu ekler. Açık bir işlemin (transaction) içinde çağrılır."""
        simdi = self.saat()
        krepo, rrepo = KullaniciRepository(bag), RandevuRepository(bag)
        doktor = krepo.personel_profili(personel_id)
        if doktor is None or not doktor.aktif:
            raise BulunamadiHatasi("Doktor bulunamadı.")
        if isinstance(aktor, Personel) and aktor.bolum_id != doktor.bolum_id:  # K9
            raise YetkisizErisimHatasi("Yalnızca kendi bölümünüze randevu verebilirsiniz.")
        if krepo.hasta_profili(hasta_id) is None:
            raise BulunamadiHatasi("Hasta bulunamadı.")

        plan = CalismaPlaniRepository(bag).personel_gunu(personel_id, baslangic.weekday())
        slot = next(((b, e) for b, e in slotlari_uret(plan, baslangic.date()) if b == baslangic),
                    None) if plan else None
        if slot is None:                                                       # K1
            raise IsKuraliHatasi("Seçilen saat doktorun çalışma planında bir slot değil.")
        bas, bit = slot

        if rrepo.doktor_aralik_aktif(personel_id, bas, bit):                  # K3
            raise CakismaHatasi("Bu slot dolu. Lütfen başka bir saat seçin.")
        if rrepo.hasta_aralik_aktif(hasta_id, bas, bit):                       # K4
            raise CakismaHatasi("Bu saatte başka bir randevunuz var.")
        if rrepo.hasta_gun_bolum_aktif(hasta_id, doktor.bolum_id, bas.date()):  # K5
            raise IsKuraliHatasi("Aynı gün aynı bölümden yalnızca bir randevu alabilirsiniz.")
        if rrepo.hasta_gelecek_aktif_sayisi(hasta_id, simdi) >= self.ayarlar.hasta_max_aktif_randevu:  # K6
            raise IsKuraliHatasi(
                f"En fazla {self.ayarlar.hasta_max_aktif_randevu} aktif randevunuz olabilir.")

        randevu = Randevu(hasta_id=hasta_id, personel_id=personel_id, bolum_id=doktor.bolum_id,
                          baslangic=bas, bitis=bit, notlar=(notlar or "").strip() or None,
                          belirti_kaydi_id=belirti_kaydi_id)
        try:
            rrepo.ekle(randevu)
        except sqlite3.IntegrityError as e:  # K3'ün veritabanı düzeyindeki karşılığı (yarış durumu)
            raise CakismaHatasi("Bu slot az önce doldu. Lütfen başka bir saat seçin.") from e
        rrepo.durum_gecmisi_ekle(DurumDegisikligi(randevu_id=randevu.id, eski_durum=None,
                                                  yeni_durum=randevu.durum.value, degistiren_id=aktor.id,
                                                  aciklama=aciklama, zaman=simdi))
        return rrepo.getir(randevu.id)

    @yetki(Rol.HASTA, Rol.PERSONEL, Rol.YONETICI)
    def randevu_al(self, aktor: Kullanici, *, personel_id: int, baslangic: datetime,
                   hasta_id: int | None = None, belirti_kaydi_id: int | None = None,
                   notlar: str | None = None) -> Randevu:
        hasta_id = self._hasta_belirle(aktor, hasta_id)
        self._zaman_kontrol(baslangic)
        with self.db.islem() as bag:  # BEGIN IMMEDIATE: kontrol ve ekleme atomik
            randevu = self._olustur(bag, aktor, hasta_id=hasta_id, personel_id=personel_id, baslangic=baslangic,
                                    belirti_kaydi_id=belirti_kaydi_id, notlar=notlar, aciklama="Randevu oluşturuldu")
            for dinleyici in self._dinleyiciler:
                dinleyici.randevu_olusturuldu(bag, randevu)
            return randevu

    @yetki(Rol.HASTA, Rol.PERSONEL, Rol.YONETICI)
    def randevu_tasi(self, aktor: Kullanici, randevu_id: int, *, personel_id: int, baslangic: datetime) -> Randevu:
        """K11: Randevunun saatini (ve isterse aynı bölümde doktorunu) değiştirir; yeni randevuyu döner."""
        self._zaman_kontrol(baslangic)
        with self.db.islem() as bag:
            eski = self._getir(bag, aktor, randevu_id)
            if not eski.durum.aktif_mi or eski.baslangic <= self.saat():
                raise IsKuraliHatasi("Yalnızca gelecekteki aktif bir randevunun saati değiştirilebilir.")
            if isinstance(aktor, Hasta) and \
                    eski.baslangic - self.saat() < timedelta(hours=self.ayarlar.hasta_iptal_min_saat):   # K7
                raise IsKuraliHatasi(f"Randevuya {self.ayarlar.hasta_iptal_min_saat} saatten az kaldığı için "
                                     "saati değiştirilemez. Lütfen hastaneyi arayın.")
            if eski.personel_id == personel_id and eski.baslangic == baslangic:
                raise DogrulamaHatasi("Yeni saat mevcut randevunuzla aynı.")
            doktor = KullaniciRepository(bag).personel_profili(personel_id)
            if doktor is None or doktor.bolum_id != eski.bolum_id:
                raise IsKuraliHatasi("Randevu yalnızca aynı bölümdeki bir doktora taşınabilir.")
            # Önce eski randevu bırakılır (K5/K6 onu saymasın); yeni randevu kurala takılırsa
            # istisna işlemi geri alır ve eski randevu olduğu gibi kalır.
            rrepo, simdi = RandevuRepository(bag), self.saat()
            rrepo.durum_guncelle(eski.id, RandevuDurumu.IPTAL, simdi, "Yeni saate taşındı")
            yeni = self._olustur(bag, aktor, hasta_id=eski.hasta_id, personel_id=personel_id, baslangic=baslangic,
                                 belirti_kaydi_id=eski.belirti_kaydi_id, notlar=eski.notlar,
                                 aciklama=f"#{eski.id} numaralı randevudan taşındı")
            rrepo.durum_gecmisi_ekle(DurumDegisikligi(
                randevu_id=eski.id, eski_durum=eski.durum.value, yeni_durum=RandevuDurumu.IPTAL.value,
                degistiren_id=aktor.id, aciklama=f"Yeni saate taşındı (#{yeni.id})", zaman=simdi))
            eski = rrepo.getir(eski.id)
            for dinleyici in self._dinleyiciler:
                dinleyici.randevu_tasindi(bag, eski, yeni)
            return yeni

    # ------------------------------------------------------------ durum yönetimi
    def _erisim_kontrol(self, aktor: Kullanici, r: Randevu) -> None:               # K9
        if isinstance(aktor, Hasta) and r.hasta_id != aktor.hasta_id:
            raise YetkisizErisimHatasi("Bu randevuya erişim yetkiniz yok.")
        if isinstance(aktor, Personel) and r.bolum_id != aktor.bolum_id:
            raise YetkisizErisimHatasi("Bu randevu sizin bölümünüze ait değil.")

    def _getir(self, bag, aktor: Kullanici, randevu_id: int) -> Randevu:
        r = RandevuRepository(bag).getir(randevu_id)
        if r is None:
            raise BulunamadiHatasi("Randevu bulunamadı.")
        self._erisim_kontrol(aktor, r)
        return r

    def _durum_uygula(self, bag, aktor: Kullanici, r: Randevu, yeni: RandevuDurumu,
                      aciklama: str | None, iptal_nedeni: str | None = None) -> Randevu:
        if not r.durum.gecebilir_mi(yeni):                                         # K8
            raise IsKuraliHatasi(f"'{r.durum.etiket}' durumundaki randevu '{yeni.etiket}' yapılamaz.")
        simdi = self.saat()
        rrepo = RandevuRepository(bag)
        rrepo.durum_guncelle(r.id, yeni, simdi, iptal_nedeni)
        rrepo.durum_gecmisi_ekle(DurumDegisikligi(randevu_id=r.id, eski_durum=r.durum.value, yeni_durum=yeni.value,
                                                  degistiren_id=aktor.id, aciklama=aciklama, zaman=simdi))
        guncel = rrepo.getir(r.id)
        if yeni is RandevuDurumu.IPTAL:
            for dinleyici in self._dinleyiciler:
                dinleyici.randevu_iptal_edildi(bag, guncel)
        return guncel

    @yetki(Rol.HASTA, Rol.PERSONEL, Rol.YONETICI)
    def iptal_et(self, aktor: Kullanici, randevu_id: int, neden: str | None = None) -> Randevu:
        neden = (neden or "").strip()
        with self.db.islem() as bag:
            r = self._getir(bag, aktor, randevu_id)
            if isinstance(aktor, Hasta):
                if r.baslangic - self.saat() < timedelta(hours=self.ayarlar.hasta_iptal_min_saat):  # K7
                    raise IsKuraliHatasi(f"Randevuya {self.ayarlar.hasta_iptal_min_saat} saatten az kaldığı "
                                         "için iptal edilemez. Lütfen hastaneyi arayın.")
                neden = neden or "Hasta tarafından iptal edildi"
            elif not neden:
                raise DogrulamaHatasi("Personel iptallerinde neden yazılması zorunludur.")
            return self._durum_uygula(bag, aktor, r, RandevuDurumu.IPTAL, neden, iptal_nedeni=neden)

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def durum_degistir(self, aktor: Kullanici, randevu_id: int, yeni: RandevuDurumu,
                       aciklama: str | None = None) -> Randevu:
        if yeni is RandevuDurumu.IPTAL:
            return self.iptal_et(aktor, randevu_id, aciklama)
        with self.db.islem() as bag:
            r = self._getir(bag, aktor, randevu_id)
            if yeni in (RandevuDurumu.GELDI, RandevuDurumu.TAMAMLANDI, RandevuDurumu.GELMEDI):
                if r.baslangic.date() > self.saat().date():
                    raise IsKuraliHatasi("Gelecek günlerin randevusu için bu durum işaretlenemez.")
            return self._durum_uygula(bag, aktor, r, yeni, aciklama)

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def not_ekle(self, aktor: Kullanici, randevu_id: int, notlar: str) -> None:
        with self.db.islem() as bag:
            self._getir(bag, aktor, randevu_id)
            RandevuRepository(bag).not_guncelle(randevu_id, notlar.strip())

    # ------------------------------------------------------------ listeleme
    @yetki(Rol.HASTA)
    def randevularim(self, aktor: Hasta) -> list[Randevu]:
        with self.db.islem(yazma=False) as bag:
            return RandevuRepository(bag).hastanin(aktor.hasta_id)

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def gunluk_liste(self, aktor: Kullanici, gun: date, personel_id: int | None = None,
                     bolum_id: int | None = None) -> list[Randevu]:
        if isinstance(aktor, Personel):
            bolum_id = aktor.bolum_id  # personel başka bölümü göremez
        with self.db.islem(yazma=False) as bag:
            return RandevuRepository(bag).filtrele(bolum_id=bolum_id, personel_id=personel_id, bas=gun, bit=gun)

    def detay(self, aktor: Kullanici, randevu_id: int) -> tuple[Randevu, list[DurumDegisikligi]]:
        rol_kontrol(aktor)
        with self.db.islem(yazma=False) as bag:
            r = self._getir(bag, aktor, randevu_id)
            return r, RandevuRepository(bag).durum_gecmisi(r.id)
