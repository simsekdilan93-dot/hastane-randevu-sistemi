"""Sürüm 1.2: e-posta doğrulama, resmi tatiller, saat değiştirme, bekleme listesi, KVKK, doktor yönetimi."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from app.core.hatalar import (CakismaHatasi, DogrulamaHatasi, EpostaDogrulanmamisHatasi, IsKuraliHatasi,
                              KimlikDogrulamaHatasi, YetkisizErisimHatasi)
from app.core.tatiller import calisilir_mi, tatil_adi, yarim_gun_adi
from app.data.repositories import HastaneRepository, KullaniciRepository
from app.models import Hastane, RandevuDurumu
from app.models.bekleme import BeklemeDurumu
from app.services.personel_yonetimi import PlanGirdisi
from tests.conftest import yarin_saat

ANKARA = 6
KAYIT = dict(eposta="yeni@ornek.test", parola="Parola123", parola_tekrar="Parola123", ad="Yeni",
             soyad="Hasta", dogum_tarihi="1995-05-05")


def _kullanici(k, eposta):
    with k.db.islem(yazma=False) as bag:
        return KullaniciRepository(bag).eposta_ile(eposta)


def _ankaraya_bagla(k):
    """Test verisindeki doktorları Ankara'daki bir hastaneye bağlar (bekleme listesi il bazlı çalışır)."""
    with k.db.islem() as bag:
        h = HastaneRepository(bag).ekle(Hastane(sehir_id=ANKARA, ad="Test Hastanesi"))
        bag.execute("UPDATE personel SET hastane_id = ?", (h.id,))


# ================================================================ E-posta doğrulama
def test_yeni_hesap_dogrulanmadan_giris_yapamaz(k, v):
    k.auth.kayit_ol(**KAYIT)
    with pytest.raises(KimlikDogrulamaHatasi, match="hatalı"):           # yanlış şifrede hesap durumu söylenmez
        k.auth.giris("yeni@ornek.test", "Yanlis123")
    with pytest.raises(EpostaDogrulanmamisHatasi) as h:
        k.auth.giris("yeni@ornek.test", "Parola123")
    assert h.value.eposta == "yeni@ornek.test"
    sonuc = k.eposta_dogrulama.kod_gonder("yeni@ornek.test")
    k.eposta_dogrulama.dogrula("yeni@ornek.test", sonuc.demo_kodu)
    assert k.auth.giris("yeni@ornek.test", "Parola123")[0]


def test_dogrulama_kodu_ozet_olarak_saklanir_ve_deneme_siniri(k, v, saglayici):
    k.auth.kayit_ol(**KAYIT)
    kod = k.eposta_dogrulama.kod_gonder("yeni@ornek.test").demo_kodu
    assert saglayici.gonderilenler[-1][0] == "yeni@ornek.test" and kod in saglayici.gonderilenler[-1][2]
    with k.db.islem(yazma=False) as bag:
        assert kod not in str(tuple(bag.execute("SELECT * FROM eposta_dogrulama").fetchone()))
    yanlis = "000000" if kod != "000000" else "111111"
    for _ in range(k.ayarlar.sifirlama_max_deneme):
        with pytest.raises(DogrulamaHatasi, match="hatalı"):
            k.eposta_dogrulama.dogrula("yeni@ornek.test", yanlis)
    with pytest.raises(DogrulamaHatasi, match="Çok fazla"):
        k.eposta_dogrulama.dogrula("yeni@ornek.test", kod)


def test_yeni_kod_icin_bekleme_ve_eski_kod_gecersiz(k, v, saat):
    k.auth.kayit_ol(**KAYIT)
    eski = k.eposta_dogrulama.kod_gonder("yeni@ornek.test").demo_kodu
    with pytest.raises(IsKuraliHatasi, match="bekleyin"):
        k.eposta_dogrulama.kod_gonder("yeni@ornek.test")
    saat.ilerle(seconds=k.ayarlar.sifirlama_bekleme_sn)
    yeni = k.eposta_dogrulama.kod_gonder("yeni@ornek.test").demo_kodu
    if eski != yeni:
        with pytest.raises(DogrulamaHatasi):
            k.eposta_dogrulama.dogrula("yeni@ornek.test", eski)
    k.eposta_dogrulama.dogrula("yeni@ornek.test", yeni)


