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
