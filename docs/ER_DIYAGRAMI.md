# ER Diyagramı ve Veri Modeli (Hafta 3–4)

Ders yönergesinde istenen varlıklar: **kullanıcı, hasta, randevu, bölüm, belirti kaydı**. Bunlara gerekçesiyle üç tablo daha eklendi:

- **personel:** Randevu bir doktora verilir. Doktorun bölümü ve unvanı hastanınkinden farklı alanlardır.
- **calisma_plani:** Slotlar (randevu saatleri) bu plandan üretilir.
- **belirti:** Yönlendirme kurallarının dayandığı katalog.

Altyapı tabloları (oturum, durum geçmişi, bildirim, AI günlüğü) sonraki haftalarda migration ile eklendi.

```mermaid
erDiagram
    KULLANICI ||--o| HASTA : "1-1 (rol=hasta)"
    KULLANICI ||--o| PERSONEL : "1-1 (rol=personel)"
    BOLUM ||--o{ PERSONEL : "1-N çalışır"
    PERSONEL ||--o{ CALISMA_PLANI : "1-N"
    HASTA ||--o{ RANDEVU : "1-N alır"
    PERSONEL ||--o{ RANDEVU : "1-N verir"
    BOLUM ||--o{ RANDEVU : "1-N"
    HASTA ||--o{ BELIRTI_KAYDI : "1-N girer"
    BOLUM |o--o{ BELIRTI_KAYDI : "önerilen bölüm"
    BELIRTI_KAYDI |o--o{ RANDEVU : "randevuya dönüşür"
    BELIRTI_KAYDI ||--o{ BELIRTI_KAYDI_BELIRTI : ""
    BELIRTI ||--o{ BELIRTI_KAYDI_BELIRTI : "N-N"
    BOLUM ||--o{ BOLUM_BELIRTI : ""
    BELIRTI ||--o{ BOLUM_BELIRTI : "N-N (ağırlıklı kural)"
    RANDEVU ||--o{ RANDEVU_DURUM_GECMISI : "1-N"
    RANDEVU ||--o{ BILDIRIM : "1-N"
    KULLANICI ||--o{ OTURUM : "1-N"

    KULLANICI {
        int id PK
        text eposta UK "COLLATE NOCASE"
        text parola_hash "pbkdf2_sha256$..."
        text rol "CHECK hasta|personel|yonetici"
        text ad
        text soyad
        text telefon
        int aktif
        int basarisiz_giris "002"
        text kilit_bitis "002"
    }
    HASTA {
        int id PK
        int kullanici_id FK,UK
        text dogum_tarihi
        text cinsiyet "CHECK K|E|D"
    }
    PERSONEL {
        int id PK
        int kullanici_id FK,UK
        int bolum_id FK
        text unvan
    }
    BOLUM {
        int id PK
        text kod UK
        text ad UK
        text aciklama
        int aktif
    }
    CALISMA_PLANI {
        int id PK
        int personel_id FK
        int haftanin_gunu "0-6"
        text baslangic "SS:DD"
        text bitis
        int slot_dakika "5-120"
    }
    RANDEVU {
        int id PK
        int hasta_id FK
        int personel_id FK
        int bolum_id FK
        text baslangic
        text bitis
        text durum "CHECK 6 durum"
        int belirti_kaydi_id FK
        text iptal_nedeni
    }
    BELIRTI {
        int id PK
        text kod UK
        text ad UK
        text anahtar_kelimeler
        int kirmizi_bayrak
    }
    BOLUM_BELIRTI {
        int bolum_id PK,FK
        int belirti_id PK,FK
        int agirlik "1-10"
    }
    BELIRTI_KAYDI {
        int id PK
        int hasta_id FK
        text serbest_metin
        int siddet "1-10"
        int sure_gun
        int onerilen_bolum_id FK
        text yontem "kural|yapay_zeka"
        real guven "0-1"
        text gerekce
        int acil_uyari
    }
    BELIRTI_KAYDI_BELIRTI {
        int belirti_kaydi_id PK,FK
        int belirti_id PK,FK
    }
    RANDEVU_DURUM_GECMISI {
        int id PK
        int randevu_id FK
        text eski_durum
        text yeni_durum
        int degistiren_id FK
        text zaman
    }
    BILDIRIM {
        int id PK
        int randevu_id FK
        text tur
        text kanal
        text durum
        int deneme_sayisi
        text planlanan_zaman
    }
    OTURUM {
        text token_ozeti PK "SHA-256"
        int kullanici_id FK
        text son_etkinlik
        text bitis
    }
```

