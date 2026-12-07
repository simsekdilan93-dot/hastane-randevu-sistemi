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
