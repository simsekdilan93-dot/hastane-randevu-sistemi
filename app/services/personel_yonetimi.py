"""Yönetici: doktor ekleme, çalışma planı düzenleme, pasif/aktif yapma (sürüm 1.2).

Kurallar:
  P1  Yalnızca yönetici (servis düzeyinde @yetki ile; arayüzü atlamak yetmez).
  P2  Çalışma planı: en az bir gün, SS:DD biçiminde başlangıç < bitiş, randevu süresi
      10/15/20/30 dk ve günde en az bir randevu sığmalı.
  P3  Plan değişikliği, gelecekteki aktif bir randevuyu plan dışında bırakıyorsa reddedilir
      (önce o randevular taşınmalı ya da iptal edilmeli). Aynısı doktoru pasif yapmak için de geçerli.
  P4  Doktor ekleme ve planı tek işlemdir: plan geçersizse doktor da eklenmez.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from app.config import Ayarlar
from app.core import dogrulama as d
from app.core.guvenlik import parola_hashle
from app.core.hatalar import BulunamadiHatasi, DogrulamaHatasi, IsKuraliHatasi
from app.data.repositories import (BolumRepository, CalismaPlaniRepository, HastaneRepository, KullaniciRepository,
                                   RandevuRepository)
from app.data.veritabani import Veritabani
from app.models import CalismaPlani, Kullanici, Personel, Rol
from app.services.randevu_servisi import slotlari_uret
from app.services.yetki import yetki

UNVANLAR = ["Uzm. Dr.", "Op. Dr.", "Doç. Dr.", "Prof. Dr.", "Dr."]
SLOT_SURELERI = (10, 15, 20, 30)
_SAAT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@dataclass
class PlanGirdisi:
    gunler: list[int] = field(default_factory=lambda: [0, 1, 2, 3, 4])   # 0 = Pazartesi
    baslangic: str = "09:00"
    bitis: str = "16:00"
    slot_dakika: int = 20

    def dogrula(self) -> "PlanGirdisi":                                                   # P2
        gunler = sorted(set(self.gunler or []))
        if not gunler or any(g not in range(7) for g in gunler):
            raise DogrulamaHatasi("Doktorun çalışacağı en az bir gün seçin.")
        if not (_SAAT.match(self.baslangic or "") and _SAAT.match(self.bitis or "")):
            raise DogrulamaHatasi("Saatleri SS:DD biçiminde girin (ör. 09:00).")
        if self.baslangic >= self.bitis:
            raise DogrulamaHatasi("Başlangıç saati bitiş saatinden önce olmalı.")
        if self.slot_dakika not in SLOT_SURELERI:
            raise DogrulamaHatasi("Randevu süresi 10, 15, 20 ya da 30 dakika olmalı.")
        ornek = CalismaPlani(baslangic=self.baslangic, bitis=self.bitis, slot_dakika=self.slot_dakika)
        if not slotlari_uret(ornek, datetime.now().date()):
            raise DogrulamaHatasi("Bu saat aralığına hiç randevu sığmıyor.")
        return PlanGirdisi(gunler, self.baslangic, self.bitis, self.slot_dakika)


class PersonelYonetimServisi:
    def __init__(self, db: Veritabani, ayarlar: Ayarlar, saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.saat = saat

    @yetki(Rol.YONETICI)
    def doktorlar(self, aktor: Kullanici, sehir_id: int | None = None, bolum_id: int | None = None) -> list[Personel]:
        with self.db.islem(yazma=False) as bag:
            return KullaniciRepository(bag).personel_listesi(sehir_id, bolum_id)

    def plan(self, personel_id: int) -> list[CalismaPlani]:
        with self.db.islem(yazma=False) as bag:
            return CalismaPlaniRepository(bag).personel_plani(personel_id)

    @yetki(Rol.YONETICI)
    def doktor_ekle(self, aktor: Kullanici, *, ad: str, soyad: str, unvan: str, eposta: str, sehir_id: int | None,
                    bolum_id: int | None, gecici_sifre: str, plan: PlanGirdisi, telefon: str | None = None) -> Personel:
        eposta = d.eposta(eposta)
        d.parola_politikasi(gecici_sifre)
        if unvan not in UNVANLAR:
            raise DogrulamaHatasi("Unvan seçin.")
        if not sehir_id or not bolum_id:
            raise DogrulamaHatasi("İl ve bölüm seçin.")
        plan = plan.dogrula()
        p = Personel(eposta=eposta, ad=d.zorunlu(ad, "Ad"), soyad=d.zorunlu(soyad, "Soyad"),
                     telefon=d.telefon(telefon), bolum_id=bolum_id, unvan=unvan)
        with self.db.islem() as bag:                                                       # P4
            krepo = KullaniciRepository(bag)
            if krepo.eposta_ile(eposta):
                raise DogrulamaHatasi("Bu e-posta adresiyle kayıtlı bir hesap var.")
            if BolumRepository(bag).getir(bolum_id) is None:
                raise DogrulamaHatasi("Bölüm bulunamadı.")
            hastaneler = HastaneRepository(bag).sehrin(sehir_id)
            if not hastaneler:
                raise DogrulamaHatasi("Bu ilde hastane yok.")
            p.hastane_id = hastaneler[0].id
            p = krepo.personel_ekle(p, parola_hashle(gecici_sifre, self.ayarlar.parola_iterasyon))
            self._plani_yaz(bag, p.personel_id, plan)
            return krepo.personel_profili(p.personel_id)

    @yetki(Rol.YONETICI)
    def plan_guncelle(self, aktor: Kullanici, personel_id: int, plan: PlanGirdisi) -> None:
        plan = plan.dogrula()
        with self.db.islem() as bag:
            if KullaniciRepository(bag).personel_profili(personel_id) is None:
                raise BulunamadiHatasi("Doktor bulunamadı.")
            disarida = self._plan_disi_randevular(bag, personel_id, plan)                     # P3
            if disarida:
                ilk = disarida[0]
                raise IsKuraliHatasi(f"Bu plan {len(disarida)} gelecek randevuyu dışarıda bırakıyor "
                                     f"(ilki {ilk.baslangic:%d.%m.%Y %H:%M}). Önce bu randevuları taşıyın ya da iptal edin.")
            self._plani_yaz(bag, personel_id, plan)

    @yetki(Rol.YONETICI)
    def aktiflik_degistir(self, aktor: Kullanici, personel_id: int, aktif: bool) -> None:
        with self.db.islem() as bag:
            krepo = KullaniciRepository(bag)
            p = krepo.personel_profili(personel_id)
            if p is None:
                raise BulunamadiHatasi("Doktor bulunamadı.")
            if not aktif:
                gelecek = self._gelecek_aktif(bag, personel_id)                                 # P3
                if gelecek:
                    raise IsKuraliHatasi(f"Doktorun {len(gelecek)} gelecek randevusu var. "
                                         "Pasif yapmadan önce bu randevuları taşıyın ya da iptal edin.")
            krepo.aktiflik_guncelle(p.id, aktif)

    # ------------------------------------------------------------ yardımcılar
    def _gelecek_aktif(self, bag, personel_id: int):
        simdi = self.saat()
        return [r for r in RandevuRepository(bag).filtrele(personel_id=personel_id, bas=simdi.date())
                if r.durum.aktif_mi and r.baslangic > simdi]

    def _plan_disi_randevular(self, bag, personel_id: int, plan: PlanGirdisi):
        sonuc = []
        for r in self._gelecek_aktif(bag, personel_id):
            if r.baslangic.weekday() not in plan.gunler:
                sonuc.append(r)
                continue
            ornek = CalismaPlani(baslangic=plan.baslangic, bitis=plan.bitis, slot_dakika=plan.slot_dakika)
            if r.baslangic not in {b for b, _ in slotlari_uret(ornek, r.baslangic.date())}:
                sonuc.append(r)
        return sonuc

    @staticmethod
    def _plani_yaz(bag, personel_id: int, plan: PlanGirdisi) -> None:
        prepo = CalismaPlaniRepository(bag)
        prepo.personel_planini_sil(personel_id)
        for g in plan.gunler:
            prepo.ekle(CalismaPlani(personel_id=personel_id, haftanin_gunu=g, baslangic=plan.baslangic,
                                    bitis=plan.bitis, slot_dakika=plan.slot_dakika))