def test_kayitsiz_ya_da_dogrulanmis_adres_icin_ayni_mesaj(k, v, saglayici):
    a = k.eposta_dogrulama.kod_gonder("yok@ornek.test")
    b = k.eposta_dogrulama.kod_gonder("h1@ornek.test")                 # zaten doğrulanmış
    assert "gönderildi" in a.mesaj and "gönderildi" in b.mesaj and saglayici.gonderilenler == []


def test_dogrulanmamis_hesap_24_saat_sonra_yeniden_kayda_yer_acar(k, v, saat):
    k.auth.kayit_ol(**KAYIT)
    with pytest.raises(DogrulamaHatasi, match="kayıtlı"):
        k.auth.kayit_ol(**{**KAYIT, "ad": "Gerçek"})
    saat.ilerle(hours=24)
    h = k.auth.kayit_ol(**{**KAYIT, "ad": "Gerçek"})
    assert _kullanici(k, "yeni@ornek.test").ad == "Gerçek" and h.id


def test_sifre_yenileme_epostayi_dogrular(k, v, saglayici):
    k.auth.kayit_ol(**KAYIT)
    kod = k.sifirlama.kod_gonder("yeni@ornek.test").demo_kodu
    k.sifirlama.sifirla("yeni@ornek.test", kod, "Baska1234", "Baska1234")
    assert k.auth.giris("yeni@ornek.test", "Baska1234")[0]


# ================================================================ Resmi tatiller
def test_tatil_takvimi():
    assert tatil_adi(date(2027, 1, 1)) == "Yılbaşı"
    assert tatil_adi(date(2027, 3, 10)) == "Ramazan Bayramı"
    assert tatil_adi(date(2027, 5, 19)) is not None                  # hem Kurban Bayramı hem 19 Mayıs
    assert tatil_adi(date(2027, 3, 12)) is None
    assert yarim_gun_adi(date(2027, 3, 8)) == "Ramazan Bayramı arifesi"
    assert yarim_gun_adi(date(2026, 10, 28)) == "Cumhuriyet Bayramı arifesi"
    assert calisilir_mi(datetime(2027, 3, 8, 12, 40)) and not calisilir_mi(datetime(2027, 3, 8, 13, 0))


def test_resmi_tatilde_randevu_verilmez(k, v):
    yilbasi = date(2027, 1, 1)                                         # Cuma; doktor hafta içi çalışıyor
    assert k.randevu.musait_slotlar(v.dr_kalp.personel_id, yilbasi) == []
    assert k.randevu.musait_slotlar(v.dr_kalp.personel_id, date(2027, 1, 4))   # sonraki iş günü açık
    with pytest.raises(IsKuraliHatasi, match="resmi tatil"):
        k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2027, 1, 1, 9, 0))


# ================================================================ Saat değiştirme (K11)
def test_randevu_saati_ve_doktoru_degistirilir(k, v, saat):
    eski = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    yeni = k.randevu.randevu_tasi(v.hasta1, eski.id, personel_id=v.dr_kalp2.personel_id,
                                  baslangic=yarin_saat(saat, 10, 20))
    _, gecmis = k.randevu.detay(v.hasta1, eski.id)
    eski = k.randevu.detay(v.hasta1, eski.id)[0]
    assert eski.durum is RandevuDurumu.IPTAL and eski.iptal_nedeni == "Yeni saate taşındı"
    assert yeni.durum.aktif_mi and yeni.baslangic == yarin_saat(saat, 10, 20)
    assert f"#{yeni.id}" in gecmis[-1].aciklama
    # Eski randevunun bekleyen hatırlatması iptal; hastaya "iptal" değil "değiştirildi" mesajı gider
    eski_b = k.bildirim.randevu_bildirimleri(eski.id)
    assert all(b.durum.value != "bekliyor" for b in eski_b) and not any(b.tur.value == "iptal" for b in eski_b)
    assert any("değiştirildi" in b.mesaj for b in k.bildirim.randevu_bildirimleri(yeni.id))


