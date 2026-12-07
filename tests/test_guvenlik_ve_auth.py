"""Hafta 5: parola hash, giriş, kilitleme, oturum yönetimi, rol kontrolü."""
import pytest

from app.core.guvenlik import parola_dogrula, parola_hashle, token_ozeti, yeniden_hashlenmeli
from app.core.hatalar import DogrulamaHatasi, KimlikDogrulamaHatasi, YetkisizErisimHatasi


# --- Birim: parola hash ------------------------------------------------------
def test_hash_bicimi_ve_dogrulama():
    h = parola_hashle("Gizli123", 1000)
    algoritma, it, tuz, ozet = h.split("$")
    assert algoritma == "pbkdf2_sha256" and it == "1000" and len(tuz) == 32
    assert "Gizli123" not in h
    assert parola_dogrula("Gizli123", h)
    assert not parola_dogrula("gizli123", h)


def test_ayni_parola_farkli_tuz_farkli_hash():
    assert parola_hashle("Gizli123", 1000) != parola_hashle("Gizli123", 1000)


@pytest.mark.parametrize("bozuk", ["", "duz-metin", "md5$1$aa$bb", "pbkdf2_sha256$1000$zz$yy"])
def test_bozuk_hash_dogrulanmaz(bozuk):
    try:
        assert not parola_dogrula("x", bozuk)
    except ValueError:
        pytest.fail("Bozuk hash istisna fırlatmamalı")


@pytest.mark.parametrize("saklanan, hedef, beklenen", [
    ("pbkdf2_sha256$500$aa$bb", 1000, True),     # eski / düşük tur sayısı
    ("pbkdf2_sha256$1000$aa$bb", 1000, False),   # güncel
    ("pbkdf2_sha256$2000$aa$bb", 1000, False),   # daha güçlü: düşürülmez
    ("bozuk", 1000, False),                      # bozuk kayıt: dokunma
])
def test_yeniden_hashlenmeli(saklanan, hedef, beklenen):
    assert yeniden_hashlenmeli(saklanan, hedef) is beklenen


def test_token_ozeti_sabit_ve_tek_yonlu():
    assert token_ozeti("abc") == token_ozeti("abc")
    assert token_ozeti("abc") != "abc" and len(token_ozeti("abc")) == 64


# --- Kayıt ---------------------------------------------------------------------
KAYIT = dict(eposta="Yeni@Ornek.test", parola="Parola123", parola_tekrar="Parola123", ad="Yeni",
             soyad="Hasta", dogum_tarihi="1995-05-05", cinsiyet="K")


def test_kayit_parolayi_duz_metin_saklamaz(k):
    h = k.auth.kayit_ol(**KAYIT)
    with k.db.islem(yazma=False) as bag:
        saklanan = bag.execute("SELECT parola_hash FROM kullanici WHERE id = ?", (h.id,)).fetchone()[0]
    assert saklanan.startswith("pbkdf2_sha256$") and "Parola123" not in saklanan
    assert h.eposta == "yeni@ornek.test"  # küçük harfe çevrildi


@pytest.mark.parametrize("degisiklik,mesaj", [
    ({"parola": "kisa1", "parola_tekrar": "kisa1"}, "8 karakter"),
    ({"parola": "sadeceharf", "parola_tekrar": "sadeceharf"}, "rakam"),
    ({"parola_tekrar": "Baska123"}, "eşleşmiyor"),
    ({"eposta": "gecersiz"}, "e-posta"),
    ({"dogum_tarihi": "2099-01-01"}, "Doğum tarihi"),
    ({"dogum_tarihi": "05.05.1995"}, "YYYY-AA-GG"),
    ({"ad": "  "}, "Ad"),
])
def test_kayit_dogrulama(k, degisiklik, mesaj):
    with pytest.raises(DogrulamaHatasi, match=mesaj):
        k.auth.kayit_ol(**{**KAYIT, **degisiklik})


def test_ayni_eposta_buyuk_kucuk_harf_farki_ile_tekrar_kayit_olamaz(k):
    k.auth.kayit_ol(**KAYIT)
    with pytest.raises(DogrulamaHatasi, match="kayıtlı"):
        k.auth.kayit_ol(**{**KAYIT, "eposta": "YENI@ornek.TEST"})


# --- Giriş ve kilitleme ----------------------------------------------------------
def test_basarili_giris_token_dondurur(k, v):
    token, kullanici = k.auth.giris("H1@ornek.test", "Hasta123")
    assert kullanici.hasta_id == v.hasta1.hasta_id and len(token) > 30
    assert k.auth.dogrula(token).id == v.hasta1.id


