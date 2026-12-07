-- 006: İndeks iyileştirmesi (Hafta 13 — performans incelemesi)
-- EXPLAIN QUERY PLAN ile görüldü ki doktor çakışma sorgusu, kısmi UNIQUE indeks
-- (ux_randevu_doktor_slot) yerine düşük seçicilikli ix_randevu_durum indeksini
-- kullanıyordu. 'durum' sütununda yalnızca 6 farklı değer olduğu için bu indeks
-- tablonun büyük kısmını taramaya yol açar. Kaldırıldı; sorgu kısmi indeksin
-- koşulunu (durum <> 'iptal') içerecek şekilde güncellendi.
-- Uygulanmış bir migration DEĞİŞTİRİLMEZ; düzeltme yeni bir migration olarak eklenir.

DROP INDEX IF EXISTS ix_randevu_durum;
