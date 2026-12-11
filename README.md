# HRYS — Hastane Randevu ve Belirtiden Bölüm Yönlendirme Sistemi

Python ile yazılmış nesne yönelimli bir hastane randevu uygulaması. Hasta şikâyetini yazar, sistem hangi polikliniğe başvurması gerektiğini önerir (kural tabanlı ve isteğe bağlı yapay zekâ). Hasta çakışmasız bir randevu alır; doktor günlük listesini ve sıra panosunu yönetir; yönetici istatistikleri izler.

Aynı kod tabanından **Windows masaüstü uygulaması (exe)** ve **Android uygulaması (APK)** üretilir.

> ⚠️ Eğitim amaçlı bir projedir. Yönlendirme **tıbbi tanı değildir**. Tüm veriler sentetiktir.

<p align="center">
  <img src="docs/ekranlar/04_hasta_belirti_sonuc.png" width="62%" alt="Belirti değerlendirme sonucu">
  <img src="docs/ekranlar/11_mobil_hasta_ana.png" width="20%" alt="Mobil ana sayfa">
</p>

## Özellikler

| Modül | Hafta | Öne çıkanlar |
|---|---|---|
| Kimlik doğrulama | 5 | PBKDF2 (600 000 tur), sunucu tarafı oturum, 5 hatalı denemede kilit, **şifremi unuttum** ve **kayıtta e-posta doğrulama** (6 haneli süreli kod), rol tabanlı erişim (hasta / doktor / yönetici) |
| Randevu | 6 | **81 il**, 33 poliklinik; il → bölüm → **doktor seçimi** → gün → saat adımları, **üç katmanlı çakışma önleme**, durum makinesi, hastanın neden seçerek iptal etmesi, **saatini değiştirme** (tek işlemde taşıma), **resmî tatil ve arife günlerinde** randevu verilmemesi |
| Belirti → bölüm | 7 | Türkçe metin eşleştirme, ağırlıklı kurallar, güven yüzdesi, **acil uyarısı (112)** |
| Bildirim | 9 | Onay ve hatırlatma (24 saat / 2 saat önce), SMS / e-posta API, yeniden deneme (üstel geri çekilme) |
| Yapay zekâ | 10 | Claude API, JSON şemalı çıktı, çıktı doğrulama, kural tabanlıya geri dönüş |
| Hasta geçmişi | 11 | Zaman çizelgesi, en az yetki ilkesi, filtreler |
| İstatistik | 12 | Doluluk, iptal ve gelmeme oranları, saat / gün dağılımı, sıra panosu, CSV dışa aktarma |
| Bekleme listesi | 1.2 | Boş saat yoksa listeye yazılma; iptal ya da taşımayla yer açılınca sıradaki hastaya bildirim |
| Doktor yönetimi | 1.2 | Yönetici doktor ekler, çalışma planını düzenler, pasif/aktif yapar (gelecek randevuları korunur) |
| KVKK | 1.2 | **Verilerimi indir** (masaüstüne PDF) ve **hesabımı sil** (randevular iptal, kişisel veriler anonimleştirilir) |
| Görünüm | 1.2 | **Koyu tema** (tercih saklanır), geniş ekranda kenar çubuğu, telefonda çekmece menü |

## Hızlı başlangıç

**Gereksinim:** Python 3.11+

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

- İlk açılışta veritabanı `~/.hrys/hrys.db` konumunda oluşturulur ve sentetik örnek veriyle doldurulur.
- Flet masaüstü istemcisi ilk çalıştırmada bir kez indirilir (~43 MB).

> 💡 Proje klasörü OneDrive gibi senkronize bir klasördeyse sanal ortamı (`.venv`) senkronize **olmayan** bir yerde oluşturun (ör. `python -m venv C:\venvs\hrys`). Binlerce küçük dosyanın senkronizasyonu kurulumu çok yavaşlatır.

### Demo hesapları
Giriş ekranındaki **"Demo hesapları"** bölümünden tek tıkla doldurulabilir.

| Rol | E-posta | Parola |
|---|---|---|
| Hasta | `hasta@ornek.test` | `Hasta123!` |
| Doktor (Kardiyoloji) | `doktor@ornek.test` | `Doktor123!` |
| Yönetici | `yonetici@ornek.test` | `Yonetici123!` |

Örnek veriyi sıfırlamak için: `python -m app.data.seed --sifirla`

### Yapay zekâ ile yönlendirme (isteğe bağlı)
Kimlik bilgisi yoksa uygulama **kural tabanlı** yönlendirmeyle tam olarak çalışır. Yapay zekâyı açmak için:

```bash
ant auth login   # ya da ANTHROPIC_API_KEY ortam değişkenini tanımlayın (.env dosyasına da yazılabilir)
```

Belirti ekranındaki **"Yapay zekâ ile değerlendir"** anahtarı bundan sonra etkin olur.

### Ayarlar (`.env`)
`.env.example` dosyasını `.env` olarak kopyalayın.
- Bildirim kanalı (`konsol` / `eposta` / `sms`), SMS ve SMTP bilgileri ve model seçimi buradan yapılır.
- `.env` dosyası `.gitignore` içindedir; **anahtarlar depoya girmez**.

## Testler

```bash
python -m pytest        # 243 test, ~10 sn
```

Ayrıntılar: [docs/TEST_RAPORU.md](docs/TEST_RAPORU.md). Arayüz duman testi ve ekran görüntüleri:

```bash
python tools/ekran_goruntusu.py   # her rolle tüm sayfaları gezer, docs/ekranlar/ altına kaydeder
```

## Dağıtım