def test_tasima_basarisizsa_eski_randevu_kalir(k, v, saat):
    eski = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    k.randevu.randevu_al(v.hasta2, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    with pytest.raises(CakismaHatasi):
        k.randevu.randevu_tasi(v.hasta1, eski.id, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    assert k.randevu.detay(v.hasta1, eski.id)[0].durum is RandevuDurumu.PLANLANDI


def test_tasima_kurallari(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(IsKuraliHatasi, match="aynı bölüm"):
        k.randevu.randevu_tasi(v.hasta1, r.id, personel_id=v.dr_dah.personel_id, baslangic=yarin_saat(saat, 10))
    with pytest.raises(YetkisizErisimHatasi):
        k.randevu.randevu_tasi(v.hasta2, r.id, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    saat.an = yarin_saat(saat, 8)                                       # randevuya 1 saat kaldı (K7)
    with pytest.raises(IsKuraliHatasi, match="saatten az"):
        k.randevu.randevu_tasi(v.hasta1, r.id, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 11))


# ================================================================ Bekleme listesi
def test_iptal_edilen_saat_siradaki_hastaya_bildirilir(k, v, saat, saglayici):
    _ankaraya_bagla(k)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    ilk = k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA)
    saat.ilerle(minutes=1)
    k.bekleme.ekle(v.cocuk, v.kardiyo.id, ANKARA)
    assert ilk.sira == 1 and k.bekleme.listem(v.cocuk)[0].sira == 2
    with pytest.raises(IsKuraliHatasi, match="zaten"):
        k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA)

    k.randevu.iptal_et(v.hasta1, r.id, "Gelemeyeceğim")
    kayit = k.bekleme.listem(v.hasta2)[0]
    assert kayit.durum is BeklemeDurumu.BILDIRILDI and kayit.acilan_baslangic == yarin_saat(saat, 9)
    assert k.bekleme.listem(v.cocuk)[0].durum is BeklemeDurumu.BEKLIYOR       # yalnızca sıradaki ilk hasta
    assert k.bekleme.bildirimleri_gonder() == {"bekleme_bildirimi": 1}
    alici, _, mesaj = saglayici.gonderilenler[-1]
    assert alici == "h2@ornek.test" and "Kardiyoloji" not in mesaj           # B4: bölüm adı yazılmaz
    assert k.bekleme.bildirimleri_gonder() == {"bekleme_bildirimi": 0}       # ikinci kez gönderilmez

    k.randevu.randevu_al(v.hasta2, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    assert k.bekleme.listem(v.hasta2) == []                                  # B3: randevu alınca kapanır


def test_acilan_saati_baskasi_alirsa_hasta_siraya_doner(k, v, saat):
    _ankaraya_bagla(k)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA)
    k.randevu.iptal_et(v.hasta1, r.id)
    k.randevu.randevu_al(v.cocuk, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    kayit = k.bekleme.listem(v.hasta2)[0]
    assert kayit.durum is BeklemeDurumu.BEKLIYOR and kayit.sira == 1


def test_doktor_tercihi_olan_hastaya_baska_doktorun_saati_bildirilmez(k, v, saat):
    _ankaraya_bagla(k)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA, personel_id=v.dr_kalp2.personel_id)
    k.randevu.iptal_et(v.hasta1, r.id)
    assert k.bekleme.listem(v.hasta2)[0].durum is BeklemeDurumu.BEKLIYOR


def test_tasima_da_bekleme_listesine_yer_acar(k, v, saat):
    _ankaraya_bagla(k)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA)
    k.randevu.randevu_tasi(v.hasta1, r.id, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 11))
    assert k.bekleme.listem(v.hasta2)[0].acilan_baslangic == yarin_saat(saat, 9)


def test_listeden_cikilir(k, v):
    kayit = k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA)
    with pytest.raises(Exception):
        k.bekleme.cik(v.hasta1, kayit.id)                                  # başkasının kaydı
    k.bekleme.cik(v.hasta2, kayit.id)
    assert k.bekleme.listem(v.hasta2) == []


