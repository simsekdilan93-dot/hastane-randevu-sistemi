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
    _gez(app, hatalar, ["/giris", "/kayit"])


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
