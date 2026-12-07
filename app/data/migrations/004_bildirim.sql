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
