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
