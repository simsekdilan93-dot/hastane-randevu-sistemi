"""Hafta 11-12: hasta geçmişi erişim/filtreleme, istatistik hesapları, sıra panosu, CSV."""
from datetime import date, datetime

import pytest

from app.core.hatalar import DogrulamaHatasi, YetkisizErisimHatasi
from app.models import RandevuDurumu
from app.services.gecmis_servisi import GecmisFiltresi
from app.services.istatistik_servisi import oran
from tests.conftest import yarin_saat

BUGUN = date(2026, 12, 7)


@pytest.fixture
def dolu(k, v, saat):
    """hasta1: kardiyoloji (bugün, tamamlandı) + dahiliye (yarın) + bir yönlendirme; hasta2: dahiliye."""
    kayit, _ = k.belirti.degerlendir(v.hasta1, metin="kalbim çarpıyor")
    r1 = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 9, 0),
                              belirti_kaydi_id=kayit.id)
    r2 = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_dah.personel_id, baslangic=yarin_saat(saat, 9))
    r3 = k.randevu.randevu_al(v.hasta2, personel_id=v.dr_dah.personel_id, baslangic=datetime(2026, 12, 7, 9, 20))
    r4 = k.randevu.randevu_al(v.hasta2, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 9, 40))
    for d in (RandevuDurumu.GELDI, RandevuDurumu.TAMAMLANDI):
        k.randevu.durum_degistir(v.dr_kalp, r1.id, d)
    k.randevu.durum_degistir(v.dr_kalp, r4.id, RandevuDurumu.GELDI)
    k.randevu.iptal_et(v.dr_dah, r3.id, "Hasta aradı")
    return dict(kayit=kayit, r1=r1, r2=r2, r3=r3, r4=r4)


# --- Geçmiş: erişim (G1-G3) ------------------------------------------------------
def test_G1_hasta_kendi_gecmisini_gorur_baskasini_goremez(k, v, dolu):
    ogeler, ozet = k.gecmis.gecmis(v.hasta1)
    assert ozet.toplam_randevu == 2 and ozet.yonlendirme == 1 and ozet.tamamlanan == 1
    with pytest.raises(YetkisizErisimHatasi):
        k.gecmis.gecmis(v.hasta1, hasta_id=v.hasta2.hasta_id)


def test_G2_personel_yalnizca_kendi_bolumu_ile_ilgili_kayitlari_gorur(k, v, dolu):
    ogeler, _ = k.gecmis.gecmis(v.dr_kalp, hasta_id=v.hasta1.hasta_id)
    randevu_bolumleri = {o.bolum_adi for o in ogeler if o.tur == "randevu"}
    assert randevu_bolumleri == {"Kardiyoloji"}                      # dahiliye randevusu gizli
    assert any(o.tur == "yonlendirme" for o in ogeler)               # kardiyolojiye yönlendirme görünür
    ogeler_dah, _ = k.gecmis.gecmis(v.dr_dah, hasta_id=v.hasta1.hasta_id)
    assert not any(o.tur == "yonlendirme" for o in ogeler_dah)       # kardiyoloji yönlendirmesi gizli


def test_G2_bolumunde_kaydi_olmayan_hastayi_goremez(k, v, dolu):
    with pytest.raises(YetkisizErisimHatasi):
        k.gecmis.gecmis(v.dr_kalp, hasta_id=v.cocuk.hasta_id)
    assert {h.hasta_id for h in k.gecmis.hasta_listesi(v.dr_kalp)} == {v.hasta1.hasta_id, v.hasta2.hasta_id}
    with pytest.raises(YetkisizErisimHatasi):
        k.gecmis.gecmis(v.dr_kalp, hasta_id=v.hasta1.hasta_id, filtre=GecmisFiltresi(bolum_id=v.dahiliye.id))


def test_G3_yonetici_tumunu_gorur(k, v, dolu):
    _, ozet = k.gecmis.gecmis(v.yonetici, hasta_id=v.hasta1.hasta_id)
    assert ozet.toplam_randevu == 2
    assert len(k.gecmis.hasta_listesi(v.yonetici)) == 3


def test_hasta_listesine_erisemez(k, v):
    with pytest.raises(YetkisizErisimHatasi):
        k.gecmis.hasta_listesi(v.hasta1)


def test_hasta_personel_notunu_gormez(k, v, dolu):
    k.randevu.not_ekle(v.dr_kalp, dolu["r1"].id, "İç not")
    assert not any("İç not" in o.detay for o in k.gecmis.gecmis(v.hasta1)[0])
    assert any("İç not" in o.detay for o in k.gecmis.gecmis(v.dr_kalp, v.hasta1.hasta_id)[0])


# --- Geçmiş: filtreler -------------------------------------------------------------
@pytest.mark.parametrize("filtre,beklenen_tur_sayisi", [
    (GecmisFiltresi(tur="randevu"), {"randevu": 2}),
    (GecmisFiltresi(tur="yonlendirme"), {"yonlendirme": 1}),
    (GecmisFiltresi(durum="tamamlandi"), {"randevu": 1}),
    (GecmisFiltresi(bas=date(2026, 12, 8), bit=date(2026, 12, 8)), {"randevu": 1}),
])
def test_gecmis_filtreleri(k, v, dolu, filtre, beklenen_tur_sayisi):
    ogeler, _ = k.gecmis.gecmis(v.hasta1, filtre=filtre)
    sayim = {}
    for o in ogeler:
        sayim[o.tur] = sayim.get(o.tur, 0) + 1
    assert sayim == beklenen_tur_sayisi


