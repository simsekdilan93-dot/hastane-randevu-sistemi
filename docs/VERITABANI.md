# Veritabanı ve Veri Erişim Katmanı (Hafta 4)

## Migration

Şema elle değil, sürümlü SQL dosyalarıyla oluşturulur (`app/data/migrations/`):

| Dosya | Hafta | İçerik |
|---|---|---|
| `001_cekirdek_sema.sql` | 4 | bolum, kullanici, hasta, personel, calisma_plani, belirti, bolum_belirti, belirti_kaydi, belirti_kaydi_belirti, randevu + indeksler |
| `002_kimlik_dogrulama.sql` | 5 | kullanici'ya `basarisiz_giris`, `kilit_bitis`, `son_giris` (ALTER TABLE) + `oturum` tablosu |
| `003_randevu_durum_gecmisi.sql` | 6 | `randevu_durum_gecmisi` (denetim izi) |
| `004_bildirim.sql` | 9 | `bildirim` kuyruğu |
| `005_ai_gunlugu.sql` | 10 | `ai_gunlugu` |
| `006_indeks_iyilestirme.sql` | 13 | Düşük seçicilikli `ix_randevu_durum` indeksinin kaldırılması (aşağıya bakın) |
| `007_sehir_hastane.sql` | 1.1 | `sehir` (81 il, id = plaka kodu) ve `hastane` tabloları; `personel.hastane_id`, `hasta.sehir_id` sütunları (`ALTER TABLE ... ADD COLUMN`) |
| `008_parola_sifirlama.sql` | 1.1 | "Şifremi unuttum" kodları: e-posta, kod özeti, son geçerlilik, deneme sayısı (bkz. GUVENLIK_NOTU.md) |
| `009_dogrulama_bekleme_kvkk.sql` | 1.2 | `kullanici.eposta_dogrulandi` (eski hesaplar için varsayılan 1, böylece güncelleme sonrası kimse kilitlenmez) ve `kullanici.silinme`; `eposta_dogrulama` kodları; `bekleme_listesi` |

`Migrator.guncelle()` uygulama her açıldığında çalışır:
1. `sema_surumu` tablosunu okur.
2. Uygulanmamış dosyaları numara sırasıyla çalıştırır.
3. Her dosyayı kendi transaction'ında çalıştırır. Hata olursa ROLLBACK yapılır ve yarım kalmış şema oluşmaz.

**Neden migration?**
- Şema değişiklikleri kodla birlikte sürüm kontrolünde izlenir.
- Var olan kullanıcı verisi silinmeden şema güncellenir (`002` var olan tabloya sütun ekler).
- Herkes aynı komutla aynı şemayı elde eder.

## ORM mi saf SQL mi?

**Saf SQL** seçildi:
- ✔ Her sorgu açıkça görülür ve sözlü sınavda satır satır açıklanabilir.
- ✔ SQLite'a özgü özellikler (kısmi indeks, `BEGIN IMMEDIATE`) doğrudan kullanılabilir.
- ✔ Ek bağımlılık yok, mobil paket küçük kalır.
- ✘ Satır→nesne dönüşümü elle yazılır (`_nesneye()`). Bu tekrarı `BaseRepository` generic sınıfı azaltır.

SQL enjeksiyonuna karşı **her sorgu parametreli** (`?`) çalıştırılır. Kullanıcı girdisi SQL metnine asla birleştirilmez.

## İndeksler ve gerekçeleri

| İndeks | Hangi sorgu için | Neden |
|---|---|---|
| `ux_randevu_doktor_slot (personel_id, baslangic) WHERE durum <> 'iptal'` | Çakışma kontrolü | Hem **benzersizlik kısıtı** (aynı slota iki aktif randevu yazılamaz) hem de doktorun günlük listesini hızlandırır. İptaller indekse girmez, böylece iptal edilen slot yeniden alınabilir. |
| `ix_randevu_hasta_tarih (hasta_id, baslangic)` | "Randevularım", hasta çakışması (K4), geçmiş | Hasta bazlı sorgular en sık çalışan sorgulardır |
| `ix_randevu_bolum_tarih (bolum_id, baslangic)` | Personelin bölüm listesi, istatistikler | Tarih aralığı + bölüm filtresi |
| ~~`ix_randevu_durum (durum)`~~ | — | **006 ile kaldırıldı:** yalnızca 6 farklı değeri olduğu için seçiciliği düşük. Sorgu planlayıcı onu daha iyi indeksin yerine seçiyordu. |
| `ix_bildirim_bekleyen (durum, planlanan_zaman)` | Zamanlayıcının "zamanı gelmiş bekleyenler" sorgusu | 30 saniyede bir çalışır, tüm tabloyu taramamalı |
| `ix_belirti_kaydi_hasta (hasta_id, olusturma)` | Geçmiş | |
| `ix_personel_bolum`, `ix_bolum_belirti_belirti` | JOIN'ler | Yabancı anahtar sütunları SQLite'ta otomatik indekslenmez |