# ================================================================ KVKK
def test_verilerimi_indir(k, v, saat, tmp_path):
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    veri = k.kvkk.veri_disa_aktar(v.hasta1)
    assert veri["profil"]["eposta"] == "h1@ornek.test" and len(veri["randevular"]) == 1
    assert veri["randevular"][0]["durum_gecmisi"][0]["yeni"] == "planlandi"
    yol = k.kvkk.dosyaya_yaz(v.hasta1, tmp_path)
    assert yol.suffix == ".pdf" and yol.read_bytes().startswith(b"%PDF") and yol.stat().st_size > 1000
    with pytest.raises(YetkisizErisimHatasi):
        k.kvkk.veri_disa_aktar(v.yonetici)



def test_veri_pdf_varsayilan_olarak_masaustune_yazilir(k, v, tmp_path, monkeypatch):
    import app.services.kvkk_servisi as kvkk
    monkeypatch.setattr(kvkk, "masaustu_klasoru", lambda: tmp_path)
    yol = k.kvkk.dosyaya_yaz(v.hasta1)
    assert yol.parent == tmp_path and yol.name.startswith("HRYS-verilerim-") and yol.suffix == ".pdf"


def test_veri_pdf_yazi_tipi_yoksa_da_uretilir(tmp_path, monkeypatch):
    """Türkçe yazı tipi bulunamayan sistemde (ör. bazı Linux/Android) PDF yine üretilir."""
    import app.services.veri_raporu_pdf as rapor
    monkeypatch.setattr(rapor, "YAZI_TIPI_ADAYLARI", [])
    veri = {"olusturma": "2026-12-11 12:00", "profil": {"ad": "Şükrü", "soyad": "Güneş", "il": "İzmir"},
            "randevular": [{"no": 1, "baslangic": "2026-12-20 09:00", "bolum": "Göğüs Hastalıkları", "durum": "iptal",
                            "durum_gecmisi": [{"zaman": "2026-12-11 10:00", "eski": None, "yeni": "planlandi"}]}]}
    yol = rapor.pdf_olustur(veri, tmp_path / "rapor.pdf")
    assert yol.read_bytes().startswith(b"%PDF")

def test_hesap_silme_anonimlestirir(k, v, saat):
    _ankaraya_bagla(k)
    kayit, _ = k.belirti.degerlendir(v.hasta1, metin="Göğsüm ağrıyor", siddet=5, sure_gun=1)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    k.bekleme.ekle(v.hasta2, v.kardiyo.id, ANKARA)
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    with pytest.raises(DogrulamaHatasi, match="Şifre hatalı"):  # oturumu kapatmamalı
        k.kvkk.hesap_sil(v.hasta1, "Yanlis123")
    k.kvkk.hesap_sil(v.hasta1, "Hasta123")

    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.dogrula(token)                                              # oturum kapandı
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.giris("h1@ornek.test", "Hasta123")
    with k.db.islem(yazma=False) as bag:
        ku = bag.execute("SELECT * FROM kullanici WHERE id = ?", (v.hasta1.id,)).fetchone()
        h = bag.execute("SELECT * FROM hasta WHERE id = ?", (v.hasta1.hasta_id,)).fetchone()
        metin = bag.execute("SELECT serbest_metin FROM belirti_kaydi WHERE id = ?", (kayit.id,)).fetchone()[0]
        bildirim = bag.execute("SELECT alici, mesaj FROM bildirim WHERE randevu_id = ?", (r.id,)).fetchall()
        durum = bag.execute("SELECT durum FROM randevu WHERE id = ?", (r.id,)).fetchone()[0]
    assert ku["ad"] == "Silinmiş" and "h1@" not in ku["eposta"] and ku["telefon"] is None and ku["silinme"]
    assert h["dogum_tarihi"] == "1990-01-01" and h["cinsiyet"] is None
    assert metin == "" and all(b["alici"] == "[silindi]" for b in bildirim)
    assert durum == "iptal"                                                 # V2: gelecek randevu iptal
    assert k.bekleme.listem(v.hasta2)[0].durum is BeklemeDurumu.BILDIRILDI   # boşalan saat bildirildi


def test_yakin_randevusu_olan_hesap_silinemez(k, v, saat):
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    saat.an = yarin_saat(saat, 8)
    with pytest.raises(IsKuraliHatasi, match="saatten az"):
        k.kvkk.hesap_sil(v.hasta1, "Hasta123")
    assert k.auth.giris("h1@ornek.test", "Hasta123")[0]                     # hesap duruyor