def test_gecmis_yeniden_eskiye_sirali_ve_durum_gecmisi_icerir(k, v, dolu):
    ogeler, _ = k.gecmis.gecmis(v.hasta1)
    assert [o.zaman for o in ogeler] == sorted([o.zaman for o in ogeler], reverse=True)
    r1 = next(o for o in ogeler if o.kaynak_id == dolu["r1"].id and o.tur == "randevu")
    assert len(r1.alt_satirlar) == 3   # planlandi, geldi, tamamlandi


@pytest.mark.parametrize("filtre", [GecmisFiltresi(bas=date(2026, 12, 9), bit=date(2026, 12, 1)),
                                    GecmisFiltresi(tur="fatura"), GecmisFiltresi(durum="silindi")])
def test_gecersiz_filtre(k, v, filtre):
    with pytest.raises(DogrulamaHatasi):
        k.gecmis.gecmis(v.hasta1, filtre=filtre)


# --- İstatistik -----------------------------------------------------------------------
def test_oran_sifira_bolme():
    assert oran(1, 0) == 0.0 and oran(1, 4) == 0.25


def test_rapor_hesaplari(k, v, dolu):
    r = k.istatistik.rapor(v.yonetici, BUGUN, date(2026, 12, 8))
    assert r.toplam == 4
    assert r.durumlar == {"tamamlandi": 1, "planlandi": 1, "iptal": 1, "geldi": 1}
    assert r.iptal_orani == 0.25
    assert r.gelmeme_orani == 0.0
    # Kapasite: 3 doktor x 2 gün x 9 slot = 54 ; dolu (iptal hariç) = 3
    assert sum(b.kapasite for b in r.bolumler) == 54 and r.doluluk == round(3 / 54, 3)
    kalp = next(b for b in r.bolumler if b.bolum == "Kardiyoloji")
    assert (kalp.dolu, kalp.kapasite) == (2, 36)
    assert r.saatler == {9: 3} and r.gunler["Pzt"] == 2 and r.gunler["Sal"] == 1
    # Randevusu olmayan bölüm de 0 ile listelenir (eksik veri gizlenmez)
    assert any(b.bolum == "Kulak Burun Boğaz" and b.toplam == 0 for b in r.bolumler)


def test_guncellenmemis_gecmis_randevu_sayilir(k, v, dolu, saat):
    saat.an = datetime(2026, 12, 9, 12, 0)   # yarınki randevu geçti ama durum güncellenmedi
    assert k.istatistik.rapor(v.yonetici, BUGUN, date(2026, 12, 9)).guncellenmemis == 1


def test_personel_yalnizca_kendi_bolumu_istatistigi(k, v, dolu):
    r = k.istatistik.rapor(v.dr_kalp, BUGUN, date(2026, 12, 8), bolum_id=v.dahiliye.id)
    assert [b.bolum for b in r.bolumler] == ["Kardiyoloji"] and r.toplam == 2


def test_hasta_istatistik_goremez(k, v):
    with pytest.raises(YetkisizErisimHatasi):
        k.istatistik.rapor(v.hasta1, BUGUN, BUGUN)


def test_rapor_tarih_dogrulama(k, v):
    with pytest.raises(DogrulamaHatasi):
        k.istatistik.rapor(v.yonetici, date(2026, 12, 9), BUGUN)


def test_sira_panosu(k, v, dolu, saat):
    saat.an = datetime(2026, 12, 7, 8, 30)
    sira = {s.personel_id: s for s in k.istatistik.sira_panosu(v.yonetici)}
    kalp = sira[v.dr_kalp.personel_id]
    assert [(r.id, dk) for r, dk in kalp.bekleyenler] == [(dolu["r4"].id, 0)]
    assert kalp.tamamlanan == 1
    assert v.dr_dah.personel_id not in sira or not sira[v.dr_dah.personel_id].bekleyenler


def test_sira_bekleme_suresi_tahmini(k, v, saat):
    rs = [k.randevu.randevu_al(h, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 9, dk))
          for h, dk in ((v.hasta1, 20), (v.hasta2, 0))]
    for r in rs:
        k.randevu.durum_degistir(v.dr_kalp, r.id, RandevuDurumu.GELDI)
    kalp = k.istatistik.sira_panosu(v.dr_kalp)[0]
    assert [(r.baslangic.minute, dk) for r, dk in kalp.bekleyenler] == [(0, 0), (20, 20)]


def test_csv_disa_aktarma(k, v, dolu, tmp_path):
    r = k.istatistik.rapor(v.yonetici, BUGUN, date(2026, 12, 8))
    yol = k.istatistik.rapor_csv(v.yonetici, r, tmp_path / "rapor.csv")
    satirlar = yol.read_text(encoding="utf-8-sig").splitlines()
    assert satirlar[0].startswith("Bölüm;Toplam") and satirlar[-1].startswith("TOPLAM;4;3")
    yol2 = k.istatistik.randevular_csv(v.dr_kalp, BUGUN, date(2026, 12, 8), tmp_path / "r.csv")
    icerik = yol2.read_text(encoding="utf-8-sig")
    assert "Kardiyoloji" in icerik and "Dahiliye" not in icerik