def test_dusuk_turlu_hash_basarili_giriste_guncel_ture_yukseltilir(k, v):
    """OWASP: tur sayısı artırıldığında eski hash'ler kullanıcı giriş yaptıkça yükseltilir
    (parola düz metin olarak yalnızca giriş anında elde olduğu için başka zaman yapılamaz)."""
    from app.data.repositories import KullaniciRepository
    with k.db.islem() as bag:
        KullaniciRepository(bag).parola_guncelle(v.hasta2.id, parola_hashle("Hasta123", 100))
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.giris("h2@ornek.test", "Yanlis123")              # yanlış parola: yükseltme yok
    with k.db.islem(yazma=False) as bag:
        assert KullaniciRepository(bag).eposta_ile("h2@ornek.test").parola_hash.split("$")[1] == "100"
    k.auth.giris("h2@ornek.test", "Hasta123")
    with k.db.islem(yazma=False) as bag:
        yeni = KullaniciRepository(bag).eposta_ile("h2@ornek.test").parola_hash
    assert yeni.split("$")[1] == str(k.ayarlar.parola_iterasyon)
    assert parola_dogrula("Hasta123", yeni)


def test_yanlis_parola_ve_olmayan_hesap_ayni_mesaji_verir(k, v):
    with pytest.raises(KimlikDogrulamaHatasi) as e1:
        k.auth.giris("h1@ornek.test", "Yanlis123")
    with pytest.raises(KimlikDogrulamaHatasi) as e2:
        k.auth.giris("yok@ornek.test", "Yanlis123")
    assert e1.value.mesaj == e2.value.mesaj  # kullanıcı numaralandırmasını engeller


def test_bes_hatali_denemede_hesap_kilitlenir_ve_sure_sonunda_acilir(k, v, saat):
    for _ in range(4):
        with pytest.raises(KimlikDogrulamaHatasi, match="hatalı"):
            k.auth.giris("h1@ornek.test", "Yanlis123")
    with pytest.raises(KimlikDogrulamaHatasi, match="kilitlendi"):
        k.auth.giris("h1@ornek.test", "Yanlis123")
    # Doğru parola bile kilit süresince reddedilir
    with pytest.raises(KimlikDogrulamaHatasi, match="kilitli"):
        k.auth.giris("h1@ornek.test", "Hasta123")
    saat.ilerle(minutes=5, seconds=1)
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    assert token


def test_basarili_giris_sayaci_sifirlar(k, v):
    for _ in range(3):
        with pytest.raises(KimlikDogrulamaHatasi):
            k.auth.giris("h1@ornek.test", "Yanlis123")
    k.auth.giris("h1@ornek.test", "Hasta123")
    for _ in range(4):  # sayaç sıfırlandığı için 4 hata daha kilitlemez
        with pytest.raises(KimlikDogrulamaHatasi, match="hatalı"):
            k.auth.giris("h1@ornek.test", "Yanlis123")


# --- Oturum ----------------------------------------------------------------------
def test_bosta_kalan_oturum_kapanir(k, v, saat):
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    saat.ilerle(minutes=29)
    k.auth.dogrula(token)          # etkinlik süreyi yeniler
    saat.ilerle(minutes=29)
    k.auth.dogrula(token)
    saat.ilerle(minutes=31)
    with pytest.raises(KimlikDogrulamaHatasi, match="işlem yapılmadığı"):
        k.auth.dogrula(token)


def test_mutlak_oturum_suresi_dolar(k, v, saat):
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    for _ in range(17):            # 17 x 29 dk = 8 saati aşar, ama boşta kalmaz
        saat.ilerle(minutes=29)
        try:
            k.auth.dogrula(token)
        except KimlikDogrulamaHatasi as e:
            assert "süresi doldu" in e.mesaj
            return
    pytest.fail("8 saatlik mutlak süre uygulanmadı")


def test_cikis_tokeni_gecersiz_kilar(k, v):
    token, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    k.auth.cikis(token)
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.dogrula(token)


def test_sahte_token_reddedilir(k, v):
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.dogrula("uydurma-token")
    with pytest.raises(KimlikDogrulamaHatasi):
        k.auth.dogrula(None)


def test_parola_degisince_eski_oturumlar_kapanir(k, v):
    t1, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    t2, _ = k.auth.giris("h1@ornek.test", "Hasta123")
    yeni = k.auth.parola_degistir(t1, "Hasta123", "YeniParola9")
    for eski in (t1, t2):
        with pytest.raises(KimlikDogrulamaHatasi):
            k.auth.dogrula(eski)
    assert k.auth.dogrula(yeni).id == v.hasta1.id
    k.auth.giris("h1@ornek.test", "YeniParola9")


# --- Rol tabanlı erişim -----------------------------------------------------------
def test_hasta_personel_hesabi_acamaz(k, v):
    with pytest.raises(YetkisizErisimHatasi):
        k.auth.personel_olustur(v.hasta1, eposta="x@ornek.test", parola="Parola123", ad="X", soyad="Y",
                                bolum_id=v.kardiyo.id, unvan="Dr.")


def test_yonetici_personel_hesabi_acabilir(k, v):
    p = k.auth.personel_olustur(v.yonetici, eposta="x@ornek.test", parola="Parola123", ad="X", soyad="Y",
                                bolum_id=v.kardiyo.id, unvan="Dr.")
    _, giren = k.auth.giris("x@ornek.test", "Parola123")
    assert giren.personel_id == p.personel_id


def test_giris_yapmamis_aktor_reddedilir(k, v):
    with pytest.raises(YetkisizErisimHatasi, match="giriş"):
        k.randevu.randevularim(None)
