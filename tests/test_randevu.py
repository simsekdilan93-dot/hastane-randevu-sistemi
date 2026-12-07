"""Hafta 6: slot modeli, çakışma kontrolü, durum makinesi, sahiplik (K1-K9)."""
import sqlite3
from datetime import date, datetime, timedelta

import pytest

from app.core.hatalar import (CakismaHatasi, DogrulamaHatasi, IsKuraliHatasi, YetkisizErisimHatasi)
from app.models import CalismaPlani, RandevuDurumu
from app.services.randevu_servisi import slotlari_uret
from tests.conftest import yarin_saat


# --- Birim: slot üretimi ------------------------------------------------------
def test_slot_uretimi():
    plan = CalismaPlani(personel_id=1, haftanin_gunu=0, baslangic="09:00", bitis="10:00", slot_dakika=20)
    slotlar = slotlari_uret(plan, date(2026, 12, 7))
    assert [b.strftime("%H:%M") for b, _ in slotlar] == ["09:00", "09:20", "09:40"]
    assert all(e - b == timedelta(minutes=20) for b, e in slotlar)


def test_slot_suresi_bolunmuyorsa_artan_sure_kullanilmaz():
    plan = CalismaPlani(personel_id=1, haftanin_gunu=0, baslangic="09:00", bitis="09:50", slot_dakika=20)
    assert len(slotlari_uret(plan, date(2026, 12, 7))) == 2  # 09:40-10:00 plan dışına taşar


@pytest.mark.parametrize("eski,yeni,izin", [
    (RandevuDurumu.PLANLANDI, RandevuDurumu.ONAYLANDI, True),
    (RandevuDurumu.ONAYLANDI, RandevuDurumu.GELDI, True),
    (RandevuDurumu.GELDI, RandevuDurumu.TAMAMLANDI, True),
    (RandevuDurumu.PLANLANDI, RandevuDurumu.TAMAMLANDI, False),   # gelmeden tamamlanamaz
    (RandevuDurumu.IPTAL, RandevuDurumu.PLANLANDI, False),        # iptal geri alınamaz
    (RandevuDurumu.TAMAMLANDI, RandevuDurumu.IPTAL, False),
    (RandevuDurumu.GELDI, RandevuDurumu.IPTAL, False),
])
def test_durum_makinesi(eski, yeni, izin):
    assert eski.gecebilir_mi(yeni) is izin


# --- Müsait slotlar --------------------------------------------------------------
def test_musait_slotlar_dolu_slotu_isaretler(k, v, saat):
    bas = yarin_saat(saat, 9)
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=bas)
    slotlar = k.randevu.musait_slotlar(v.dr_kalp.personel_id, bas.date())
    assert len(slotlar) == 9
    assert [s.dolu for s in slotlar if s.baslangic == bas] == [True]


def test_gecmis_slotlar_listelenmez(k, v, saat):
    saat.an = datetime(2026, 12, 7, 10, 5)
    slotlar = k.randevu.musait_slotlar(v.dr_kalp.personel_id, saat().date())
    assert slotlar[0].baslangic.strftime("%H:%M") == "10:20"


def test_hafta_sonu_plan_yok(k, v):
    assert k.randevu.musait_slotlar(v.dr_kalp.personel_id, date(2026, 12, 12)) == []  # Cumartesi


def test_ilk_musait_slot(k, v, saat):
    s = k.randevu.ilk_musait_slot(v.kardiyo.id)
    assert s.baslangic == datetime(2026, 12, 7, 9, 0)


# --- Randevu alma kuralları -----------------------------------------------------------
def test_randevu_alma_ve_gecmis_kaydi(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9, 20),
                             notlar="  ilk muayene ")
    assert r.durum is RandevuDurumu.PLANLANDI and r.bolum_id == v.kardiyo.id
    assert r.bitis - r.baslangic == timedelta(minutes=20) and r.notlar == "ilk muayene"
    _, gecmis = k.randevu.detay(v.hasta1, r.id)
    assert [g.yeni_durum for g in gecmis] == ["planlandi"]


def test_K1_plan_disi_saat_reddedilir(k, v, saat):
    for bas in (yarin_saat(saat, 9, 10), yarin_saat(saat, 13), yarin_saat(saat, 8, 40)):
        with pytest.raises(IsKuraliHatasi, match="slot değil"):
            k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=bas)


def test_K2_gecmis_ve_cok_ileri_tarih(k, v, saat):
    with pytest.raises(IsKuraliHatasi, match="Geçmiş"):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 4, 9, 0))
    with pytest.raises(IsKuraliHatasi, match="60 gün"):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2027, 3, 1, 9, 0))


def test_K3_ayni_slot_iki_hastaya_verilemez(k, v, saat):
    bas = yarin_saat(saat, 9)
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=bas)
    with pytest.raises(CakismaHatasi, match="dolu"):
        k.randevu.randevu_al(v.hasta2, personel_id=v.dr_kalp.personel_id, baslangic=bas)


def test_K3_veritabani_unique_indeksi_son_savunma_hatti(k, v, saat):
    """Servis kontrolü atlansa bile (ör. yarış durumu) veritabanı çakışmayı reddeder."""
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(sqlite3.IntegrityError):
        with k.db.islem() as bag:
            bag.execute("INSERT INTO randevu (hasta_id, personel_id, bolum_id, baslangic, bitis)"
                        " VALUES (?, ?, ?, '2026-12-08 09:00', '2026-12-08 09:20')",
                        (v.hasta2.hasta_id, v.dr_kalp.personel_id, v.kardiyo.id))


