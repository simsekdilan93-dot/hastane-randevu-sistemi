# Kod Haritası — Ne Nerede?

HRYS projesinin **tüm kodu**: 87 dosya, 11049 satır (11.12.2026).
Her satırda dosyanın ne işe yaradığı ve içindeki sınıflar var; **Kodu** sütunundaki bağlantı, kodun tamamının açıklamasıyla birlikte durduğu belgeye gider.

> Bu belge `python tools/kodlari_topla.py` ile üretilir; elle düzenlemeyin, kod değişince programı yeniden çalıştırın. OOP kavramlarının (kalıtım, kapsülleme...) yerleri: [NESNE_KAVRAMLARI.md](NESNE_KAVRAMLARI.md).

## Katmanlar

```
Arayüz (app/ui)            ekranlar: kullanıcı burada tıklar
   │ çağırır
   ▼
Servisler (app/services)   iş kuralları: randevu, giriş, bildirim, yönlendirme...
   │ çağırır                     │ kullanır
   ▼                             ▼
Veritabanı (app/data)      Dış servisler (app/integrations): SMS, e-posta, Claude API
   │
   ▼
SQLite dosyası (~/.hrys/hrys.db)

Modeller (app/models) ve Çekirdek (app/core) tüm katmanlarca kullanılır.
```

## Özet

