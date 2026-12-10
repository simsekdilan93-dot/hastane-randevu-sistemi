"""Şifremi unuttum (S1–S5) ve şifre değiştirme."""
from __future__ import annotations

import pytest

from app.core.hatalar import DogrulamaHatasi, IsKuraliHatasi, KimlikDogrulamaHatasi
from app.services.parola_sifirlama import GENEL_GONDERIM_MESAJI

YENI = "YeniSifre9"


def _kod(saglayici) -> str:
    """Konsol sağlayıcısına 'gönderilen' son mesajdaki 6 haneli kod."""
    mesaj = saglayici.gonderilenler[-1][2]
    return next(p.strip(".") for p in mesaj.split() if p.strip(".").isdigit() and len(p.strip(".")) == 6)


def test_kod_gonderilir_ve_sifre_yenilenir(k, v, saglayici):
    sonuc = k.sifirlama.kod_gonder("h1@ornek.test")
    alici, konu, _ = saglayici.gonderilenler[-1]
    assert alici == "h1@ornek.test" and "şifre" in konu
    assert sonuc.demo_kodu == _kod(saglayici)          # konsol (demo) kanalında kod ekranda da gösterilir
    k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), YENI, YENI)
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.giris("h1@ornek.test", "Hasta123")      # eski şifre artık geçmez
    token, _ = k.auth.giris("h1@ornek.test", YENI)
    assert token


def test_S1_kayitsiz_adres_icin_ayni_yanit_ve_kod_ise_yaramaz(k, v, saglayici):
    kayitli = k.sifirlama.kod_gonder("h1@ornek.test")
    gonderilen = len(saglayici.gonderilenler)
    kayitsiz = k.sifirlama.kod_gonder("yok@ornek.test")
    assert kayitli.mesaj == kayitsiz.mesaj == GENEL_GONDERIM_MESAJI.format(dakika=k.ayarlar.sifirlama_kod_dakika)
    assert kayitsiz.demo_kodu and len(kayitsiz.demo_kodu) == 6   # demo modunda bile varlık belli olmaz
    assert len(saglayici.gonderilenler) == gonderilen            # ama kimseye mesaj gitmez
    with pytest.raises(DogrulamaHatasi, match="Kod hatalı"):
        k.sifirlama.sifirla("yok@ornek.test", kayitsiz.demo_kodu, YENI, YENI)


def test_S2_kod_duz_metin_saklanmaz(k, v, saglayici):
    k.sifirlama.kod_gonder("h1@ornek.test")
    kod = _kod(saglayici)
    with k.db.islem(yazma=False) as bag:
        satir = bag.execute("SELECT * FROM parola_sifirlama").fetchone()
    assert kod not in tuple(str(x) for x in satir)


def test_S3_kodun_suresi_dolar(k, v, saglayici, saat):
    k.sifirlama.kod_gonder("h1@ornek.test")
    saat.ilerle(minutes=k.ayarlar.sifirlama_kod_dakika, seconds=1)
    with pytest.raises(DogrulamaHatasi, match="süresi dolmuş"):
        k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), YENI, YENI)


def test_S3_yeni_kod_istenince_eskisi_gecersiz(k, v, saglayici, saat):
    k.sifirlama.kod_gonder("h1@ornek.test")
    eski = _kod(saglayici)
    saat.ilerle(seconds=k.ayarlar.sifirlama_bekleme_sn + 1)
    k.sifirlama.kod_gonder("h1@ornek.test")
    if eski != _kod(saglayici):                          # aynı kod gelme olasılığı 1/10^6
        with pytest.raises(DogrulamaHatasi):
            k.sifirlama.sifirla("h1@ornek.test", eski, YENI, YENI)
    k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), YENI, YENI)


def test_S4_hatali_deneme_siniri_ve_sayac_kalici(k, v, saglayici):
    k.sifirlama.kod_gonder("h1@ornek.test")
    dogru = _kod(saglayici)
    yanlis = "000000" if dogru != "000000" else "111111"
    for _ in range(k.ayarlar.sifirlama_max_deneme):
        with pytest.raises(DogrulamaHatasi, match="Kod hatalı"):
            k.sifirlama.sifirla("h1@ornek.test", yanlis, YENI, YENI)
    with pytest.raises(DogrulamaHatasi, match="Çok fazla"):     # doğru kod bile artık kabul edilmez
        k.sifirlama.sifirla("h1@ornek.test", dogru, YENI, YENI)


