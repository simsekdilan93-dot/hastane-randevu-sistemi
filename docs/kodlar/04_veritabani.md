# Veritabanı

SQLite bağlantısı, migration'lar (tablolar), repository'ler (SQL sorguları) ve örnek veri.

23 dosya · 1810 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`app/data/migrations/001_cekirdek_sema.sql`](#appdatamigrations001_cekirdek_semasql) — 001: Çekirdek şema (Hafta 4)
- [`app/data/migrations/002_kimlik_dogrulama.sql`](#appdatamigrations002_kimlik_dogrulamasql) — 002: Kimlik doğrulama (Hafta 5)
- [`app/data/migrations/003_randevu_durum_gecmisi.sql`](#appdatamigrations003_randevu_durum_gecmisisql) — 003: Randevu durum geçmişi (Hafta 6)
- [`app/data/migrations/004_bildirim.sql`](#appdatamigrations004_bildirimsql) — 004: Bildirim kuyruğu (Hafta 9)
- [`app/data/migrations/005_ai_gunlugu.sql`](#appdatamigrations005_ai_gunlugusql) — 005: Yapay zekâ çağrı günlüğü (Hafta 10)
- [`app/data/migrations/006_indeks_iyilestirme.sql`](#appdatamigrations006_indeks_iyilestirmesql) — 006: İndeks iyileştirmesi (Hafta 13 — performans incelemesi)
- [`app/data/migrations/007_sehir_hastane.sql`](#appdatamigrations007_sehir_hastanesql) — 007: Şehir ve hastane (randevu alırken il seçimi)
- [`app/data/migrations/008_parola_sifirlama.sql`](#appdatamigrations008_parola_sifirlamasql) — 008: "Şifremi unuttum" için tek kullanımlık doğrulama kodları
- [`app/data/migrations/009_dogrulama_bekleme_kvkk.sql`](#appdatamigrations009_dogrulama_bekleme_kvkksql) — 009: E-posta doğrulama, bekleme listesi, KVKK hesap silme (sürüm 1.2)
- [`app/data/migrator.py`](#appdatamigratorpy) — Basit migration çalıştırıcısı.
- [`app/data/repositories/__init__.py`](#appdatarepositories__init__py) — Repository sınıflarını tek yerden dışa açar.
- [`app/data/repositories/base.py`](#appdatarepositoriesbasepy) — Generic repository temel sınıfı.
- [`app/data/repositories/bekleme_repo.py`](#appdatarepositoriesbekleme_repopy) — Bekleme listesi tablosunun SQL sorguları.
- [`app/data/repositories/belirti_repo.py`](#appdatarepositoriesbelirti_repopy) — Belirtiler, belirti-bölüm kuralları ve şikâyet kayıtlarının SQL sorguları.
- [`app/data/repositories/bolum_repo.py`](#appdatarepositoriesbolum_repopy) — Bölüm, çalışma planı, şehir ve hastane tablolarının SQL sorguları.
- [`app/data/repositories/diger_repo.py`](#appdatarepositoriesdiger_repopy) — Oturum, bildirim ve yapay zekâ günlüğü repository'leri.
- [`app/data/repositories/dogrulama_repo.py`](#appdatarepositoriesdogrulama_repopy) — E-posta doğrulama kodlarının SQL sorguları.
- [`app/data/repositories/istatistik_repo.py`](#appdatarepositoriesistatistik_repopy) — Toplulaştırma (aggregation) sorguları: GROUP BY, COUNT, SUM, CASE.
- [`app/data/repositories/kullanici_repo.py`](#appdatarepositorieskullanici_repopy) — Kullanıcı, hasta ve personel tablolarının SQL sorguları.
- [`app/data/repositories/randevu_repo.py`](#appdatarepositoriesrandevu_repopy) — Randevu ve randevu durum geçmişinin SQL sorguları.
- [`app/data/repositories/sifirlama_repo.py`](#appdatarepositoriessifirlama_repopy) — "Şifremi unuttum" kodlarının SQL sorguları.
- [`app/data/seed.py`](#appdataseedpy) — Sentetik örnek veri (KVKK uyumlu).
- [`app/data/veritabani.py`](#appdataveritabanipy) — SQLite bağlantı yönetimi ve işlem (transaction) desteği.

---

## `app/data/migrations/001_cekirdek_sema.sql`

**Ne işe yarar:** 001: Çekirdek şema (Hafta 4)

**Dosya:** [`app/data/migrations/001_cekirdek_sema.sql`](../../app/data/migrations/001_cekirdek_sema.sql) · 122 satır

````sql
-- 001: Çekirdek şema (Hafta 4)
-- Varlıklar: bolum, kullanici, hasta, personel, calisma_plani, belirti,
--            bolum_belirti (N-N), belirti_kaydi, belirti_kaydi_belirti (N-N), randevu
-- Normalizasyon: her tablo 3NF'dir. Örn. bölüm adı randevu tablosunda tekrar
-- edilmez, yalnızca bolum_id (yabancı anahtar) tutulur.

-- Poliklinikler
CREATE TABLE bolum (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    kod         TEXT    NOT NULL UNIQUE,
    ad          TEXT    NOT NULL UNIQUE,
    aciklama    TEXT    NOT NULL DEFAULT '',
    aktif       INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
);

-- Ortak kullanıcı bilgileri (kimlik doğrulama burada yapılır)
CREATE TABLE kullanici (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    eposta       TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    parola_hash  TEXT    NOT NULL,
    rol          TEXT    NOT NULL CHECK (rol IN ('hasta', 'personel', 'yonetici')),
    ad           TEXT    NOT NULL CHECK (length(ad) > 0),
    soyad        TEXT    NOT NULL CHECK (length(soyad) > 0),
    telefon      TEXT,
    aktif        INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1)),
    olusturma    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'))
);

-- Hasta profili: kullanici ile 1-1 (kullanici_id UNIQUE)
CREATE TABLE hasta (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id  INTEGER NOT NULL UNIQUE REFERENCES kullanici(id) ON DELETE CASCADE,
    dogum_tarihi  TEXT    NOT NULL,
    cinsiyet      TEXT    CHECK (cinsiyet IN ('K', 'E', 'D'))
);

-- Personel profili: kullanici ile 1-1, bolum ile N-1
CREATE TABLE personel (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id  INTEGER NOT NULL UNIQUE REFERENCES kullanici(id) ON DELETE CASCADE,
    bolum_id      INTEGER NOT NULL REFERENCES bolum(id) ON DELETE RESTRICT,
    unvan         TEXT    NOT NULL
);
CREATE INDEX ix_personel_bolum ON personel(bolum_id);

-- Haftalık çalışma planı (slotlar buradan üretilir)
CREATE TABLE calisma_plani (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    personel_id    INTEGER NOT NULL REFERENCES personel(id) ON DELETE CASCADE,
    haftanin_gunu  INTEGER NOT NULL CHECK (haftanin_gunu BETWEEN 0 AND 6),
    baslangic      TEXT    NOT NULL,   -- 'SS:DD'
    bitis          TEXT    NOT NULL,
    slot_dakika    INTEGER NOT NULL DEFAULT 15 CHECK (slot_dakika BETWEEN 5 AND 120),
    CHECK (baslangic < bitis),
    UNIQUE (personel_id, haftanin_gunu)
);

-- Belirti kataloğu
CREATE TABLE belirti (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    kod                TEXT    NOT NULL UNIQUE,
    ad                 TEXT    NOT NULL UNIQUE,
    anahtar_kelimeler  TEXT    NOT NULL DEFAULT '',   -- virgülle ayrılmış eş anlamlılar
    kirmizi_bayrak     INTEGER NOT NULL DEFAULT 0 CHECK (kirmizi_bayrak IN (0, 1))
);

-- N-N: hangi belirti hangi bölümle ne ağırlıkta ilişkili (yönlendirme kuralları)
CREATE TABLE bolum_belirti (
    bolum_id    INTEGER NOT NULL REFERENCES bolum(id) ON DELETE CASCADE,
    belirti_id  INTEGER NOT NULL REFERENCES belirti(id) ON DELETE CASCADE,
    agirlik     INTEGER NOT NULL DEFAULT 5 CHECK (agirlik BETWEEN 1 AND 10),
    PRIMARY KEY (bolum_id, belirti_id)
);
CREATE INDEX ix_bolum_belirti_belirti ON bolum_belirti(belirti_id);

-- Hastanın girdiği belirti kaydı ve sistemin ürettiği öneri
CREATE TABLE belirti_kaydi (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    hasta_id           INTEGER NOT NULL REFERENCES hasta(id) ON DELETE CASCADE,
    serbest_metin      TEXT    NOT NULL DEFAULT '',
    siddet             INTEGER NOT NULL CHECK (siddet BETWEEN 1 AND 10),
    sure_gun           INTEGER NOT NULL CHECK (sure_gun BETWEEN 0 AND 3650),
    onerilen_bolum_id  INTEGER REFERENCES bolum(id) ON DELETE SET NULL,
    yontem             TEXT    NOT NULL CHECK (yontem IN ('kural', 'yapay_zeka')),
    guven              REAL    NOT NULL CHECK (guven BETWEEN 0 AND 1),
    gerekce            TEXT    NOT NULL DEFAULT '',
    acil_uyari         INTEGER NOT NULL DEFAULT 0 CHECK (acil_uyari IN (0, 1)),
    olusturma          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'))
);
CREATE INDEX ix_belirti_kaydi_hasta ON belirti_kaydi(hasta_id, olusturma);

-- N-N: bir kayıtta birden çok belirti seçilebilir
CREATE TABLE belirti_kaydi_belirti (
    belirti_kaydi_id  INTEGER NOT NULL REFERENCES belirti_kaydi(id) ON DELETE CASCADE,
    belirti_id        INTEGER NOT NULL REFERENCES belirti(id) ON DELETE RESTRICT,
    PRIMARY KEY (belirti_kaydi_id, belirti_id)
);

-- Randevular
CREATE TABLE randevu (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    hasta_id          INTEGER NOT NULL REFERENCES hasta(id) ON DELETE CASCADE,
    personel_id       INTEGER NOT NULL REFERENCES personel(id) ON DELETE RESTRICT,
    bolum_id          INTEGER NOT NULL REFERENCES bolum(id) ON DELETE RESTRICT,
    baslangic         TEXT    NOT NULL,   -- 'YYYY-AA-GG SS:DD'
    bitis             TEXT    NOT NULL,
    durum             TEXT    NOT NULL DEFAULT 'planlandi'
                      CHECK (durum IN ('planlandi', 'onaylandi', 'geldi', 'tamamlandi', 'iptal', 'gelmedi')),
    notlar            TEXT,
    iptal_nedeni      TEXT,
    belirti_kaydi_id  INTEGER REFERENCES belirti_kaydi(id) ON DELETE SET NULL,
    olusturma         TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime')),
    guncelleme        TEXT,
    CHECK (baslangic < bitis)
);
-- Çakışma koruması (veritabanı düzeyinde son savunma hattı):
-- aynı doktorun aynı başlangıç saatinde iptal edilmemiş iki randevusu olamaz.
CREATE UNIQUE INDEX ux_randevu_doktor_slot ON randevu(personel_id, baslangic) WHERE durum <> 'iptal';
-- Sık sorgular için indeksler
CREATE INDEX ix_randevu_hasta_tarih ON randevu(hasta_id, baslangic);
CREATE INDEX ix_randevu_bolum_tarih ON randevu(bolum_id, baslangic);
CREATE INDEX ix_randevu_durum ON randevu(durum);
````

---

## `app/data/migrations/002_kimlik_dogrulama.sql`

**Ne işe yarar:** 002: Kimlik doğrulama (Hafta 5)

**Dosya:** [`app/data/migrations/002_kimlik_dogrulama.sql`](../../app/data/migrations/002_kimlik_dogrulama.sql) · 16 satır

````sql
-- 002: Kimlik doğrulama (Hafta 5)
-- Başarısız giriş sayacı + geçici hesap kilidi ve sunucu tarafı oturum tablosu.

ALTER TABLE kullanici ADD COLUMN basarisiz_giris INTEGER NOT NULL DEFAULT 0;
ALTER TABLE kullanici ADD COLUMN kilit_bitis TEXT;
ALTER TABLE kullanici ADD COLUMN son_giris TEXT;

-- Token'ın kendisi değil SHA-256 özeti saklanır.
CREATE TABLE oturum (
    token_ozeti   TEXT    PRIMARY KEY,
    kullanici_id  INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    olusturma     TEXT    NOT NULL,
    son_etkinlik  TEXT    NOT NULL,
    bitis         TEXT    NOT NULL   -- mutlak bitiş zamanı
);
CREATE INDEX ix_oturum_kullanici ON oturum(kullanici_id);
````

---

## `app/data/migrations/003_randevu_durum_gecmisi.sql`

**Ne işe yarar:** 003: Randevu durum geçmişi (Hafta 6)

**Dosya:** [`app/data/migrations/003_randevu_durum_gecmisi.sql`](../../app/data/migrations/003_randevu_durum_gecmisi.sql) · 13 satır

````sql
-- 003: Randevu durum geçmişi (Hafta 6)
-- Her durum değişikliği kim tarafından, ne zaman, neden yapıldı: denetim izi.

CREATE TABLE randevu_durum_gecmisi (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    randevu_id     INTEGER NOT NULL REFERENCES randevu(id) ON DELETE CASCADE,
    eski_durum     TEXT,
    yeni_durum     TEXT    NOT NULL,
    degistiren_id  INTEGER REFERENCES kullanici(id) ON DELETE SET NULL,
    aciklama       TEXT,
    zaman          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'))
);
CREATE INDEX ix_durum_gecmisi_randevu ON randevu_durum_gecmisi(randevu_id);
````

---

## `app/data/migrations/004_bildirim.sql`

**Ne işe yarar:** 004: Bildirim kuyruğu (Hafta 9)

**Dosya:** [`app/data/migrations/004_bildirim.sql`](../../app/data/migrations/004_bildirim.sql) · 21 satır

````sql
-- 004: Bildirim kuyruğu (Hafta 9)
-- Onay / hatırlatma / iptal mesajları burada sıraya alınır, zamanlayıcı gönderir.

CREATE TABLE bildirim (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    randevu_id       INTEGER NOT NULL REFERENCES randevu(id) ON DELETE CASCADE,
    tur              TEXT    NOT NULL CHECK (tur IN ('onay', 'hatirlatma', 'iptal')),
    kanal            TEXT    NOT NULL CHECK (kanal IN ('konsol', 'eposta', 'sms')),
    alici            TEXT    NOT NULL,
    mesaj            TEXT    NOT NULL,
    planlanan_zaman  TEXT    NOT NULL,
    durum            TEXT    NOT NULL DEFAULT 'bekliyor'
                     CHECK (durum IN ('bekliyor', 'gonderildi', 'basarisiz', 'iptal')),
    deneme_sayisi    INTEGER NOT NULL DEFAULT 0,
    son_hata         TEXT,
    gonderim_zamani  TEXT,
    dis_kimlik       TEXT
);
-- Zamanlayıcının "zamanı gelmiş bekleyen bildirimler" sorgusu için
CREATE INDEX ix_bildirim_bekleyen ON bildirim(durum, planlanan_zaman);
CREATE INDEX ix_bildirim_randevu ON bildirim(randevu_id);
````

---

## `app/data/migrations/005_ai_gunlugu.sql`

**Ne işe yarar:** 005: Yapay zekâ çağrı günlüğü (Hafta 10)

**Dosya:** [`app/data/migrations/005_ai_gunlugu.sql`](../../app/data/migrations/005_ai_gunlugu.sql) · 16 satır

````sql
-- 005: Yapay zekâ çağrı günlüğü (Hafta 10)
-- Her LLM çağrısının istem sürümü, ham çıktısı ve doğrulama sonucu saklanır
-- (şeffaflık ve hata ayıklama için). Kişisel veri (ad, e-posta) GÖNDERİLMEZ ve saklanmaz.

CREATE TABLE ai_gunlugu (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    belirti_kaydi_id  INTEGER REFERENCES belirti_kaydi(id) ON DELETE SET NULL,
    model             TEXT    NOT NULL,
    istem_surumu      TEXT    NOT NULL,
    girdi_ozeti       TEXT    NOT NULL,
    ham_cikti         TEXT,
    gecerli           INTEGER NOT NULL CHECK (gecerli IN (0, 1)),
    hata              TEXT,
    sure_ms           INTEGER,
    zaman             TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'))
);
````

---

## `app/data/migrations/006_indeks_iyilestirme.sql`

**Ne işe yarar:** 006: İndeks iyileştirmesi (Hafta 13 — performans incelemesi)

**Dosya:** [`app/data/migrations/006_indeks_iyilestirme.sql`](../../app/data/migrations/006_indeks_iyilestirme.sql) · 9 satır

````sql
-- 006: İndeks iyileştirmesi (Hafta 13 — performans incelemesi)
-- EXPLAIN QUERY PLAN ile görüldü ki doktor çakışma sorgusu, kısmi UNIQUE indeks
-- (ux_randevu_doktor_slot) yerine düşük seçicilikli ix_randevu_durum indeksini
-- kullanıyordu. 'durum' sütununda yalnızca 6 farklı değer olduğu için bu indeks
-- tablonun büyük kısmını taramaya yol açar. Kaldırıldı; sorgu kısmi indeksin
-- koşulunu (durum <> 'iptal') içerecek şekilde güncellendi.
-- Uygulanmış bir migration DEĞİŞTİRİLMEZ; düzeltme yeni bir migration olarak eklenir.

DROP INDEX IF EXISTS ix_randevu_durum;
````

---

## `app/data/migrations/007_sehir_hastane.sql`

**Ne işe yarar:** 007: Şehir ve hastane (randevu alırken il seçimi)

**Dosya:** [`app/data/migrations/007_sehir_hastane.sql`](../../app/data/migrations/007_sehir_hastane.sql) · 107 satır

````sql
-- 007: Şehir ve hastane (randevu alırken il seçimi)
-- Yapı: sehir 1-N hastane 1-N personel. Hasta isteğe bağlı olarak bir il seçer; randevu ekranı
-- bu ili varsayılan alır. İller sabit başvuru verisidir (plaka kodu = id), bu yüzden migration
-- içinde eklenir. Hastaneler ve doktorlar sentetik veridir (app/data/seed.py -> tamamla).

CREATE TABLE sehir (
    id  INTEGER PRIMARY KEY,                 -- plaka kodu
    ad  TEXT    NOT NULL UNIQUE
);

CREATE TABLE hastane (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    sehir_id  INTEGER NOT NULL REFERENCES sehir(id) ON DELETE RESTRICT,
    ad        TEXT    NOT NULL,
    UNIQUE (sehir_id, ad)
);

-- Mevcut doktorlar için NULL kalabilir (eski kayıtlar); seed.tamamla bir hastaneye atar.
ALTER TABLE personel ADD COLUMN hastane_id INTEGER REFERENCES hastane(id) ON DELETE RESTRICT;
ALTER TABLE hasta ADD COLUMN sehir_id INTEGER REFERENCES sehir(id) ON DELETE SET NULL;

-- Randevu ekranındaki "bu ildeki bu bölümün doktorları" sorgusu için
CREATE INDEX ix_personel_bolum_hastane ON personel(bolum_id, hastane_id);
CREATE INDEX ix_hastane_sehir ON hastane(sehir_id);

INSERT INTO sehir (id, ad) VALUES
    (1, 'Adana'),
    (2, 'Adıyaman'),
    (3, 'Afyonkarahisar'),
    (4, 'Ağrı'),
    (5, 'Amasya'),
    (6, 'Ankara'),
    (7, 'Antalya'),
    (8, 'Artvin'),
    (9, 'Aydın'),
    (10, 'Balıkesir'),
    (11, 'Bilecik'),
    (12, 'Bingöl'),
    (13, 'Bitlis'),
    (14, 'Bolu'),
    (15, 'Burdur'),
    (16, 'Bursa'),
    (17, 'Çanakkale'),
    (18, 'Çankırı'),
    (19, 'Çorum'),
    (20, 'Denizli'),
    (21, 'Diyarbakır'),
    (22, 'Edirne'),
    (23, 'Elazığ'),
    (24, 'Erzincan'),
    (25, 'Erzurum'),
    (26, 'Eskişehir'),
    (27, 'Gaziantep'),
    (28, 'Giresun'),
    (29, 'Gümüşhane'),
    (30, 'Hakkari'),
    (31, 'Hatay'),
    (32, 'Isparta'),
    (33, 'Mersin'),
    (34, 'İstanbul'),
    (35, 'İzmir'),
    (36, 'Kars'),
    (37, 'Kastamonu'),
    (38, 'Kayseri'),
    (39, 'Kırklareli'),
    (40, 'Kırşehir'),
    (41, 'Kocaeli'),
    (42, 'Konya'),
    (43, 'Kütahya'),
    (44, 'Malatya'),
    (45, 'Manisa'),
    (46, 'Kahramanmaraş'),
    (47, 'Mardin'),
    (48, 'Muğla'),
    (49, 'Muş'),
    (50, 'Nevşehir'),
    (51, 'Niğde'),
    (52, 'Ordu'),
    (53, 'Rize'),
    (54, 'Sakarya'),
    (55, 'Samsun'),
    (56, 'Siirt'),
    (57, 'Sinop'),
    (58, 'Sivas'),
    (59, 'Tekirdağ'),
    (60, 'Tokat'),
    (61, 'Trabzon'),
    (62, 'Tunceli'),
    (63, 'Şanlıurfa'),
    (64, 'Uşak'),
    (65, 'Van'),
    (66, 'Yozgat'),
    (67, 'Zonguldak'),
    (68, 'Aksaray'),
    (69, 'Bayburt'),
    (70, 'Karaman'),
    (71, 'Kırıkkale'),
    (72, 'Batman'),
    (73, 'Şırnak'),
    (74, 'Bartın'),
    (75, 'Ardahan'),
    (76, 'Iğdır'),
    (77, 'Yalova'),
    (78, 'Karabük'),
    (79, 'Kilis'),
    (80, 'Osmaniye'),
    (81, 'Düzce');
````

---

## `app/data/migrations/008_parola_sifirlama.sql`

**Ne işe yarar:** 008: "Şifremi unuttum" için tek kullanımlık doğrulama kodları

**Dosya:** [`app/data/migrations/008_parola_sifirlama.sql`](../../app/data/migrations/008_parola_sifirlama.sql) · 18 satır

````sql
-- 008: "Şifremi unuttum" için tek kullanımlık doğrulama kodları
-- Kayıt e-posta adresine göre tutulur (kullanici_id NULL olabilir): sistemde olmayan bir adres
-- için de satır açılır. Böylece "bu e-posta kayıtlı mı?" sorusu yanıttan, süreden ya da
-- bekleme kuralından anlaşılamaz (hesap numaralandırmasına karşı). Kodun kendisi değil,
-- SHA-256 özeti saklanır.

CREATE TABLE parola_sifirlama (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    eposta         TEXT    NOT NULL,
    kullanici_id   INTEGER REFERENCES kullanici(id) ON DELETE CASCADE,
    kod_ozeti      TEXT    NOT NULL,
    olusturma      TEXT    NOT NULL,
    son_gecerlilik TEXT    NOT NULL,
    deneme         INTEGER NOT NULL DEFAULT 0 CHECK (deneme >= 0),
    kullanildi     INTEGER NOT NULL DEFAULT 0 CHECK (kullanildi IN (0, 1))
);

CREATE INDEX ix_parola_sifirlama_eposta ON parola_sifirlama(eposta, olusturma);
````

---

## `app/data/migrations/009_dogrulama_bekleme_kvkk.sql`

**Ne işe yarar:** 009: E-posta doğrulama, bekleme listesi, KVKK hesap silme (sürüm 1.2)

**Dosya:** [`app/data/migrations/009_dogrulama_bekleme_kvkk.sql`](../../app/data/migrations/009_dogrulama_bekleme_kvkk.sql) · 41 satır

````sql
-- 009: E-posta doğrulama, bekleme listesi, KVKK hesap silme (sürüm 1.2)

-- E-posta doğrulama: eski hesaplar doğrulanmış sayılır (DEFAULT 1); yeni hasta kayıtları 0 ile açılır
-- ve kod girilene kadar giriş yapamaz. Yanlış yazılmış bir adresle açılan hesap böylece kullanılamaz.
ALTER TABLE kullanici ADD COLUMN eposta_dogrulandi INTEGER NOT NULL DEFAULT 1 CHECK (eposta_dogrulandi IN (0, 1));
-- KVKK: hesabı silinen hastanın kimlik bilgileri anonimleştirilir; satır istatistik ve tıbbi kayıt
-- bütünlüğü için kalır. Silinme zamanı burada tutulur.
ALTER TABLE kullanici ADD COLUMN silinme TEXT;

-- Kayıt sonrası e-posta doğrulama kodları (kodun kendisi değil SHA-256 özeti saklanır)
CREATE TABLE eposta_dogrulama (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id   INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    kod_ozeti      TEXT    NOT NULL,
    olusturma      TEXT    NOT NULL,
    son_gecerlilik TEXT    NOT NULL,
    deneme         INTEGER NOT NULL DEFAULT 0 CHECK (deneme >= 0),
    kullanildi     INTEGER NOT NULL DEFAULT 0 CHECK (kullanildi IN (0, 1))
);
CREATE INDEX ix_eposta_dogrulama_kullanici ON eposta_dogrulama(kullanici_id, olusturma);

-- Bekleme listesi: boş saat bulamayan hasta yazılır; o bölümde (ve ilde) bir randevu iptal edilince
-- sıradaki ilk hastaya açılan saat bildirilir (ilk gelen ilk bilgilendirilir).
CREATE TABLE bekleme_listesi (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    hasta_id           INTEGER NOT NULL REFERENCES hasta(id) ON DELETE CASCADE,
    bolum_id           INTEGER NOT NULL REFERENCES bolum(id) ON DELETE CASCADE,
    sehir_id           INTEGER NOT NULL REFERENCES sehir(id),
    personel_id        INTEGER REFERENCES personel(id) ON DELETE CASCADE,   -- NULL: doktor fark etmez
    olusturma          TEXT    NOT NULL,
    durum              TEXT    NOT NULL DEFAULT 'bekliyor'
                       CHECK (durum IN ('bekliyor', 'bildirildi', 'tamamlandi', 'cikti')),
    acilan_personel_id INTEGER REFERENCES personel(id) ON DELETE SET NULL,
    acilan_baslangic   TEXT,
    bildirim_zamani    TEXT,
    gonderildi         INTEGER NOT NULL DEFAULT 0 CHECK (gonderildi IN (0, 1))
);
-- Bir hasta aynı bölüm için listede en fazla bir kez bekleyebilir
CREATE UNIQUE INDEX ux_bekleme_hasta_bolum ON bekleme_listesi(hasta_id, bolum_id)
    WHERE durum IN ('bekliyor', 'bildirildi');
CREATE INDEX ix_bekleme_sira ON bekleme_listesi(bolum_id, sehir_id, durum, olusturma);
````

---

## `app/data/migrator.py`

**Ne işe yarar:** Basit migration çalıştırıcısı.

**İçinde:** Sınıflar: `Migrator`

**Dosya:** [`app/data/migrator.py`](../../app/data/migrator.py) · 64 satır

````python
"""Basit migration çalıştırıcısı.

`migrations/` klasöründeki `NNN_ad.sql` dosyaları numara sırasıyla çalıştırılır.
Hangi sürümlerin uygulandığı `sema_surumu` tablosunda tutulur; böylece
uygulama her açıldığında yalnızca yeni migration'lar uygulanır ve var olan
veri korunur. Şemayı elle değiştirmek yerine her değişiklik yeni bir dosya
olarak eklenir; bu da şema geçmişini sürüm kontrolünde izlenebilir kılar.
"""
from __future__ import annotations

import re
from pathlib import Path

from app.data.veritabani import Veritabani

MIGRATION_KLASORU = Path(__file__).parent / "migrations"
_DOSYA_DESENI = re.compile(r"^(\d{3})_(.+)\.sql$")


class Migrator:
    def __init__(self, db: Veritabani, klasor: Path = MIGRATION_KLASORU):
        self.db = db
        self.klasor = klasor

    def _dosyalar(self) -> list[tuple[int, str, Path]]:
        sonuc = []
        for yol in self.klasor.glob("*.sql"):
            eslesme = _DOSYA_DESENI.match(yol.name)
            if eslesme:
                sonuc.append((int(eslesme.group(1)), eslesme.group(2), yol))
        return sorted(sonuc)

    def uygulanan_surumler(self) -> set[int]:
        with self.db.baglanti() as bag:
            bag.execute(
                "CREATE TABLE IF NOT EXISTS sema_surumu ("
                " surum INTEGER PRIMARY KEY, ad TEXT NOT NULL,"
                " uygulanma TEXT NOT NULL DEFAULT (datetime('now','localtime')))"
            )
            return {r[0] for r in bag.execute("SELECT surum FROM sema_surumu")}

    def guncelle(self) -> list[str]:
        """Bekleyen migration'ları uygular, uygulananların adlarını döndürür."""
        uygulanan = self.uygulanan_surumler()
        yeni = []
        for surum, ad, yol in self._dosyalar():
            if surum in uygulanan:
                continue
            sql = yol.read_text(encoding="utf-8")
            with self.db.baglanti() as bag:
                # Her migration kendi transaction'ında: yarım kalan şema olmaz
                try:
                    bag.executescript(
                        f"BEGIN;\n{sql}\nINSERT INTO sema_surumu(surum, ad) VALUES ({surum}, '{ad}');\nCOMMIT;"
                    )
                except Exception:
                    if bag.in_transaction:
                        bag.execute("ROLLBACK")
                    raise
            yeni.append(yol.name)
        return yeni

    def mevcut_surum(self) -> int:
        return max(self.uygulanan_surumler(), default=0)
````

---

## `app/data/repositories/__init__.py`

**Ne işe yarar:** Repository sınıflarını tek yerden dışa açar.

**Dosya:** [`app/data/repositories/__init__.py`](../../app/data/repositories/__init__.py) · 12 satır

````python
from app.data.repositories.belirti_repo import BelirtiKaydiRepository, BelirtiRepository
from app.data.repositories.bolum_repo import (BolumRepository, CalismaPlaniRepository, HastaneRepository,
                                             SehirRepository)
from app.data.repositories.diger_repo import AiGunluguRepository, BildirimRepository, OturumRepository
from app.data.repositories.kullanici_repo import KullaniciRepository
from app.data.repositories.randevu_repo import RandevuRepository

__all__ = [
    "BelirtiKaydiRepository", "BelirtiRepository", "BolumRepository", "CalismaPlaniRepository",
    "AiGunluguRepository", "BildirimRepository", "OturumRepository", "KullaniciRepository",
    "RandevuRepository", "SehirRepository", "HastaneRepository",
]
````

---

## `app/data/repositories/base.py`

**Ne işe yarar:** Generic repository temel sınıfı.

**İçinde:** Sınıflar: `BaseRepository` · Fonksiyonlar: `dt_yaz`, `dt_yaz_sn`, `dt_oku`, `tarih_oku`

**Dosya:** [`app/data/repositories/base.py`](../../app/data/repositories/base.py) · 84 satır

````python
"""Generic repository temel sınıfı.

Repository deseni: SQL kodu yalnızca bu katmanda bulunur. Servisler tabloları
bilmez, yalnızca nesnelerle (Randevu, Hasta...) çalışır. Her repository
kendisine verilen bağlantı (transaction) üzerinde çalışır; böylece bir servis
birden çok repository'yi tek bir transaction içinde kullanabilir (Unit of Work).
"""
from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Generic, Iterable, TypeVar

T = TypeVar("T")

DT_BICIM = "%Y-%m-%d %H:%M"


def dt_yaz(deger: datetime | None) -> str | None:
    """Dakika hassasiyeti: randevu saatleri (slotlar) için. Biçim sabit olmalı, çünkü
    UNIQUE indeks ve aralık sorguları metin karşılaştırmasıyla çalışır."""
    return deger.strftime(DT_BICIM) if deger else None


def dt_yaz_sn(deger: datetime | None) -> str | None:
    """Saniye hassasiyeti: bildirim zamanlaması gibi saniyenin önemli olduğu alanlar için
    (Hata #1 — Retry-After: 30 sn dakikaya yuvarlanınca kayboluyordu)."""
    return deger.strftime("%Y-%m-%d %H:%M:%S") if deger else None


def dt_oku(deger: str | None) -> datetime | None:
    if not deger:
        return None
    for bicim in ("%Y-%m-%d %H:%M:%S", DT_BICIM):
        try:
            return datetime.strptime(deger, bicim)
        except ValueError:
            continue
    raise ValueError(f"Tarih çözümlenemedi: {deger}")


def tarih_oku(deger: str | None) -> date | None:
    return datetime.strptime(deger, "%Y-%m-%d").date() if deger else None


class BaseRepository(ABC, Generic[T]):
    tablo: str = ""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    # --- Alt sınıfların doldurması gereken kısım -------------------------
    @abstractmethod
    def _nesneye(self, satir: sqlite3.Row) -> T:
        """Veritabanı satırını model nesnesine dönüştürür."""

    def _secim_sql(self) -> str:
        """Varsayılan SELECT; JOIN gereken repository'ler bunu ezer (override)."""
        return f"SELECT * FROM {self.tablo}"

    # --- Ortak CRUD ------------------------------------------------------
    def _calistir(self, sql: str, parametreler: Iterable[Any] = ()) -> sqlite3.Cursor:
        # Parametreli sorgu (?): SQL enjeksiyonuna karşı koruma
        return self.bag.execute(sql, tuple(parametreler))

    def _liste(self, sql: str, parametreler: Iterable[Any] = ()) -> list[T]:
        return [self._nesneye(s) for s in self._calistir(sql, parametreler).fetchall()]

    def _tek(self, sql: str, parametreler: Iterable[Any] = ()) -> T | None:
        satir = self._calistir(sql, parametreler).fetchone()
        return self._nesneye(satir) if satir else None

    def getir(self, kimlik: int) -> T | None:
        return self._tek(f"{self._secim_sql()} WHERE {self.tablo}.id = ?", (kimlik,))

    def tumu(self) -> list[T]:
        return self._liste(f"{self._secim_sql()} ORDER BY {self.tablo}.id")

    def sil(self, kimlik: int) -> bool:
        return self._calistir(f"DELETE FROM {self.tablo} WHERE id = ?", (kimlik,)).rowcount > 0

    def sayi(self) -> int:
        return self._calistir(f"SELECT COUNT(*) FROM {self.tablo}").fetchone()[0]
````

---

## `app/data/repositories/bekleme_repo.py`

**Ne işe yarar:** Bekleme listesi tablosunun SQL sorguları.

**İçinde:** Sınıflar: `BeklemeListesiRepository`

**Dosya:** [`app/data/repositories/bekleme_repo.py`](../../app/data/repositories/bekleme_repo.py) · 84 satır

````python
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz_sn
from app.models.bekleme import BeklemeDurumu, BeklemeKaydi

AKTIF = ("bekliyor", "bildirildi")


class BeklemeListesiRepository(BaseRepository[BeklemeKaydi]):
    tablo = "bekleme_listesi"

    def _secim_sql(self) -> str:
        return (
            "SELECT bl.*, b.ad AS bolum_adi, s.ad AS sehir_adi,"
            " (SELECT k.ad || ' ' || k.soyad FROM personel p JOIN kullanici k ON k.id = p.kullanici_id"
            "   WHERE p.id = bl.personel_id) AS doktor_adi,"
            " (SELECT p.unvan || ' ' || k.ad || ' ' || k.soyad FROM personel p"
            "   JOIN kullanici k ON k.id = p.kullanici_id WHERE p.id = bl.acilan_personel_id) AS acilan_doktor_adi,"
            " CASE WHEN bl.durum = 'bekliyor' THEN (SELECT COUNT(*) FROM bekleme_listesi o"
            "   WHERE o.bolum_id = bl.bolum_id AND o.sehir_id = bl.sehir_id AND o.durum = 'bekliyor'"
            "   AND (o.olusturma < bl.olusturma OR (o.olusturma = bl.olusturma AND o.id <= bl.id))) END AS sira"
            " FROM bekleme_listesi bl JOIN bolum b ON b.id = bl.bolum_id JOIN sehir s ON s.id = bl.sehir_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> BeklemeKaydi:
        return BeklemeKaydi(
            id=s["id"], hasta_id=s["hasta_id"], bolum_id=s["bolum_id"], sehir_id=s["sehir_id"],
            personel_id=s["personel_id"], olusturma=dt_oku(s["olusturma"]), durum=BeklemeDurumu(s["durum"]),
            acilan_personel_id=s["acilan_personel_id"], acilan_baslangic=dt_oku(s["acilan_baslangic"]),
            bolum_adi=s["bolum_adi"], sehir_adi=s["sehir_adi"], doktor_adi=s["doktor_adi"],
            acilan_doktor_adi=s["acilan_doktor_adi"], sira=s["sira"])

    def getir(self, kimlik: int) -> BeklemeKaydi | None:   # tablo takma adı (bl) kullanıldığı için
        return self._tek(f"{self._secim_sql()} WHERE bl.id = ?", (kimlik,))

    def ekle(self, k: BeklemeKaydi) -> BeklemeKaydi:
        k.id = self._calistir(
            "INSERT INTO bekleme_listesi (hasta_id, bolum_id, sehir_id, personel_id, olusturma) VALUES (?, ?, ?, ?, ?)",
            (k.hasta_id, k.bolum_id, k.sehir_id, k.personel_id, dt_yaz_sn(k.olusturma))).lastrowid
        return self.getir(k.id)

    def hastanin(self, hasta_id: int, yalnizca_aktif: bool = True) -> list[BeklemeKaydi]:
        kosul = " AND bl.durum IN ('bekliyor', 'bildirildi')" if yalnizca_aktif else ""
        return self._liste(f"{self._secim_sql()} WHERE bl.hasta_id = ?{kosul} ORDER BY bl.olusturma", (hasta_id,))

    def aktif_kayit(self, hasta_id: int, bolum_id: int) -> BeklemeKaydi | None:
        return self._tek(f"{self._secim_sql()} WHERE bl.hasta_id = ? AND bl.bolum_id = ?"
                         " AND bl.durum IN ('bekliyor', 'bildirildi')", (hasta_id, bolum_id))

    def siradaki(self, bolum_id: int, sehir_id: int, personel_id: int, haric_hasta_id: int) -> BeklemeKaydi | None:
        """Açılan saate uyan, en uzun süredir bekleyen hasta (doktor tercihi yoksa ya da aynı doktorsa)."""
        return self._tek(
            f"{self._secim_sql()} WHERE bl.bolum_id = ? AND bl.sehir_id = ? AND bl.durum = 'bekliyor'"
            " AND (bl.personel_id IS NULL OR bl.personel_id = ?) AND bl.hasta_id <> ?"
            " ORDER BY bl.olusturma, bl.id LIMIT 1", (bolum_id, sehir_id, personel_id, haric_hasta_id))

    def bildirildi_isaretle(self, kayit_id: int, personel_id: int, baslangic: datetime, zaman: datetime) -> None:
        self._calistir("UPDATE bekleme_listesi SET durum = 'bildirildi', acilan_personel_id = ?, acilan_baslangic = ?,"
                       " bildirim_zamani = ?, gonderildi = 0 WHERE id = ?",
                       (personel_id, dt_yaz_sn(baslangic), dt_yaz_sn(zaman), kayit_id))

    def siraya_geri_al(self, kayit_id: int) -> None:
        """Açılan saati başkası aldıysa hasta, ilk yazıldığı sıradaki yerine geri döner."""
        self._calistir("UPDATE bekleme_listesi SET durum = 'bekliyor', acilan_personel_id = NULL,"
                       " acilan_baslangic = NULL WHERE id = ?", (kayit_id,))

    def durum_guncelle(self, kayit_id: int, durum: BeklemeDurumu) -> None:
        self._calistir("UPDATE bekleme_listesi SET durum = ? WHERE id = ?", (durum.value, kayit_id))

    def hasta_bolum_tamamla(self, hasta_id: int, bolum_id: int) -> None:
        self._calistir("UPDATE bekleme_listesi SET durum = 'tamamlandi' WHERE hasta_id = ? AND bolum_id = ?"
                       " AND durum IN ('bekliyor', 'bildirildi')", (hasta_id, bolum_id))

    def gonderilecekler(self) -> list[sqlite3.Row]:
        return self._calistir(
            "SELECT bl.id, bl.acilan_baslangic, k.ad, k.eposta, k.telefon FROM bekleme_listesi bl"
            " JOIN hasta h ON h.id = bl.hasta_id JOIN kullanici k ON k.id = h.kullanici_id"
            " WHERE bl.durum = 'bildirildi' AND bl.gonderildi = 0").fetchall()

    def gonderildi_isaretle(self, kayit_id: int) -> None:
        self._calistir("UPDATE bekleme_listesi SET gonderildi = 1 WHERE id = ?", (kayit_id,))
````

---

## `app/data/repositories/belirti_repo.py`

**Ne işe yarar:** Belirtiler, belirti-bölüm kuralları ve şikâyet kayıtlarının SQL sorguları.

**İçinde:** Sınıflar: `BelirtiRepository`, `BelirtiKaydiRepository`

**Dosya:** [`app/data/repositories/belirti_repo.py`](../../app/data/repositories/belirti_repo.py) · 82 satır

````python
from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz_sn
from app.models import Belirti, BelirtiKaydi


class BelirtiRepository(BaseRepository[Belirti]):
    tablo = "belirti"

    def _nesneye(self, s: sqlite3.Row) -> Belirti:
        kelimeler = [k.strip() for k in s["anahtar_kelimeler"].split(",") if k.strip()]
        return Belirti(id=s["id"], kod=s["kod"], ad=s["ad"], anahtar_kelimeler=kelimeler,
                       kirmizi_bayrak=bool(s["kirmizi_bayrak"]))

    def tumu(self) -> list[Belirti]:
        return self._liste("SELECT * FROM belirti ORDER BY ad")

    def ekle(self, b: Belirti) -> Belirti:
        b.id = self._calistir(
            "INSERT INTO belirti (kod, ad, anahtar_kelimeler, kirmizi_bayrak) VALUES (?, ?, ?, ?)",
            (b.kod, b.ad, ",".join(b.anahtar_kelimeler), int(b.kirmizi_bayrak))).lastrowid
        return b

    def kural_ekle(self, bolum_id: int, belirti_id: int, agirlik: int) -> None:
        self._calistir("INSERT INTO bolum_belirti (bolum_id, belirti_id, agirlik) VALUES (?, ?, ?)",
                       (bolum_id, belirti_id, agirlik))

    def kurallar(self) -> list[tuple[int, int, int]]:
        """(belirti_id, bolum_id, agirlik) üçlüleri — yönlendirme motorunun kural tablosu."""
        return [(s[0], s[1], s[2]) for s in
                self._calistir("SELECT belirti_id, bolum_id, agirlik FROM bolum_belirti").fetchall()]


class BelirtiKaydiRepository(BaseRepository[BelirtiKaydi]):
    tablo = "belirti_kaydi"

    def _secim_sql(self) -> str:
        return (
            "SELECT belirti_kaydi.*, b.ad AS onerilen_bolum_adi,"
            " (SELECT group_concat(bl.ad, ', ') FROM belirti_kaydi_belirti kb"
            "   JOIN belirti bl ON bl.id = kb.belirti_id WHERE kb.belirti_kaydi_id = belirti_kaydi.id) AS belirtiler,"
            " (SELECT group_concat(kb.belirti_id) FROM belirti_kaydi_belirti kb"
            "   WHERE kb.belirti_kaydi_id = belirti_kaydi.id) AS belirti_idleri"
            " FROM belirti_kaydi LEFT JOIN bolum b ON b.id = belirti_kaydi.onerilen_bolum_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> BelirtiKaydi:
        return BelirtiKaydi(
            id=s["id"], hasta_id=s["hasta_id"], serbest_metin=s["serbest_metin"], siddet=s["siddet"],
            sure_gun=s["sure_gun"], onerilen_bolum_id=s["onerilen_bolum_id"], yontem=s["yontem"],
            guven=s["guven"], gerekce=s["gerekce"], acil_uyari=bool(s["acil_uyari"]),
            olusturma=dt_oku(s["olusturma"]), onerilen_bolum_adi=s["onerilen_bolum_adi"],
            belirti_adlari=s["belirtiler"].split(", ") if s["belirtiler"] else [],
            secili_belirti_idleri=[int(x) for x in s["belirti_idleri"].split(",")] if s["belirti_idleri"] else [])

    def ekle(self, k: BelirtiKaydi) -> BelirtiKaydi:
        k.id = self._calistir(
            # olusturma verilmezse veritabanının varsayılanı (yerel saat) kullanılır
            "INSERT INTO belirti_kaydi (hasta_id, serbest_metin, siddet, sure_gun, onerilen_bolum_id,"
            " yontem, guven, gerekce, acil_uyari, olusturma)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime')))",
            (k.hasta_id, k.serbest_metin, k.siddet, k.sure_gun, k.onerilen_bolum_id, k.yontem,
             round(k.guven, 3), k.gerekce, int(k.acil_uyari), dt_yaz_sn(k.olusturma))).lastrowid
        for belirti_id in dict.fromkeys(k.secili_belirti_idleri):  # tekrarları at, sırayı koru
            self._calistir("INSERT INTO belirti_kaydi_belirti (belirti_kaydi_id, belirti_id) VALUES (?, ?)",
                           (k.id, belirti_id))
        return k

    def hastanin(self, hasta_id: int, bas: date | None = None, bit: date | None = None,
                 bolum_id: int | None = None) -> list[BelirtiKaydi]:
        kosullar, params = ["belirti_kaydi.hasta_id = ?"], [hasta_id]
        if bas:
            kosullar.append("belirti_kaydi.olusturma >= ?"); params.append(bas.isoformat())
        if bit:
            kosullar.append("belirti_kaydi.olusturma < ?"); params.append((bit + timedelta(days=1)).isoformat())
        if bolum_id:
            kosullar.append("belirti_kaydi.onerilen_bolum_id = ?"); params.append(bolum_id)
        return self._liste(f"{self._secim_sql()} WHERE {' AND '.join(kosullar)}"
                           " ORDER BY belirti_kaydi.olusturma DESC", params)
````

---

## `app/data/repositories/bolum_repo.py`

**Ne işe yarar:** Bölüm, çalışma planı, şehir ve hastane tablolarının SQL sorguları.

**İçinde:** Sınıflar: `BolumRepository`, `CalismaPlaniRepository`, `SehirRepository`, `HastaneRepository`

**Dosya:** [`app/data/repositories/bolum_repo.py`](../../app/data/repositories/bolum_repo.py) · 99 satır

````python
from __future__ import annotations

import sqlite3

from app.data.repositories.base import BaseRepository
from app.core.metin import turkce_sirala_anahtari
from app.models import Bolum, CalismaPlani, Hastane, Sehir


class BolumRepository(BaseRepository[Bolum]):
    tablo = "bolum"

    def _nesneye(self, s: sqlite3.Row) -> Bolum:
        return Bolum(id=s["id"], kod=s["kod"], ad=s["ad"], aciklama=s["aciklama"], aktif=bool(s["aktif"]))

    def aktifler(self) -> list[Bolum]:
        return sorted(self._liste("SELECT * FROM bolum WHERE aktif = 1"), key=lambda b: turkce_sirala_anahtari(b.ad))

    def kod_ile(self, kod: str) -> Bolum | None:
        return self._tek("SELECT * FROM bolum WHERE kod = ?", (kod,))

    def ekle(self, b: Bolum) -> Bolum:
        b.id = self._calistir("INSERT INTO bolum (kod, ad, aciklama, aktif) VALUES (?, ?, ?, ?)",
                              (b.kod, b.ad, b.aciklama, int(b.aktif))).lastrowid
        return b

    def guncelle(self, b: Bolum) -> None:
        self._calistir("UPDATE bolum SET kod = ?, ad = ?, aciklama = ?, aktif = ? WHERE id = ?",
                       (b.kod, b.ad, b.aciklama, int(b.aktif), b.id))


class CalismaPlaniRepository(BaseRepository[CalismaPlani]):
    tablo = "calisma_plani"

    def _nesneye(self, s: sqlite3.Row) -> CalismaPlani:
        return CalismaPlani(id=s["id"], personel_id=s["personel_id"], haftanin_gunu=s["haftanin_gunu"],
                            baslangic=s["baslangic"], bitis=s["bitis"], slot_dakika=s["slot_dakika"])

    def personel_gunu(self, personel_id: int, gun: int) -> CalismaPlani | None:
        return self._tek("SELECT * FROM calisma_plani WHERE personel_id = ? AND haftanin_gunu = ?",
                         (personel_id, gun))

    def personel_plani(self, personel_id: int) -> list[CalismaPlani]:
        return self._liste("SELECT * FROM calisma_plani WHERE personel_id = ? ORDER BY haftanin_gunu",
                           (personel_id,))

    def bolum_planlari(self, bolum_id: int, sehir_id: int | None = None) -> list[CalismaPlani]:
        """Bölümdeki aktif doktorların tüm planları (kapasite hesabı için tek sorgu)."""
        sql = ("SELECT cp.* FROM calisma_plani cp JOIN personel p ON p.id = cp.personel_id"
               " JOIN kullanici k ON k.id = p.kullanici_id LEFT JOIN hastane hs ON hs.id = p.hastane_id"
               " WHERE p.bolum_id = ? AND k.aktif = 1")
        params: list = [bolum_id]
        if sehir_id:
            sql += " AND hs.sehir_id = ?"
            params.append(sehir_id)
        return self._liste(sql, params)

    def ekle(self, p: CalismaPlani) -> CalismaPlani:
        p.id = self._calistir(
            "INSERT INTO calisma_plani (personel_id, haftanin_gunu, baslangic, bitis, slot_dakika)"
            " VALUES (?, ?, ?, ?, ?)",
            (p.personel_id, p.haftanin_gunu, p.baslangic, p.bitis, p.slot_dakika)).lastrowid
        return p

    def personel_planini_sil(self, personel_id: int) -> None:
        self._calistir("DELETE FROM calisma_plani WHERE personel_id = ?", (personel_id,))


class SehirRepository(BaseRepository[Sehir]):
    tablo = "sehir"

    def _nesneye(self, s: sqlite3.Row) -> Sehir:
        return Sehir(id=s["id"], ad=s["ad"])

    def tumu(self) -> list[Sehir]:
        return sorted(self._liste("SELECT * FROM sehir"), key=lambda s: turkce_sirala_anahtari(s.ad))

    def var_mi(self, sehir_id: int) -> bool:
        return self._calistir("SELECT 1 FROM sehir WHERE id = ?", (sehir_id,)).fetchone() is not None


class HastaneRepository(BaseRepository[Hastane]):
    tablo = "hastane"

    def _nesneye(self, s: sqlite3.Row) -> Hastane:
        return Hastane(id=s["id"], sehir_id=s["sehir_id"], ad=s["ad"], sehir_adi=s["sehir_adi"])

    def tumu(self) -> list[Hastane]:
        return self._liste("SELECT hastane.*, sehir.ad AS sehir_adi FROM hastane"
                           " JOIN sehir ON sehir.id = hastane.sehir_id ORDER BY hastane.sehir_id, hastane.ad")

    def sehrin(self, sehir_id: int) -> list[Hastane]:
        return self._liste("SELECT hastane.*, sehir.ad AS sehir_adi FROM hastane"
                           " JOIN sehir ON sehir.id = hastane.sehir_id WHERE hastane.sehir_id = ?"
                           " ORDER BY hastane.ad", (sehir_id,))

    def ekle(self, h: Hastane) -> Hastane:
        h.id = self._calistir("INSERT INTO hastane (sehir_id, ad) VALUES (?, ?)", (h.sehir_id, h.ad)).lastrowid
        return h
````

---

## `app/data/repositories/diger_repo.py`

**Ne işe yarar:** Oturum, bildirim ve yapay zekâ günlüğü repository'leri.

**İçinde:** Sınıflar: `OturumRepository`, `BildirimRepository`, `AiGunluguRepository`

**Dosya:** [`app/data/repositories/diger_repo.py`](../../app/data/repositories/diger_repo.py) · 94 satır

````python
"""Oturum, bildirim ve yapay zekâ günlüğü repository'leri."""
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz, dt_yaz_sn
from app.models import Bildirim, BildirimDurumu, BildirimTuru


class OturumRepository:
    """Oturum tablosunun birincil anahtarı token özeti olduğu için generic tabandan türetilmedi."""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, token_ozeti: str, kullanici_id: int, simdi: datetime, bitis: datetime) -> None:
        self.bag.execute(
            "INSERT INTO oturum (token_ozeti, kullanici_id, olusturma, son_etkinlik, bitis) VALUES (?, ?, ?, ?, ?)",
            (token_ozeti, kullanici_id, dt_yaz(simdi), dt_yaz(simdi), dt_yaz(bitis)))

    def getir(self, token_ozeti: str) -> sqlite3.Row | None:
        return self.bag.execute("SELECT * FROM oturum WHERE token_ozeti = ?", (token_ozeti,)).fetchone()

    def etkinlik_guncelle(self, token_ozeti: str, simdi: datetime) -> None:
        self.bag.execute("UPDATE oturum SET son_etkinlik = ? WHERE token_ozeti = ?", (dt_yaz(simdi), token_ozeti))

    def sil(self, token_ozeti: str) -> None:
        self.bag.execute("DELETE FROM oturum WHERE token_ozeti = ?", (token_ozeti,))

    def kullanici_oturumlarini_sil(self, kullanici_id: int) -> None:
        self.bag.execute("DELETE FROM oturum WHERE kullanici_id = ?", (kullanici_id,))

    def suresi_dolanlari_sil(self, simdi: datetime) -> int:
        return self.bag.execute("DELETE FROM oturum WHERE bitis <= ?", (dt_yaz(simdi),)).rowcount


class BildirimRepository(BaseRepository[Bildirim]):
    tablo = "bildirim"

    def _nesneye(self, s: sqlite3.Row) -> Bildirim:
        return Bildirim(
            id=s["id"], randevu_id=s["randevu_id"], tur=BildirimTuru(s["tur"]), kanal=s["kanal"],
            alici=s["alici"], mesaj=s["mesaj"], planlanan_zaman=dt_oku(s["planlanan_zaman"]),
            durum=BildirimDurumu(s["durum"]), deneme_sayisi=s["deneme_sayisi"], son_hata=s["son_hata"],
            gonderim_zamani=dt_oku(s["gonderim_zamani"]), dis_kimlik=s["dis_kimlik"])

    def ekle(self, b: Bildirim) -> Bildirim:
        b.id = self._calistir(
            "INSERT INTO bildirim (randevu_id, tur, kanal, alici, mesaj, planlanan_zaman, durum)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (b.randevu_id, b.tur.value, b.kanal, b.alici, b.mesaj, dt_yaz_sn(b.planlanan_zaman), b.durum.value)
        ).lastrowid
        return b

    def zamani_gelenler(self, simdi: datetime, limit: int = 20) -> list[Bildirim]:
        return self._liste("SELECT * FROM bildirim WHERE durum = 'bekliyor' AND planlanan_zaman <= ?"
                           " ORDER BY planlanan_zaman LIMIT ?", (dt_yaz_sn(simdi), limit))

    def sonuc_kaydet(self, b: Bildirim) -> None:
        self._calistir(
            "UPDATE bildirim SET durum = ?, deneme_sayisi = ?, son_hata = ?, gonderim_zamani = ?,"
            " dis_kimlik = ?, planlanan_zaman = ? WHERE id = ?",
            (b.durum.value, b.deneme_sayisi, b.son_hata, dt_yaz_sn(b.gonderim_zamani), b.dis_kimlik,
             dt_yaz_sn(b.planlanan_zaman), b.id))

    def randevu_bekleyenlerini_iptal_et(self, randevu_id: int) -> int:
        return self._calistir("UPDATE bildirim SET durum = 'iptal' WHERE randevu_id = ? AND durum = 'bekliyor'",
                              (randevu_id,)).rowcount

    def randevunun(self, randevu_id: int) -> list[Bildirim]:
        return self._liste("SELECT * FROM bildirim WHERE randevu_id = ? ORDER BY planlanan_zaman", (randevu_id,))

    def son_kayitlar(self, limit: int = 100) -> list[Bildirim]:
        return self._liste("SELECT * FROM bildirim ORDER BY planlanan_zaman DESC LIMIT ?", (limit,))


class AiGunluguRepository:
    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, *, model: str, istem_surumu: str, girdi_ozeti: str, ham_cikti: str | None,
             gecerli: bool, hata: str | None, sure_ms: int | None, belirti_kaydi_id: int | None = None) -> int:
        return self.bag.execute(
            "INSERT INTO ai_gunlugu (belirti_kaydi_id, model, istem_surumu, girdi_ozeti, ham_cikti, gecerli,"
            " hata, sure_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (belirti_kaydi_id, model, istem_surumu, girdi_ozeti, ham_cikti, int(gecerli), hata, sure_ms)
        ).lastrowid

    def kayda_bagla(self, gunluk_id: int, belirti_kaydi_id: int) -> None:
        self.bag.execute("UPDATE ai_gunlugu SET belirti_kaydi_id = ? WHERE id = ?", (belirti_kaydi_id, gunluk_id))

    def son_kayitlar(self, limit: int = 50) -> list[sqlite3.Row]:
        return self.bag.execute("SELECT * FROM ai_gunlugu ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
````

---

## `app/data/repositories/dogrulama_repo.py`

**Ne işe yarar:** E-posta doğrulama kodlarının SQL sorguları.

**İçinde:** Sınıflar: `EpostaDogrulamaRepository`

**Dosya:** [`app/data/repositories/dogrulama_repo.py`](../../app/data/repositories/dogrulama_repo.py) · 37 satır

````python
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import dt_oku, dt_yaz_sn


class EpostaDogrulamaRepository:
    """Kayıt sonrası e-posta doğrulama kodları (009). Kodun kendisi değil özeti saklanır."""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, kullanici_id: int, kod_ozeti: str, simdi: datetime, son_gecerlilik: datetime) -> int:
        # Yeni kod istenince eski kodlar geçersiz olur (yalnızca en son kod çalışır)
        self.bag.execute("UPDATE eposta_dogrulama SET kullanildi = 1 WHERE kullanici_id = ? AND kullanildi = 0",
                         (kullanici_id,))
        return self.bag.execute(
            "INSERT INTO eposta_dogrulama (kullanici_id, kod_ozeti, olusturma, son_gecerlilik) VALUES (?, ?, ?, ?)",
            (kullanici_id, kod_ozeti, dt_yaz_sn(simdi), dt_yaz_sn(son_gecerlilik))).lastrowid

    def son_istek_zamani(self, kullanici_id: int) -> datetime | None:
        s = self.bag.execute("SELECT MAX(olusturma) FROM eposta_dogrulama WHERE kullanici_id = ?",
                             (kullanici_id,)).fetchone()
        return dt_oku(s[0]) if s and s[0] else None

    def gecerli(self, kullanici_id: int, simdi: datetime) -> sqlite3.Row | None:
        return self.bag.execute(
            "SELECT * FROM eposta_dogrulama WHERE kullanici_id = ? AND kullanildi = 0 AND son_gecerlilik > ?"
            " ORDER BY id DESC LIMIT 1", (kullanici_id, dt_yaz_sn(simdi))).fetchone()

    def deneme_artir(self, kayit_id: int) -> None:
        self.bag.execute("UPDATE eposta_dogrulama SET deneme = deneme + 1 WHERE id = ?", (kayit_id,))

    def kullanildi_isaretle(self, kullanici_id: int) -> None:
        self.bag.execute("UPDATE eposta_dogrulama SET kullanildi = 1 WHERE kullanici_id = ?", (kullanici_id,))
````

---

## `app/data/repositories/istatistik_repo.py`

**Ne işe yarar:** Toplulaştırma (aggregation) sorguları: GROUP BY, COUNT, SUM, CASE.

**İçinde:** Sınıflar: `IstatistikRepository`

**Dosya:** [`app/data/repositories/istatistik_repo.py`](../../app/data/repositories/istatistik_repo.py) · 79 satır

````python
"""Toplulaştırma (aggregation) sorguları: GROUP BY, COUNT, SUM, CASE."""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta


class IstatistikRepository:
    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    @staticmethod
    def _filtre(bas: date, bit: date, bolum_id: int | None, sehir_id: int | None = None) -> tuple[str, list]:
        kosul = "r.baslangic >= ? AND r.baslangic < ?"
        params: list = [bas.isoformat(), (bit + timedelta(days=1)).isoformat()]
        if bolum_id:
            kosul += " AND r.bolum_id = ?"
            params.append(bolum_id)
        if sehir_id:
            kosul += (" AND r.personel_id IN (SELECT p.id FROM personel p JOIN hastane hs ON hs.id = p.hastane_id"
                      " WHERE hs.sehir_id = ?)")
            params.append(sehir_id)
        return kosul, params

    def durum_dagilimi(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[str, int]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT r.durum, COUNT(*) FROM randevu r WHERE {kosul} GROUP BY r.durum", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def bolum_bazinda(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> list[sqlite3.Row]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        # LEFT JOIN: hiç randevusu olmayan bölüm de 0 ile listelensin (eksik veriyi gizleme)
        return self.bag.execute(
            f"""SELECT b.id AS bolum_id, b.ad AS bolum,
                       COUNT(r.id) AS toplam,
                       SUM(CASE WHEN r.durum <> 'iptal' THEN 1 ELSE 0 END) AS dolu,
                       SUM(CASE WHEN r.durum = 'iptal' THEN 1 ELSE 0 END) AS iptal,
                       SUM(CASE WHEN r.durum = 'gelmedi' THEN 1 ELSE 0 END) AS gelmedi,
                       SUM(CASE WHEN r.durum = 'tamamlandi' THEN 1 ELSE 0 END) AS tamamlandi
                FROM bolum b LEFT JOIN randevu r ON r.bolum_id = b.id AND {kosul}
                WHERE b.aktif = 1 {"AND b.id = ?" if bolum_id else ""}
                GROUP BY b.id, b.ad ORDER BY dolu DESC, b.ad""",
            params + ([bolum_id] if bolum_id else [])).fetchall()

    def saat_dagilimi(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[int, int]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT CAST(substr(r.baslangic, 12, 2) AS INTEGER) AS saat, COUNT(*) FROM randevu r"
            f" WHERE {kosul} AND r.durum <> 'iptal' GROUP BY saat ORDER BY saat", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def gun_dagilimi(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[int, int]:
        """Haftanın günü (0=Pazartesi). SQLite strftime('%w') Pazar=0 verdiği için dönüştürülür."""
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT (CAST(strftime('%w', r.baslangic) AS INTEGER) + 6) % 7 AS gun, COUNT(*) FROM randevu r"
            f" WHERE {kosul} AND r.durum <> 'iptal' GROUP BY gun", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def gunluk_trend(self, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> dict[str, int]:
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        satirlar = self.bag.execute(
            f"SELECT substr(r.baslangic, 1, 10) AS gun, COUNT(*) FROM randevu r"
            f" WHERE {kosul} AND r.durum <> 'iptal' GROUP BY gun ORDER BY gun", params).fetchall()
        return {s[0]: s[1] for s in satirlar}

    def guncellenmemis_gecmis(self, simdi_str: str, bas: date, bit: date, bolum_id: int | None = None,
                  sehir_id: int | None = None) -> int:
        """Saati geçtiği hâlde hâlâ 'planlandi/onaylandi' kalan randevular (veri kalitesi göstergesi)."""
        kosul, params = self._filtre(bas, bit, bolum_id, sehir_id)
        return self.bag.execute(
            f"SELECT COUNT(*) FROM randevu r WHERE {kosul} AND r.durum IN ('planlandi','onaylandi')"
            f" AND r.bitis < ?", params + [simdi_str]).fetchone()[0]
````

---

## `app/data/repositories/kullanici_repo.py`

**Ne işe yarar:** Kullanıcı, hasta ve personel tablolarının SQL sorguları.

**İçinde:** Sınıflar: `KullaniciRepository`

**Dosya:** [`app/data/repositories/kullanici_repo.py`](../../app/data/repositories/kullanici_repo.py) · 155 satır

````python
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz, dt_yaz_sn, tarih_oku
from app.models import Hasta, Kullanici, Personel, Rol, Yonetici


class KullaniciRepository(BaseRepository[Kullanici]):
    """kullanici + hasta/personel tablolarını birleştirip doğru alt sınıfı üretir."""

    tablo = "kullanici"

    def _secim_sql(self) -> str:
        return (
            "SELECT kullanici.*, h.id AS hasta_id, h.dogum_tarihi, h.cinsiyet,"
            " h.sehir_id AS hasta_sehir_id, hsh.ad AS hasta_sehir_adi,"
            " p.id AS personel_id, p.bolum_id, p.unvan, b.ad AS bolum_adi,"
            " p.hastane_id, hs.ad AS hastane_adi, hs.sehir_id AS personel_sehir_id"
            " FROM kullanici"
            " LEFT JOIN hasta h ON h.kullanici_id = kullanici.id"
            " LEFT JOIN sehir hsh ON hsh.id = h.sehir_id"
            " LEFT JOIN personel p ON p.kullanici_id = kullanici.id"
            " LEFT JOIN bolum b ON b.id = p.bolum_id"
            " LEFT JOIN hastane hs ON hs.id = p.hastane_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> Kullanici:
        ortak = dict(id=s["id"], eposta=s["eposta"], ad=s["ad"], soyad=s["soyad"],
                     telefon=s["telefon"], aktif=bool(s["aktif"]), _parola_hash=s["parola_hash"],
                     eposta_dogrulandi=bool(s["eposta_dogrulandi"]))
        rol = Rol(s["rol"])
        if rol is Rol.HASTA:
            return Hasta(**ortak, hasta_id=s["hasta_id"], dogum_tarihi=tarih_oku(s["dogum_tarihi"]),
                         cinsiyet=s["cinsiyet"], sehir_id=s["hasta_sehir_id"], sehir_adi=s["hasta_sehir_adi"])
        if rol is Rol.PERSONEL:
            return Personel(**ortak, personel_id=s["personel_id"], bolum_id=s["bolum_id"],
                            unvan=s["unvan"] or "", bolum_adi=s["bolum_adi"], hastane_id=s["hastane_id"],
                            hastane_adi=s["hastane_adi"], sehir_id=s["personel_sehir_id"])
        return Yonetici(**ortak)

    # --- Okuma -----------------------------------------------------------
    def eposta_ile(self, eposta: str) -> Kullanici | None:
        return self._tek(f"{self._secim_sql()} WHERE kullanici.eposta = ?", (eposta,))

    def hasta_profili(self, hasta_id: int) -> Hasta | None:
        return self._tek(f"{self._secim_sql()} WHERE h.id = ?", (hasta_id,))

    def personel_profili(self, personel_id: int) -> Personel | None:
        return self._tek(f"{self._secim_sql()} WHERE p.id = ?", (personel_id,))

    def bolum_personeli(self, bolum_id: int, sehir_id: int | None = None) -> list[Personel]:
        """Bölümün aktif doktorları; sehir_id verilirse yalnızca o ildeki hastanelerinkiler."""
        kosul, params = "p.bolum_id = ? AND kullanici.aktif = 1", [bolum_id]
        if sehir_id:
            kosul += " AND hs.sehir_id = ?"
            params.append(sehir_id)
        return self._liste(f"{self._secim_sql()} WHERE {kosul} ORDER BY kullanici.ad", params)

    def personel_listesi(self, sehir_id: int | None = None, bolum_id: int | None = None) -> list[Personel]:
        """Yönetici ekranı: pasif doktorlar dahil."""
        kosul, params = ["kullanici.rol = 'personel'"], []
        if sehir_id:
            kosul.append("hs.sehir_id = ?")
            params.append(sehir_id)
        if bolum_id:
            kosul.append("p.bolum_id = ?")
            params.append(bolum_id)
        return self._liste(f"{self._secim_sql()} WHERE {' AND '.join(kosul)}"
                           " ORDER BY kullanici.aktif DESC, kullanici.ad, kullanici.soyad", params)

    def hasta_ara(self, metin: str = "", limit: int = 50) -> list[Hasta]:
        desen = f"%{metin}%"
        return self._liste(
            f"{self._secim_sql()} WHERE kullanici.rol = 'hasta'"
            " AND (kullanici.ad || ' ' || kullanici.soyad LIKE ? OR kullanici.eposta LIKE ?)"
            " ORDER BY kullanici.ad, kullanici.soyad LIMIT ?", (desen, desen, limit))

    def giris_bilgisi(self, kullanici_id: int) -> sqlite3.Row:
        return self._calistir(
            "SELECT basarisiz_giris, kilit_bitis FROM kullanici WHERE id = ?", (kullanici_id,)
        ).fetchone()

    # --- Yazma -----------------------------------------------------------
    def _kullanici_ekle(self, k: Kullanici, parola_hash: str, olusturma: datetime | None = None) -> int:
        imlec = self._calistir(
            "INSERT INTO kullanici (eposta, parola_hash, rol, ad, soyad, telefon, eposta_dogrulandi, olusturma)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, COALESCE(?, strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime')))",
            (k.eposta, parola_hash, k.rol.value, k.ad, k.soyad, k.telefon, int(k.eposta_dogrulandi),
             dt_yaz_sn(olusturma)))
        return imlec.lastrowid

    def olusturma_zamani(self, kullanici_id: int) -> datetime | None:
        s = self._calistir("SELECT olusturma FROM kullanici WHERE id = ?", (kullanici_id,)).fetchone()
        return dt_oku(s[0]) if s else None

    def hasta_ekle(self, h: Hasta, parola_hash: str, olusturma: datetime | None = None) -> Hasta:
        h.id = self._kullanici_ekle(h, parola_hash, olusturma)
        h.hasta_id = self._calistir(
            "INSERT INTO hasta (kullanici_id, dogum_tarihi, cinsiyet, sehir_id) VALUES (?, ?, ?, ?)",
            (h.id, h.dogum_tarihi.isoformat(), h.cinsiyet, h.sehir_id)).lastrowid
        h._parola_hash = parola_hash
        return h

    def personel_ekle(self, p: Personel, parola_hash: str) -> Personel:
        p.id = self._kullanici_ekle(p, parola_hash)
        p.personel_id = self._calistir(
            "INSERT INTO personel (kullanici_id, bolum_id, unvan, hastane_id) VALUES (?, ?, ?, ?)",
            (p.id, p.bolum_id, p.unvan, p.hastane_id)).lastrowid
        p._parola_hash = parola_hash
        return p

    def yonetici_ekle(self, y: Yonetici, parola_hash: str) -> Yonetici:
        y.id = self._kullanici_ekle(y, parola_hash)
        y._parola_hash = parola_hash
        return y

    def iletisim_guncelle(self, kullanici_id: int, ad: str, soyad: str, telefon: str | None) -> None:
        self._calistir("UPDATE kullanici SET ad = ?, soyad = ?, telefon = ? WHERE id = ?",
                       (ad, soyad, telefon, kullanici_id))

    def hasta_sehri_guncelle(self, hasta_id: int, sehir_id: int | None) -> None:
        self._calistir("UPDATE hasta SET sehir_id = ? WHERE id = ?", (sehir_id, hasta_id))

    def eposta_dogrulandi_isaretle(self, kullanici_id: int) -> None:
        self._calistir("UPDATE kullanici SET eposta_dogrulandi = 1 WHERE id = ?", (kullanici_id,))

    def aktiflik_guncelle(self, kullanici_id: int, aktif: bool) -> None:
        self._calistir("UPDATE kullanici SET aktif = ? WHERE id = ?", (int(aktif), kullanici_id))

    def kullanici_sil(self, kullanici_id: int) -> None:
        """Yalnızca hiç kullanılmamış (e-postası doğrulanmamış) hesaplar için: satır tamamen silinir."""
        self._calistir("DELETE FROM kullanici WHERE id = ?", (kullanici_id,))

    def anonimlestir(self, kullanici_id: int, parola_hash: str, zaman: datetime) -> None:
        """KVKK: kimlik bilgileri silinir, satır (randevu/istatistik bütünlüğü için) kalır."""
        self._calistir(
            "UPDATE kullanici SET eposta = ?, ad = 'Silinmiş', soyad = 'Hesap', telefon = NULL, aktif = 0,"
            " parola_hash = ?, silinme = ?, son_giris = NULL WHERE id = ?",
            (f"silindi-{kullanici_id}@silindi.invalid", parola_hash, dt_yaz(zaman), kullanici_id))
        # Doğum tarihinden yalnızca yıl kalır (yaş grubu istatistiği için), cinsiyet silinir
        self._calistir("UPDATE hasta SET dogum_tarihi = substr(dogum_tarihi, 1, 4) || '-01-01', cinsiyet = NULL,"
                       " sehir_id = NULL WHERE kullanici_id = ?", (kullanici_id,))

    def parola_guncelle(self, kullanici_id: int, parola_hash: str) -> None:
        self._calistir("UPDATE kullanici SET parola_hash = ? WHERE id = ?", (parola_hash, kullanici_id))

    def basarisiz_giris_kaydet(self, kullanici_id: int, sayi: int, kilit_bitis: datetime | None) -> None:
        self._calistir("UPDATE kullanici SET basarisiz_giris = ?, kilit_bitis = ? WHERE id = ?",
                       (sayi, dt_yaz(kilit_bitis), kullanici_id))

    def basarili_giris_kaydet(self, kullanici_id: int, zaman: datetime) -> None:
        self._calistir("UPDATE kullanici SET basarisiz_giris = 0, kilit_bitis = NULL, son_giris = ? WHERE id = ?",
                       (dt_yaz(zaman), kullanici_id))
````

---

## `app/data/repositories/randevu_repo.py`

**Ne işe yarar:** Randevu ve randevu durum geçmişinin SQL sorguları.

**İçinde:** Sınıflar: `RandevuRepository`

**Dosya:** [`app/data/repositories/randevu_repo.py`](../../app/data/repositories/randevu_repo.py) · 121 satır

````python
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from app.data.repositories.base import BaseRepository, dt_oku, dt_yaz
from app.models import DurumDegisikligi, Randevu, RandevuDurumu

AKTIF_DURUMLAR = ("planlandi", "onaylandi", "geldi")


class RandevuRepository(BaseRepository[Randevu]):
    tablo = "randevu"

    def _secim_sql(self) -> str:
        return (
            "SELECT randevu.*, hk.ad || ' ' || hk.soyad AS hasta_adi,"
            " p.unvan || ' ' || pk.ad || ' ' || pk.soyad AS personel_adi, b.ad AS bolum_adi, hs.ad AS hastane_adi"
            " FROM randevu"
            " JOIN hasta h ON h.id = randevu.hasta_id JOIN kullanici hk ON hk.id = h.kullanici_id"
            " JOIN personel p ON p.id = randevu.personel_id JOIN kullanici pk ON pk.id = p.kullanici_id"
            " JOIN bolum b ON b.id = randevu.bolum_id"
            " LEFT JOIN hastane hs ON hs.id = p.hastane_id"
        )

    def _nesneye(self, s: sqlite3.Row) -> Randevu:
        return Randevu(
            id=s["id"], hasta_id=s["hasta_id"], personel_id=s["personel_id"], bolum_id=s["bolum_id"],
            baslangic=dt_oku(s["baslangic"]), bitis=dt_oku(s["bitis"]), durum=RandevuDurumu(s["durum"]),
            notlar=s["notlar"], iptal_nedeni=s["iptal_nedeni"], belirti_kaydi_id=s["belirti_kaydi_id"],
            olusturma=dt_oku(s["olusturma"]), hasta_adi=s["hasta_adi"], personel_adi=s["personel_adi"],
            bolum_adi=s["bolum_adi"], hastane_adi=s["hastane_adi"])

    # --- CREATE ------------------------------------------------------------
    def ekle(self, r: Randevu) -> Randevu:
        r.id = self._calistir(
            "INSERT INTO randevu (hasta_id, personel_id, bolum_id, baslangic, bitis, durum, notlar, belirti_kaydi_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (r.hasta_id, r.personel_id, r.bolum_id, dt_yaz(r.baslangic), dt_yaz(r.bitis),
             r.durum.value, r.notlar, r.belirti_kaydi_id)).lastrowid
        return r

    # --- UPDATE ------------------------------------------------------------
    def durum_guncelle(self, randevu_id: int, durum: RandevuDurumu, zaman: datetime,
                       iptal_nedeni: str | None = None) -> None:
        self._calistir(
            "UPDATE randevu SET durum = ?, guncelleme = ?, iptal_nedeni = COALESCE(?, iptal_nedeni) WHERE id = ?",
            (durum.value, dt_yaz(zaman), iptal_nedeni, randevu_id))

    def not_guncelle(self, randevu_id: int, notlar: str) -> None:
        self._calistir("UPDATE randevu SET notlar = ? WHERE id = ?", (notlar, randevu_id))

    # --- READ (iş kuralları için sorgular) ---------------------------------
    def doktor_aralik_aktif(self, personel_id: int, bas: datetime, bit: datetime) -> list[Randevu]:
        """Doktorun [bas, bit) ile kesişen aktif randevuları (çakışma kontrolü)."""
        return self._liste(
            # 'durum <> iptal' terimi kısmi UNIQUE indeksin (ux_randevu_doktor_slot) kullanılabilmesi içindir
            f"{self._secim_sql()} WHERE randevu.personel_id = ? AND randevu.durum <> 'iptal'"
            f" AND randevu.durum IN {AKTIF_DURUMLAR} AND randevu.baslangic < ? AND randevu.bitis > ?",
            (personel_id, dt_yaz(bit), dt_yaz(bas)))

    def hasta_aralik_aktif(self, hasta_id: int, bas: datetime, bit: datetime) -> list[Randevu]:
        return self._liste(
            f"{self._secim_sql()} WHERE randevu.hasta_id = ? AND randevu.durum IN {AKTIF_DURUMLAR}"
            " AND randevu.baslangic < ? AND randevu.bitis > ?",
            (hasta_id, dt_yaz(bit), dt_yaz(bas)))

    def hasta_gelecek_aktif_sayisi(self, hasta_id: int, simdi: datetime) -> int:
        return self._calistir(
            f"SELECT COUNT(*) FROM randevu WHERE hasta_id = ? AND durum IN {AKTIF_DURUMLAR} AND baslangic >= ?",
            (hasta_id, dt_yaz(simdi))).fetchone()[0]

    def hasta_gun_bolum_aktif(self, hasta_id: int, bolum_id: int, gun: date) -> int:
        return self._calistir(
            f"SELECT COUNT(*) FROM randevu WHERE hasta_id = ? AND bolum_id = ? AND durum IN {AKTIF_DURUMLAR}"
            " AND substr(baslangic, 1, 10) = ?",
            (hasta_id, bolum_id, gun.isoformat())).fetchone()[0]

    def doktor_gunu(self, personel_id: int, gun: date) -> list[Randevu]:
        return self._liste(
            f"{self._secim_sql()} WHERE randevu.personel_id = ? AND substr(randevu.baslangic, 1, 10) = ?"
            " ORDER BY randevu.baslangic", (personel_id, gun.isoformat()))

    def hastanin(self, hasta_id: int) -> list[Randevu]:
        return self._liste(f"{self._secim_sql()} WHERE randevu.hasta_id = ? ORDER BY randevu.baslangic DESC",
                           (hasta_id,))

    def filtrele(self, *, bolum_id: int | None = None, personel_id: int | None = None,
                 hasta_id: int | None = None, bas: date | None = None, bit: date | None = None,
                 durumlar: list[str] | None = None) -> list[Randevu]:
        """Dinamik filtreleme: yalnızca verilen koşullar WHERE'e eklenir."""
        kosullar, params = [], []
        if bolum_id:
            kosullar.append("randevu.bolum_id = ?"); params.append(bolum_id)
        if personel_id:
            kosullar.append("randevu.personel_id = ?"); params.append(personel_id)
        if hasta_id:
            kosullar.append("randevu.hasta_id = ?"); params.append(hasta_id)
        if bas:
            kosullar.append("randevu.baslangic >= ?"); params.append(bas.isoformat())
        if bit:
            kosullar.append("randevu.baslangic < ?"); params.append((bit + timedelta(days=1)).isoformat())
        if durumlar:
            kosullar.append(f"randevu.durum IN ({','.join('?' * len(durumlar))})"); params.extend(durumlar)
        where = f" WHERE {' AND '.join(kosullar)}" if kosullar else ""
        return self._liste(f"{self._secim_sql()}{where} ORDER BY randevu.baslangic", params)

    # --- Durum geçmişi -------------------------------------------------------
    def durum_gecmisi_ekle(self, d: DurumDegisikligi) -> None:
        self._calistir(
            "INSERT INTO randevu_durum_gecmisi (randevu_id, eski_durum, yeni_durum, degistiren_id, aciklama, zaman)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (d.randevu_id, d.eski_durum, d.yeni_durum, d.degistiren_id, d.aciklama,
             d.zaman.strftime("%Y-%m-%d %H:%M:%S")))

    def durum_gecmisi(self, randevu_id: int) -> list[DurumDegisikligi]:
        satirlar = self._calistir(
            "SELECT * FROM randevu_durum_gecmisi WHERE randevu_id = ? ORDER BY zaman, id", (randevu_id,)).fetchall()
        return [DurumDegisikligi(id=s["id"], randevu_id=s["randevu_id"], eski_durum=s["eski_durum"],
                                 yeni_durum=s["yeni_durum"], degistiren_id=s["degistiren_id"],
                                 aciklama=s["aciklama"], zaman=dt_oku(s["zaman"])) for s in satirlar]
````

---

## `app/data/repositories/sifirlama_repo.py`

**Ne işe yarar:** "Şifremi unuttum" kodlarının SQL sorguları.

**İçinde:** Sınıflar: `ParolaSifirlamaRepository`

**Dosya:** [`app/data/repositories/sifirlama_repo.py`](../../app/data/repositories/sifirlama_repo.py) · 38 satır

````python
from __future__ import annotations

import sqlite3
from datetime import datetime

from app.data.repositories.base import dt_oku, dt_yaz_sn


class ParolaSifirlamaRepository:
    """'Şifremi unuttum' kodları (008). Kodun kendisi değil özeti saklanır."""

    def __init__(self, bag: sqlite3.Connection):
        self.bag = bag

    def ekle(self, eposta: str, kullanici_id: int | None, kod_ozeti: str, simdi: datetime,
             son_gecerlilik: datetime) -> int:
        # Aynı adrese yeni kod istenince eski kodlar geçersiz olur (yalnızca en son kod çalışır)
        self.bag.execute("UPDATE parola_sifirlama SET kullanildi = 1 WHERE eposta = ? AND kullanildi = 0", (eposta,))
        return self.bag.execute(
            "INSERT INTO parola_sifirlama (eposta, kullanici_id, kod_ozeti, olusturma, son_gecerlilik)"
            " VALUES (?, ?, ?, ?, ?)",
            (eposta, kullanici_id, kod_ozeti, dt_yaz_sn(simdi), dt_yaz_sn(son_gecerlilik))).lastrowid

    def son_istek_zamani(self, eposta: str) -> datetime | None:
        s = self.bag.execute("SELECT MAX(olusturma) FROM parola_sifirlama WHERE eposta = ?", (eposta,)).fetchone()
        return dt_oku(s[0]) if s and s[0] else None

    def gecerli(self, eposta: str, simdi: datetime) -> sqlite3.Row | None:
        """Kullanılmamış ve süresi dolmamış en son kod."""
        return self.bag.execute(
            "SELECT * FROM parola_sifirlama WHERE eposta = ? AND kullanildi = 0 AND son_gecerlilik > ?"
            " ORDER BY id DESC LIMIT 1", (eposta, dt_yaz_sn(simdi))).fetchone()

    def deneme_artir(self, kayit_id: int) -> None:
        self.bag.execute("UPDATE parola_sifirlama SET deneme = deneme + 1 WHERE id = ?", (kayit_id,))

    def kullanildi_isaretle(self, eposta: str) -> None:
        self.bag.execute("UPDATE parola_sifirlama SET kullanildi = 1 WHERE eposta = ?", (eposta,))
````

---

## `app/data/seed.py`

**Ne işe yarar:** Sentetik örnek veri (KVKK uyumlu).

**İçinde:** Fonksiyonlar: `_telefon`, `doldur`, `tamamla`, `main`

**Dosya:** [`app/data/seed.py`](../../app/data/seed.py) · 427 satır

````python
"""Sentetik örnek veri (KVKK uyumlu).

Tüm kişiler HAYALİDİR: adlar listelerden rastgele birleştirilir, e-postalar
ayrılmış `.test` alan adını, telefonlar 555 000 bloklarını kullanır.
Gerçek kişisel veri yoktur. Aynı tohum (seed) ile her çalıştırmada aynı veri üretilir.

Kullanım:  python -m app.data.seed            (veritabanı boşsa doldurur)
           python -m app.data.seed --sifirla  (veritabanını silip yeniden oluşturur)
"""
from __future__ import annotations

import random
import sys
from datetime import date, datetime, timedelta

from app.config import Ayarlar
from app.core.guvenlik import parola_hashle
from app.data.migrator import Migrator
from app.data.repositories import (BelirtiKaydiRepository, BelirtiRepository, BolumRepository,
                                   CalismaPlaniRepository, HastaneRepository, KullaniciRepository,
                                   RandevuRepository, SehirRepository)
from app.data.veritabani import Veritabani
from app.models import (Belirti, BelirtiKaydi, Bolum, CalismaPlani, DurumDegisikligi, Hasta, Hastane, Personel,
                        Randevu, RandevuDurumu, Yonetici)
from app.services.randevu_servisi import slotlari_uret

SENTETIK_PAROLA_ITERASYON = 10_000

DEMO_HESAPLAR = {
    "hasta": ("hasta@ornek.test", "Hasta123!"),
    "personel": ("doktor@ornek.test", "Doktor123!"),
    "yonetici": ("yonetici@ornek.test", "Yonetici123!"),
}

BOLUMLER = [
    ("DAHILIYE", "Dahiliye (İç Hastalıkları)", "Ateş, halsizlik, mide-bağırsak şikâyetleri, genel değerlendirme"),
    ("KARDIYOLOJI", "Kardiyoloji", "Kalp ve damar: göğüs ağrısı, çarpıntı, yüksek tansiyon"),
    ("NOROLOJI", "Nöroloji", "Sinir sistemi: baş ağrısı, baş dönmesi, uyuşma, nöbet"),
    ("KBB", "Kulak Burun Boğaz", "Boğaz, kulak, burun ve sinüs şikâyetleri"),
    ("ORTOPEDI", "Ortopedi ve Travmatoloji", "Kemik, eklem, bel-sırt ağrısı, düşme ve kırıklar"),
    ("DERMATOLOJI", "Dermatoloji", "Cilt: döküntü, kaşıntı, akne"),
    ("GOZ", "Göz Hastalıkları", "Görme bozukluğu, göz kızarıklığı ve sulanma"),
    ("GOGUS", "Göğüs Hastalıkları", "Akciğer ve solunum: öksürük, balgam, nefes darlığı"),
    ("UROLOJI", "Üroloji", "İdrar yolları: idrarda yanma, sık idrar, idrarda kan"),
    ("PSIKIYATRI", "Psikiyatri", "Ruh sağlığı: kaygı, uykusuzluk, mutsuzluk"),
    ("PEDIATRI", "Çocuk Sağlığı ve Hastalıkları", "16 yaş altı hastaların genel değerlendirmesi"),
    # Sürüm 1.1: hastanelerdeki diğer poliklinikler
    ("AGIZ_DIS", "Ağız ve Diş Sağlığı", "Diş ve diş eti ağrısı, çürük, ağız içi yaralar"),
    ("ALGOLOJI", "Algoloji (Ağrı)", "Geçmeyen kronik ağrıların tedavisi"),
    ("ALERJI", "İmmünoloji ve Alerji Hastalıkları", "Alerji, saman nezlesi, alerjik astım"),
    ("BEYIN_CERRAHI", "Beyin ve Sinir Cerrahisi", "Kafa travması, beyin ve omurilik cerrahisi"),
    ("COCUK_CERRAHI", "Çocuk Cerrahisi", "Çocuklarda cerrahi gerektiren durumlar"),
    ("COCUK_PSIKIYATRI", "Çocuk ve Ergen Ruh Sağlığı", "Çocuk ve gençlerde dikkat, davranış ve duygu sorunları"),
    ("ENDOKRIN", "Endokrinoloji ve Metabolizma", "Şeker hastalığı, tiroit ve hormon bozuklukları"),
    ("ENFEKSIYON", "Enfeksiyon Hastalıkları", "Uzun süren ateş, enfeksiyonlar, hepatit"),
    ("FTR", "Fiziksel Tıp ve Rehabilitasyon", "Kas-iskelet ağrıları, fizik tedavi"),
    ("GASTRO", "Gastroenteroloji", "Mide, bağırsak, karaciğer: reflü, kabızlık"),
    ("GENEL_CERRAHI", "Genel Cerrahi", "Fıtık, safra kesesi, meme ve karın cerrahisi"),
    ("GERIATRI", "Geriatri", "İleri yaş hastaların değerlendirmesi, unutkanlık"),
    ("GOGUS_CERRAHI", "Göğüs Cerrahisi", "Akciğer ve göğüs duvarı cerrahisi"),
    ("HEMATOLOJI", "Hematoloji", "Kan hastalıkları: kansızlık, kolay morarma"),
    ("KADIN_DOGUM", "Kadın Hastalıkları ve Doğum", "Gebelik takibi, adet düzensizliği"),
    ("KALP_DAMAR", "Kalp ve Damar Cerrahisi", "Varis ve damar hastalıkları cerrahisi"),
    ("NEFROLOJI", "Nefroloji", "Böbrek hastalıkları, ödem"),
    ("ONKOLOJI", "Tıbbi Onkoloji", "Kanser tanısı ve tedavisi"),
    ("PLASTIK", "Plastik, Rekonstrüktif ve Estetik Cerrahi", "Yanık, iyileşmeyen yara, onarım cerrahisi"),
    ("ROMATOLOJI", "Romatoloji", "Romatizmal hastalıklar: eklem şişliği, sabah tutukluğu"),
    ("SPOR", "Spor Hekimliği", "Spor yaralanmaları ve sporcu sağlığı"),
    ("TIBBI_GENETIK", "Tıbbi Genetik", "Kalıtsal hastalık şüphesi ve genetik danışmanlık"),
]

# (kod, ad, anahtar kelimeler, kırmızı bayrak, [(bölüm kodu, ağırlık)])
BELIRTILER = [
    ("GOGUS_AGRISI", "Göğüs ağrısı", "göğüs ağrı,göğsüm ağrı,göğsümde ağrı,göğüste baskı,göğsümde sıkışma,göğüs sıkışma", True,
     [("KARDIYOLOJI", 9), ("GOGUS", 4)]),
    ("CARPINTI", "Çarpıntı", "çarpıntı,kalbim hızlı,kalbim çarpıyor,kalp çarpıntı", False, [("KARDIYOLOJI", 9)]),
    ("NEFES_DARLIGI", "Nefes darlığı", "nefes alamıyorum,nefesim daralıyor,nefes darlığı,soluk", False,
     [("GOGUS", 8), ("KARDIYOLOJI", 6)]),
    ("OKSURUK", "Öksürük", "öksürük,öksürüyorum,öksürme", False, [("GOGUS", 7), ("KBB", 3), ("DAHILIYE", 2)]),
    ("BALGAM", "Balgam", "balgam", False, [("GOGUS", 7)]),
    ("TANSIYON", "Yüksek tansiyon", "tansiyon,tansiyonum yüksek", False, [("KARDIYOLOJI", 7), ("DAHILIYE", 4)]),
    ("BAS_AGRISI", "Baş ağrısı", "başım ağrı,baş ağrı,migren,başımın ağrı", False,
     [("NOROLOJI", 8), ("DAHILIYE", 2), ("GOZ", 1)]),
    ("BAS_DONMESI", "Baş dönmesi", "başım dönüyor,baş dönme,vertigo", False,
     [("NOROLOJI", 6), ("KBB", 5), ("DAHILIYE", 2)]),
    ("UYUSMA", "Uyuşma / karıncalanma", "uyuşma,uyuşuyor,karıncalanma", False, [("NOROLOJI", 8), ("ORTOPEDI", 3)]),
    ("FELC_BELIRTISI", "Konuşma bozukluğu / yüzde kayma", "konuşamıyorum,ağzım kaydı,yüzüm kaydı,felç,konuşmam bozuldu",
     True, [("NOROLOJI", 10)]),
    ("BILINC_KAYBI", "Bayılma / bilinç kaybı", "bayıldım,bayılma,bilincimi kaybettim,kendimden geçtim", True,
     [("NOROLOJI", 6), ("KARDIYOLOJI", 6)]),
    ("NOBET", "Nöbet / kasılma", "nöbet,sara,epilepsi,kasılma", True, [("NOROLOJI", 9)]),
    ("BOGAZ_AGRISI", "Boğaz ağrısı", "boğazım ağrı,boğaz ağrı,yutkunurken,bademcik", False, [("KBB", 9), ("DAHILIYE", 2)]),
    ("KULAK_AGRISI", "Kulak ağrısı", "kulağım ağrı,kulak ağrı,kulak akıntı", False, [("KBB", 9)]),
    ("ISITME", "İşitme azalması / çınlama", "duyamıyorum,çınlama,işitme,az duyuyorum", False, [("KBB", 9)]),
    ("BURUN", "Burun tıkanıklığı / akıntı", "burnum tıkalı,burun tıkanık,sinüzit,burun akıntı,burnum akıyor", False,
     [("KBB", 8)]),
    ("ATES", "Ateş", "ateş,ateşim,ateşlendim,titreme", False, [("DAHILIYE", 6), ("KBB", 2), ("GOGUS", 2)]),
    ("HALSIZLIK", "Halsizlik / yorgunluk", "halsiz,yorgun,bitkin,güçsüz", False, [("DAHILIYE", 7)]),
    ("KARIN_AGRISI", "Karın / mide ağrısı", "karnım ağrı,karın ağrı,mide ağrı,midem ağrı,midem yanıyor", False,
     [("DAHILIYE", 8)]),
    ("BULANTI", "Bulantı / kusma", "bulantı,midem bulanıyor,kustum,kusma,kusuyorum", False,
     [("DAHILIYE", 7), ("NOROLOJI", 1)]),
    ("ISHAL", "İshal", "ishal,sulu dışkı", False, [("DAHILIYE", 8)]),
    ("IDRAR_YANMASI", "İdrarda yanma / sık idrar", "idrar yaparken yanma,idrarda yanma,sık idrar,idrar yolu", False,
     [("UROLOJI", 9), ("DAHILIYE", 3)]),
    ("IDRARDA_KAN", "İdrarda kan", "idrarımda kan,idrarda kan", False, [("UROLOJI", 10)]),
    ("BEL_AGRISI", "Bel / sırt ağrısı", "belim ağrı,bel ağrı,sırtım ağrı,sırt ağrı,bel fıtığı", False,
     [("ORTOPEDI", 8), ("NOROLOJI", 3), ("UROLOJI", 2)]),
    ("EKLEM_AGRISI", "Eklem ağrısı", "eklem,dizim ağrı,diz ağrı,omzum ağrı,omuz ağrı,bileğim ağrı", False,
     [("ORTOPEDI", 9)]),
    ("KIRIK", "Düşme / kırık şüphesi", "düştüm,kırık,burkuldu,burkulma,çıkık", False, [("ORTOPEDI", 10)]),
    ("DOKUNTU", "Döküntü / ciltte kızarıklık", "döküntü,ciltte kızarıklık,lekeler,kurdeşen", False, [("DERMATOLOJI", 9)]),
    ("KASINTI", "Kaşıntı", "kaşıntı,kaşınıyor", False, [("DERMATOLOJI", 8)]),
    ("AKNE", "Sivilce / akne", "sivilce,akne", False, [("DERMATOLOJI", 9)]),
    ("GORME", "Görme bulanıklığı", "bulanık görüyorum,görme,göremiyorum,net göremiyorum", False,
     [("GOZ", 9), ("NOROLOJI", 2)]),
    ("GOZ_KIZARIKLIGI", "Göz kızarıklığı / sulanma", "gözüm kızar,göz kızarık,gözüm sulanıyor,gözüm yanıyor,göz yanma",
     False, [("GOZ", 9)]),
    ("KAYGI", "Kaygı / panik", "kaygı,endişe,panik,anksiyete", False, [("PSIKIYATRI", 8), ("KARDIYOLOJI", 1)]),
    ("UYKUSUZLUK", "Uykusuzluk", "uyuyamıyorum,uykusuzluk,uykum kaçıyor", False, [("PSIKIYATRI", 6), ("NOROLOJI", 2)]),
    ("DEPRESIF", "Mutsuzluk / isteksizlik", "depresyon,mutsuzum,isteksizim,hiçbir şey yapmak istemiyorum", False,
     [("PSIKIYATRI", 9)]),
    ("KENDINE_ZARAR", "Kendine zarar verme düşüncesi", "intihar,kendime zarar,ölmek istiyorum", True,
     [("PSIKIYATRI", 10)]),
    ("KANAMA", "Şiddetli kanama", "kanama durmuyor,çok kan kaybı,şiddetli kanama", True, [("DAHILIYE", 3)]),
    # Sürüm 1.1: yeni poliklinikler için. Anahtar kelimeler kelime BAŞINDAN eşleşir; bu yüzden başka
    # sözcüklerin başı olabilecek kısa kökler ('diş' -> 'dışarı', 'fıtık') yerine ifadeler kullanıldı.
    ("DIS_AGRISI", "Diş / diş eti ağrısı", "diş ağrı,dişim ağrı,dişim,dişlerim,diş eti,dişetim,çürük diş,apse",
     False, [("AGIZ_DIS", 10)]),
    ("SEKER", "Yüksek kan şekeri / çok su içme", "şekerim,kan şekeri,diyabet,çok su içiyorum,ağzım kuruyor",
     False, [("ENDOKRIN", 9), ("DAHILIYE", 3)]),
    ("TIROIT", "Tiroit / guatr", "tiroit,tiroid,guatr,boynumda şişlik", False, [("ENDOKRIN", 9)]),
    ("KILO", "Açıklanamayan kilo değişimi", "kilo kaybı,kilo veriyorum,kilo aldım,kilo alıyorum", False,
     [("ENDOKRIN", 6), ("DAHILIYE", 4), ("ONKOLOJI", 2)]),
    ("REFLU", "Reflü / mide ekşimesi", "reflü,mide ekşime,ekşime,geğirme", False, [("GASTRO", 9), ("DAHILIYE", 2)]),
    ("KABIZLIK", "Kabızlık / makatta kanama", "kabız,kabızlık,makat,hemoroit,hemoroid,basur", False,
     [("GASTRO", 7), ("GENEL_CERRAHI", 6)]),
    ("FITIK", "Kasık / göbek fıtığı", "kasık fıtığı,göbek fıtığı,karnımda şişlik,kasığımda şişlik,safra kesesi", False,
     [("GENEL_CERRAHI", 9)]),
    ("MEME", "Memede kitle / ağrı", "memede,memem", False, [("GENEL_CERRAHI", 8), ("KADIN_DOGUM", 3)]),
    ("ADET", "Adet düzensizliği / kasık ağrısı", "adet,adetim,regl,kasık ağrı,vajinal akıntı", False,
     [("KADIN_DOGUM", 9)]),
    ("GEBELIK", "Gebelik / gebelik takibi", "hamile,hamileyim,gebe,gebelik", False, [("KADIN_DOGUM", 10)]),
    ("EKLEM_SISLIGI", "Eklem şişliği / sabah tutukluğu", "eklemlerim şiş,eklemlerimde şişlik,sabah tutukluğu,romatizma",
     False, [("ROMATOLOJI", 10), ("FTR", 3)]),
    ("KAS_AGRISI", "Kas ağrısı / tutulma", "kas ağrı,kaslarım ağrı,boynum tutul,boyun tutul,fizik tedavi", False,
     [("FTR", 8), ("ORTOPEDI", 3)]),
    ("ODEM", "Ayaklarda şişlik / idrar azalması", "ayaklarım şiş,ayaklarımda şişlik,ödem,idrarım azaldı,böbrek",
     False, [("NEFROLOJI", 8), ("KARDIYOLOJI", 3)]),
    ("KANSIZLIK", "Kansızlık / kolay morarma", "kansızlık,anemi,morarma,morluk,solgun", False,
     [("HEMATOLOJI", 8), ("DAHILIYE", 4)]),
    ("KITLE", "Vücutta ele gelen kitle", "kitle,tümör,kanser,ele gelen", False, [("ONKOLOJI", 7), ("GENEL_CERRAHI", 5)]),
    ("YANIK", "Yanık / iyileşmeyen yara", "yanık,yandı,iyileşmeyen yara,yara izi", False,
     [("PLASTIK", 8), ("DERMATOLOJI", 3)]),
    ("ALERJI", "Alerji / saman nezlesi", "alerji,saman nezlesi,polen,hapşırık,hapşırıyorum", False,
     [("ALERJI", 9), ("KBB", 3)]),
    ("ENFEKSIYON", "Enfeksiyon şüphesi / sarılık", "enfeksiyon,mikrop kaptım,uzun süren ateş,hepatit,sarılık", False,
     [("ENFEKSIYON", 9), ("DAHILIYE", 3)]),
    ("UNUTKANLIK", "Unutkanlık (ileri yaş)", "unutkanlık,unutuyorum,hafızam,bunama", False,
     [("GERIATRI", 7), ("NOROLOJI", 6)]),
    ("SPOR_YARALANMASI", "Spor yaralanması", "spor yaralanma,sporcu,antrenman", False, [("SPOR", 8), ("ORTOPEDI", 5)]),
    ("GENETIK", "Kalıtsal hastalık şüphesi", "genetik,kalıtsal,akraba evliliği", False, [("TIBBI_GENETIK", 9)]),
    ("KRONIK_AGRI", "Geçmeyen (kronik) ağrı", "kronik ağrı,geçmeyen ağrı,ağrı kesici işe yaramıyor", False,
     [("ALGOLOJI", 8), ("FTR", 3)]),
    ("DIKKAT", "Çocukta dikkat / davranış sorunu", "dikkat eksikliği,hiperaktif,otizm", False,
     [("COCUK_PSIKIYATRI", 9)]),
    ("KAFA_TRAVMASI", "Başa darbe", "başımı çarptım,kafamı çarptım,kafa travması", False,
     [("BEYIN_CERRAHI", 7), ("NOROLOJI", 4)]),
    ("VARIS", "Varis / bacak damarlarında şişlik", "varis,bacağımda damar,damar tıkanıklığı", False,
     [("KALP_DAMAR", 9)]),
    ("AKCIGER_KITLE", "Akciğerde kitle", "akciğerde kitle,akciğerimde kitle,pnömotoraks", False,
     [("GOGUS_CERRAHI", 9)]),
    ("COCUK_CERRAHI", "Çocukta cerrahi durum", "sünnet,inmemiş testis", False, [("COCUK_CERRAHI", 9)]),
]

# Sürüm 1.1: her ilde bir (sentetik) hastane. Adlar şablondan üretilir, gerçek kurum verisi değildir.
HASTANE_SABLONU = "{il} Devlet Hastanesi"
VARSAYILAN_SEHIR = 6   # Ankara: ilk sürümün doktorları, örnek randevular ve demo hasta burada
# Hasta doktor seçebilsin diye her il ve poliklinikte en az bu kadar doktor olur.
BOLUM_DOKTOR_SAYISI = 3
# Doktorların çalışma günü/saatleri farklı: (günler 0=Pzt, başlangıç, bitiş). Doktor seçimi takvimi değiştirir.
DOKTOR_PLANLARI = [
    ((0, 1, 2, 3, 4), "09:00", "16:00"),
    ((0, 2, 4), "08:30", "12:30"),
    ((1, 3), "13:00", "17:00"),
]

ADLAR = ["Deniz", "Ece", "Mert", "Zeynep", "Can", "Elif", "Kaan", "Derya", "Emre", "Selin", "Burak", "İrem",
         "Onur", "Gizem", "Tolga", "Nehir", "Umut", "Damla", "Barış", "Ceren", "Arda", "Yağmur", "Kerem", "Aslı"]
SOYADLAR = ["Yıldırım", "Aksoy", "Kaplan", "Çetin", "Korkmaz", "Erdem", "Aydın", "Özkan", "Kara", "Şahin",
            "Polat", "Tekin", "Güneş", "Bulut", "Toprak", "Ateş", "Demirci", "Uçar"]
UNVANLAR = ["Uzm. Dr.", "Doç. Dr.", "Prof. Dr.", "Op. Dr."]

ORNEK_SIKAYETLER = {
    "KARDIYOLOJI": "Merdiven çıkarken çarpıntı oluyor, tansiyonum da yüksek çıktı.",
    "NOROLOJI": "Bir haftadır başım ağrıyor ve ara ara başım dönüyor.",
    "KBB": "Boğazım ağrıyor, yutkunurken zorlanıyorum, burnum tıkalı.",
    "ORTOPEDI": "Spor yaparken dizim burkuldu, dizim ağrıyor.",
    "DERMATOLOJI": "Kollarımda döküntü ve kaşıntı var.",
    "GOZ": "Gözüm kızardı ve sulanıyor, biraz bulanık görüyorum.",
    "GOGUS": "Üç haftadır öksürüyorum, balgam var.",
    "UROLOJI": "İdrar yaparken yanma ve sık idrara çıkma şikâyetim var.",
    "PSIKIYATRI": "Son aylarda uyuyamıyorum, sürekli endişe ve kaygı hissediyorum.",
    "DAHILIYE": "Halsizlik ve mide ağrısı var, ara ara midem bulanıyor.",
}


def _telefon(i: int) -> str:
    return f"+90 555 000 {i // 100:02d} {i % 100:02d}"


def doldur(db: Veritabani, ayarlar: Ayarlar, simdi: datetime | None = None, hasta_sayisi: int = 40,
           tohum: int = 42) -> dict[str, int]:
    """Boş veritabanını sentetik veriyle doldurur. Zaten veri varsa dokunmaz."""
    rnd = random.Random(tohum)
    simdi = simdi or datetime.now()
    bugun = simdi.date()
    # Sentetik hesapların parolaları README'de açıktır; 600 000 tur burada güvenlik sağlamaz,
    # yalnızca ilk açılışı ~13 sn (telefonda çok daha fazla) yavaşlatır. Her hesap yine kendi
    # rastgele tuzunu alır; demo hesabıyla giriş yapılınca hash güncel tura yükseltilir
    # (AuthServisi.giris -> yeniden_hashlenmeli).
    it = min(ayarlar.parola_iterasyon, SENTETIK_PAROLA_ITERASYON)

    with db.islem() as bag:
        brepo, krepo = BolumRepository(bag), KullaniciRepository(bag)
        if brepo.sayi() > 0:
            return {"atlandi": 1}

        bolumler = {kod: brepo.ekle(Bolum(kod=kod, ad=ad, aciklama=acik)) for kod, ad, acik in BOLUMLER}

        belirti_repo = BelirtiRepository(bag)
        for kod, ad, kelimeler, kirmizi, kurallar in BELIRTILER:
            b = belirti_repo.ekle(Belirti(kod=kod, ad=ad, anahtar_kelimeler=kelimeler.split(","), kirmizi_bayrak=kirmizi))
            for bolum_kodu, agirlik in kurallar:
                belirti_repo.kural_ekle(bolumler[bolum_kodu].id, b.id, agirlik)

        krepo.yonetici_ekle(Yonetici(eposta=DEMO_HESAPLAR["yonetici"][0], ad="Sistem", soyad="Yöneticisi"),
                            parola_hashle(DEMO_HESAPLAR["yonetici"][1], it))

        # Personel: her bölüme 1, yoğun bölümlere 2 doktor
        plan_repo = CalismaPlaniRepository(bag)
        doktorlar: list[Personel] = []
        sayac = 0
        for kod, bolum in bolumler.items():
            adet = 2 if kod in ("DAHILIYE", "KARDIYOLOJI", "KBB") else 1
            for j in range(adet):
                sayac += 1
                demo = kod == "KARDIYOLOJI" and j == 0
                eposta, parola = DEMO_HESAPLAR["personel"] if demo else (f"doktor{sayac:02d}@ornek.test", "Doktor123!")
                p = krepo.personel_ekle(
                    Personel(eposta=eposta, ad=rnd.choice(ADLAR), soyad=rnd.choice(SOYADLAR),
                             telefon=_telefon(900 + sayac), bolum_id=bolum.id, unvan=rnd.choice(UNVANLAR)),
                    parola_hashle(parola, it))
                p.bolum_adi = bolum.ad
                doktorlar.append(p)
                for gun in range(5):  # Pazartesi-Cuma
                    plan_repo.ekle(CalismaPlani(personel_id=p.personel_id, haftanin_gunu=gun,
                                                baslangic="09:00", bitis="16:00", slot_dakika=20))
                if j == 0 and kod in ("DAHILIYE", "PEDIATRI"):  # cumartesi yarım gün
                    plan_repo.ekle(CalismaPlani(personel_id=p.personel_id, haftanin_gunu=5,
                                                baslangic="09:00", bitis="13:00", slot_dakika=20))

        hastalar: list[Hasta] = []
        for i in range(hasta_sayisi):
            demo = i == 0
            eposta, parola = DEMO_HESAPLAR["hasta"] if demo else (f"hasta{i:02d}@ornek.test", "Hasta123!")
            dogum = date(rnd.randint(1950, 2005), rnd.randint(1, 12), rnd.randint(1, 28))
            if i == hasta_sayisi - 1:
                dogum = date(bugun.year - 10, 5, 14)  # çocuk hasta (pediatri kuralı demosu)
            h = krepo.hasta_ekle(Hasta(eposta=eposta, ad="Deniz" if demo else rnd.choice(ADLAR),
                                       soyad="Örnek" if demo else rnd.choice(SOYADLAR), telefon=_telefon(i + 1),
                                       dogum_tarihi=dogum, cinsiyet=rnd.choice(["K", "E", "D"]),
                                       sehir_id=VARSAYILAN_SEHIR),
                                 parola_hashle(parola, it))
            hastalar.append(h)

        # Randevular: son 30 gün + önümüzdeki 14 gün
        rrepo, kayit_repo = RandevuRepository(bag), BelirtiKaydiRepository(bag)
        tum_belirtiler = {b.kod: b for b in belirti_repo.tumu()}
        dolu_slotlar: set[tuple[int, datetime]] = set()
        hasta_gun_bolum: set[tuple[int, date, int]] = set()
        randevu_sayisi = 0
        for h in hastalar:
            for _ in range(rnd.randint(4, 10)):
                doktor = rnd.choice(doktorlar)
                gun = bugun + timedelta(days=rnd.randint(-30, 14))
                plan = plan_repo.personel_gunu(doktor.personel_id, gun.weekday())
                if not plan:
                    continue
                bas, bit = rnd.choice(slotlari_uret(plan, gun))
                if (doktor.personel_id, bas) in dolu_slotlar or (h.hasta_id, gun, doktor.bolum_id) in hasta_gun_bolum:
                    continue
                dolu_slotlar.add((doktor.personel_id, bas))
                hasta_gun_bolum.add((h.hasta_id, gun, doktor.bolum_id))

                if bit <= simdi:
                    durum = rnd.choices([RandevuDurumu.TAMAMLANDI, RandevuDurumu.GELMEDI, RandevuDurumu.IPTAL,
                                         RandevuDurumu.PLANLANDI], [70, 10, 15, 5])[0]
                elif gun == bugun:
                    durum = rnd.choice([RandevuDurumu.GELDI, RandevuDurumu.ONAYLANDI, RandevuDurumu.PLANLANDI])
                else:
                    durum = rnd.choices([RandevuDurumu.PLANLANDI, RandevuDurumu.ONAYLANDI, RandevuDurumu.IPTAL],
                                        [70, 20, 10])[0]

                bolum_kodu = next(k for k, b in bolumler.items() if b.id == doktor.bolum_id)
                kayit_id = None
                if rnd.random() < 0.5 and bolum_kodu in ORNEK_SIKAYETLER:
                    ilgili = [b for b in tum_belirtiler.values()
                              if any(kod == bolum_kodu for kod, _ in next(x[4] for x in BELIRTILER if x[0] == b.kod))]
                    secili = [b.id for b in rnd.sample(ilgili, k=min(2, len(ilgili)))]
                    kayit = kayit_repo.ekle(BelirtiKaydi(
                        hasta_id=h.hasta_id, serbest_metin=ORNEK_SIKAYETLER[bolum_kodu], siddet=rnd.randint(3, 7),
                        sure_gun=rnd.randint(1, 30), secili_belirti_idleri=secili, onerilen_bolum_id=doktor.bolum_id,
                        yontem="kural", guven=round(rnd.uniform(0.55, 0.9), 2),
                        gerekce=f"Belirtiler en çok {doktor.bolum_adi} ile ilişkili."))
                    bag.execute("UPDATE belirti_kaydi SET olusturma = ? WHERE id = ?",
                                ((bas - timedelta(days=rnd.randint(1, 3))).strftime("%Y-%m-%d %H:%M:%S"), kayit.id))
                    kayit_id = kayit.id

                r = rrepo.ekle(Randevu(hasta_id=h.hasta_id, personel_id=doktor.personel_id, bolum_id=doktor.bolum_id,
                                       baslangic=bas, bitis=bit, durum=durum, belirti_kaydi_id=kayit_id,
                                       iptal_nedeni="Hasta tarafından iptal edildi" if durum is RandevuDurumu.IPTAL else None))
                olusma = bas - timedelta(days=rnd.randint(1, 10))
                bag.execute("UPDATE randevu SET olusturma = ? WHERE id = ?", (olusma.strftime("%Y-%m-%d %H:%M:%S"), r.id))
                rrepo.durum_gecmisi_ekle(DurumDegisikligi(randevu_id=r.id, yeni_durum="planlandi",
                                                          degistiren_id=h.id, aciklama="Randevu oluşturuldu", zaman=olusma))
                if durum is not RandevuDurumu.PLANLANDI:
                    rrepo.durum_gecmisi_ekle(DurumDegisikligi(randevu_id=r.id, eski_durum="planlandi",
                                                              yeni_durum=durum.value, degistiren_id=doktor.id,
                                                              aciklama="Örnek veri", zaman=min(bit, simdi)))
                randevu_sayisi += 1

    return {"bolum": len(BOLUMLER), "belirti": len(BELIRTILER), "doktor": len(doktorlar),
            "hasta": len(hastalar), "randevu": randevu_sayisi}


def tamamla(db: Veritabani, ayarlar: Ayarlar, tohum: int = 7) -> dict[str, int]:
    """Var olan bir veritabanını güncel örnek veriye tamamlar; tekrar çalıştırılabilir (idempotent).

    - Eksik bölüm ve belirtileri (kurallarıyla) ekler.
    - Her ile bir hastane açar; hastanesi olmayan eski doktorları Ankara'daki hastaneye bağlar.
    - Her hastane x bölüm için doktor yoksa bir doktor ve hafta içi çalışma planı ekler.
    Kullanıcıların kendi kayıtlarına (hasta, randevu) dokunmaz.
    """
    rnd = random.Random(tohum)
    sayac = {"bolum": 0, "belirti": 0, "hastane": 0, "doktor": 0}
    with db.islem() as bag:
        brepo = BolumRepository(bag)
        if brepo.sayi() == 0:
            return {"atlandi": 1}   # boş veritabanı: önce doldur() çalışmalı
        bolumler = {b.kod: b for b in BolumRepository(bag).tumu()}
        for kod, ad, acik in BOLUMLER:
            if kod not in bolumler:
                bolumler[kod] = brepo.ekle(Bolum(kod=kod, ad=ad, aciklama=acik))
                sayac["bolum"] += 1

        belirti_repo = BelirtiRepository(bag)
        mevcut = {b.kod for b in belirti_repo.tumu()}
        for kod, ad, kelimeler, kirmizi, kurallar in BELIRTILER:
            if kod in mevcut:
                continue
            b = belirti_repo.ekle(Belirti(kod=kod, ad=ad, anahtar_kelimeler=kelimeler.split(","), kirmizi_bayrak=kirmizi))
            for bolum_kodu, agirlik in kurallar:
                belirti_repo.kural_ekle(bolumler[bolum_kodu].id, b.id, agirlik)
            sayac["belirti"] += 1

        hrepo = HastaneRepository(bag)
        hastaneler = {h.sehir_id: h for h in hrepo.tumu()}
        for s in SehirRepository(bag).tumu():
            if s.id not in hastaneler:
                hastaneler[s.id] = hrepo.ekle(Hastane(sehir_id=s.id, ad=HASTANE_SABLONU.format(il=s.ad)))
                sayac["hastane"] += 1
        bag.execute("UPDATE personel SET hastane_id = ? WHERE hastane_id IS NULL", (hastaneler[VARSAYILAN_SEHIR].id,))
        bag.execute("UPDATE hasta SET sehir_id = ? WHERE sehir_id IS NULL AND kullanici_id IN"
                    " (SELECT id FROM kullanici WHERE eposta LIKE '%@ornek.test')", (VARSAYILAN_SEHIR,))

        mevcut_sayi: dict[tuple[int, int], int] = {}
        mevcut_adlar: dict[tuple[int, int], set[str]] = {}
        for hid, bid, ad, soyad in bag.execute(
                "SELECT p.hastane_id, p.bolum_id, k.ad, k.soyad FROM personel p JOIN kullanici k ON k.id = p.kullanici_id"):
            mevcut_sayi[(hid, bid)] = mevcut_sayi.get((hid, bid), 0) + 1
            mevcut_adlar.setdefault((hid, bid), set()).add(f"{ad} {soyad}")
        eksik = [(sid, h, kod, b, sira) for sid, h in sorted(hastaneler.items()) for kod, b in bolumler.items()
                 for sira in range(mevcut_sayi.get((h.id, b.id), 0), BOLUM_DOKTOR_SAYISI)]
        if eksik:
            # Binlerce sentetik doktor için PBKDF2 tek tek hesaplansa ilk açılış dakikalar sürerdi.
            # Bu hesaplar giriş için değil, randevu takvimi içindir; parolaları README'deki örnek parola
            # ile aynıdır. Ortak hash, girişte AuthServisi tarafından hesaba özel tuzla yenilenir.
            ortak_hash = parola_hashle("Doktor123!", min(ayarlar.parola_iterasyon, SENTETIK_PAROLA_ITERASYON))
            krepo, plan_repo = KullaniciRepository(bag), CalismaPlaniRepository(bag)
            for sid, h, kod, b, sira in eksik:
                adlar = mevcut_adlar.setdefault((h.id, b.id), set())
                ad, soyad = rnd.choice(ADLAR), rnd.choice(SOYADLAR)
                while f"{ad} {soyad}" in adlar:       # aynı poliklinikte iki aynı isimli doktor olmasın
                    ad, soyad = rnd.choice(ADLAR), rnd.choice(SOYADLAR)
                adlar.add(f"{ad} {soyad}")
                ek = "" if sira == 0 else f".{sira + 1}"   # ilk doktorun adresi eski sürümle aynı kalır
                p = krepo.personel_ekle(
                    Personel(eposta=f"dr{sid:02d}.{kod.lower()}{ek}@ornek.test", ad=ad, soyad=soyad,
                             bolum_id=b.id, unvan=rnd.choice(UNVANLAR), hastane_id=h.id),
                    ortak_hash)
                gunler, bas, bit = DOKTOR_PLANLARI[sira % len(DOKTOR_PLANLARI)]
                for gun in gunler:
                    plan_repo.ekle(CalismaPlani(personel_id=p.personel_id, haftanin_gunu=gun,
                                                baslangic=bas, bitis=bit, slot_dakika=20))
                sayac["doktor"] += 1
    return sayac


def main(argv: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows konsolunda Türkçe karakterler için
    ayarlar = Ayarlar.ortamdan()
    if "--sifirla" in argv and ayarlar.veritabani_yolu.exists():
        for ek in ("", "-wal", "-shm"):
            yol = ayarlar.veritabani_yolu.with_name(ayarlar.veritabani_yolu.name + ek)
            if yol.exists():
                yol.unlink()
    db = Veritabani(ayarlar.veritabani_yolu)
    print("Uygulanan migration'lar:", Migrator(db).guncelle() or "yok (güncel)")
    print("Örnek veri:", doldur(db, ayarlar))
    print("Tamamlanan:", tamamla(db, ayarlar))
    print("Veritabanı:", ayarlar.veritabani_yolu)


if __name__ == "__main__":
    main(sys.argv[1:])
````

---

## `app/data/veritabani.py`

**Ne işe yarar:** SQLite bağlantı yönetimi ve işlem (transaction) desteği.

**İçinde:** Sınıflar: `Veritabani`

**Dosya:** [`app/data/veritabani.py`](../../app/data/veritabani.py) · 71 satır

````python
"""SQLite bağlantı yönetimi ve işlem (transaction) desteği."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class Veritabani:
    """Veritabanı dosyasına erişimi tek noktadan yönetir.

    Her `islem()` çağrısı yeni bir bağlantı açar ve işi tek bir transaction
    içinde yapar: blok hatasız biterse COMMIT, hata olursa ROLLBACK.
    Böylece arayüz iş parçacığı ile bildirim zamanlayıcı iş parçacığı
    aynı bağlantıyı paylaşmaz (SQLite bağlantıları thread-safe değildir).
    """

    def __init__(self, yol: str | Path):
        self.yol = str(yol)
        if self.yol != ":memory:":
            Path(self.yol).parent.mkdir(parents=True, exist_ok=True)
        self._bellek_baglantisi: sqlite3.Connection | None = None

    def _baglan(self) -> sqlite3.Connection:
        if self.yol == ":memory:":
            # Testler için: bellek içi veritabanı tek bağlantıda yaşar
            if self._bellek_baglantisi is None:
                self._bellek_baglantisi = self._yeni_baglanti()
            return self._bellek_baglantisi
        return self._yeni_baglanti()

    def _yeni_baglanti(self) -> sqlite3.Connection:
        bag = sqlite3.connect(self.yol, timeout=10, isolation_level=None, check_same_thread=False)
        bag.row_factory = sqlite3.Row
        bag.execute("PRAGMA foreign_keys = ON")   # SQLite'ta FK kısıtları varsayılan kapalıdır!
        if self.yol != ":memory:":
            bag.execute("PRAGMA journal_mode = WAL")  # okuma/yazma eşzamanlılığı
        return bag

    @contextmanager
    def islem(self, yazma: bool = True) -> Iterator[sqlite3.Connection]:
        """Transaction bloğu. yazma=True ise BEGIN IMMEDIATE ile yazma kilidi
        baştan alınır; böylece "kontrol et, sonra ekle" adımları arasında başka
        bir yazıcı araya giremez (randevu çakışma kontrolü için önemli)."""
        bag = self._baglan()
        bag.execute("BEGIN IMMEDIATE" if yazma else "BEGIN")
        try:
            yield bag
            bag.execute("COMMIT")
        except BaseException:
            bag.execute("ROLLBACK")
            raise
        finally:
            if bag is not self._bellek_baglantisi:
                bag.close()

    @contextmanager
    def baglanti(self) -> Iterator[sqlite3.Connection]:
        """Transaction'sız bağlantı (migration betikleri için)."""
        bag = self._baglan()
        try:
            yield bag
        finally:
            if bag is not self._bellek_baglantisi:
                bag.close()

    def kapat(self) -> None:
        if self._bellek_baglantisi is not None:
            self._bellek_baglantisi.close()
            self._bellek_baglantisi = None
````