| Bölüm | Dosya | Satır | Tüm kodu |
|---|---:|---:|---|
| [Giriş noktası ve ayarlar](#giriş-noktası-ve-ayarlar) | 2 | 216 | [kodlar/01_giris_ve_ayarlar.md](kodlar/01_giris_ve_ayarlar.md) |
| [Modeller (varlık sınıfları)](#modeller-varlık-sınıfları) | 8 | 416 | [kodlar/02_modeller.md](kodlar/02_modeller.md) |
| [Çekirdek yardımcılar](#çekirdek-yardımcılar) | 5 | 277 | [kodlar/03_cekirdek.md](kodlar/03_cekirdek.md) |
| [Veritabanı](#veritabanı) | 23 | 1810 | [kodlar/04_veritabani.md](kodlar/04_veritabani.md) |
| [Servisler (iş kuralları)](#servisler-iş-kuralları) | 19 | 2473 | [kodlar/05_servisler.md](kodlar/05_servisler.md) |
| [Dış servis bağlantıları](#dış-servis-bağlantıları) | 2 | 262 | [kodlar/06_entegrasyonlar.md](kodlar/06_entegrasyonlar.md) |
| [Arayüz (ekranlar)](#arayüz-ekranlar) | 11 | 2462 | [kodlar/07_arayuz.md](kodlar/07_arayuz.md) |
| [Testler](#testler) | 11 | 2141 | [kodlar/08_testler.md](kodlar/08_testler.md) |
| [Araçlar](#araçlar) | 6 | 992 | [kodlar/09_araclar.md](kodlar/09_araclar.md) |

## Giriş noktası ve ayarlar

Uygulamanın başladığı yer ve ayarlar.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/config.py`](../app/config.py) | Uygulama ayarları. | Sınıflar: `Ayarlar` · Fonksiyonlar: `env_dosyasi_yukle`, `_veri_klasoru` | 82 | [göster](kodlar/01_giris_ve_ayarlar.md#appconfigpy) |
| [`main.py`](../main.py) | Hastane Randevu ve Yönlendirme Sistemi (HRYS) — giriş noktası. | Fonksiyonlar: `konteyner_hazirla`, `main`, `gunluk_kur`, `paketli_istemciyi_kullan`, `hata_goster` | 134 | [göster](kodlar/01_giris_ve_ayarlar.md#mainpy) |

## Modeller (varlık sınıfları)

Kullanıcı, randevu, bölüm gibi nesnelerin sınıfları. Kalıtım burada başlar.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/models/__init__.py`](../app/models/__init__.py) | Model sınıflarını tek yerden dışa açar (`from app.models import Hasta`). | — | 13 | [göster](kodlar/02_modeller.md#appmodels__init__py) |
| [`app/models/bekleme.py`](../app/models/bekleme.py) | Bekleme listesi kaydı ve durumları (bekliyor, bildirildi, tamamlandı, çıktı). | Sınıflar: `BeklemeDurumu`, `BeklemeKaydi` | 33 | [göster](kodlar/02_modeller.md#appmodelsbeklemepy) |
| [`app/models/belirti.py`](../app/models/belirti.py) | Belirti, şikâyet kaydı ve yönlendirme sonucu sınıfları. | Sınıflar: `Belirti`, `YonlendirmeYontemi`, `YonlendirmeSonucu`, `BelirtiKaydi` | 57 | [göster](kodlar/02_modeller.md#appmodelsbelirtipy) |
| [`app/models/bildirim.py`](../app/models/bildirim.py) | Bildirim (onay, hatırlatma, iptal) ve gönderim durumları. | Sınıflar: `BildirimTuru`, `BildirimDurumu`, `Bildirim` | 35 | [göster](kodlar/02_modeller.md#appmodelsbildirimpy) |
| [`app/models/bolum.py`](../app/models/bolum.py) | Bölüm (poliklinik), şehir, hastane ve doktor çalışma planı. | Sınıflar: `Bolum`, `Sehir`, `Hastane`, `CalismaPlani` | 43 | [göster](kodlar/02_modeller.md#appmodelsbolumpy) |
| [`app/models/kullanici.py`](../app/models/kullanici.py) | Kullanıcı hiyerarşisi: Kullanici -> Hasta / Personel / Yonetici. | Sınıflar: `Rol`, `Kullanici`, `Hasta`, `Personel`, `Yonetici` | 123 | [göster](kodlar/02_modeller.md#appmodelskullanicipy) |
| [`app/models/randevu.py`](../app/models/randevu.py) | Randevu, randevu durumları ve durum makinesi (hangi durumdan hangisine geçilebilir). | Sınıflar: `RandevuDurumu`, `Randevu`, `DurumDegisikligi`, `Slot` | 90 | [göster](kodlar/02_modeller.md#appmodelsrandevupy) |
| [`app/models/varlik.py`](../app/models/varlik.py) | Tüm varlık (entity) sınıflarının ortak atası. | Sınıflar: `Varlik` | 22 | [göster](kodlar/02_modeller.md#appmodelsvarlikpy) |

## Çekirdek yardımcılar

Hata sınıfları, parola güvenliği, girdi doğrulama, Türkçe metin, resmî tatiller.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/core/dogrulama.py`](../app/core/dogrulama.py) | Girdi doğrulama yardımcıları (iş katmanında kullanılır). | Fonksiyonlar: `zorunlu`, `eposta`, `telefon`, `parola_politikasi`, `tarih`, `tarih_saat`, `aralik` | 67 | [göster](kodlar/03_cekirdek.md#appcoredogrulamapy) |
| [`app/core/guvenlik.py`](../app/core/guvenlik.py) | Parola hash'leme ve token üretimi. | Fonksiyonlar: `parola_hashle`, `parola_dogrula`, `yeniden_hashlenmeli`, `token_uret`, `token_ozeti` | 64 | [göster](kodlar/03_cekirdek.md#appcoreguvenlikpy) |
| [`app/core/hatalar.py`](../app/core/hatalar.py) | Uygulamaya özgü hata sınıfları. | Sınıflar: `UygulamaHatasi`, `DogrulamaHatasi`, `KimlikDogrulamaHatasi`, `YetkisizErisimHatasi`, `BulunamadiHatasi`, `CakismaHatasi`, `IsKuraliHatasi`, `DisServisHatasi`, `EpostaDogrulanmamisHatasi` | 54 | [göster](kodlar/03_cekirdek.md#appcorehatalarpy) |
| [`app/core/metin.py`](../app/core/metin.py) | Türkçe metin normalleştirme (belirti eşleştirmesi için). | Fonksiyonlar: `turkce_sirala_anahtari`, `normallestir` | 25 | [göster](kodlar/03_cekirdek.md#appcoremetinpy) |
| [`app/core/tatiller.py`](../app/core/tatiller.py) | Türkiye resmi tatilleri (2394 sayılı Kanun). Tatil günlerinde poliklinik randevusu verilmez; arife ve 28 Ekim öğleden sonra (13:00'ten sonra) yarım gün tatildir. | Fonksiyonlar: `_dini`, `tatil_adi`, `yarim_gun_adi`, `calisilir_mi` | 67 | [göster](kodlar/03_cekirdek.md#appcoretatillerpy) |

## Veritabanı

SQLite bağlantısı, migration'lar (tablolar), repository'ler (SQL sorguları) ve örnek veri.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/data/migrations/001_cekirdek_sema.sql`](../app/data/migrations/001_cekirdek_sema.sql) | 001: Çekirdek şema (Hafta 4) | — | 122 | [göster](kodlar/04_veritabani.md#appdatamigrations001_cekirdek_semasql) |
| [`app/data/migrations/002_kimlik_dogrulama.sql`](../app/data/migrations/002_kimlik_dogrulama.sql) | 002: Kimlik doğrulama (Hafta 5) | — | 16 | [göster](kodlar/04_veritabani.md#appdatamigrations002_kimlik_dogrulamasql) |
| [`app/data/migrations/003_randevu_durum_gecmisi.sql`](../app/data/migrations/003_randevu_durum_gecmisi.sql) | 003: Randevu durum geçmişi (Hafta 6) | — | 13 | [göster](kodlar/04_veritabani.md#appdatamigrations003_randevu_durum_gecmisisql) |
| [`app/data/migrations/004_bildirim.sql`](../app/data/migrations/004_bildirim.sql) | 004: Bildirim kuyruğu (Hafta 9) | — | 21 | [göster](kodlar/04_veritabani.md#appdatamigrations004_bildirimsql) |
| [`app/data/migrations/005_ai_gunlugu.sql`](../app/data/migrations/005_ai_gunlugu.sql) | 005: Yapay zekâ çağrı günlüğü (Hafta 10) | — | 16 | [göster](kodlar/04_veritabani.md#appdatamigrations005_ai_gunlugusql) |
| [`app/data/migrations/006_indeks_iyilestirme.sql`](../app/data/migrations/006_indeks_iyilestirme.sql) | 006: İndeks iyileştirmesi (Hafta 13 — performans incelemesi) | — | 9 | [göster](kodlar/04_veritabani.md#appdatamigrations006_indeks_iyilestirmesql) |
| [`app/data/migrations/007_sehir_hastane.sql`](../app/data/migrations/007_sehir_hastane.sql) | 007: Şehir ve hastane (randevu alırken il seçimi) | — | 107 | [göster](kodlar/04_veritabani.md#appdatamigrations007_sehir_hastanesql) |
| [`app/data/migrations/008_parola_sifirlama.sql`](../app/data/migrations/008_parola_sifirlama.sql) | 008: "Şifremi unuttum" için tek kullanımlık doğrulama kodları | — | 18 | [göster](kodlar/04_veritabani.md#appdatamigrations008_parola_sifirlamasql) |
| [`app/data/migrations/009_dogrulama_bekleme_kvkk.sql`](../app/data/migrations/009_dogrulama_bekleme_kvkk.sql) | 009: E-posta doğrulama, bekleme listesi, KVKK hesap silme (sürüm 1.2) | — | 41 | [göster](kodlar/04_veritabani.md#appdatamigrations009_dogrulama_bekleme_kvkksql) |
| [`app/data/migrator.py`](../app/data/migrator.py) | Basit migration çalıştırıcısı. | Sınıflar: `Migrator` | 64 | [göster](kodlar/04_veritabani.md#appdatamigratorpy) |
| [`app/data/repositories/__init__.py`](../app/data/repositories/__init__.py) | Repository sınıflarını tek yerden dışa açar. | — | 12 | [göster](kodlar/04_veritabani.md#appdatarepositories__init__py) |
| [`app/data/repositories/base.py`](../app/data/repositories/base.py) | Generic repository temel sınıfı. | Sınıflar: `BaseRepository` · Fonksiyonlar: `dt_yaz`, `dt_yaz_sn`, `dt_oku`, `tarih_oku` | 84 | [göster](kodlar/04_veritabani.md#appdatarepositoriesbasepy) |
| [`app/data/repositories/bekleme_repo.py`](../app/data/repositories/bekleme_repo.py) | Bekleme listesi tablosunun SQL sorguları. | Sınıflar: `BeklemeListesiRepository` | 84 | [göster](kodlar/04_veritabani.md#appdatarepositoriesbekleme_repopy) |
| [`app/data/repositories/belirti_repo.py`](../app/data/repositories/belirti_repo.py) | Belirtiler, belirti-bölüm kuralları ve şikâyet kayıtlarının SQL sorguları. | Sınıflar: `BelirtiRepository`, `BelirtiKaydiRepository` | 82 | [göster](kodlar/04_veritabani.md#appdatarepositoriesbelirti_repopy) |
| [`app/data/repositories/bolum_repo.py`](../app/data/repositories/bolum_repo.py) | Bölüm, çalışma planı, şehir ve hastane tablolarının SQL sorguları. | Sınıflar: `BolumRepository`, `CalismaPlaniRepository`, `SehirRepository`, `HastaneRepository` | 99 | [göster](kodlar/04_veritabani.md#appdatarepositoriesbolum_repopy) |
| [`app/data/repositories/diger_repo.py`](../app/data/repositories/diger_repo.py) | Oturum, bildirim ve yapay zekâ günlüğü repository'leri. | Sınıflar: `OturumRepository`, `BildirimRepository`, `AiGunluguRepository` | 94 | [göster](kodlar/04_veritabani.md#appdatarepositoriesdiger_repopy) |
| [`app/data/repositories/dogrulama_repo.py`](../app/data/repositories/dogrulama_repo.py) | E-posta doğrulama kodlarının SQL sorguları. | Sınıflar: `EpostaDogrulamaRepository` | 37 | [göster](kodlar/04_veritabani.md#appdatarepositoriesdogrulama_repopy) |
| [`app/data/repositories/istatistik_repo.py`](../app/data/repositories/istatistik_repo.py) | Toplulaştırma (aggregation) sorguları: GROUP BY, COUNT, SUM, CASE. | Sınıflar: `IstatistikRepository` | 79 | [göster](kodlar/04_veritabani.md#appdatarepositoriesistatistik_repopy) |
| [`app/data/repositories/kullanici_repo.py`](../app/data/repositories/kullanici_repo.py) | Kullanıcı, hasta ve personel tablolarının SQL sorguları. | Sınıflar: `KullaniciRepository` | 155 | [göster](kodlar/04_veritabani.md#appdatarepositorieskullanici_repopy) |
| [`app/data/repositories/randevu_repo.py`](../app/data/repositories/randevu_repo.py) | Randevu ve randevu durum geçmişinin SQL sorguları. | Sınıflar: `RandevuRepository` | 121 | [göster](kodlar/04_veritabani.md#appdatarepositoriesrandevu_repopy) |
| [`app/data/repositories/sifirlama_repo.py`](../app/data/repositories/sifirlama_repo.py) | "Şifremi unuttum" kodlarının SQL sorguları. | Sınıflar: `ParolaSifirlamaRepository` | 38 | [göster](kodlar/04_veritabani.md#appdatarepositoriessifirlama_repopy) |
| [`app/data/seed.py`](../app/data/seed.py) | Sentetik örnek veri (KVKK uyumlu). | Fonksiyonlar: `_telefon`, `doldur`, `tamamla`, `main` | 427 | [göster](kodlar/04_veritabani.md#appdataseedpy) |
| [`app/data/veritabani.py`](../app/data/veritabani.py) | SQLite bağlantı yönetimi ve işlem (transaction) desteği. | Sınıflar: `Veritabani` | 71 | [göster](kodlar/04_veritabani.md#appdataveritabanipy) |

## Servisler (iş kuralları)

Randevu, giriş, bildirim, belirti yönlendirme, KVKK... Uygulamanın asıl mantığı.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/services/auth_servisi.py`](../app/services/auth_servisi.py) | Kimlik doğrulama: kayıt, giriş, oturum (token) yönetimi, çıkış. | Sınıflar: `AuthServisi` | 189 | [göster](kodlar/05_servisler.md#appservicesauth_servisipy) |
| [`app/services/bekleme_servisi.py`](../app/services/bekleme_servisi.py) | Bekleme listesi (sürüm 1.2). | Sınıflar: `BeklemeListesiServisi` | 128 | [göster](kodlar/05_servisler.md#appservicesbekleme_servisipy) |
| [`app/services/belirti_servisi.py`](../app/services/belirti_servisi.py) | Belirti Girişi ve Temel Yönlendirme servisi (Çekirdek Modül B + Hafta 10 entegrasyonu). | Sınıflar: `BelirtiServisi` | 90 | [göster](kodlar/05_servisler.md#appservicesbelirti_servisipy) |
| [`app/services/bildirim_servisi.py`](../app/services/bildirim_servisi.py) | Randevu bildirim entegrasyonu (Hafta 9). | Sınıflar: `BildirimServisi`, `BildirimZamanlayici` | 176 | [göster](kodlar/05_servisler.md#appservicesbildirim_servisipy) |
| [`app/services/eposta_dogrulama.py`](../app/services/eposta_dogrulama.py) | Kayıt sonrası e-posta doğrulama (sürüm 1.2). | Sınıflar: `EpostaDogrulamaServisi` · Fonksiyonlar: `_ozet` | 112 | [göster](kodlar/05_servisler.md#appserviceseposta_dogrulamapy) |
| [`app/services/gecmis_servisi.py`](../app/services/gecmis_servisi.py) | Hasta Geçmişi Modülü (Hafta 11). | Sınıflar: `GecmisFiltresi`, `GecmisOgesi`, `GecmisOzeti`, `GecmisServisi` | 150 | [göster](kodlar/05_servisler.md#appservicesgecmis_servisipy) |
| [`app/services/istatistik_servisi.py`](../app/services/istatistik_servisi.py) | Randevu İstatistikleri ve Sıra Panosu (Hafta 12). | Sınıflar: `BolumIstatistigi`, `IstatistikRaporu`, `DoktorSirasi`, `IstatistikServisi` · Fonksiyonlar: `oran` | 208 | [göster](kodlar/05_servisler.md#appservicesistatistik_servisipy) |
| [`app/services/konteyner.py`](../app/services/konteyner.py) | Bileşim kökü (composition root). | Sınıflar: `Konteyner` | 74 | [göster](kodlar/05_servisler.md#appserviceskonteynerpy) |
| [`app/services/kvkk_servisi.py`](../app/services/kvkk_servisi.py) | KVKK hakları (6698 sayılı Kanun, md. 11): verilerimi indir ve hesabımı sil (sürüm 1.2). | Sınıflar: `KvkkServisi` · Fonksiyonlar: `_metin`, `masaustu_klasoru` | 150 | [göster](kodlar/05_servisler.md#appserviceskvkk_servisipy) |
| [`app/services/parola_sifirlama.py`](../app/services/parola_sifirlama.py) | Şifremi unuttum: e-posta/SMS ile tek kullanımlık kod ve yeni şifre. | Sınıflar: `KodGonderimSonucu`, `ParolaSifirlamaServisi` · Fonksiyonlar: `_kod_ozeti` | 125 | [göster](kodlar/05_servisler.md#appservicesparola_sifirlamapy) |
| [`app/services/personel_yonetimi.py`](../app/services/personel_yonetimi.py) | Yönetici: doktor ekleme, çalışma planı düzenleme, pasif/aktif yapma (sürüm 1.2). | Sınıflar: `PlanGirdisi`, `PersonelYonetimServisi` | 148 | [göster](kodlar/05_servisler.md#appservicespersonel_yonetimipy) |
| [`app/services/randevu_servisi.py`](../app/services/randevu_servisi.py) | Randevu Takvimi ve Yönetimi (Çekirdek Modül A). | Sınıflar: `RandevuDinleyici`, `RandevuServisi` · Fonksiyonlar: `slotlari_uret` | 299 | [göster](kodlar/05_servisler.md#appservicesrandevu_servisipy) |
| [`app/services/veri_raporu_pdf.py`](../app/services/veri_raporu_pdf.py) | KVKK veri dökümünü okunaklı bir PDF'e çevirir (Profil > "Verilerimi indir"). | Sınıflar: `_Rapor` · Fonksiyonlar: `_tarih`, `pdf_olustur` | 220 | [göster](kodlar/05_servisler.md#appservicesveri_raporu_pdfpy) |
| [`app/services/yetki.py`](../app/services/yetki.py) | Yetkilendirme katmanı. | Fonksiyonlar: `rol_kontrol`, `yetki` | 47 | [göster](kodlar/05_servisler.md#appservicesyetkipy) |
| [`app/services/yonlendirme/__init__.py`](../app/services/yonlendirme/__init__.py) | Yönlendirici sınıflarını tek yerden dışa açar. | — | 10 | [göster](kodlar/05_servisler.md#appservicesyonlendirme__init__py) |
| [`app/services/yonlendirme/hibrit.py`](../app/services/yonlendirme/hibrit.py) | Hibrit yönlendirici: önce yapay zekâ, olmazsa kural tabanlı. | Sınıflar: `HibritYonlendirici` | 45 | [göster](kodlar/05_servisler.md#appservicesyonlendirmehibritpy) |
| [`app/services/yonlendirme/kural.py`](../app/services/yonlendirme/kural.py) | Kural tabanlı önyönlendirme (Çekirdek Modül B). | Sınıflar: `KuralTabanliYonlendirici` · Fonksiyonlar: `metinde_belirtiler` | 93 | [göster](kodlar/05_servisler.md#appservicesyonlendirmekuralpy) |
| [`app/services/yonlendirme/temel.py`](../app/services/yonlendirme/temel.py) | Yönlendirici soyut sınıfı ve ortak veri yapıları (Strateji deseni). | Sınıflar: `YonlendirmeGirdisi`, `YonlendirmeBaglami`, `Yonlendirici` | 57 | [göster](kodlar/05_servisler.md#appservicesyonlendirmetemelpy) |
| [`app/services/yonlendirme/yapay_zeka.py`](../app/services/yonlendirme/yapay_zeka.py) | Yapay zekâ ile belirtiden bölüm yönlendirme (Hafta 10). | Sınıflar: `AiCagriKaydi`, `AiCiktiHatasi`, `YapayZekaYonlendirici` · Fonksiyonlar: `cikti_semasi`, `cikti_dogrula` | 152 | [göster](kodlar/05_servisler.md#appservicesyonlendirmeyapay_zekapy) |

## Dış servis bağlantıları

SMS, e-posta ve yapay zekâ (Claude API) istemcileri.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/integrations/bildirim_saglayicilar.py`](../app/integrations/bildirim_saglayicilar.py) | Harici bildirim sağlayıcıları (SMS / e-posta). | Sınıflar: `YapilandirmaHatasi`, `BildirimSaglayici`, `KonsolSaglayici`, `HttpSmsSaglayici`, `SmtpEpostaSaglayici` · Fonksiyonlar: `_env`, `saglayici_olustur` | 150 | [göster](kodlar/06_entegrasyonlar.md#appintegrationsbildirim_saglayicilarpy) |
| [`app/integrations/llm_istemci.py`](../app/integrations/llm_istemci.py) | Büyük dil modeli (LLM) istemcisi. | Sınıflar: `LLMIstemcisi`, `AnthropicIstemcisi`, `SahteLLMIstemcisi` | 112 | [göster](kodlar/06_entegrasyonlar.md#appintegrationsllm_istemcipy) |

## Arayüz (ekranlar)

Flet ile yazılmış ekranlar ve ortak arayüz parçaları.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`app/ui/bilesenler.py`](../app/ui/bilesenler.py) | Tekrar kullanılan arayüz parçaları (renkler, kartlar, rozetler, basit grafikler). | Fonksiyonlar: `baslik`, `kart`, `simge_dairesi`, `rozet`, `bilgi_kutusu`, `bos_durum`, `sayi_karti`, `yatay_cubuk_grafik`, `dikey_cubuk_grafik`, `adim` | 158 | [göster](kodlar/07_arayuz.md#appuibilesenlerpy) |
| [`app/ui/gorunumler/ana.py`](../app/ui/gorunumler/ana.py) | Ana sayfa (role göre özet) ve profil. | Sınıflar: `AnaSayfaGorunumu`, `ProfilGorunumu` · Fonksiyonlar: `_bolum_basligi`, `_ustunde_vurgula`, `_bilgi_satiri` | 301 | [göster](kodlar/07_arayuz.md#appuigorunumleranapy) |
| [`app/ui/gorunumler/belirti.py`](../app/ui/gorunumler/belirti.py) | Belirti girişi ve bölüm yönlendirme ekranı (Hafta 7 + 10). | Sınıflar: `BelirtiGorunumu` | 152 | [göster](kodlar/07_arayuz.md#appuigorunumlerbelirtipy) |
| [`app/ui/gorunumler/doktorlar.py`](../app/ui/gorunumler/doktorlar.py) | Yönetici: doktor ekleme, çalışma planı düzenleme, pasif/aktif yapma (sürüm 1.2, kurallar P1-P4). | Sınıflar: `DoktorYonetimiGorunumu` · Fonksiyonlar: `plan_duzenleyici`, `plandan_girdi` | 183 | [göster](kodlar/07_arayuz.md#appuigorunumlerdoktorlarpy) |
| [`app/ui/gorunumler/gecmis.py`](../app/ui/gorunumler/gecmis.py) | Hasta geçmişi ekranı (Hafta 11). | Sınıflar: `GecmisGorunumu` | 98 | [göster](kodlar/07_arayuz.md#appuigorunumlergecmispy) |
| [`app/ui/gorunumler/giris.py`](../app/ui/gorunumler/giris.py) | Giriş ve kayıt ekranları (Hafta 5). | Sınıflar: `GirisGorunumu`, `KayitGorunumu`, `SifremiUnuttumGorunumu`, `EpostaDogrulaGorunumu` · Fonksiyonlar: `eposta_dogrulamaya_git`, `_tanitim_paneli`, `_form_basligi`, `_ekran` | 346 | [göster](kodlar/07_arayuz.md#appuigorunumlergirispy) |
| [`app/ui/gorunumler/ortak.py`](../app/ui/gorunumler/ortak.py) | Sayfalarda ortak kullanılan küçük yardımcılar. | Fonksiyonlar: `tarih_metni`, `_yerel_tarih`, `tarih_secici`, `secenekler`, `yukleniyor`, `plan_ozeti` | 80 | [göster](kodlar/07_arayuz.md#appuigorunumlerortakpy) |
| [`app/ui/gorunumler/personel.py`](../app/ui/gorunumler/personel.py) | Personel ekranları: günlük randevu listesi ve sıra panosu (Hafta 6 + 12). | Sınıflar: `PersonelGorunumu`, `SiraPanosuGorunumu` | 168 | [göster](kodlar/07_arayuz.md#appuigorunumlerpersonelpy) |
| [`app/ui/gorunumler/randevu.py`](../app/ui/gorunumler/randevu.py) | Randevu alma ve hastanın randevuları (Hafta 6). | Sınıflar: `RandevuAlGorunumu`, `RandevularimGorunumu` · Fonksiyonlar: `iptal_edilebilir_mi`, `iptal_dugmesi`, `saat_degistir_dugmesi`, `bekleme_karti`, `iptal_penceresi` | 446 | [göster](kodlar/07_arayuz.md#appuigorunumlerrandevupy) |
| [`app/ui/gorunumler/yonetim.py`](../app/ui/gorunumler/yonetim.py) | İstatistik panosu (Hafta 12) ve bildirim/AI günlüğü izleme (Hafta 9-10). | Sınıflar: `IstatistikGorunumu`, `BildirimlerGorunumu` · Fonksiyonlar: `rapor_klasoru`, `otomatik_ozet` | 182 | [göster](kodlar/07_arayuz.md#appuigorunumleryonetimpy) |
| [`app/ui/uygulama.py`](../app/ui/uygulama.py) | Arayüz kabuğu: yönlendirme (router), oturum koruması, menü, mesajlar. | Sınıflar: `Gorunum`, `Uygulama` · Fonksiyonlar: `tema`, `bas_harfler` | 348 | [göster](kodlar/07_arayuz.md#appuiuygulamapy) |

## Testler

pytest testleri.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`tests/conftest.py`](../tests/conftest.py) | Ortak test düzeneği (fixture'lar). | Sınıflar: `SabitSaat`, `Veri` · Fonksiyonlar: `saat`, `ayarlar`, `saglayici`, `k`, `v`, `yarin_saat` | 116 | [göster](kodlar/08_testler.md#testsconftestpy) |
| [`tests/test_arayuz_duman.py`](../tests/test_arayuz_duman.py) | Arayüz duman testi (pencere açmadan). | Fonksiyonlar: `kont`, `_uygulama`, `_giris`, `_gez`, `test_hasta_sayfalari`, `test_giris_ve_kayit_sayfalari`, `test_personel_ve_yonetici_sayfalari`, `test_iptal_penceresi_kurulur`, `_tum_denetimler`, `_bul`, `test_sifremi_unuttum_ekrani_bastan_sona`, `test_sifremi_unuttum_kod_gonderilince_adres_kilitlenir`, `test_randevu_al_doktor_secimi`, `_metinler`, `test_eposta_dogrulama_ekrani_kayittan_girise`, `test_saat_degistirme_modu`, `test_profil_kvkk_ve_tema`, `test_yonetici_doktor_ekler_ve_plan_duzenler` | 262 | [göster](kodlar/08_testler.md#teststest_arayuz_dumanpy) |
| [`tests/test_bildirim.py`](../tests/test_bildirim.py) | Hafta 9: bildirim kuyruğu, hatırlatma zamanlaması, yeniden deneme, HTTP SMS sağlayıcısı. | Sınıflar: `HataliSaglayici`, `SahteSmsSunucusu` · Fonksiyonlar: `bildirimler`, `test_randevu_olusunca_onay_ve_24_saat_once_hatirlatma`, `test_yakin_randevuda_2_saat_once_hatirlatma`, `test_cok_yakin_randevuda_hatirlatma_yok`, `test_iptalde_bekleyen_hatirlatma_iptal_olur_iptal_bildirimi_eklenir`, `test_zamani_gelen_gonderilir_gelmeyen_bekler`, `test_gecici_hatada_ustel_geri_cekilme_ile_yeniden_dener`, `test_max_deneme_sonrasi_basarisiz`, `test_kalici_hatada_hemen_basarisiz`, `test_rate_limit_retry_after_kullanilir`, `test_beklenmeyen_hata_zamanlayiciyi_durdurmaz`, `sms_sunucusu`, `test_sms_basarili_istek_ve_yanit_ayristirma`, `test_sms_hata_kodlari`, `test_sms_zaman_asimi`, `test_sms_sunucuya_ulasilamiyor`, `test_anahtar_yoksa_konsola_duser` | 181 | [göster](kodlar/08_testler.md#teststest_bildirimpy) |
| [`tests/test_gecmis_istatistik.py`](../tests/test_gecmis_istatistik.py) | Hafta 11-12: hasta geçmişi erişim/filtreleme, istatistik hesapları, sıra panosu, CSV. | Fonksiyonlar: `dolu`, `test_G1_hasta_kendi_gecmisini_gorur_baskasini_goremez`, `test_G2_personel_yalnizca_kendi_bolumu_ile_ilgili_kayitlari_gorur`, `test_G2_bolumunde_kaydi_olmayan_hastayi_goremez`, `test_G3_yonetici_tumunu_gorur`, `test_hasta_listesine_erisemez`, `test_hasta_personel_notunu_gormez`, `test_gecmis_filtreleri`, `test_gecmis_yeniden_eskiye_sirali_ve_durum_gecmisi_icerir`, `test_gecersiz_filtre`, `test_oran_sifira_bolme`, `test_rapor_hesaplari`, `test_guncellenmemis_gecmis_randevu_sayilir`, `test_personel_yalnizca_kendi_bolumu_istatistigi`, `test_hasta_istatistik_goremez`, `test_rapor_tarih_dogrulama`, `test_sira_panosu`, `test_sira_bekleme_suresi_tahmini`, `test_csv_disa_aktarma` | 167 | [göster](kodlar/08_testler.md#teststest_gecmis_istatistikpy) |
| [`tests/test_guvenlik_ve_auth.py`](../tests/test_guvenlik_ve_auth.py) | Hafta 5: parola hash, giriş, kilitleme, oturum yönetimi, rol kontrolü. | Fonksiyonlar: `test_hash_bicimi_ve_dogrulama`, `test_ayni_parola_farkli_tuz_farkli_hash`, `test_bozuk_hash_dogrulanmaz`, `test_yeniden_hashlenmeli`, `test_token_ozeti_sabit_ve_tek_yonlu`, `test_kayit_parolayi_duz_metin_saklamaz`, `test_kayit_dogrulama`, `test_ayni_eposta_buyuk_kucuk_harf_farki_ile_tekrar_kayit_olamaz`, `test_basarili_giris_token_dondurur`, `test_dusuk_turlu_hash_basarili_giriste_guncel_ture_yukseltilir`, `test_yanlis_parola_ve_olmayan_hesap_ayni_mesaji_verir`, `test_bes_hatali_denemede_hesap_kilitlenir_ve_sure_sonunda_acilir`, `test_basarili_giris_sayaci_sifirlar`, `test_bosta_kalan_oturum_kapanir`, `test_mutlak_oturum_suresi_dolar`, `test_cikis_tokeni_gecersiz_kilar`, `test_sahte_token_reddedilir`, `test_parola_degisince_eski_oturumlar_kapanir`, `test_hasta_personel_hesabi_acamaz`, `test_yonetici_personel_hesabi_acabilir`, `test_giris_yapmamis_aktor_reddedilir` | 199 | [göster](kodlar/08_testler.md#teststest_guvenlik_ve_authpy) |
| [`tests/test_parola_sifirlama.py`](../tests/test_parola_sifirlama.py) | Şifremi unuttum (S1–S5) ve şifre değiştirme. | Fonksiyonlar: `_kod`, `test_kod_gonderilir_ve_sifre_yenilenir`, `test_S1_kayitsiz_adres_icin_ayni_yanit_ve_kod_ise_yaramaz`, `test_S2_kod_duz_metin_saklanmaz`, `test_S3_kodun_suresi_dolar`, `test_S3_yeni_kod_istenince_eskisi_gecersiz`, `test_S4_hatali_deneme_siniri_ve_sayac_kalici`, `test_S4_yeni_kod_icin_bekleme_suresi`, `test_yeni_sifre_kurali_kod_harcanmadan_denetlenir`, `test_S5_oturumlar_kapanir_ve_kilit_kalkar`, `test_kod_kullanildiktan_sonra_tekrar_kullanilamaz`, `test_sms_kanalinda_kod_telefona_gider_ve_ekranda_gosterilmez`, `test_sifre_degistirme_tekrar_ve_ayni_sifre_kontrolu`, `test_noktali_yazim_hatasi_adres_reddedilir`, `test_gecerli_adresler_kabul_edilir`, `test_gecersiz_kod_mesaji_adresi_hatirlatir` | 153 | [göster](kodlar/08_testler.md#teststest_parola_sifirlamapy) |
| [`tests/test_randevu.py`](../tests/test_randevu.py) | Hafta 6: slot modeli, çakışma kontrolü, durum makinesi, sahiplik (K1-K9). | Fonksiyonlar: `test_slot_uretimi`, `test_slot_suresi_bolunmuyorsa_artan_sure_kullanilmaz`, `test_durum_makinesi`, `test_musait_slotlar_dolu_slotu_isaretler`, `test_gecmis_slotlar_listelenmez`, `test_hafta_sonu_plan_yok`, `test_ilk_musait_slot`, `test_randevu_alma_ve_gecmis_kaydi`, `test_K1_plan_disi_saat_reddedilir`, `test_K2_gecmis_ve_cok_ileri_tarih`, `test_K3_ayni_slot_iki_hastaya_verilemez`, `test_K3_veritabani_unique_indeksi_son_savunma_hatti`, `test_K3_iptal_edilen_slot_yeniden_alinabilir`, `test_K4_hasta_ayni_saatte_iki_randevu_alamaz`, `test_K5_ayni_gun_ayni_bolum_tek_randevu`, `test_K6_aktif_randevu_limiti`, `test_K7_hasta_son_iki_saatte_iptal_edemez_personel_edebilir`, `test_K8_gecersiz_gecis_reddedilir_gecerli_akis_kaydedilir`, `test_gelecek_gunun_randevusu_geldi_isaretlenemez`, `test_K9_hasta_baskasinin_randevusunu_goremez_iptal_edemez`, `test_K9_hasta_baskasi_adina_randevu_alamaz`, `test_K9_personel_baska_bolumu_yonetemez`, `test_hasta_durum_degistiremez`, `test_personel_kendi_bolumune_hasta_adina_randevu_verir` | 203 | [göster](kodlar/08_testler.md#teststest_randevupy) |
| [`tests/test_sehir_ve_poliklinik.py`](../tests/test_sehir_ve_poliklinik.py) | Sürüm 1.1: il / hastane, genişletilmiş poliklinik listesi, hastanın iptal nedeni. | Fonksiyonlar: `tam`, `_kullanici`, `test_81_il_ve_her_ilde_bir_hastane`, `test_her_ilde_her_poliklinikte_doktor_var`, `test_tamamla_tekrar_calistirilabilir`, `test_tamamla_bos_veritabanina_dokunmaz`, `test_bolumler_turkce_alfabe_sirasinda`, `test_turkce_siralama_anahtari`, `test_bolum_doktorlari_ile_gore_suzulur`, `test_ilk_musait_slot_yalnizca_secilen_ilde_aranir`, `test_istatistik_il_filtresi`, `test_doktor_istatistigi_kendi_iliyle_sinirli`, `test_kayitta_il_secilir_ve_sonra_degistirilebilir`, `test_il_secimi_yalnizca_hastaya_acik`, `test_ornek_hastalarin_ili_ankara`, `test_yeni_poliklinik_yonlendirmesi`, `test_disari_kelimesi_dis_belirtisi_sayilmaz`, `test_hastanin_sectigi_iptal_nedeni_kaydedilir`, `test_istatistik_varsayilan_ili_en_yogun_il`, `test_her_ilde_her_poliklinikte_secilebilir_doktorlar_var` | 206 | [göster](kodlar/08_testler.md#teststest_sehir_ve_poliklinikpy) |
| [`tests/test_surum_1_2.py`](../tests/test_surum_1_2.py) | Sürüm 1.2: e-posta doğrulama, resmi tatiller, saat değiştirme, bekleme listesi, KVKK, doktor yönetimi. | Fonksiyonlar: `_kullanici`, `_ankaraya_bagla`, `test_yeni_hesap_dogrulanmadan_giris_yapamaz`, `test_dogrulama_kodu_ozet_olarak_saklanir_ve_deneme_siniri`, `test_yeni_kod_icin_bekleme_ve_eski_kod_gecersiz`, `test_kayitsiz_ya_da_dogrulanmis_adres_icin_ayni_mesaj`, `test_dogrulanmamis_hesap_24_saat_sonra_yeniden_kayda_yer_acar`, `test_sifre_yenileme_epostayi_dogrular`, `test_tatil_takvimi`, `test_resmi_tatilde_randevu_verilmez`, `test_randevu_saati_ve_doktoru_degistirilir`, `test_tasima_basarisizsa_eski_randevu_kalir`, `test_tasima_kurallari`, `test_iptal_edilen_saat_siradaki_hastaya_bildirilir`, `test_acilan_saati_baskasi_alirsa_hasta_siraya_doner`, `test_doktor_tercihi_olan_hastaya_baska_doktorun_saati_bildirilmez`, `test_tasima_da_bekleme_listesine_yer_acar`, `test_listeden_cikilir`, `test_verilerimi_indir`, `test_veri_pdf_varsayilan_olarak_masaustune_yazilir`, `test_veri_pdf_yazi_tipi_yoksa_da_uretilir`, `test_hesap_silme_anonimlestirir`, `test_yakin_randevusu_olan_hesap_silinemez`, `test_yonetici_doktor_ekler_ve_takvimi_acilir`, `test_gecersiz_plan_reddedilir_ve_doktor_eklenmez`, `test_yalnizca_yonetici_doktor_yonetir`, `test_plan_degisikligi_ve_pasif_yapma_gelecek_randevuyu_korur` | 325 | [göster](kodlar/08_testler.md#teststest_surum_1_2py) |
| [`tests/test_veritabani_ve_entegrasyon.py`](../tests/test_veritabani_ve_entegrasyon.py) | Hafta 4 (şema, kısıtlar, migration) ve uçtan uca entegrasyon testi. | Fonksiyonlar: `test_migrationlar_sirali_ve_tekrar_calistirilabilir`, `test_yabanci_anahtar_kisiti_calisir`, `test_restrict_bolum_personeli_varken_silinemez`, `test_cascade_hasta_silinince_randevulari_silinir`, `test_check_kisitlari`, `test_islem_hata_olursa_geri_alinir`, `test_ornek_veri_kvkk_uyumlu_ve_tutarli`, `test_uctan_uca_hasta_akisi` | 120 | [göster](kodlar/08_testler.md#teststest_veritabani_ve_entegrasyonpy) |
| [`tests/test_yonlendirme.py`](../tests/test_yonlendirme.py) | Hafta 7 ve 10: kural tabanlı yönlendirme, yapay zekâ çıktı doğrulama, hibrit geri dönüş. | Fonksiyonlar: `baglam`, `test_normallestirme`, `test_metinden_belirti_buyuk_harf_ve_turkce_karakter`, `test_kirmizi_bayrak_acil_uyari_verir`, `test_yuksek_siddet_acil_uyari_verir`, `test_puanlama_ve_alternatifler`, `test_tek_belirtili_oneri_daha_dusuk_guven`, `test_eslesme_yoksa_dahiliye_dusuk_guven`, `test_cocuk_hasta_pediatriye`, `test_kelime_basi_eslesmesi_yanlis_pozitif_vermez`, `test_degerlendirme_kaydedilir`, `test_belirti_dogrulama`, `test_personel_belirti_kaydi_olusturamaz`, `test_gecerli_cikti_kabul_edilir`, `test_gecersiz_cikti_reddedilir`, `hibrit`, `test_ai_gecerli_ve_eminse_ai_sonucu`, `test_ai_basarisizsa_kurala_doner`, `test_acil_bayragi_kural_ya_da_ai_derse_acil`, `test_isteme_kisisel_veri_gitmez_ve_metin_veri_olarak_isaretlenir`, `test_ai_cagrisi_gunluge_yazilir`, `test_ai_kapaliysa_kural_kullanilir`, `test_ai_kimlik_bilgisi_algilama` | 209 | [göster](kodlar/08_testler.md#teststest_yonlendirmepy) |

## Araçlar

Exe derleme, ekran görüntüsü, simge üretimi, OOP gösterimi.

| Dosya | Ne işe yarar | İçinde | Satır | Kodu |
|---|---|---|---:|---|
| [`hrys.spec`](../hrys.spec) | PyInstaller derleme ayarı: exe'ye hangi dosyaların gireceği. | — | 61 | [göster](kodlar/09_araclar.md#hrysspec) |
| [`tools/ekran_goruntusu.py`](../tools/ekran_goruntusu.py) | Arayüz duman testi + ekran görüntüsü üretici. | Sınıflar: `HataToplayici`, `Olay` · Fonksiyonlar: `bul`, `main` | 215 | [göster](kodlar/09_araclar.md#toolsekran_goruntusupy) |
| [`tools/exe_derle.py`](../tools/exe_derle.py) | Windows dağıtım paketini üretir: dist/HRYS-windows.zip (içinde HRYS/HRYS.exe). | Fonksiyonlar: `istemci_bul`, `istemciyi_ac`, `main` | 92 | [göster](kodlar/09_araclar.md#toolsexe_derlepy) |
| [`tools/ikon_uret.py`](../tools/ikon_uret.py) | Uygulama simgesini üretir (assets/icon.png ve assets/icon.ico) — yalnızca standart kütüphane. | Fonksiyonlar: `piksel`, `png`, `ico` | 60 | [göster](kodlar/09_araclar.md#toolsikon_uretpy) |
| [`tools/kodlari_topla.py`](../tools/kodlari_topla.py) | Projenin tüm kodunu okunabilir belgelerde toplar: "ne nerede?" | Fonksiyonlar: `_goreli`, `_dosyalar`, `_grup`, `_bilgi`, `_capa`, `_icindekiler`, `_kimlik`, `_renkli_kod`, `html_yaz`, `main` | 487 | [göster](kodlar/09_araclar.md#toolskodlari_toplapy) |
| [`tools/nesne_ornekleri.py`](../tools/nesne_ornekleri.py) | Nesne yönelimli programlama kavramlarını projenin GERÇEK sınıflarıyla gösterir. | Fonksiyonlar: `baslik` | 77 | [göster](kodlar/09_araclar.md#toolsnesne_ornekleripy) |
