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
YONETICI_ROTALARI = PERSONEL_ROTALARI + ["/bildirimler"]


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