### Windows (exe)
```bash
python tools/exe_derle.py
```
Bu komut şunları yapar:
1. PyInstaller ile derler (`hrys.spec`).
2. Flet istemcisini exe'nin yanına koyar.
3. **`dist/HRYS-windows.zip`** dosyasını üretir (~66 MB).

Betik, `flet-windows.zip` istemci arşivini `~/.flet-istemci/` altında bekler. Yoksa indirme adresini yazdırır.

**Kullanıcı tarafı:** zip'i açın ve `HRYS\HRYS.exe` dosyasını çalıştırın. Kurulum ya da Python gerekmez.
- Veriler `%USERPROFILE%\.hrys\` klasöründe tutulur.
- Günlük `hrys.log` dosyasına yazılır.
- Exe imzasız olduğu için Windows SmartScreen ilk açılışta uyarı verebilir: **"Ek bilgi → Yine de çalıştır"**.

### Android (APK)
```bash
flet build apk
```
- **Flutter SDK** ve **Android SDK** gerekir. `flet build` eksik araçları ilk çalıştırmada kurmayı önerebilir; indirme birkaç GB'tır.
- Uygulama ayarları `pyproject.toml` → `[tool.flet]` bölümündedir (paket kimliği `org`, internet izni).
- Çıktı: `build/apk/`.
- Telefonda veritabanı uygulamanın kendi veri klasöründe oluşturulur.
- `anthropic` paketi Android derlemesinde sorun çıkarırsa `pyproject.toml` bağımlılıklarından çıkarın. Uygulama yapay zekâ olmadan, kural tabanlı çalışmaya devam eder.

## Proje yapısı

```
app/
  core/          hatalar, güvenlik (hash/token), doğrulama, Türkçe metin
  models/        varlık sınıfları (Kullanici→Hasta/Personel/Yonetici, Randevu, Belirti...)
  data/          veritabanı, migration'lar (SQL), repository'ler, sentetik veri
  services/      iş kuralları (auth, randevu, belirti+yönlendirme, bildirim, geçmiş, istatistik)
  integrations/  dış servisler (SMS/SMTP, Claude API)
  ui/            Flet arayüzü (görünümler, bileşenler)
tests/           pytest (birim + entegrasyon + uçtan uca)
tools/           ekran görüntüsü / duman testi, exe derleme, simge üretimi
docs/            belgeler
main.py          giriş noktası
```

## Belgeler

| Belge | İçerik |
|---|---|
| [MIMARI.md](docs/MIMARI.md) | Teknoloji seçimi, katmanlar, akış diyagramları, OOP desenleri |
| [KOD_HARITASI.md](docs/KOD_HARITASI.md) | **Tüm kod, ne nerede:** her dosyanın katmanı, görevi, sınıfları; kodun tamamı `docs/kodlar/` altında (`python tools/kodlari_topla.py` ile güncellenir) |
| [NESNE_KAVRAMLARI.md](docs/NESNE_KAVRAMLARI.md) | Kalıtım, kapsülleme, çok biçimlilik, soyutlama: projede nerede (kod + açıklama); canlı gösterim `python tools/nesne_ornekleri.py` |
| [ER_DIYAGRAMI.md](docs/ER_DIYAGRAMI.md) | Varlık-ilişki modeli, normalizasyon |
| [VERITABANI.md](docs/VERITABANI.md) | Migration, indeksler, transaction, sentetik veri |
| [GUVENLIK_NOTU.md](docs/GUVENLIK_NOTU.md) | Parola, oturum, yetki, OWASP eşlemesi |
| [MODULLER.md](docs/MODULLER.md) | Randevu, yönlendirme, bildirim, yapay zekâ, geçmiş, istatistik — kurallar ve akışlar |
| [API.md](docs/API.md) | Servis katmanı referansı |
| [TEST_RAPORU.md](docs/TEST_RAPORU.md) · [HATA_LISTESI.md](docs/HATA_LISTESI.md) | Testler ve düzeltilen hatalar |
| [ILERLEME_RAPORU_VIZE.md](docs/ILERLEME_RAPORU_VIZE.md) | Vize raporu ve demo senaryosu |
| [SUNUM_VE_DEMO.md](docs/SUNUM_VE_DEMO.md) | Final sunum akışı |
| [AI_KULLANIM_GUNLUGU.md](docs/AI_KULLANIM_GUNLUGU.md) | Geliştirmede ve uygulamada yapay zekâ kullanımı |
| [SOZLU_HAZIRLIK.md](docs/SOZLU_HAZIRLIK.md) | Haftalık sözlü sınav soruları ve cevapları |

## Teknolojiler
Python 3.11 · [Flet](https://flet.dev) 1.1.4 (Flutter) · SQLite (saf SQL, parametreli sorgular) · pytest · PyInstaller · Anthropic Claude API (isteğe bağlı)

## Bilinen sınırlamalar
- Her cihaz kendi yerel veritabanını kullanır; cihazlar arası senkronizasyon yoktur. Çok kullanıcılı gerçek kullanım için merkezi bir sunucu gerekir.
- Yönlendirme kuralları tıbbi olarak doğrulanmamıştır.
- Sentetik veri seyrek olduğu için doluluk oranları düşük görünür. Örnek randevular yalnızca Ankara'dadır; istatistik ekranı bu yüzden önce en yoğun ili gösterir.
- Hastane adları ve doktorlar sentetiktir; her ilde tek bir hastane vardır.
- Dinî bayram tarihleri 2025–2027 için tanımlıdır (`app/core/tatiller.py`); sonraki yıllar eklenmelidir, eklenmezse günlüğe uyarı yazılır.
- E-posta doğrulama ve şifre sıfırlama kodları demo modunda (bildirim kanalı `konsol`) ekranda gösterilir; gerçek kullanımda `.env` ile e-posta kanalı açılmalıdır.
