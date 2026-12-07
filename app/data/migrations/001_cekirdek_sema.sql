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