def test_K3_iptal_edilen_slot_yeniden_alinabilir(k, v, saat):
    bas = yarin_saat(saat, 9)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=bas)
    k.randevu.iptal_et(v.hasta1, r.id)
    r2 = k.randevu.randevu_al(v.hasta2, personel_id=v.dr_kalp.personel_id, baslangic=bas)
    assert r2.id != r.id


def test_K4_hasta_ayni_saatte_iki_randevu_alamaz(k, v, saat):
    bas = yarin_saat(saat, 9)
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=bas)
    with pytest.raises(CakismaHatasi, match="başka bir randevunuz"):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_dah.personel_id, baslangic=bas)


def test_K5_ayni_gun_ayni_bolum_tek_randevu(k, v, saat):
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(IsKuraliHatasi, match="Aynı gün aynı bölüm"):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp2.personel_id, baslangic=yarin_saat(saat, 11))
    # Farklı bölüm aynı gün olur
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_dah.personel_id, baslangic=yarin_saat(saat, 11))


def test_K6_aktif_randevu_limiti(k, v, saat):
    for gun in range(5):
        bas = yarin_saat(saat, 9) + timedelta(days=gun)
        if bas.weekday() >= 5:
            bas += timedelta(days=2)
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=bas + timedelta(days=7 * (gun // 5)))
    with pytest.raises(IsKuraliHatasi, match="En fazla 5"):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_dah.personel_id, baslangic=yarin_saat(saat, 10))


def test_K7_hasta_son_iki_saatte_iptal_edemez_personel_edebilir(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 11, 0))
    saat.an = datetime(2026, 12, 7, 9, 30)
    with pytest.raises(IsKuraliHatasi, match="2 saatten az"):
        k.randevu.iptal_et(v.hasta1, r.id)
    with pytest.raises(DogrulamaHatasi, match="neden"):
        k.randevu.iptal_et(v.dr_kalp, r.id)
    iptal = k.randevu.iptal_et(v.dr_kalp, r.id, "Doktor izinli")
    assert iptal.durum is RandevuDurumu.IPTAL and iptal.iptal_nedeni == "Doktor izinli"


def test_K8_gecersiz_gecis_reddedilir_gecerli_akis_kaydedilir(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 9, 0))
    with pytest.raises(IsKuraliHatasi, match="yapılamaz"):
        k.randevu.durum_degistir(v.dr_kalp, r.id, RandevuDurumu.TAMAMLANDI)
    for yeni in (RandevuDurumu.ONAYLANDI, RandevuDurumu.GELDI, RandevuDurumu.TAMAMLANDI):
        r = k.randevu.durum_degistir(v.dr_kalp, r.id, yeni)
    _, gecmis = k.randevu.detay(v.dr_kalp, r.id)
    assert [g.yeni_durum for g in gecmis] == ["planlandi", "onaylandi", "geldi", "tamamlandi"]
    assert all(g.degistiren_id is not None for g in gecmis)
    with pytest.raises(IsKuraliHatasi):
        k.randevu.iptal_et(v.dr_kalp, r.id, "geç kaldı")


def test_gelecek_gunun_randevusu_geldi_isaretlenemez(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(IsKuraliHatasi, match="Gelecek"):
        k.randevu.durum_degistir(v.dr_kalp, r.id, RandevuDurumu.GELDI)


# --- K9 sahiplik / yetki ------------------------------------------------------------
def test_K9_hasta_baskasinin_randevusunu_goremez_iptal_edemez(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.iptal_et(v.hasta2, r.id)
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.detay(v.hasta2, r.id)


def test_K9_hasta_baskasi_adina_randevu_alamaz(k, v, saat):
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9),
                             hasta_id=v.hasta2.hasta_id)


def test_K9_personel_baska_bolumu_yonetemez(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 9, 0))
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.durum_degistir(v.dr_dah, r.id, RandevuDurumu.ONAYLANDI)
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.randevu_al(v.dr_dah, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10),
                             hasta_id=v.hasta2.hasta_id)
    assert k.randevu.gunluk_liste(v.dr_dah, date(2026, 12, 7)) == []      # başka bölümü göremez
    assert len(k.randevu.gunluk_liste(v.yonetici, date(2026, 12, 7))) == 1  # yönetici hepsini görür


def test_hasta_durum_degistiremez(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.durum_degistir(v.hasta1, r.id, RandevuDurumu.ONAYLANDI)


def test_personel_kendi_bolumune_hasta_adina_randevu_verir(k, v, saat):
    r = k.randevu.randevu_al(v.dr_kalp, personel_id=v.dr_kalp2.personel_id, baslangic=yarin_saat(saat, 9),
                             hasta_id=v.hasta2.hasta_id)
    assert r.hasta_id == v.hasta2.hasta_id
    with pytest.raises(DogrulamaHatasi, match="hastayı"):
        k.randevu.randevu_al(v.dr_kalp, personel_id=v.dr_kalp2.personel_id, baslangic=yarin_saat(saat, 9, 20))
