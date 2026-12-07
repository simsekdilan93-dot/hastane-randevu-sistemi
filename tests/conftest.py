"""Ortak test düzeneği (fixture'lar).

- Her test kendi BELLEK İÇİ veritabanını kullanır (testler birbirini etkilemez).
- `SabitSaat` ile zaman kontrol edilir: 'oturum süresi doldu' gibi senaryolar
  gerçekte beklemeden test edilir.
- Parola hash iterasyonu testlerde düşürülür (hız için); üretimde 600.000'dir.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from app.config import Ayarlar
from app.core.guvenlik import parola_hashle
from app.data.repositories import (BelirtiRepository, BolumRepository, CalismaPlaniRepository,
                                   KullaniciRepository)
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import KonsolSaglayici
from app.models import Belirti, Bolum, CalismaPlani, Hasta, Personel, Yonetici
from app.services.konteyner import Konteyner

# 2026-12-07 bir Pazartesi
BASLANGIC_ANI = datetime(2026, 12, 7, 8, 0)


class SabitSaat:
    def __init__(self, an: datetime = BASLANGIC_ANI):
        self.an = an

    def __call__(self) -> datetime:
        return self.an

    def ilerle(self, **kwargs) -> None:
        self.an += timedelta(**kwargs)


@pytest.fixture
def saat() -> SabitSaat:
    return SabitSaat()


@pytest.fixture
def ayarlar() -> Ayarlar:
    a = Ayarlar()
    a.parola_iterasyon = 1_000
    a.ai_etkin = False
    return a


@pytest.fixture
def saglayici() -> KonsolSaglayici:
    return KonsolSaglayici()


@pytest.fixture
def k(ayarlar, saat, saglayici) -> Konteyner:
    """Boş şemalı konteyner (migration'lar uygulanmış)."""
    kont = Konteyner(ayarlar, db=Veritabani(":memory:"), saglayici=saglayici, saat=saat)
    yield kont
    kont.kapat()


class Veri:
    """Küçük, elle kurulmuş, tahmin edilebilir test verisi."""

    def __init__(self, kont: Konteyner):
        it = kont.ayarlar.parola_iterasyon
        with kont.db.islem() as bag:
            br, kr, pr, ber = (BolumRepository(bag), KullaniciRepository(bag), CalismaPlaniRepository(bag),
                               BelirtiRepository(bag))
            self.kardiyo = br.ekle(Bolum(kod="KARDIYOLOJI", ad="Kardiyoloji", aciklama="Kalp"))
            self.dahiliye = br.ekle(Bolum(kod="DAHILIYE", ad="Dahiliye", aciklama="Genel"))
            self.kbb = br.ekle(Bolum(kod="KBB", ad="Kulak Burun Boğaz", aciklama="KBB"))
            self.pediatri = br.ekle(Bolum(kod="PEDIATRI", ad="Çocuk Sağlığı", aciklama="Çocuk"))

            self.dr_kalp = kr.personel_ekle(Personel(eposta="kalp@ornek.test", ad="Ali", soyad="Kalp",
                                                     bolum_id=self.kardiyo.id, unvan="Dr."), parola_hashle("Doktor123", it))
            self.dr_kalp2 = kr.personel_ekle(Personel(eposta="kalp2@ornek.test", ad="Veli", soyad="Kalp",
                                                      bolum_id=self.kardiyo.id, unvan="Dr."), parola_hashle("Doktor123", it))
            self.dr_dah = kr.personel_ekle(Personel(eposta="dah@ornek.test", ad="Ayşe", soyad="Dah",
                                                    bolum_id=self.dahiliye.id, unvan="Dr."), parola_hashle("Doktor123", it))
            for dr in (self.dr_kalp, self.dr_kalp2, self.dr_dah):
                for gun in range(5):
                    pr.ekle(CalismaPlani(personel_id=dr.personel_id, haftanin_gunu=gun,
                                         baslangic="09:00", bitis="12:00", slot_dakika=20))
            self.hasta1 = kr.hasta_ekle(Hasta(eposta="h1@ornek.test", ad="Can", soyad="Bir", telefon="+90 555 000 0001",
                                              dogum_tarihi=date(1990, 1, 1), cinsiyet="E"), parola_hashle("Hasta123", it))
            self.hasta2 = kr.hasta_ekle(Hasta(eposta="h2@ornek.test", ad="Ece", soyad="Iki",
                                              dogum_tarihi=date(1985, 6, 1), cinsiyet="K"), parola_hashle("Hasta123", it))
            self.cocuk = kr.hasta_ekle(Hasta(eposta="cocuk@ornek.test", ad="Efe", soyad="Kucuk",
                                             dogum_tarihi=date(2018, 3, 3)), parola_hashle("Hasta123", it))
            self.yonetici = kr.yonetici_ekle(Yonetici(eposta="admin@ornek.test", ad="Ad", soyad="Min"),
                                             parola_hashle("Yonetici123", it))

            self.gogus_agrisi = ber.ekle(Belirti(kod="GOGUS_AGRISI", ad="Göğüs ağrısı",
                                                 anahtar_kelimeler=["göğsüm ağrı", "göğüs ağrı"], kirmizi_bayrak=True))
            self.carpinti = ber.ekle(Belirti(kod="CARPINTI", ad="Çarpıntı", anahtar_kelimeler=["kalbim çarpıyor"]))
            self.bogaz = ber.ekle(Belirti(kod="BOGAZ", ad="Boğaz ağrısı", anahtar_kelimeler=["boğazım ağrı"]))
            self.ates = ber.ekle(Belirti(kod="ATES", ad="Ateş", anahtar_kelimeler=["ateşim"]))
            ber.kural_ekle(self.kardiyo.id, self.gogus_agrisi.id, 9)
            ber.kural_ekle(self.kardiyo.id, self.carpinti.id, 9)
            ber.kural_ekle(self.kbb.id, self.bogaz.id, 9)
            ber.kural_ekle(self.dahiliye.id, self.ates.id, 6)
            ber.kural_ekle(self.kbb.id, self.ates.id, 2)


@pytest.fixture
def v(k) -> Veri:
    return Veri(k)


def yarin_saat(saat: SabitSaat, s: int, dk: int = 0) -> datetime:
    """Sabit saate göre ertesi günün s:dk anı (Salı)."""
    yarin = saat().date() + timedelta(days=1)
    return datetime(yarin.year, yarin.month, yarin.day, s, dk)