## İlişki türleri (projeden örneklerle)

| Tür | Örnek | Nasıl modellendi |
|---|---|---|
| **1-1** | `kullanici` – `hasta` | `hasta.kullanici_id` hem yabancı anahtar hem `UNIQUE`. Bir kullanıcının en fazla bir hasta profili olur. |
| **1-N** | `hasta` – `randevu` | `randevu.hasta_id` yabancı anahtar. Bir hastanın çok randevusu olur, her randevu tek hastanındır. |
| **N-N** | `belirti` – `bolum` | Ara tablo `bolum_belirti (bolum_id, belirti_id, agirlik)`. Birleşik birincil anahtar aynı çiftin iki kez eklenmesini engeller. Ara tabloda ek bilgi (ağırlık) de tutulur. |
| **N-N** | `belirti_kaydi` – `belirti` | Ara tablo `belirti_kaydi_belirti`. Bir kayıtta birden çok belirti seçilebilir. |
| **İsteğe bağlı 1-N** | `belirti_kaydi` – `randevu` | `randevu.belirti_kaydi_id` NULL olabilir (`ON DELETE SET NULL`). |

## Birincil anahtarlar

- **Vekil (surrogate) anahtar:** Varlık tablolarında `INTEGER PRIMARY KEY AUTOINCREMENT` kullanıldı. E-posta gibi doğal anahtarlar değişebilir (kullanıcı e-postasını değiştirebilir). Ayrıca yabancı anahtar olarak tekrar tekrar saklanması gereksiz yer kaplar. Doğal anahtarlar `UNIQUE` kısıtıyla korunur (`eposta`, `bolum.kod`).
- **Birleşik anahtar:** N-N ara tablolarında `(bolum_id, belirti_id)`. Çiftin kendisi kimliktir.
- **Doğal anahtar:** `oturum.token_ozeti`. Token zaten benzersiz ve rastgele olduğu için ayrı bir id gereksiz.

## Normalizasyon

- **1NF (atomik değerler):** Her hücrede tek değer var. Seçilen belirtiler "ateş, öksürük" gibi virgüllü metin olarak değil, `belirti_kaydi_belirti` satırları olarak tutulur.
  - *Bilinçli istisna:* `belirti.anahtar_kelimeler` virgüllü metindir. Bu alan yalnızca metin aramada eş anlamlı listesi olarak okunur, hiçbir zaman tek tek sorgulanmaz ya da ilişkilendirilmez.
- **2NF (kısmi bağımlılık yok):** Birleşik anahtarlı tablolarda (`bolum_belirti`) anahtar dışı tek alan `agirlik` ve iki anahtar sütununun tamamına bağlı.
- **3NF (geçişli bağımlılık yok):** Randevuda bölüm adı, doktor adı veya hasta adı saklanmaz, yalnızca id'ler tutulur. Ad gerektiğinde JOIN ile okunur. Bölümün adı değişirse tek yerde değişir.
  - *Bilinçli denormalizasyon:* `randevu.bolum_id`, doktorun bölümünden türetilebilir. Yine de saklanır, çünkü doktor ileride başka bölüme geçerse eski randevuların hangi bölümde yapıldığı korunmalıdır. Yani bu değer tarihsel bir gerçektir, türetilmiş bir bilgi değildir.

## Kısıtlar (veritabanı düzeyinde iş kuralları)

| Kısıt | Amaç |
|---|---|
| `FOREIGN KEY ... ON DELETE CASCADE` | Hasta silinirse randevuları ve belirti kayıtları da silinir |
| `FOREIGN KEY ... ON DELETE RESTRICT` | Personeli olan bölüm silinemez, randevusu olan doktor silinemez |
| `FOREIGN KEY ... ON DELETE SET NULL` | Belirti kaydı silinirse randevu kalır, bağlantı boşalır |
| `CHECK (durum IN (...))` | Geçersiz randevu durumu yazılamaz |
| `CHECK (baslangic < bitis)` | Ters zaman aralığı yazılamaz |
| `CHECK (siddet BETWEEN 1 AND 10)` | Aralık dışı değer yazılamaz |
| `UNIQUE INDEX ux_randevu_doktor_slot ... WHERE durum <> 'iptal'` | **Çakışma koruması.** Aynı doktora aynı saatte ikinci aktif randevu yazılamaz. İptal edilen randevu slotu boşaltır (kısmi indeks). |

Not: SQLite'ta yabancı anahtar denetimi varsayılan olarak kapalıdır. `Veritabani._yeni_baglanti()` her bağlantıda `PRAGMA foreign_keys = ON` çalıştırır.
