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
