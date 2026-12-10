# Mimari (Hafta 3)

## 1. Teknoloji yığını

| Katman | Teknoloji | Neden |
|---|---|---|
| Dil | Python 3.11 | Ders dili; nesne yönelimli yapı |
| Arayüz | **Flet 1.1** (Flutter tabanlı) | Aynı Python kodundan **Windows exe** ve **Android APK** üretilebiliyor. Tkinter ve PyQt mobilde çalışmıyor. |
| Veritabanı | **SQLite** + saf SQL | Python ile birlikte gelir, sunucu gerektirmez, mobilde de çalışır. SQL'i doğrudan yazmak sözlü sınavda açıklanabilirlik sağlar. |
| Şema yönetimi | Kendi migration çalıştırıcımız (`app/data/migrator.py`) | Sürümlü `.sql` dosyaları; ek bağımlılık yok |
| Parola | PBKDF2-HMAC-SHA256 (hashlib) | Standart kütüphane; derlenmiş bağımlılık yok, mobil paketlemede sorun çıkarmaz |
| Yapay zekâ | Anthropic Claude API (`anthropic` SDK) | Belirti metnini yorumlama; yoksa kural tabanlı çalışır |
| Test | pytest | Birim ve entegrasyon testleri |
| Paketleme | PyInstaller (exe), `flet build apk` (Android) | |

## 2. Katmanlı mimari

```mermaid
flowchart TB
    subgraph SUNUM["Sunum katmanı — app/ui"]
        UI["Görünümler (Giriş, Belirti, Randevu, Geçmiş, Pano...)<br/>Uygulama: yönlendirici + oturum koruması"]
    end
    subgraph IS["İş katmanı — app/services"]
        AUTH[AuthServisi]
        RND[RandevuServisi]
        BEL[BelirtiServisi]
        YON["Yonlendirici (soyut)<br/>Kural / YapayZeka / Hibrit"]
        BLD[BildirimServisi + Zamanlayıcı]
        GEC[GecmisServisi]
        IST[IstatistikServisi]
        YET["yetki.py (@yetki dekoratörü)"]
    end
    subgraph VERI["Veri katmanı — app/data"]
        REPO["Repository'ler (saf SQL)"]
        MIG["Migrator + migrations/*.sql"]
        DB[("SQLite")]
    end
    subgraph DIS["Entegrasyon — app/integrations"]
        SMS["BildirimSaglayici (soyut)<br/>Konsol / SMTP / HTTP-SMS"]
        LLM["LLMIstemcisi (soyut)<br/>AnthropicIstemcisi"]
    end
    MOD["Modeller — app/models<br/>Kullanici→Hasta/Personel/Yonetici, Randevu, Bolum, BelirtiKaydi..."]

    UI --> AUTH & RND & BEL & GEC & IST & BLD
    RND -- "gözlemci (Observer)" --> BLD
    BEL --> YON --> LLM
    BLD --> SMS
    AUTH & RND & BEL & GEC & IST & BLD --> REPO --> DB
    MIG --> DB
    UI -.-> MOD
    IS -.-> MOD
    VERI -.-> MOD
```

**Kural:** Her katman yalnızca altındaki katmanı çağırır.
- Arayüz SQL bilmez.
- Repository iş kuralı bilmez.
- Servisler Flet bilmez.

Bu sayede iş katmanı arayüz olmadan test edilebilir: 185 testin hiçbiri pencere açmaz (arayüz duman testi sahte bir sayfa nesnesi kullanır).

### Neden katmanlı mimari?
1. **Test edilebilirlik:** İş kuralları (çakışma kontrolü, yetki) arayüzden bağımsız olduğu için pytest ile doğrudan test edilir.
2. **Değiştirilebilirlik:** Arayüzü (Flet) değiştirmek servisleri etkilemez. SQLite yerine başka bir veritabanına geçmek yalnızca repository'leri etkiler.
3. **Güvenlik:** Yetki kontrolü arayüzde değil iş katmanında yapılır (`@yetki`). Arayüz atlansa bile kural çalışır.
4. **Okunabilirlik:** "Bu kural nerede?" sorusunun cevabı her zaman `services/`.

Alternatif olarak MVC/MVVM de değerlendirildi. Flet bileşenleri hem görünümü hem olay işleyicisini aynı yerde tuttuğu için klasik MVC'deki "controller" ayrımı yapay kalıyordu. Bu yüzden "sunum / iş / veri" ayrımı seçildi.

## 3. Klasör yapısı ve gerekçesi

