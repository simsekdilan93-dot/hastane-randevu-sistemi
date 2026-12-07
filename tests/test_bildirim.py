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