# ================================================================ Doktor yönetimi
PLAN = PlanGirdisi(gunler=[1, 3], baslangic="13:00", bitis="15:00", slot_dakika=30)


def test_yonetici_doktor_ekler_ve_takvimi_acilir(k, v, saat):
    _ankaraya_bagla(k)
    dr = k.personel_yonetimi.doktor_ekle(v.yonetici, ad="Yeni", soyad="Doktor", unvan="Uzm. Dr.",
                                         eposta="yenidr@ornek.test", sehir_id=ANKARA, bolum_id=v.kbb.id,
                                         gecici_sifre="Gecici123", plan=PLAN)
    assert dr.sehir_id == ANKARA and dr.hastane_adi
    assert [d.personel_id for d in k.randevu.bolum_doktorlari(v.kbb.id, ANKARA)] == [dr.personel_id]
    sali = yarin_saat(saat, 0).date()                                      # 2026-12-08 Salı
    assert [s.baslangic.strftime("%H:%M") for s in k.randevu.musait_slotlar(dr.personel_id, sali)] == \
        ["13:00", "13:30", "14:00", "14:30"]
    assert k.auth.giris("yenidr@ornek.test", "Gecici123")[0]


@pytest.mark.parametrize("plan,mesaj", [
    (PlanGirdisi(gunler=[]), "en az bir gün"),
    (PlanGirdisi(baslangic="9:00"), "SS:DD"),
    (PlanGirdisi(baslangic="16:00", bitis="09:00"), "önce"),
    (PlanGirdisi(slot_dakika=25), "dakika"),
    (PlanGirdisi(baslangic="09:00", bitis="09:10", slot_dakika=30), "sığmıyor"),
])
def test_gecersiz_plan_reddedilir_ve_doktor_eklenmez(k, v, plan, mesaj):
    _ankaraya_bagla(k)
    with pytest.raises(DogrulamaHatasi, match=mesaj):
        k.personel_yonetimi.doktor_ekle(v.yonetici, ad="A", soyad="B", unvan="Dr.", eposta="ab@ornek.test",
                                        sehir_id=ANKARA, bolum_id=v.kbb.id, gecici_sifre="Gecici123", plan=plan)
    assert _kullanici(k, "ab@ornek.test") is None                         # P4


def test_yalnizca_yonetici_doktor_yonetir(k, v):
    with pytest.raises(YetkisizErisimHatasi):
        k.personel_yonetimi.doktor_ekle(v.dr_kalp, ad="A", soyad="B", unvan="Dr.", eposta="ab@ornek.test",
                                        sehir_id=ANKARA, bolum_id=v.kbb.id, gecici_sifre="Gecici123", plan=PLAN)
    with pytest.raises(YetkisizErisimHatasi):
        k.personel_yonetimi.aktiflik_degistir(v.hasta1, v.dr_kalp.personel_id, False)


def test_plan_degisikligi_ve_pasif_yapma_gelecek_randevuyu_korur(k, v, saat):
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 9))
    with pytest.raises(IsKuraliHatasi, match="1 gelecek randevuyu"):
        k.personel_yonetimi.plan_guncelle(v.yonetici, v.dr_kalp.personel_id, PLAN)
    with pytest.raises(IsKuraliHatasi, match="gelecek randevusu"):
        k.personel_yonetimi.aktiflik_degistir(v.yonetici, v.dr_kalp.personel_id, False)
    # Randevuyu kapsayan plan kabul edilir
    k.personel_yonetimi.plan_guncelle(v.yonetici, v.dr_kalp.personel_id,
                                      PlanGirdisi(gunler=[1], baslangic="08:00", bitis="12:00", slot_dakika=20))
    assert [p.haftanin_gunu for p in k.personel_yonetimi.plan(v.dr_kalp.personel_id)] == [1]
    k.personel_yonetimi.aktiflik_degistir(v.yonetici, v.dr_kalp2.personel_id, False)
    assert v.dr_kalp2.personel_id not in [d.personel_id for d in k.randevu.bolum_doktorlari(v.kardiyo.id)]
    assert len(k.personel_yonetimi.doktorlar(v.yonetici, bolum_id=v.kardiyo.id)) == 2   # pasif de listelenir