```
NESNEPROJECT/
├── main.py                  # Giriş noktası: konteyner + Flet uygulaması
├── app/
│   ├── config.py            # Ayarlar (ortam değişkenlerinden okunur)
│   ├── core/                # Katmanlar arası ortak araçlar: hatalar, doğrulama, güvenlik, metin
│   ├── models/              # Varlık sınıfları (dataclass) — hiçbir katmana bağımlı değil
│   ├── data/
│   │   ├── veritabani.py    # Bağlantı + transaction yönetimi
│   │   ├── migrator.py      # Sürümlü şema güncellemesi
│   │   ├── migrations/      # 001_..., 002_... (her şema değişikliği yeni dosya)
│   │   ├── repositories/    # Tablo başına repository (saf SQL)
│   │   └── seed.py          # Sentetik (KVKK uyumlu) örnek veri
│   ├── services/            # İş kuralları — her modül bir servis
│   │   ├── yonlendirme/     # Strateji deseni: kural / yapay zekâ / hibrit
│   │   └── konteyner.py     # Bileşim kökü: tüm nesneleri oluşturup bağlar
│   ├── integrations/        # Dış dünya: SMS/e-posta, LLM API
│   └── ui/                  # Flet arayüzü (yalnızca servisleri çağırır)
├── tests/                   # pytest: birim + entegrasyon
├── tools/                   # Geliştirici araçları (ekran görüntüsü/duman testi)
└── docs/                    # Teknik dokümantasyon
```

- **`models` en altta:** Her katman modelleri kullanır ama modeller hiçbir şeyi import etmez. Böylece döngüsel bağımlılık oluşmaz.
- **`integrations` ayrı:** Ağ çağrısı yapan kod tek yerde toplanır. Testlerde sahte (fake) sınıflarla değiştirilir.
- **`core` ayrı:** Hata sınıfları ve doğrulayıcılar hem servisler hem arayüz tarafından kullanılır.

## 4. Kullanılan nesne yönelimli kavramlar ve tasarım desenleri

| Kavram / Desen | Nerede |
|---|---|
| **Kalıtım** | `Kullanici → Hasta / Personel / Yonetici`; `Varlik → tüm modeller`; `BaseRepository[T] → KullaniciRepository...`; `Gorunum → tüm sayfalar` |
| **Soyut sınıf (ABC)** | `Yonlendirici`, `BildirimSaglayici`, `LLMIstemcisi`, `BaseRepository`, `Gorunum` |
| **Çok biçimlilik** | `menu_ogeleri()` her kullanıcı türünde farklı; `yonlendir()` üç farklı yönlendiricide farklı |
| **Kapsülleme** | `Kullanici._parola_hash` (salt-okunur özellik); `RandevuDurumu.gecebilir_mi()` durum makinesini sınıf içinde saklar |
| **Generic** | `BaseRepository(Generic[T])` |
| **Repository** | `app/data/repositories/` |
| **Unit of Work** | `Veritabani.islem()`: aynı transaction içinde birden çok repository |
| **Strateji** | Yönlendiriciler, bildirim sağlayıcıları |
| **Gözlemci (Observer)** | `RandevuServisi` → `BildirimServisi` (`RandevuDinleyici` protokolü) |
| **Fabrika** | `saglayici_olustur(kanal)` |
| **Dekoratör** | `@yetki(Rol.PERSONEL, ...)` |
| **Bağımlılık enjeksiyonu** | `Konteyner`: veritabanı, saat, sağlayıcı dışarıdan verilir (testlerde sahteleri) |

## 5. Bir isteğin yolculuğu (örnek: randevu alma)

```mermaid
sequenceDiagram
    actor H as Hasta
    participant UI as RandevuAlGorunumu
    participant A as AuthServisi
    participant R as RandevuServisi
    participant DB as SQLite
    participant B as BildirimServisi
    H->>UI: Slot seç + onayla
    UI->>A: dogrula(token)
    A-->>UI: Hasta nesnesi (oturum geçerli)
    UI->>R: randevu_al(aktor, personel_id, baslangic)
    R->>R: @yetki: rol kontrolü
    R->>DB: BEGIN IMMEDIATE
    R->>DB: plan/slot, çakışma, limit kontrolleri (K1–K6)
    R->>DB: INSERT randevu + durum geçmişi
    R->>B: randevu_olusturuldu(bag, randevu)
    B->>DB: INSERT bildirim (onay + hatırlatma)
    R->>DB: COMMIT
    R-->>UI: Randevu
    UI-->>H: "Randevunuz oluşturuldu"
```
