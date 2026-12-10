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