**İndeks eklenmeyenler:**
- `kullanici.ad`: LIKE '%..%' araması indeks kullanamaz.
- `bildirim.mesaj`: hiç filtrelenmez.

Her indeks yazma işlemini biraz yavaşlatır ve yer kaplar. Bu yüzden yalnızca gerçekten çalışan sorgular için eklendi.

### Ölçümle bulunan bir performans sorunu (EXPLAIN QUERY PLAN)

Doktor çakışma sorgusunun ilk hâli:
```sql
EXPLAIN QUERY PLAN
SELECT * FROM randevu WHERE personel_id = 3 AND durum IN ('planlandi','onaylandi','geldi')
  AND baslangic < '2026-12-08 09:20' AND bitis > '2026-12-08 09:00';
-- SEARCH randevu USING INDEX ix_randevu_durum (durum=?)        <-- kötü seçim
```
Planlayıcı, kısmi indeks `ux_randevu_doktor_slot ... WHERE durum <> 'iptal'` yerine `ix_randevu_durum` indeksini seçti. Böylece tüm aktif randevular taranıyordu.

Bunun nedeni şu: SQLite bir kısmi indeksi ancak sorgunun WHERE koşulu indeksin koşulunu **açıkça içeriyorsa** kullanır. `durum IN (...)` ifadesinden `durum <> 'iptal'` sonucunu kendisi çıkarmaz.

**Düzeltme:**
1. Sorguya `AND durum <> 'iptal'` eklendi.
2. `006` migration'ı ile düşük seçicilikli `ix_randevu_durum` kaldırıldı.

Sonuç:
```
SEARCH randevu USING INDEX ux_randevu_doktor_slot (personel_id=? AND baslangic<?)
```

## Elle yazılmış ilişki ve kısıt örneği

```sql
CREATE TABLE randevu (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    hasta_id    INTEGER NOT NULL REFERENCES hasta(id) ON DELETE CASCADE,      -- 1-N: hasta silinirse randevuları da silinir
    personel_id INTEGER NOT NULL REFERENCES personel(id) ON DELETE RESTRICT,  -- randevusu olan doktor silinemez
    ...
    durum TEXT NOT NULL DEFAULT 'planlandi'
          CHECK (durum IN ('planlandi','onaylandi','geldi','tamamlandi','iptal','gelmedi')),
    CHECK (baslangic < bitis)
);
```

Yabancı anahtar kısıtı **referans bütünlüğünü** sağlar: var olmayan bir hastaya randevu yazılamaz (`test_yabanci_anahtar_kisiti_calisir`).

## CRUD örnekleri (`RandevuRepository`)

| İşlem | SQL |
|---|---|
| **C**reate | `INSERT INTO randevu (hasta_id, personel_id, bolum_id, baslangic, bitis, durum, notlar, belirti_kaydi_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)` |
| **R**ead | `SELECT randevu.*, hk.ad || ' ' || hk.soyad AS hasta_adi, ... FROM randevu JOIN hasta h ON ... WHERE randevu.id = ?` |
| **U**pdate | `UPDATE randevu SET durum = ?, guncelleme = ?, iptal_nedeni = COALESCE(?, iptal_nedeni) WHERE id = ?` |
| **D**elete | `DELETE FROM randevu WHERE id = ?` (`BaseRepository.sil`). Uygulamada randevular silinmez, iptal edilir (iz kalır). |

## Transaction

`Veritabani.islem()` bir bağlam yöneticisidir (context manager):

```python
with db.islem() as bag:          # BEGIN IMMEDIATE
    rrepo = RandevuRepository(bag)
    if rrepo.doktor_aralik_aktif(...):   # kontrol
        raise CakismaHatasi(...)         # -> ROLLBACK
    rrepo.ekle(randevu)                   # ekleme
                                          # blok biterse COMMIT
```

