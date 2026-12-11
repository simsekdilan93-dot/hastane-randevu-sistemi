# Testler

pytest testleri.

11 dosya · 2141 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`tests/conftest.py`](#testsconftestpy) — Ortak test düzeneği (fixture'lar).
- [`tests/test_arayuz_duman.py`](#teststest_arayuz_dumanpy) — Arayüz duman testi (pencere açmadan).
- [`tests/test_bildirim.py`](#teststest_bildirimpy) — Hafta 9: bildirim kuyruğu, hatırlatma zamanlaması, yeniden deneme, HTTP SMS sağlayıcısı.
- [`tests/test_gecmis_istatistik.py`](#teststest_gecmis_istatistikpy) — Hafta 11-12: hasta geçmişi erişim/filtreleme, istatistik hesapları, sıra panosu, CSV.
- [`tests/test_guvenlik_ve_auth.py`](#teststest_guvenlik_ve_authpy) — Hafta 5: parola hash, giriş, kilitleme, oturum yönetimi, rol kontrolü.
- [`tests/test_parola_sifirlama.py`](#teststest_parola_sifirlamapy) — Şifremi unuttum (S1–S5) ve şifre değiştirme.
- [`tests/test_randevu.py`](#teststest_randevupy) — Hafta 6: slot modeli, çakışma kontrolü, durum makinesi, sahiplik (K1-K9).
- [`tests/test_sehir_ve_poliklinik.py`](#teststest_sehir_ve_poliklinikpy) — Sürüm 1.1: il / hastane, genişletilmiş poliklinik listesi, hastanın iptal nedeni.
- [`tests/test_surum_1_2.py`](#teststest_surum_1_2py) — Sürüm 1.2: e-posta doğrulama, resmi tatiller, saat değiştirme, bekleme listesi, KVKK, doktor yönetimi.
- [`tests/test_veritabani_ve_entegrasyon.py`](#teststest_veritabani_ve_entegrasyonpy) — Hafta 4 (şema, kısıtlar, migration) ve uçtan uca entegrasyon testi.
- [`tests/test_yonlendirme.py`](#teststest_yonlendirmepy) — Hafta 7 ve 10: kural tabanlı yönlendirme, yapay zekâ çıktı doğrulama, hibrit geri dönüş.

---

## `tests/conftest.py`

**Ne işe yarar:** Ortak test düzeneği (fixture'lar).

**İçinde:** Sınıflar: `SabitSaat`, `Veri` · Fonksiyonlar: `saat`, `ayarlar`, `saglayici`, `k`, `v`, `yarin_saat`

**Dosya:** [`tests/conftest.py`](../../tests/conftest.py) · 116 satır

````python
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
````

---

## `tests/test_arayuz_duman.py`

**Ne işe yarar:** Arayüz duman testi (pencere açmadan).

**İçinde:** Fonksiyonlar: `kont`, `_uygulama`, `_giris`, `_gez`, `test_hasta_sayfalari`, `test_giris_ve_kayit_sayfalari`, `test_personel_ve_yonetici_sayfalari`, `test_iptal_penceresi_kurulur`, `_tum_denetimler`, `_bul`, `test_sifremi_unuttum_ekrani_bastan_sona`, `test_sifremi_unuttum_kod_gonderilince_adres_kilitlenir`, `test_randevu_al_doktor_secimi`, `_metinler`, `test_eposta_dogrulama_ekrani_kayittan_girise`, `test_saat_degistirme_modu`, `test_profil_kvkk_ve_tema`, `test_yonetici_doktor_ekler_ve_plan_duzenler`

**Dosya:** [`tests/test_arayuz_duman.py`](../../tests/test_arayuz_duman.py) · 262 satır

````python
"""Arayüz duman testi (pencere açmadan).

Her rolün her sayfası gerçek `Uygulama` kabuğu ve gerçek servislerle kurulur; yalnızca Flet
sayfası (`page`) sahte bir nesnedir. Bir sayfa kurulurken hata verirse (ör. bir denetime
desteklenmeyen parametre vermek) test başarısız olur. Görsel kontrol `tools/ekran_goruntusu.py` ile yapılır.
"""
from __future__ import annotations

from datetime import timedelta
from unittest.mock import MagicMock

import flet as ft
import pytest

from app.data.seed import DEMO_HESAPLAR, doldur, tamamla
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import KonsolSaglayici
from app.services.konteyner import Konteyner
from app.ui.gorunumler.randevu import iptal_penceresi
from app.ui.uygulama import Uygulama
from main import ROTALAR
from tests.conftest import SabitSaat

HASTA_ROTALARI = ["/ana", "/belirti", "/randevu-al", "/randevularim", "/gecmis", "/profil"]
PERSONEL_ROTALARI = ["/ana", "/personel", "/sira", "/gecmis", "/istatistik", "/profil"]
YONETICI_ROTALARI = PERSONEL_ROTALARI + ["/bildirimler", "/doktorlar"]


@pytest.fixture(scope="module")
def kont():
    from app.config import Ayarlar
    a = Ayarlar()
    a.parola_iterasyon = 1_000
    a.ai_etkin = False
    k = Konteyner(a, db=Veritabani(":memory:"), saglayici=KonsolSaglayici(), saat=SabitSaat())
    doldur(k.db, a, hasta_sayisi=5)
    tamamla(k.db, a)
    yield k
    k.kapat()


def _uygulama(kont, genislik=1280):
    page = MagicMock(spec=ft.Page)
    page.width, page.height = genislik, 860
    page.controls = []
    page.add.side_effect = lambda *c: page.controls.extend(c)
    app = Uygulama(page, kont, ROTALAR)
    hatalar: list[str] = []
    app.mesaj = lambda metin, hata=False: hatalar.append(metin) if hata else None
    return app, hatalar


def _giris(app, rol):
    eposta, parola = DEMO_HESAPLAR[rol]
    app.token, _ = app.k.auth.giris(eposta, parola)


def _gez(app, hatalar, rotalar, **parametreler):
    for rota in rotalar:
        app.git(rota, **parametreler.get(rota, {}))
        assert app.rota == rota, f"{rota} açılamadı"
        assert app.aktif_gorunum is not None
    assert hatalar == []


@pytest.mark.parametrize("genislik", [1280, 400])   # masaüstü ve telefon genişliği
def test_hasta_sayfalari(kont, genislik):
    app, hatalar = _uygulama(kont, genislik)
    _giris(app, "hasta")
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    _gez(app, hatalar, HASTA_ROTALARI, **{"/randevu-al": {"bolum_id": kbb.id}})


def test_giris_ve_kayit_sayfalari(kont):
    app, hatalar = _uygulama(kont)
    _gez(app, hatalar, ["/giris", "/kayit", "/sifremi-unuttum"])


def test_personel_ve_yonetici_sayfalari(kont):
    for rol, rotalar in (("personel", PERSONEL_ROTALARI), ("yonetici", YONETICI_ROTALARI)):
        app, hatalar = _uygulama(kont)
        _giris(app, rol)
        _gez(app, hatalar, rotalar, **{"/istatistik": {"sehir_id": 6}} if rol == "yonetici" else {})


def test_iptal_penceresi_kurulur(kont):
    app, _ = _uygulama(kont)
    _giris(app, "hasta")
    hasta = app.aktor()
    r = next(r for r in kont.randevu.randevularim(hasta)
             if r.durum.aktif_mi and r.baslangic > kont.randevu.saat() + timedelta(hours=3))
    iptal_penceresi(app, hasta, r)
    pencere = app.page.show_dialog.call_args.args[0]
    assert isinstance(pencere, ft.AlertDialog) and "iptal" in pencere.title.value.lower()


def _tum_denetimler(kok):
    """Denetim ağacını dolaşır (controls / content / title alanları)."""
    yigin, sonuc = [kok], []
    while yigin:
        c = yigin.pop()
        if isinstance(c, ft.Control):
            sonuc.append(c)
            for alan in ("controls", "content", "title"):
                deger = getattr(c, alan, None)
                yigin.extend(deger if isinstance(deger, list) else [deger] if deger is not None else [])
    return sonuc


def _bul(app, tur, **ozellik):
    return next(c for c in _tum_denetimler(app.page.controls[-1]) if isinstance(c, tur)
                and all(getattr(c, k, None) == v for k, v in ozellik.items()))


def test_sifremi_unuttum_ekrani_bastan_sona(kont):
    """Düğmelere basılarak: kod gönder -> ekrandaki demo kodu -> yeni şifre -> yeni şifreyle giriş."""
    app, hatalar = _uygulama(kont)
    mesajlar: list[str] = []
    app.mesaj = lambda metin, hata=False: (hatalar if hata else mesajlar).append(metin)
    app.git("/sifremi-unuttum", eposta="hasta02@ornek.test")
    _bul(app, ft.FilledButton, content="Kod gönder").on_click(None)
    demo = next(c.value for c in _tum_denetimler(app.page.controls[-1])
                if isinstance(c, ft.Text) and isinstance(c.value, str) and c.value.startswith("Demo modu"))
    kod = demo.rsplit(" ", 1)[-1]
    _bul(app, ft.TextField, label="6 haneli kod").value = kod
    _bul(app, ft.TextField, label="Yeni şifre").value = "Unuttum123"
    _bul(app, ft.TextField, label="Yeni şifre (tekrar)").value = "Unuttum123"
    _bul(app, ft.FilledButton, content="Şifremi yenile").on_click(None)
    assert hatalar == [] and app.rota == "/giris" and "yenilendi" in mesajlar[-1]
    assert kont.auth.giris("hasta02@ornek.test", "Unuttum123")[0]


def test_sifremi_unuttum_kod_gonderilince_adres_kilitlenir(kont):
    """Hata #14: kod bir adrese bağlıdır; gönderimden sonra adres değiştirilemez, 'Adresi değiştir' ile açılır."""
    app, hatalar = _uygulama(kont)
    app.git("/sifremi-unuttum", eposta="hasta03@ornek.test")
    _bul(app, ft.FilledButton, content="Kod gönder").on_click(None)
    eposta = _bul(app, ft.TextField, label="E-posta")
    assert eposta.read_only and hatalar == []
    assert any(isinstance(c, ft.Text) and "Kod gönderilen adres: hasta03@ornek.test" in str(c.value)
               for c in _tum_denetimler(app.page.controls[-1]))
    _bul(app, ft.TextButton, content="Adresi değiştir").on_click(None)
    assert not eposta.read_only
    assert _bul(app, ft.FilledButton, content="Kod gönder")


def test_randevu_al_doktor_secimi(kont):
    """Doktor adımında 'Fark etmez' + ildeki doktorlar kart olarak listelenir; bir doktor seçilince
    yalnızca onun saatleri gösterilir."""
    app, hatalar = _uygulama(kont)
    _giris(app, "hasta")
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    hasta = app.aktor()
    doktorlar = kont.randevu.bolum_doktorlari(kbb.id, hasta.sehir_id)
    assert len(doktorlar) >= 3
    app.git("/randevu-al", bolum_id=kbb.id)
    metinler = [c.value for c in _tum_denetimler(app.page.controls[-1]) if isinstance(c, ft.Text)]
    assert "Doktor seçin" in metinler and "Fark etmez" in metinler
    assert all(d.tam_ad in metinler for d in doktorlar)

    secilen = doktorlar[-1]
    kart = next(c for c in _tum_denetimler(app.page.controls[-1])
                if isinstance(c, ft.Container) and c.on_click and str(c.tooltip or "").startswith(secilen.tam_ad))
    kart.on_click(None)
    saatler = [c for c in _tum_denetimler(app.page.controls[-1]) if isinstance(c, ft.OutlinedButton)
               and str(c.content or "")[:2].isdigit()]
    assert saatler and all(c.tooltip == secilen.tam_ad for c in saatler) and hatalar == []


# ---------------------------------------------------------------- sürüm 1.2 ekranları
def _metinler(app):
    return [str(c.value) for c in _tum_denetimler(app.page.controls[-1]) if isinstance(c, ft.Text)]


def test_eposta_dogrulama_ekrani_kayittan_girise(kont):
    """Kayıt -> doğrulama ekranı (demo kodu) -> Doğrula -> giriş ekranı; doğrulanmamış hesap giremez."""
    app, hatalar = _uygulama(kont)
    mesajlar: list[str] = []
    app.mesaj = lambda metin, hata=False: (hatalar if hata else mesajlar).append(metin)
    eposta = "yeni.kayit@ornek.test"
    kont.auth.kayit_ol(ad="Yeni", soyad="Kayıt", eposta=eposta, parola="Kayit1234", parola_tekrar="Kayit1234",
                       dogum_tarihi="1995-05-05")
    app.git("/giris", eposta=eposta)
    _bul(app, ft.TextField, label="Şifre").value = "Kayit1234"
    _bul(app, ft.FilledButton, content="Giriş Yap").on_click(None)
    assert app.rota == "/eposta-dogrula" and app.token is None
    assert hatalar == ["E-posta adresiniz henüz doğrulanmadı. Adresinize gönderilen kodu girin."]
    hatalar.clear()
    demo = next(m for m in _metinler(app) if m.startswith("Demo modu"))
    _bul(app, ft.TextField, label="6 haneli kod").value = demo.rsplit(" ", 1)[-1]
    _bul(app, ft.FilledButton, content="Doğrula").on_click(None)
    assert hatalar == [] and app.rota == "/giris"
    assert kont.auth.giris(eposta, "Kayit1234")[0]


def test_saat_degistirme_modu(kont):
    """Randevularım > 'Saatini değiştir' -> aynı bölümde yeni saat -> onay -> eski randevu iptal, yenisi aktif."""
    app, hatalar = _uygulama(kont)
    _giris(app, "hasta")
    hasta = app.aktor()
    r = next(r for r in kont.randevu.randevularim(hasta)
             if r.durum.aktif_mi and r.baslangic > kont.randevu.saat() + timedelta(hours=3))
    app.git("/randevularim")
    assert _bul(app, ft.OutlinedButton, content="Saatini değiştir")
    app.git("/randevu-al", tasinan_id=r.id, doktor_id=r.personel_id)
    assert "Saati Değiştir" in " ".join(_metinler(app))
    assert _bul(app, ft.Dropdown, label="Bölüm (poliklinik)").disabled
    saat = next(c for c in _tum_denetimler(app.page.controls[-1]) if isinstance(c, ft.OutlinedButton)
                and str(c.content or "")[:2].isdigit())
    saat.on_click(None)
    pencere = app.page.show_dialog.call_args.args[0]
    assert pencere.title.value == "Randevu saatini değiştir"
    pencere.actions[-1].on_click(None)
    assert hatalar == [] and app.rota == "/randevularim"
    guncel = {x.id: x for x in kont.randevu.randevularim(hasta)}
    assert guncel[r.id].durum.value == "iptal"


def test_profil_kvkk_ve_tema(kont, tmp_path):
    app, hatalar = _uygulama(kont)
    app.tercih_dosyasi = tmp_path / "tercihler.json"
    _giris(app, "hasta")
    app.git("/profil")
    assert "Kişisel verilerim (KVKK)" in _metinler(app)
    # Yanlış şifreyle silme: hata mesajı, oturum açık kalır, hesap silinmez
    _bul(app, ft.TextButton, content="Hesabımı sil").on_click(None)
    pencere = app.page.show_dialog.call_args.args[0]
    sifre, onay = pencere.content.controls[1], pencere.content.controls[2]
    sil = pencere.actions[-1]
    assert sil.disabled
    sifre.value, onay.value = "Yanlis999", True
    sil.on_click(None)
    assert hatalar and "Şifre hatalı" in hatalar[-1] and app.token and app.aktor()
    # Koyu tema anahtarı tercihi dosyaya yazar
    hatalar.clear()
    assert not app.koyu_tema
    _bul(app, ft.Switch, label="Koyu tema").on_change(None)
    assert app.koyu_tema and app.tercih_dosyasi.exists() and app.rota == "/profil"
    app.tema_degistir()
    assert not app.koyu_tema


def test_yonetici_doktor_ekler_ve_plan_duzenler(kont):
    app, hatalar = _uygulama(kont)
    mesajlar: list[str] = []
    app.mesaj = lambda metin, hata=False: (hatalar if hata else mesajlar).append(metin)
    _giris(app, "yonetici")
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    app.git("/doktorlar", sehir_id=6, bolum_id=kbb.id, yeni=True)
    _bul(app, ft.TextField, label="Ad").value = "Deniz"
    _bul(app, ft.TextField, label="Soyad").value = "Arayüz"
    _bul(app, ft.TextField, label="E-posta").value = "dr.arayuz@ornek.test"
    _bul(app, ft.TextField, label="Geçici şifre").value = "Gecici123"
    _bul(app, ft.FilledButton, content="Doktoru ekle").on_click(None)
    assert hatalar == [], hatalar
    yeni = next(d for d in kont.randevu.bolum_doktorlari(kbb.id, 6) if d.eposta == "dr.arayuz@ornek.test")
    assert "Deniz Arayüz" in " ".join(_metinler(app))

    app.git("/doktorlar", sehir_id=6, bolum_id=kbb.id, duzenlenen=yeni.personel_id)
    _bul(app, ft.Checkbox, label="Cmt").value = True
    _bul(app, ft.FilledButton, content="Planı kaydet").on_click(None)
    assert hatalar == [] and {p.haftanin_gunu for p in kont.personel_yonetimi.plan(yeni.personel_id)} == {0, 1, 2, 3, 4, 5}
````

---

## `tests/test_bildirim.py`

**Ne işe yarar:** Hafta 9: bildirim kuyruğu, hatırlatma zamanlaması, yeniden deneme, HTTP SMS sağlayıcısı.

**İçinde:** Sınıflar: `HataliSaglayici`, `SahteSmsSunucusu` · Fonksiyonlar: `bildirimler`, `test_randevu_olusunca_onay_ve_24_saat_once_hatirlatma`, `test_yakin_randevuda_2_saat_once_hatirlatma`, `test_cok_yakin_randevuda_hatirlatma_yok`, `test_iptalde_bekleyen_hatirlatma_iptal_olur_iptal_bildirimi_eklenir`, `test_zamani_gelen_gonderilir_gelmeyen_bekler`, `test_gecici_hatada_ustel_geri_cekilme_ile_yeniden_dener`, `test_max_deneme_sonrasi_basarisiz`, `test_kalici_hatada_hemen_basarisiz`, `test_rate_limit_retry_after_kullanilir`, `test_beklenmeyen_hata_zamanlayiciyi_durdurmaz`, `sms_sunucusu`, `test_sms_basarili_istek_ve_yanit_ayristirma`, `test_sms_hata_kodlari`, `test_sms_zaman_asimi`, `test_sms_sunucuya_ulasilamiyor`, `test_anahtar_yoksa_konsola_duser`

**Dosya:** [`tests/test_bildirim.py`](../../tests/test_bildirim.py) · 181 satır

````python
"""Hafta 9: bildirim kuyruğu, hatırlatma zamanlaması, yeniden deneme, HTTP SMS sağlayıcısı."""
import json
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.core.hatalar import DisServisHatasi
from app.integrations.bildirim_saglayicilar import (BildirimSaglayici, HttpSmsSaglayici, KonsolSaglayici,
                                                    saglayici_olustur)
from app.models import BildirimDurumu, BildirimTuru
from tests.conftest import yarin_saat


def bildirimler(k, randevu_id):
    return k.bildirim.randevu_bildirimleri(randevu_id)


def test_randevu_olusunca_onay_ve_24_saat_once_hatirlatma(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    b = {x.tur: x for x in bildirimler(k, r.id)}
    assert b[BildirimTuru.ONAY].planlanan_zaman == saat()
    assert b[BildirimTuru.HATIRLATMA].planlanan_zaman == r.baslangic - timedelta(hours=24)
    assert "Can" in b[BildirimTuru.ONAY].mesaj and "Kardiyoloji" not in b[BildirimTuru.ONAY].mesaj  # KVKK


def test_yakin_randevuda_2_saat_once_hatirlatma(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 11, 0))
    hat = [x for x in bildirimler(k, r.id) if x.tur is BildirimTuru.HATIRLATMA]
    assert hat[0].planlanan_zaman == datetime(2026, 12, 7, 9, 0)


def test_cok_yakin_randevuda_hatirlatma_yok(k, v, saat):
    saat.an = datetime(2026, 12, 7, 9, 30)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 7, 11, 0))
    assert [x.tur for x in bildirimler(k, r.id)] == [BildirimTuru.ONAY]


def test_iptalde_bekleyen_hatirlatma_iptal_olur_iptal_bildirimi_eklenir(k, v, saat):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    k.randevu.iptal_et(v.hasta1, r.id)
    durumlar = {x.tur: x.durum for x in bildirimler(k, r.id)}
    assert durumlar[BildirimTuru.HATIRLATMA] is BildirimDurumu.IPTAL
    assert durumlar[BildirimTuru.IPTAL] is BildirimDurumu.BEKLIYOR


def test_zamani_gelen_gonderilir_gelmeyen_bekler(k, v, saat, saglayici):
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    assert k.bildirim.bekleyenleri_isle()["gonderildi"] == 1      # yalnızca onay
    saat.an = r.baslangic - timedelta(hours=24)
    assert k.bildirim.bekleyenleri_isle()["gonderildi"] == 1      # şimdi hatırlatma
    assert len(saglayici.gonderilenler) == 2
    assert all(x.durum is BildirimDurumu.GONDERILDI and x.dis_kimlik for x in bildirimler(k, r.id))


class HataliSaglayici(BildirimSaglayici):
    kanal = "konsol"

    def __init__(self, hatalar):
        self.hatalar = list(hatalar)

    def gonder(self, alici, konu, mesaj):
        if self.hatalar:
            raise self.hatalar.pop(0)
        return "tamam-1"


def test_gecici_hatada_ustel_geri_cekilme_ile_yeniden_dener(k, v, saat):
    k.bildirim.saglayici = HataliSaglayici([DisServisHatasi("ağ hatası"), DisServisHatasi("ağ hatası")])
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    assert k.bildirim.bekleyenleri_isle()["yeniden"] == 1
    onay = next(x for x in bildirimler(k, r.id) if x.tur is BildirimTuru.ONAY)
    assert onay.deneme_sayisi == 1 and onay.planlanan_zaman == saat() + timedelta(minutes=1)
    saat.ilerle(minutes=1)
    k.bildirim.bekleyenleri_isle()
    onay = next(x for x in bildirimler(k, r.id) if x.tur is BildirimTuru.ONAY)
    assert onay.planlanan_zaman == saat() + timedelta(minutes=2)   # 1 -> 2 dk
    saat.ilerle(minutes=2)
    assert k.bildirim.bekleyenleri_isle()["gonderildi"] == 1


def test_max_deneme_sonrasi_basarisiz(k, v, saat):
    k.bildirim.saglayici = HataliSaglayici([DisServisHatasi("x")] * 5)
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    for _ in range(3):
        k.bildirim.bekleyenleri_isle()
        saat.ilerle(minutes=10)
    onay = next(x for x in bildirimler(k, r.id) if x.tur is BildirimTuru.ONAY)
    assert onay.durum is BildirimDurumu.BASARISIZ and onay.deneme_sayisi == 3 and onay.son_hata == "x"


def test_kalici_hatada_hemen_basarisiz(k, v, saat):
    k.bildirim.saglayici = HataliSaglayici([DisServisHatasi("anahtar geçersiz", tekrar_denenebilir=False)])
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    assert k.bildirim.bekleyenleri_isle()["basarisiz"] == 1


def test_rate_limit_retry_after_kullanilir(k, v, saat):
    k.bildirim.saglayici = HataliSaglayici([DisServisHatasi("429", True, bekle_sn=30)])
    r = k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    k.bildirim.bekleyenleri_isle()
    onay = next(x for x in bildirimler(k, r.id) if x.tur is BildirimTuru.ONAY)
    assert onay.planlanan_zaman == saat() + timedelta(seconds=30)


def test_beklenmeyen_hata_zamanlayiciyi_durdurmaz(k, v, saat):
    k.bildirim.saglayici = HataliSaglayici([RuntimeError("bug")])
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=yarin_saat(saat, 10))
    assert k.bildirim.bekleyenleri_isle()["basarisiz"] == 1


# --- HTTP SMS sağlayıcısı: yerel sahte sunucuya karşı gerçek HTTP istekleri ----------------
class SahteSmsSunucusu(BaseHTTPRequestHandler):
    yanit = (200, {"id": "msg-42"}, {})
    son_istek: dict = {}

    def do_POST(self):
        govde = self.rfile.read(int(self.headers["Content-Length"]))
        SahteSmsSunucusu.son_istek = {"govde": json.loads(govde), "yetki": self.headers["Authorization"]}
        kod, veri, basliklar = SahteSmsSunucusu.yanit
        if kod == "yavas":
            import time
            time.sleep(1.5)
            kod = 200
        self.send_response(kod)
        for a, d in basliklar.items():
            self.send_header(a, d)
        self.end_headers()
        self.wfile.write(json.dumps(veri).encode())

    def log_message(self, *a):
        pass


@pytest.fixture
def sms_sunucusu():
    sunucu = HTTPServer(("127.0.0.1", 0), SahteSmsSunucusu)
    t = threading.Thread(target=sunucu.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{sunucu.server_port}/sms"
    sunucu.shutdown()


def test_sms_basarili_istek_ve_yanit_ayristirma(sms_sunucusu):
    SahteSmsSunucusu.yanit = (200, {"id": "msg-42"}, {})
    s = HttpSmsSaglayici(url=sms_sunucusu, api_anahtari="test-anahtar")
    assert s.gonder("+905550000001", "Konu", "Merhaba") == "msg-42"
    assert SahteSmsSunucusu.son_istek["yetki"] == "Bearer test-anahtar"
    assert SahteSmsSunucusu.son_istek["govde"] == {"to": "+905550000001", "from": "HASTANE", "text": "Merhaba"}


@pytest.mark.parametrize("yanit,tekrar,bekle", [
    ((429, {}, {"Retry-After": "12"}), True, 12.0),
    ((401, {}, {}), False, None),
    ((400, {}, {}), False, None),
    ((503, {}, {}), True, None),
])
def test_sms_hata_kodlari(sms_sunucusu, yanit, tekrar, bekle):
    SahteSmsSunucusu.yanit = yanit
    with pytest.raises(DisServisHatasi) as e:
        HttpSmsSaglayici(url=sms_sunucusu, api_anahtari="x").gonder("+90", "k", "m")
    assert e.value.tekrar_denenebilir is tekrar and e.value.bekle_sn == bekle


def test_sms_zaman_asimi(sms_sunucusu):
    SahteSmsSunucusu.yanit = ("yavas", {"id": "1"}, {})
    with pytest.raises(DisServisHatasi, match="zaman aşımı") as e:
        HttpSmsSaglayici(url=sms_sunucusu, api_anahtari="x", zaman_asimi_sn=0.3).gonder("+90", "k", "m")
    assert e.value.tekrar_denenebilir


def test_sms_sunucuya_ulasilamiyor():
    with pytest.raises(DisServisHatasi, match="bağlanılamadı"):
        HttpSmsSaglayici(url="http://127.0.0.1:9/yok", api_anahtari="x", zaman_asimi_sn=1).gonder("+90", "k", "m")


def test_anahtar_yoksa_konsola_duser(monkeypatch):
    monkeypatch.delenv("SMS_API_URL", raising=False)
    monkeypatch.delenv("SMS_API_KEY", raising=False)
    assert isinstance(saglayici_olustur("sms"), KonsolSaglayici)
````

---

## `tests/test_gecmis_istatistik.py`

**Ne işe yarar:** Hafta 11-12: hasta geçmişi erişim/filtreleme, istatistik hesapları, sıra panosu, CSV.

**İçinde:** Fonksiyonlar: `dolu`, `test_G1_hasta_kendi_gecmisini_gorur_baskasini_goremez`, `test_G2_personel_yalnizca_kendi_bolumu_ile_ilgili_kayitlari_gorur`, `test_G2_bolumunde_kaydi_olmayan_hastayi_goremez`, `test_G3_yonetici_tumunu_gorur`, `test_hasta_listesine_erisemez`, `test_hasta_personel_notunu_gormez`, `test_gecmis_filtreleri`, `test_gecmis_yeniden_eskiye_sirali_ve_durum_gecmisi_icerir`, `test_gecersiz_filtre`, `test_oran_sifira_bolme`, `test_rapor_hesaplari`, `test_guncellenmemis_gecmis_randevu_sayilir`, `test_personel_yalnizca_kendi_bolumu_istatistigi`, `test_hasta_istatistik_goremez`, `test_rapor_tarih_dogrulama`, `test_sira_panosu`, `test_sira_bekleme_suresi_tahmini`, `test_csv_disa_aktarma`

**Dosya:** [`tests/test_gecmis_istatistik.py`](../../tests/test_gecmis_istatistik.py) · 167 satır

````python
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
````

---

## `tests/test_guvenlik_ve_auth.py`

**Ne işe yarar:** Hafta 5: parola hash, giriş, kilitleme, oturum yönetimi, rol kontrolü.

**İçinde:** Fonksiyonlar: `test_hash_bicimi_ve_dogrulama`, `test_ayni_parola_farkli_tuz_farkli_hash`, `test_bozuk_hash_dogrulanmaz`, `test_yeniden_hashlenmeli`, `test_token_ozeti_sabit_ve_tek_yonlu`, `test_kayit_parolayi_duz_metin_saklamaz`, `test_kayit_dogrulama`, `test_ayni_eposta_buyuk_kucuk_harf_farki_ile_tekrar_kayit_olamaz`, `test_basarili_giris_token_dondurur`, `test_dusuk_turlu_hash_basarili_giriste_guncel_ture_yukseltilir`, `test_yanlis_parola_ve_olmayan_hesap_ayni_mesaji_verir`, `test_bes_hatali_denemede_hesap_kilitlenir_ve_sure_sonunda_acilir`, `test_basarili_giris_sayaci_sifirlar`, `test_bosta_kalan_oturum_kapanir`, `test_mutlak_oturum_suresi_dolar`, `test_cikis_tokeni_gecersiz_kilar`, `test_sahte_token_reddedilir`, `test_parola_degisince_eski_oturumlar_kapanir`, `test_hasta_personel_hesabi_acamaz`, `test_yonetici_personel_hesabi_acabilir`, `test_giris_yapmamis_aktor_reddedilir`

**Dosya:** [`tests/test_guvenlik_ve_auth.py`](../../tests/test_guvenlik_ve_auth.py) · 199 satır

````python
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
````

---

## `tests/test_parola_sifirlama.py`

**Ne işe yarar:** Şifremi unuttum (S1–S5) ve şifre değiştirme.

**İçinde:** Fonksiyonlar: `_kod`, `test_kod_gonderilir_ve_sifre_yenilenir`, `test_S1_kayitsiz_adres_icin_ayni_yanit_ve_kod_ise_yaramaz`, `test_S2_kod_duz_metin_saklanmaz`, `test_S3_kodun_suresi_dolar`, `test_S3_yeni_kod_istenince_eskisi_gecersiz`, `test_S4_hatali_deneme_siniri_ve_sayac_kalici`, `test_S4_yeni_kod_icin_bekleme_suresi`, `test_yeni_sifre_kurali_kod_harcanmadan_denetlenir`, `test_S5_oturumlar_kapanir_ve_kilit_kalkar`, `test_kod_kullanildiktan_sonra_tekrar_kullanilamaz`, `test_sms_kanalinda_kod_telefona_gider_ve_ekranda_gosterilmez`, `test_sifre_degistirme_tekrar_ve_ayni_sifre_kontrolu`, `test_noktali_yazim_hatasi_adres_reddedilir`, `test_gecerli_adresler_kabul_edilir`, `test_gecersiz_kod_mesaji_adresi_hatirlatir`

**Dosya:** [`tests/test_parola_sifirlama.py`](../../tests/test_parola_sifirlama.py) · 153 satır

````python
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
````

---

## `tests/test_randevu.py`

**Ne işe yarar:** Hafta 6: slot modeli, çakışma kontrolü, durum makinesi, sahiplik (K1-K9).

**İçinde:** Fonksiyonlar: `test_slot_uretimi`, `test_slot_suresi_bolunmuyorsa_artan_sure_kullanilmaz`, `test_durum_makinesi`, `test_musait_slotlar_dolu_slotu_isaretler`, `test_gecmis_slotlar_listelenmez`, `test_hafta_sonu_plan_yok`, `test_ilk_musait_slot`, `test_randevu_alma_ve_gecmis_kaydi`, `test_K1_plan_disi_saat_reddedilir`, `test_K2_gecmis_ve_cok_ileri_tarih`, `test_K3_ayni_slot_iki_hastaya_verilemez`, `test_K3_veritabani_unique_indeksi_son_savunma_hatti`, `test_K3_iptal_edilen_slot_yeniden_alinabilir`, `test_K4_hasta_ayni_saatte_iki_randevu_alamaz`, `test_K5_ayni_gun_ayni_bolum_tek_randevu`, `test_K6_aktif_randevu_limiti`, `test_K7_hasta_son_iki_saatte_iptal_edemez_personel_edebilir`, `test_K8_gecersiz_gecis_reddedilir_gecerli_akis_kaydedilir`, `test_gelecek_gunun_randevusu_geldi_isaretlenemez`, `test_K9_hasta_baskasinin_randevusunu_goremez_iptal_edemez`, `test_K9_hasta_baskasi_adina_randevu_alamaz`, `test_K9_personel_baska_bolumu_yonetemez`, `test_hasta_durum_degistiremez`, `test_personel_kendi_bolumune_hasta_adina_randevu_verir`

**Dosya:** [`tests/test_randevu.py`](../../tests/test_randevu.py) · 203 satır

````python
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
````

---

## `tests/test_sehir_ve_poliklinik.py`

**Ne işe yarar:** Sürüm 1.1: il / hastane, genişletilmiş poliklinik listesi, hastanın iptal nedeni.

**İçinde:** Fonksiyonlar: `tam`, `_kullanici`, `test_81_il_ve_her_ilde_bir_hastane`, `test_her_ilde_her_poliklinikte_doktor_var`, `test_tamamla_tekrar_calistirilabilir`, `test_tamamla_bos_veritabanina_dokunmaz`, `test_bolumler_turkce_alfabe_sirasinda`, `test_turkce_siralama_anahtari`, `test_bolum_doktorlari_ile_gore_suzulur`, `test_ilk_musait_slot_yalnizca_secilen_ilde_aranir`, `test_istatistik_il_filtresi`, `test_doktor_istatistigi_kendi_iliyle_sinirli`, `test_kayitta_il_secilir_ve_sonra_degistirilebilir`, `test_il_secimi_yalnizca_hastaya_acik`, `test_ornek_hastalarin_ili_ankara`, `test_yeni_poliklinik_yonlendirmesi`, `test_disari_kelimesi_dis_belirtisi_sayilmaz`, `test_hastanin_sectigi_iptal_nedeni_kaydedilir`, `test_istatistik_varsayilan_ili_en_yogun_il`, `test_her_ilde_her_poliklinikte_secilebilir_doktorlar_var`

**Dosya:** [`tests/test_sehir_ve_poliklinik.py`](../../tests/test_sehir_ve_poliklinik.py) · 206 satır

````python
"""Sürüm 1.1: il / hastane, genişletilmiş poliklinik listesi, hastanın iptal nedeni."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.config import Ayarlar
from app.core.hatalar import DogrulamaHatasi, YetkisizErisimHatasi
from app.core.metin import turkce_sirala_anahtari
from app.data.repositories import KullaniciRepository
from app.data.seed import BOLUMLER, VARSAYILAN_SEHIR, doldur, tamamla
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import KonsolSaglayici
from app.models import RandevuDurumu
from app.services.konteyner import Konteyner
from tests.conftest import SabitSaat

IZMIR, VAN = 35, 65


@pytest.fixture(scope="module")
def tam():
    """Örnek veriyle doldurulmuş ve tamamlanmış veritabanı (modül boyunca bir kez kurulur)."""
    a = Ayarlar()
    a.parola_iterasyon = 1_000
    a.ai_etkin = False
    saat = SabitSaat()
    kont = Konteyner(a, db=Veritabani(":memory:"), saglayici=KonsolSaglayici(), saat=saat)
    doldur(kont.db, a, simdi=saat(), hasta_sayisi=5)
    ozet = tamamla(kont.db, a)
    yield kont, ozet
    kont.kapat()


def _kullanici(kont, eposta):
    with kont.db.islem(yazma=False) as bag:
        return KullaniciRepository(bag).eposta_ile(eposta)


# --- Veri ------------------------------------------------------------------------
def test_81_il_ve_her_ilde_bir_hastane(tam):
    kont, ozet = tam
    sehirler = kont.randevu.sehirler()
    assert len(sehirler) == 81 and ozet["hastane"] == 81
    assert {s.id: s.ad for s in sehirler}[34] == "İstanbul"          # id = plaka kodu


def test_her_ilde_her_poliklinikte_doktor_var(tam):
    kont, _ = tam
    bolumler = kont.randevu.bolumler()
    assert len(bolumler) == len(BOLUMLER) >= 30
    with kont.db.islem(yazma=False) as bag:
        eksik = bag.execute("SELECT COUNT(*) FROM hastane h CROSS JOIN bolum b WHERE NOT EXISTS"
                            " (SELECT 1 FROM personel p WHERE p.hastane_id = h.id AND p.bolum_id = b.id)").fetchone()[0]
        hastanesiz = bag.execute("SELECT COUNT(*) FROM personel WHERE hastane_id IS NULL").fetchone()[0]
    assert eksik == 0 and hastanesiz == 0


def test_tamamla_tekrar_calistirilabilir(tam):
    kont, _ = tam
    assert tamamla(kont.db, kont.ayarlar) == {"bolum": 0, "belirti": 0, "hastane": 0, "doktor": 0}


def test_tamamla_bos_veritabanina_dokunmaz(k):
    assert tamamla(k.db, k.ayarlar) == {"atlandi": 1}


def test_bolumler_turkce_alfabe_sirasinda(tam):
    kont, _ = tam
    adlar = [b.ad for b in kont.randevu.bolumler()]
    assert adlar == sorted(adlar, key=turkce_sirala_anahtari)
    # SQLite bayt sırasında Ç ve Ü en sona düşüyordu
    assert adlar.index("Çocuk Sağlığı ve Hastalıkları") < adlar.index("Dahiliye (İç Hastalıkları)")
    assert adlar[-1] == "Üroloji"


def test_turkce_siralama_anahtari():
    assert sorted(["Üroloji", "Çorum", "Ceyhan", "İzmir", "Isparta", "Ordu", "Ödemiş"], key=turkce_sirala_anahtari) == \
        ["Ceyhan", "Çorum", "Isparta", "İzmir", "Ordu", "Ödemiş", "Üroloji"]


# --- İl filtresi -------------------------------------------------------------------
def test_bolum_doktorlari_ile_gore_suzulur(tam):
    kont, _ = tam
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    izmir = kont.randevu.bolum_doktorlari(kbb.id, IZMIR)
    assert len(izmir) >= 1 and {d.hastane_adi for d in izmir} == {"İzmir Devlet Hastanesi"}
    assert len(kont.randevu.bolum_doktorlari(kbb.id)) > 81          # il verilmezse tüm ülke


def test_ilk_musait_slot_yalnizca_secilen_ilde_aranir(tam):
    kont, _ = tam
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    slot = kont.randevu.ilk_musait_slot(kbb.id, sehir_id=VAN)
    van_doktorlari = {d.personel_id for d in kont.randevu.bolum_doktorlari(kbb.id, VAN)}
    assert slot is not None and slot.personel_id in van_doktorlari


def test_istatistik_il_filtresi(tam):
    kont, _ = tam
    yon = _kullanici(kont, "yonetici@ornek.test")
    bas, bit = date(2026, 11, 8), date(2026, 12, 7)
    tum = kont.istatistik.rapor(yon, bas, bit)
    ankara = kont.istatistik.rapor(yon, bas, bit, sehir_id=VARSAYILAN_SEHIR)
    izmir = kont.istatistik.rapor(yon, bas, bit, sehir_id=IZMIR)
    assert tum.toplam == ankara.toplam > 0 and izmir.toplam == 0      # örnek randevular Ankara'da
    assert sum(b.kapasite for b in ankara.bolumler) < sum(b.kapasite for b in tum.bolumler)


def test_doktor_istatistigi_kendi_iliyle_sinirli(tam):
    kont, _ = tam
    doktor = _kullanici(kont, "doktor@ornek.test")
    r = kont.istatistik.rapor(doktor, date(2026, 11, 8), date(2026, 12, 7), sehir_id=IZMIR)  # parametre yok sayılır
    assert r.toplam > 0 and {b.bolum for b in r.bolumler} == {"Kardiyoloji"}


# --- Hasta ili -------------------------------------------------------------------
def test_kayitta_il_secilir_ve_sonra_degistirilebilir(tam):
    kont, _ = tam
    h = kont.auth.kayit_ol(eposta="il@ornek.test", parola="Parola123", parola_tekrar="Parola123", ad="İl",
                           soyad="Deneme", dogum_tarihi="1990-01-01", sehir_id=IZMIR)
    assert _kullanici(kont, "il@ornek.test").sehir_adi == "İzmir"
    kont.auth.sehir_sec(_kullanici(kont, "il@ornek.test"), VAN)
    assert _kullanici(kont, "il@ornek.test").sehir_id == VAN
    with pytest.raises(DogrulamaHatasi):
        kont.auth.sehir_sec(h, 99)
    with pytest.raises(DogrulamaHatasi):
        kont.auth.kayit_ol(eposta="il2@ornek.test", parola="Parola123", parola_tekrar="Parola123", ad="A",
                           soyad="B", dogum_tarihi="1990-01-01", sehir_id=999)


def test_il_secimi_yalnizca_hastaya_acik(tam):
    kont, _ = tam
    with pytest.raises(YetkisizErisimHatasi):
        kont.auth.sehir_sec(_kullanici(kont, "doktor@ornek.test"), IZMIR)


def test_ornek_hastalarin_ili_ankara(tam):
    kont, _ = tam
    assert _kullanici(kont, "hasta@ornek.test").sehir_adi == "Ankara"


# --- Yeni poliklinikler için yönlendirme -------------------------------------------
@pytest.mark.parametrize("metin,bolum", [
    ("Dişim çok ağrıyor, diş etim şişti", "Ağız ve Diş Sağlığı"),
    ("Hamileyim, kontrol olmak istiyorum", "Kadın Hastalıkları ve Doğum"),
    ("Şekerim yüksek çıktı, çok su içiyorum", "Endokrinoloji ve Metabolizma"),
    ("Midem ekşiyor, reflü var", "Gastroenteroloji"),
    ("Eklemlerim şişiyor, sabah tutukluğu oluyor", "Romatoloji"),
    ("Kasık fıtığı var", "Genel Cerrahi"),
    ("Bacağımda varis var", "Kalp ve Damar Cerrahisi"),
    ("Boğazım ağrıyor, ateşim var", "Kulak Burun Boğaz"),                    # eski kurallar bozulmadı
])
def test_yeni_poliklinik_yonlendirmesi(tam, metin, bolum):
    kont, _ = tam
    _, oneri = kont.belirti.degerlendir(_kullanici(kont, "hasta@ornek.test"), metin=metin)
    assert oneri.bolum_adi == bolum


def test_disari_kelimesi_dis_belirtisi_sayilmaz(tam):
    """'diş' tek başına anahtar kelime olsaydı 'dışarı' da eşleşirdi (kelime başı eşleşmesi)."""
    kont, _ = tam
    _, oneri = kont.belirti.degerlendir(_kullanici(kont, "hasta@ornek.test"), metin="Dışarı çıkınca başım ağrıyor")
    assert oneri.bolum_adi != "Ağız ve Diş Sağlığı"


# --- İptal nedeni -------------------------------------------------------------------
def test_hastanin_sectigi_iptal_nedeni_kaydedilir(tam):
    kont, _ = tam
    hasta = _kullanici(kont, "hasta@ornek.test")
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    ilk = kont.randevu.ilk_musait_slot(kbb.id, sehir_id=IZMIR)
    # Ertesi gün ya da sonrasının bir saati: son 2 saat içindeki randevuyu hasta iptal edemez (K7).
    # Doktorlar her gün çalışmadığı için doktorun bir sonraki çalışma günü aranır.
    slot = next(s for i in range(1, 8)
                for s in kont.randevu.musait_slotlar(ilk.personel_id, ilk.baslangic.date() + timedelta(days=i)))
    r = kont.randevu.randevu_al(hasta, personel_id=slot.personel_id, baslangic=slot.baslangic)
    assert r.hastane_adi == "İzmir Devlet Hastanesi"
    iptal = kont.randevu.iptal_et(hasta, r.id, "Başka bir gün randevu alacağım")
    assert iptal.durum is RandevuDurumu.IPTAL and iptal.iptal_nedeni == "Başka bir gün randevu alacağım"


def test_istatistik_varsayilan_ili_en_yogun_il(tam):
    kont, _ = tam
    yon = _kullanici(kont, "yonetici@ornek.test")
    assert kont.istatistik.en_yogun_sehir(yon, date(2026, 11, 8), date(2026, 12, 7)) == VARSAYILAN_SEHIR
    assert kont.istatistik.en_yogun_sehir(yon, date(2020, 1, 1), date(2020, 1, 2)) is None   # randevu yoksa
    with pytest.raises(YetkisizErisimHatasi):
        kont.istatistik.en_yogun_sehir(_kullanici(kont, "hasta@ornek.test"), date(2026, 11, 8), date(2026, 12, 7))


# --- Doktor seçimi ----------------------------------------------------------------
def test_her_ilde_her_poliklinikte_secilebilir_doktorlar_var(tam):
    """Hasta doktor seçebilsin diye her il x bölümde en az BOLUM_DOKTOR_SAYISI doktor; adları ayrı, planları farklı."""
    from app.data.seed import BOLUM_DOKTOR_SAYISI
    kont, _ = tam
    with kont.db.islem(yazma=False) as bag:
        az = bag.execute("SELECT COUNT(*) FROM (SELECT hastane_id, bolum_id FROM personel GROUP BY 1, 2"
                         " HAVING COUNT(*) < ?)", (BOLUM_DOKTOR_SAYISI,)).fetchone()[0]
    assert az == 0
    kbb = next(b for b in kont.randevu.bolumler() if b.kod == "KBB")
    van = kont.randevu.bolum_doktorlari(kbb.id, VAN)
    assert len({d.tam_ad for d in van}) == len(van) >= BOLUM_DOKTOR_SAYISI
    planlar = {tuple((p.haftanin_gunu, p.baslangic) for p in kont.randevu.calisma_plani(d.personel_id)) for d in van}
    assert len(planlar) == len(van)                                  # her doktorun takvimi farklı
````

---

## `tests/test_surum_1_2.py`

**Ne işe yarar:** Sürüm 1.2: e-posta doğrulama, resmi tatiller, saat değiştirme, bekleme listesi, KVKK, doktor yönetimi.

**İçinde:** Fonksiyonlar: `_kullanici`, `_ankaraya_bagla`, `test_yeni_hesap_dogrulanmadan_giris_yapamaz`, `test_dogrulama_kodu_ozet_olarak_saklanir_ve_deneme_siniri`, `test_yeni_kod_icin_bekleme_ve_eski_kod_gecersiz`, `test_kayitsiz_ya_da_dogrulanmis_adres_icin_ayni_mesaj`, `test_dogrulanmamis_hesap_24_saat_sonra_yeniden_kayda_yer_acar`, `test_sifre_yenileme_epostayi_dogrular`, `test_tatil_takvimi`, `test_resmi_tatilde_randevu_verilmez`, `test_randevu_saati_ve_doktoru_degistirilir`, `test_tasima_basarisizsa_eski_randevu_kalir`, `test_tasima_kurallari`, `test_iptal_edilen_saat_siradaki_hastaya_bildirilir`, `test_acilan_saati_baskasi_alirsa_hasta_siraya_doner`, `test_doktor_tercihi_olan_hastaya_baska_doktorun_saati_bildirilmez`, `test_tasima_da_bekleme_listesine_yer_acar`, `test_listeden_cikilir`, `test_verilerimi_indir`, `test_veri_pdf_varsayilan_olarak_masaustune_yazilir`, `test_veri_pdf_yazi_tipi_yoksa_da_uretilir`, `test_hesap_silme_anonimlestirir`, `test_yakin_randevusu_olan_hesap_silinemez`, `test_yonetici_doktor_ekler_ve_takvimi_acilir`, `test_gecersiz_plan_reddedilir_ve_doktor_eklenmez`, `test_yalnizca_yonetici_doktor_yonetir`, `test_plan_degisikligi_ve_pasif_yapma_gelecek_randevuyu_korur`

**Dosya:** [`tests/test_surum_1_2.py`](../../tests/test_surum_1_2.py) · 325 satır

````python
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
````

---

## `tests/test_veritabani_ve_entegrasyon.py`

**Ne işe yarar:** Hafta 4 (şema, kısıtlar, migration) ve uçtan uca entegrasyon testi.

**İçinde:** Fonksiyonlar: `test_migrationlar_sirali_ve_tekrar_calistirilabilir`, `test_yabanci_anahtar_kisiti_calisir`, `test_restrict_bolum_personeli_varken_silinemez`, `test_cascade_hasta_silinince_randevulari_silinir`, `test_check_kisitlari`, `test_islem_hata_olursa_geri_alinir`, `test_ornek_veri_kvkk_uyumlu_ve_tutarli`, `test_uctan_uca_hasta_akisi`

**Dosya:** [`tests/test_veritabani_ve_entegrasyon.py`](../../tests/test_veritabani_ve_entegrasyon.py) · 120 satır

````python
"""Hafta 4 (şema, kısıtlar, migration) ve uçtan uca entegrasyon testi."""
import sqlite3
from datetime import datetime, timedelta

import pytest

from app.config import Ayarlar
from app.core.hatalar import KimlikDogrulamaHatasi
from app.data.migrator import Migrator
from app.data.seed import DEMO_HESAPLAR, doldur
from app.data.veritabani import Veritabani
from app.models import BildirimDurumu, RandevuDurumu
from app.services.konteyner import Konteyner
from tests.conftest import SabitSaat


def test_migrationlar_sirali_ve_tekrar_calistirilabilir(k):
    m = Migrator(k.db)
    assert m.mevcut_surum() == 9
    assert m.guncelle() == []                       # ikinci çalıştırma hiçbir şey yapmaz
    assert k.uygulanan_migrationlar[0] == "001_cekirdek_sema.sql"


def test_yabanci_anahtar_kisiti_calisir(k, v):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        with k.db.islem() as bag:
            bag.execute("INSERT INTO randevu (hasta_id, personel_id, bolum_id, baslangic, bitis)"
                        " VALUES (9999, 1, 1, '2026-12-08 09:00', '2026-12-08 09:20')")


def test_restrict_bolum_personeli_varken_silinemez(k, v):
    with pytest.raises(sqlite3.IntegrityError):
        with k.db.islem() as bag:
            bag.execute("DELETE FROM bolum WHERE id = ?", (v.kardiyo.id,))


def test_cascade_hasta_silinince_randevulari_silinir(k, v, saat):
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 8, 9, 0))
    with k.db.islem() as bag:
        bag.execute("DELETE FROM kullanici WHERE id = ?", (v.hasta1.id,))
        assert bag.execute("SELECT COUNT(*) FROM randevu").fetchone()[0] == 0


@pytest.mark.parametrize("sql", [
    "UPDATE randevu SET durum = 'silindi'",
    "UPDATE randevu SET bitis = baslangic",
    "INSERT INTO kullanici (eposta, parola_hash, rol, ad, soyad) VALUES ('a@b.c', 'x', 'admin', 'A', 'B')",
    "INSERT INTO belirti_kaydi (hasta_id, siddet, sure_gun, yontem, guven) VALUES (1, 11, 1, 'kural', 0.5)",
])
def test_check_kisitlari(k, v, saat, sql):
    k.randevu.randevu_al(v.hasta1, personel_id=v.dr_kalp.personel_id, baslangic=datetime(2026, 12, 8, 9, 0))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        with k.db.islem() as bag:
            bag.execute(sql)


def test_islem_hata_olursa_geri_alinir(k, v):
    with pytest.raises(RuntimeError):
        with k.db.islem() as bag:
            bag.execute("UPDATE bolum SET ad = 'Değişti' WHERE id = ?", (v.kardiyo.id,))
            raise RuntimeError("yarıda kaldı")
    with k.db.islem(yazma=False) as bag:
        assert bag.execute("SELECT ad FROM bolum WHERE id = ?", (v.kardiyo.id,)).fetchone()[0] == "Kardiyoloji"


def test_ornek_veri_kvkk_uyumlu_ve_tutarli(ayarlar, saglayici):
    saat = SabitSaat()
    kont = Konteyner(ayarlar, db=Veritabani(":memory:"), saglayici=saglayici, saat=saat)
    ozet = doldur(kont.db, ayarlar, simdi=saat())
    assert ozet["randevu"] > 100 and ozet["hasta"] == 40
    with kont.db.islem(yazma=False) as bag:
        epostalar = [r[0] for r in bag.execute("SELECT eposta FROM kullanici")]
        telefonlar = [r[0] for r in bag.execute("SELECT telefon FROM kullanici WHERE telefon IS NOT NULL")]
        cakisma = bag.execute("SELECT COUNT(*) FROM (SELECT personel_id, baslangic FROM randevu WHERE durum <> 'iptal'"
                              " GROUP BY 1, 2 HAVING COUNT(*) > 1)").fetchone()[0]
    assert all(e.endswith("@ornek.test") for e in epostalar)    # ayrılmış test alan adı
    assert all(t.startswith("+90 555 000") for t in telefonlar)   # kurgusal numara bloğu
    assert cakisma == 0
    assert doldur(kont.db, ayarlar) == {"atlandi": 1}             # ikinci kez doldurmaz
    kont.kapat()


def test_uctan_uca_hasta_akisi(ayarlar, saglayici):
    """Kayıt -> giriş -> belirti -> öneri -> ilk boş slot -> randevu -> bildirim ->
    doktor kabul -> tamamlandı -> geçmiş -> istatistik."""
    saat = SabitSaat(datetime(2026, 12, 7, 8, 0))
    kont = Konteyner(ayarlar, db=Veritabani(":memory:"), saglayici=saglayici, saat=saat)
    doldur(kont.db, ayarlar, simdi=saat(), hasta_sayisi=5)

    kont.auth.kayit_ol(eposta="yeni@ornek.test", parola="Parola123", parola_tekrar="Parola123", ad="Yeni",
                       soyad="Hasta", dogum_tarihi="1990-01-01", telefon="+90 555 000 9999")
    # Yeni hesap e-posta doğrulanana kadar giriş yapamaz (sürüm 1.2)
    with pytest.raises(KimlikDogrulamaHatasi, match="doğrulanmadı"):
        kont.auth.giris("yeni@ornek.test", "Parola123")
    kont.eposta_dogrulama.dogrula("yeni@ornek.test", kont.eposta_dogrulama.kod_gonder("yeni@ornek.test").demo_kodu)
    token, hasta = kont.auth.giris("yeni@ornek.test", "Parola123")
    hasta = kont.auth.dogrula(token)

    kayit, oneri = kont.belirti.degerlendir(hasta, metin="Boğazım ağrıyor ve yutkunurken zorlanıyorum, ateşim var",
                                            siddet=5, sure_gun=2)
    assert oneri.bolum_adi == "Kulak Burun Boğaz" and not oneri.acil_uyari

    slot = kont.randevu.ilk_musait_slot(oneri.bolum_id)
    randevu = kont.randevu.randevu_al(hasta, personel_id=slot.personel_id, baslangic=slot.baslangic,
                                      belirti_kaydi_id=kayit.id)
    assert kont.bildirim.bekleyenleri_isle()["gonderildi"] >= 1
    assert any("Yeni" in m for _, _, m in saglayici.gonderilenler)

    _, doktor = kont.auth.giris(DEMO_HESAPLAR["yonetici"][0], DEMO_HESAPLAR["yonetici"][1])
    saat.an = randevu.baslangic - timedelta(minutes=10)
    for durum in (RandevuDurumu.GELDI, RandevuDurumu.TAMAMLANDI):
        kont.randevu.durum_degistir(doktor, randevu.id, durum)

    ogeler, ozet = kont.gecmis.gecmis(hasta)
    assert ozet.tamamlanan == 1 and ozet.yonlendirme == 1
    rapor = kont.istatistik.rapor(doktor, saat().date(), saat().date())
    assert rapor.durumlar.get("tamamlandi", 0) >= 1
    assert all(b.durum in (BildirimDurumu.GONDERILDI, BildirimDurumu.BEKLIYOR, BildirimDurumu.IPTAL)
               for b in kont.bildirim.randevu_bildirimleri(randevu.id))
    kont.kapat()
````

---

## `tests/test_yonlendirme.py`

**Ne işe yarar:** Hafta 7 ve 10: kural tabanlı yönlendirme, yapay zekâ çıktı doğrulama, hibrit geri dönüş.

**İçinde:** Fonksiyonlar: `baglam`, `test_normallestirme`, `test_metinden_belirti_buyuk_harf_ve_turkce_karakter`, `test_kirmizi_bayrak_acil_uyari_verir`, `test_yuksek_siddet_acil_uyari_verir`, `test_puanlama_ve_alternatifler`, `test_tek_belirtili_oneri_daha_dusuk_guven`, `test_eslesme_yoksa_dahiliye_dusuk_guven`, `test_cocuk_hasta_pediatriye`, `test_kelime_basi_eslesmesi_yanlis_pozitif_vermez`, `test_degerlendirme_kaydedilir`, `test_belirti_dogrulama`, `test_personel_belirti_kaydi_olusturamaz`, `test_gecerli_cikti_kabul_edilir`, `test_gecersiz_cikti_reddedilir`, `hibrit`, `test_ai_gecerli_ve_eminse_ai_sonucu`, `test_ai_basarisizsa_kurala_doner`, `test_acil_bayragi_kural_ya_da_ai_derse_acil`, `test_isteme_kisisel_veri_gitmez_ve_metin_veri_olarak_isaretlenir`, `test_ai_cagrisi_gunluge_yazilir`, `test_ai_kapaliysa_kural_kullanilir`, `test_ai_kimlik_bilgisi_algilama`

**Dosya:** [`tests/test_yonlendirme.py`](../../tests/test_yonlendirme.py) · 209 satır

````python
"""Hafta 7 ve 10: kural tabanlı yönlendirme, yapay zekâ çıktı doğrulama, hibrit geri dönüş."""
import json

import pytest

from app.core.hatalar import DisServisHatasi, DogrulamaHatasi, YetkisizErisimHatasi
from app.core.metin import normallestir
from app.integrations.llm_istemci import SahteLLMIstemcisi
from app.models import YonlendirmeYontemi
from app.services.belirti_servisi import BelirtiServisi
from app.services.yonlendirme import (HibritYonlendirici, KuralTabanliYonlendirici, YapayZekaYonlendirici,
                                      YonlendirmeGirdisi)
from app.services.yonlendirme.yapay_zeka import AiCiktiHatasi, cikti_dogrula

KODLAR = {"KARDIYOLOJI", "DAHILIYE", "KBB", "PEDIATRI"}


def baglam(k):
    with k.db.islem(yazma=False) as bag:
        return BelirtiServisi(k.db)._baglam(bag)


# --- Metin normalleştirme -------------------------------------------------------
@pytest.mark.parametrize("girdi,beklenen", [
    ("GÖĞSÜM AĞRIYOR!", "gogsum agriyor"),
    ("İzmir'de ISIRGAN", "izmir de isirgan"),
    ("  çok   şiddetli   ", "cok siddetli"),
])
def test_normallestirme(girdi, beklenen):
    assert normallestir(girdi) == beklenen


# --- Kural tabanlı ----------------------------------------------------------------
def test_metinden_belirti_buyuk_harf_ve_turkce_karakter(k, v):
    s = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(metin="KALBİM ÇARPIYOR geceleri", yas=40), baglam(k))
    assert s.bolum_id == v.kardiyo.id and s.eslesen_belirtiler == ["Çarpıntı"]
    assert s.yontem is YonlendirmeYontemi.KURAL and not s.acil_uyari


def test_kirmizi_bayrak_acil_uyari_verir(k, v):
    s = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(metin="göğsüm ağrıyor", yas=50), baglam(k))
    assert s.acil_uyari and s.bolum_id == v.kardiyo.id


def test_yuksek_siddet_acil_uyari_verir(k, v):
    s = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(metin="boğazım ağrıyor", siddet=10, yas=30), baglam(k))
    assert s.acil_uyari and s.bolum_id == v.kbb.id


def test_puanlama_ve_alternatifler(k, v):
    # Ateş: Dahiliye 6, KBB 2 ; Boğaz: KBB 9  -> KBB 11, Dahiliye 6
    s = KuralTabanliYonlendirici().yonlendir(
        YonlendirmeGirdisi(metin="ateşim var", secili_belirti_idleri=[v.bogaz.id], yas=30), baglam(k))
    assert s.bolum_id == v.kbb.id
    assert s.alternatifler == [("Dahiliye", round(6 / 17, 2))]
    assert 0 < s.guven <= 0.95


def test_tek_belirtili_oneri_daha_dusuk_guven(k, v):
    tek = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(secili_belirti_idleri=[v.carpinti.id], yas=30), baglam(k))
    iki = KuralTabanliYonlendirici().yonlendir(
        YonlendirmeGirdisi(secili_belirti_idleri=[v.carpinti.id, v.gogus_agrisi.id], yas=30), baglam(k))
    assert tek.guven < iki.guven


def test_eslesme_yoksa_dahiliye_dusuk_guven(k, v):
    s = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(metin="kendimi garip hissediyorum", yas=30), baglam(k))
    assert s.bolum_id == v.dahiliye.id and s.guven == 0.2


def test_cocuk_hasta_pediatriye(k, v):
    s = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(metin="kalbim çarpıyor", yas=8), baglam(k))
    assert s.bolum_id == v.pediatri.id


def test_kelime_basi_eslesmesi_yanlis_pozitif_vermez(k, v):
    # 'ateşim' kelimesi 'kateşimi' gibi bir kelimenin ortasında eşleşmemeli
    s = KuralTabanliYonlendirici().yonlendir(YonlendirmeGirdisi(metin="kateşimiz", yas=30), baglam(k))
    assert s.eslesen_belirtiler == []


# --- Belirti servisi (iş kuralları B1-B4) --------------------------------------------
def test_degerlendirme_kaydedilir(k, v):
    kayit, sonuc = k.belirti.degerlendir(v.hasta1, metin="göğsüm ağrıyor", secili_belirti_idleri=[v.carpinti.id],
                                         siddet=6, sure_gun=3)
    assert kayit.id and kayit.onerilen_bolum_id == v.kardiyo.id and kayit.acil_uyari
    assert set(kayit.belirti_adlari) == {"Çarpıntı"}  # N-N tabloya yalnızca seçilenler yazılır
    assert k.belirti.kayitlarim(v.hasta1)[0].id == kayit.id


@pytest.mark.parametrize("parametre,mesaj", [
    (dict(metin="", secili_belirti_idleri=[]), "en az bir"),
    (dict(metin="x" * 1001), "1000"),
    (dict(metin="ateş", siddet=11), "Şiddet"),
    (dict(metin="ateş", sure_gun=-1), "Süre"),
    (dict(secili_belirti_idleri=[9999]), "Geçersiz belirti"),
])
def test_belirti_dogrulama(k, v, parametre, mesaj):
    with pytest.raises(DogrulamaHatasi, match=mesaj):
        k.belirti.degerlendir(v.hasta1, **parametre)


def test_personel_belirti_kaydi_olusturamaz(k, v):
    with pytest.raises(YetkisizErisimHatasi):
        k.belirti.degerlendir(v.dr_kalp, metin="ateş")


# --- Yapay zekâ çıktı doğrulama (birim) -----------------------------------------------
GECERLI = {"bolum_kodu": "KARDIYOLOJI", "guven": 0.82, "gerekce": "Çarpıntı kalp kaynaklı olabilir.", "acil_durum": False}


def test_gecerli_cikti_kabul_edilir():
    assert cikti_dogrula(json.dumps(GECERLI), KODLAR)["bolum_kodu"] == "KARDIYOLOJI"


@pytest.mark.parametrize("bozuk,mesaj", [
    ("bu json değil", "JSON"),
    ("[1, 2]", "nesnesi"),
    (json.dumps({**GECERLI, "bolum_kodu": "ONKOLOJI"}), "Bilinmeyen"),
    (json.dumps({**GECERLI, "guven": 1.7}), "Güven"),
    (json.dumps({**GECERLI, "guven": True}), "Güven"),
    (json.dumps({**GECERLI, "guven": "yüksek"}), "Güven"),
    (json.dumps({**GECERLI, "gerekce": ""}), "Gerekçe"),
    (json.dumps({**GECERLI, "gerekce": "Günde 2 tablet ilaç alın."}), "ilaç"),
    (json.dumps({**GECERLI, "acil_durum": "evet"}), "acil_durum"),
    (json.dumps({k: v for k, v in GECERLI.items() if k != "gerekce"}), "eksik"),
])
def test_gecersiz_cikti_reddedilir(bozuk, mesaj):
    with pytest.raises(AiCiktiHatasi, match=mesaj):
        cikti_dogrula(bozuk, KODLAR)


# --- Hibrit yönlendirici -----------------------------------------------------------------
def hibrit(yanit):
    return HibritYonlendirici(YapayZekaYonlendirici(SahteLLMIstemcisi([yanit])), min_guven=0.5)


def test_ai_gecerli_ve_eminse_ai_sonucu(k, v):
    s = hibrit({**GECERLI, "bolum_kodu": "DAHILIYE"}).yonlendir(YonlendirmeGirdisi(metin="kalbim çarpıyor", yas=30), baglam(k))
    assert s.yontem is YonlendirmeYontemi.YAPAY_ZEKA and s.bolum_id == v.dahiliye.id
    assert s.alternatifler and "kural" in s.alternatifler[0][0]  # kural önerisi alternatif olarak


@pytest.mark.parametrize("yanit,not_parcasi", [
    ({**GECERLI, "guven": 0.3}, "emin olamadı"),
    ({**GECERLI, "bolum_kodu": "BELIRSIZ", "guven": 0.9}, "emin olamadı"),
    ("{bozuk", "kullanılamadı"),
    (DisServisHatasi("zaman aşımı"), "kullanılamadı"),
])
def test_ai_basarisizsa_kurala_doner(k, v, yanit, not_parcasi):
    s = hibrit(yanit).yonlendir(YonlendirmeGirdisi(metin="kalbim çarpıyor", yas=30), baglam(k))
    assert s.yontem is YonlendirmeYontemi.KURAL and s.bolum_id == v.kardiyo.id
    assert not_parcasi in s.uyari_notu


def test_acil_bayragi_kural_ya_da_ai_derse_acil(k, v):
    # AI acil demese de kural kırmızı bayrak buldu
    s = hibrit(GECERLI).yonlendir(YonlendirmeGirdisi(metin="göğsüm ağrıyor", yas=50), baglam(k))
    assert s.acil_uyari
    # Kural acil demese de AI acil dedi
    s = hibrit({**GECERLI, "acil_durum": True}).yonlendir(YonlendirmeGirdisi(metin="kalbim çarpıyor", yas=50), baglam(k))
    assert s.acil_uyari


def test_isteme_kisisel_veri_gitmez_ve_metin_veri_olarak_isaretlenir(k, v):
    istemci = SahteLLMIstemcisi([GECERLI])
    servis = BelirtiServisi(k.db, ai_yonlendirici=HibritYonlendirici(YapayZekaYonlendirici(istemci)))
    servis.degerlendir(v.hasta1, metin="kalbim çarpıyor", yapay_zeka=True)
    sistem, mesaj = istemci.cagrilar[0]
    for kisisel in (v.hasta1.ad, v.hasta1.soyad, v.hasta1.eposta, "1990"):
        assert kisisel not in mesaj and kisisel not in sistem
    assert "<belirti_metni>kalbim çarpıyor</belirti_metni>" in mesaj
    assert "Yaş grubu: 16-64" in mesaj and "KARDIYOLOJI" in sistem


def test_ai_cagrisi_gunluge_yazilir(k, v):
    servis = BelirtiServisi(k.db, ai_yonlendirici=hibrit("{bozuk"))
    kayit, _ = servis.degerlendir(v.hasta1, metin="kalbim çarpıyor", yapay_zeka=True)
    with k.db.islem(yazma=False) as bag:
        g = bag.execute("SELECT * FROM ai_gunlugu").fetchone()
    assert g["belirti_kaydi_id"] == kayit.id and g["gecerli"] == 0 and "JSON" in g["hata"]
    assert g["istem_surumu"] and g["ham_cikti"] == "{bozuk"


def test_ai_kapaliysa_kural_kullanilir(k, v):
    assert not k.belirti.ai_kullanilabilir
    _, s = k.belirti.degerlendir(v.hasta1, metin="kalbim çarpıyor", yapay_zeka=True)
    assert s.yontem is YonlendirmeYontemi.KURAL


@pytest.mark.parametrize("ortam, dosya, beklenen", [
    ({}, False, False),                                   # hiçbir şey yok
    ({"ANTHROPIC_API_KEY": "x"}, False, True),            # API anahtarı
    ({}, True, True),                                     # `ant auth login` oturum dosyası
])
def test_ai_kimlik_bilgisi_algilama(monkeypatch, tmp_path, ortam, dosya, beklenen):
    from app.integrations.llm_istemci import AnthropicIstemcisi
    for d in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(d, raising=False)
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "yok"))
    monkeypatch.setenv("HOME", str(tmp_path / "yok"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "yok"))
    for anahtar, deger in ortam.items():
        monkeypatch.setenv(anahtar, deger)
    if dosya:
        (tmp_path / "credentials").mkdir()
        (tmp_path / "credentials" / "default.json").write_text("{}")
    assert AnthropicIstemcisi.kimlik_bilgisi_var_mi() is beklenen
````
