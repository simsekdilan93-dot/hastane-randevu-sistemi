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