def test_S4_yeni_kod_icin_bekleme_suresi(k, v, saat):
    k.sifirlama.kod_gonder("h1@ornek.test")
    with pytest.raises(IsKuraliHatasi, match="bekleyin"):
        k.sifirlama.kod_gonder("h1@ornek.test")
    k.sifirlama.kod_gonder("yok@ornek.test")
    with pytest.raises(IsKuraliHatasi, match="bekleyin"):       # kayıtsız adreste de aynı kural (S1)
        k.sifirlama.kod_gonder("yok@ornek.test")
    saat.ilerle(seconds=k.ayarlar.sifirlama_bekleme_sn)
    assert k.sifirlama.kod_gonder("h1@ornek.test")


def test_yeni_sifre_kurali_kod_harcanmadan_denetlenir(k, v, saglayici):
    k.sifirlama.kod_gonder("h1@ornek.test")
    for _ in range(k.ayarlar.sifirlama_max_deneme + 2):
        with pytest.raises(DogrulamaHatasi):
            k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), "kisa", "kisa")
        with pytest.raises(DogrulamaHatasi, match="eşleşmiyor"):
            k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), YENI, YENI + "x")
    k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), YENI, YENI)   # hak harcanmadı


def test_S5_oturumlar_kapanir_ve_kilit_kalkar(k, v, saglayici):
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    for _ in range(k.ayarlar.max_basarisiz_giris):
        with pytest.raises(KimlikDogrulamaHatasi):
            k.auth.giris("h1@ornek.test", "Yanlis123")
    k.sifirlama.kod_gonder("h1@ornek.test")
    k.sifirlama.sifirla("h1@ornek.test", _kod(saglayici), YENI, YENI)
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.dogrula(token)                         # eski oturum kapandı
    assert k.auth.giris("h1@ornek.test", YENI)[0]     # kilit kalktı


def test_kod_kullanildiktan_sonra_tekrar_kullanilamaz(k, v, saglayici):
    k.sifirlama.kod_gonder("h1@ornek.test")
    kod = _kod(saglayici)
    k.sifirlama.sifirla("h1@ornek.test", kod, YENI, YENI)
    with pytest.raises(DogrulamaHatasi):
        k.sifirlama.sifirla("h1@ornek.test", kod, "BaskaSifre1", "BaskaSifre1")


def test_sms_kanalinda_kod_telefona_gider_ve_ekranda_gosterilmez(k, v, saglayici):
    saglayici.kanal = "sms"                           # örnek nesnede kanal değiştirilir (sınıf etkilenmez)
    sonuc = k.sifirlama.kod_gonder("h1@ornek.test")
    assert saglayici.gonderilenler[-1][0] == "+90 555 000 0001" and sonuc.demo_kodu is None


# --- Şifre değiştirme (Profil) -------------------------------------------------------
def test_sifre_degistirme_tekrar_ve_ayni_sifre_kontrolu(k, v):
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    with pytest.raises(DogrulamaHatasi, match="eşleşmiyor"):
        k.auth.parola_degistir(token, "Hasta123", YENI, YENI + "x")
    with pytest.raises(DogrulamaHatasi, match="aynı olamaz"):
        k.auth.parola_degistir(token, "Hasta123", "Hasta123", "Hasta123")
    yeni_token = k.auth.parola_degistir(token, "Hasta123", YENI, YENI)
    assert k.auth.dogrula(yeni_token)


# --- Hata #14: "ali.@gmail.com" gibi yazım hatalı adres -------------------------------
@pytest.mark.parametrize("adres", ["ali.@gmail.com", ".ali@gmail.com", "ali..veli@gmail.com", "ali@gmail..com",
                                   "ali@.gmail.com"])
def test_noktali_yazim_hatasi_adres_reddedilir(k, v, adres):
    with pytest.raises(DogrulamaHatasi, match="Geçerli bir e-posta"):
        k.sifirlama.kod_gonder(adres)


@pytest.mark.parametrize("adres", ["ali.veli@gmail.com", "a_b-c+d@mail.example.com.tr", "H1@ORNEK.TEST"])
def test_gecerli_adresler_kabul_edilir(adres):
    from app.core import dogrulama as d
    assert d.eposta(adres) == adres.lower()


def test_gecersiz_kod_mesaji_adresi_hatirlatir(k, v):
    k.sifirlama.kod_gonder("yok@ornek.test")
    with pytest.raises(DogrulamaHatasi, match="E-posta adresini"):
        k.sifirlama.sifirla("yok@ornek.test", "123456", YENI, YENI)
