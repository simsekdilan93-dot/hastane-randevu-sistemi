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