`BEGIN IMMEDIATE` yazma kilidini en başta alır. "Kontrol et, sonra ekle" arasında başka bir işlem araya giremez, bu da yarış durumunu (race condition) önler. Yine de bir şekilde iki kayıt yazılmaya çalışılırsa UNIQUE indeks ikinciyi reddeder ve servis bunu `CakismaHatasi`na çevirir.

### Sürüm 1.2 tabloları

**`bekleme_listesi`**: hasta, bölüm, il, isteğe bağlı doktor tercihi (`personel_id` NULL ise "fark etmez") ve durum
(`bekliyor` → `bildirildi` → `tamamlandi` / `cikti`). Yer açıldığında açılan saat ve doktor (`acilan_*`) kayda yazılır; mesaj
zamanlayıcı tarafından gönderilir (`gonderildi`).

| İndeks | Neden |
|---|---|
| `ux_bekleme_hasta_bolum (hasta_id, bolum_id) WHERE durum IN ('bekliyor','bildirildi')` | Kısmi benzersiz indeks: hasta aynı bölüm için listede bir kez bulunur (B1), ama listeden çıktıktan sonra yeniden yazılabilir |
| `ix_bekleme_sira (bolum_id, durum, olusturma)` | "Bu bölümde sıradaki bekleyen kim?" sorgusu (FIFO) |

**Saat değiştirme tek transaction'dır:** eski randevu `iptal` ("Yeni saate taşındı"), yenisi eklenir; yeni saat doluysa
UNIQUE indeks reddeder, ROLLBACK ile eski randevu yerinde kalır.

**Hesap silme (KVKK) tek transaction'dır:** oturumlar ve doğrulama/sıfırlama kodları silinir; gelecek randevular iptal edilir;
bildirim metinleri boşaltılır; şikâyet metinleri ve yapay zekâ günlüğündeki metin silinir; bekleme kayıtları kapatılır;
kullanıcı satırı silinmez, **anonimleştirilir** (ad "Silinmiş Hesap", e-posta `silindi-{id}@silindi.invalid`, telefon, cinsiyet
ve il boş, doğum tarihinden yalnızca yıl, `aktif = 0`). Satır silinmez çünkü randevu ve muayene kayıtları ona yabancı anahtarla
bağlıdır (`RESTRICT`) ve istatistikler bozulmamalıdır.

## Sentetik veri (KVKK)

`app/data/seed.py` tamamen hayali veri üretir:
- Ad ve soyadlar listeden rastgele birleştirilir.
- E-postalar `@ornek.test` (RFC 2606 ile ayrılmış test alan adı).
- Telefonlar `+90 555 000 ...` kurgusal blokta.
- Sabit tohum (`random.Random(42)`) kullanıldığı için her çalıştırmada aynı veri üretilir (tekrarlanabilir demo).

`test_ornek_veri_kvkk_uyumlu_ve_tutarli` bu kuralları doğrular.

**Var olan veritabanının güncellenmesi (`tamamla`).** Sürüm 1.1'de bölüm sayısı 11'den 33'e çıktı ve her ile bir hastane eklendi. Kullanıcının kendi kayıtları silinmesin diye veritabanı sıfırlanmaz; açılışta `tamamla()` yalnızca eksikleri ekler ve tekrar çalıştırılabilir (idempotent):
- eksik bölüm ve belirtileri (kurallarıyla),
- 81 ilin her birine bir hastane (`{İl} Devlet Hastanesi`; ad şablondan üretilir, gerçek kurum verisi değildir),
- her hastane × bölüm için en az 3 doktor (`BOLUM_DOKTOR_SAYISI`; hasta Randevu Al'da doktor seçebilsin diye) ve
  farklı çalışma planları: hafta içi 09:00–16:00, Pzt/Çar/Cum 08:30–12:30, Sal/Per 13:00–17:00
  (yaklaşık 8.000 sentetik doktor, ~0,1 sn). Eski veritabanında eksik doktorlar tamamlanır.

Binlerce sentetik doktor için PBKDF2 tek tek hesaplansa ilk açılış dakikalar sürerdi; bu hesaplar tek bir ortak hash ile oluşturulur. Parolaları zaten README'deki örnek paroladır; girişte hash hesaba özel tuzla güncel tura yükseltilir.

Komutlar:
```bash
python -m app.data.seed            # boşsa doldur, sonra eksikleri tamamla
python -m app.data.seed --sifirla  # sil ve baştan oluştur
```
