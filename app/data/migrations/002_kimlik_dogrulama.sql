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
