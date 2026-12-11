# Güvenlik Notu (Hafta 5)

## Kimlik doğrulama ve yetkilendirme

- **Kimlik doğrulama (authentication):** "Sen kimsin?" sorusunun cevabı. E-posta + parola ile giriş yapılır, sonucunda oturum token'ı üretilir.
- **Yetkilendirme (authorization):** "Bunu yapmaya iznin var mı?" sorusunun cevabı. Rol (hasta / personel / yönetici) ve sahiplik kontrolüyle yapılır.

## Parola saklama

- Parolalar **düz metin olarak saklanmaz**. `PBKDF2-HMAC-SHA256` ile **600.000 tur** hash'lenir (OWASP 2023 önerisi).
- Her parolaya 16 baytlık **rastgele tuz (salt)** eklenir. Aynı parolaya sahip iki kullanıcının hash'i farklıdır, bu da önceden hesaplanmış tablo (rainbow table) saldırısını işe yaramaz hâle getirir.
- Saklama biçimi: `pbkdf2_sha256$600000$<tuz>$<özet>`. Tur sayısı kayıtta tutulduğu için ileride artırılabilir.
- **Girişte yeniden hash'leme:** Kayıtlı tur sayısı güncel ayarın altındaysa, kullanıcı doğru parolayla giriş yaptığında hash otomatik olarak güncel tura yükseltilir (`yeniden_hashlenmeli`). Düz parola yalnızca giriş anında elde olduğu için bu ancak o anda yapılabilir.
- **Sentetik demo hesapları** 10 000 turla oluşturulur; her biri yine kendi rastgele tuzunu alır. Bu hesapların parolaları README'de açık olduğundan yüksek tur sayısı bir koruma sağlamaz, yalnızca ilk açılışı yavaşlatırdı: 55 hesap × 0,24 sn ≈ 13 sn, telefonda daha da fazla. Demo hesabıyla giriş yapıldığında hash yukarıdaki mekanizmayla 600 000 tura yükselir. Gerçek kullanıcı kayıtları her zaman 600 000 turla oluşturulur.
- Karşılaştırma `hmac.compare_digest` ile **sabit zamanlı** yapılır (zamanlama saldırısına karşı).
- Parola politikası: en az 8 karakter, en az bir harf ve bir rakam.
- bcrypt yerine PBKDF2 seçildi, çünkü Python'un standart kütüphanesinde gelir. Derlenmiş bağımlılık olmadığı için exe ve Android paketlemesi sorunsuzdur. Her ikisi de OWASP'ın kabul ettiği algoritmalardır.

## Oturum (token) yönetimi

**Oturum mu, JWT mi?**

| | Sunucu tarafı oturum (seçilen) | JWT |
|---|---|---|
| Nerede tutulur | Veritabanında (`oturum` tablosu) | İstemcide, imzalı |
| İptal (çıkış) | Satır silinir, anında geçersiz | Süresi dolana kadar geçerli kalır (kara liste gerekir) |
| Durum | Sunucu durum tutar | Durumsuz (stateless), ölçeklenmesi kolay |

Bu uygulamada istemci ve veritabanı aynı cihazdadır, anında çıkış ve parola değişince tüm oturumları kapatma da gereklidir. Bu yüzden **sunucu tarafı oturum** seçildi.

- Token `secrets.token_urlsafe(32)` ile üretilir (256 bit, tahmin edilemez).
- Veritabanında token'ın kendisi değil **SHA-256 özeti** saklanır. Veritabanı sızsa bile token'lar kullanılamaz.
- **Boşta kalma süresi:** 30 dakika işlem yapılmazsa oturum kapanır. Her işlemde süre yenilenir.
- **Mutlak süre:** Etkinlik olsa da 8 saat sonra oturum kapanır.
- **Çıkış:** Oturum satırı silinir.
- **Parola değişikliği:** Kullanıcının tüm oturumları silinir, yeni token verilir.

## Başarısız giriş

- Hesap yoksa da parola yanlışsa da **aynı mesaj** gösterilir: "E-posta veya şifre hatalı." Saldırgan hangi e-postaların kayıtlı olduğunu öğrenemez (kullanıcı numaralandırma koruması).
- **5 hatalı denemede** hesap **5 dakika kilitlenir** (kaba kuvvet / brute-force koruması). Kilit süresince doğru parola da reddedilir.
- Başarılı giriş sayacı sıfırlar.

## Şifremi unuttum (sürüm 1.1)

Kod: `app/services/parola_sifirlama.py` · Tablo: `parola_sifirlama` (migration 008) · Testler: `tests/test_parola_sifirlama.py`

Akış: e-posta → 6 haneli kod (e-posta ya da SMS kanalıyla) → kod + yeni şifre. OWASP *Forgot Password Cheat Sheet* önerilerine göre:

| Kural | Uygulama |
|---|---|
| S1 Hesap numaralandırmaya karşı | Mesaj her durumda aynıdır: "Bu e-posta adresiyle kayıtlı bir hesap varsa…". Kayıtsız adres için de kod satırı açılır ve aynı bekleme kuralı uygulanır, ama bu kod hiçbir şifreyi değiştiremez. Gönderim hatası da kullanıcıya farklı bir mesajla yansıtılmaz (yalnızca günlüğe yazılır). |
| S2 Kodun saklanması | `secrets` ile üretilir; veritabanında yalnızca SHA-256 özeti tutulur. |
| S3 Süre ve tek kullanım | 15 dakika geçerlidir. Yeni kod istenince eskisi, şifre yenilenince adrese ait bütün kodlar geçersiz olur. |
| S4 Kaba kuvvete karşı | Bir koda en fazla 5 hatalı deneme; deneme sayacı hata fırlatılmadan önce kaydedilir (geri alınmaz). Aynı adrese 60 saniye içinde ikinci kod gönderilmez. Yeni şifre kuralları koddan **önce** denetlenir; yazım hatası deneme hakkı harcatmaz. |
| S5 Yenileme sonrası | Bütün oturumlar kapanır, hesap kilidi kalkar. |

**Demo modu:** Bildirim kanalı `konsol` ise mesaj gerçekten gönderilmez; kod bu yüzden ekranda da gösterilir. S1'i korumak için kayıtsız adreste de (işe yaramayan) bir kod gösterilir. `eposta` ya da `sms` kanalında kod ekranda **gösterilmez**.

**Sınırlama:** 6 haneli kodun özeti, veritabanı ele geçirilirse çevrimdışı olarak kısa sürede çözülebilir (10⁶ olasılık). Kısa geçerlilik süresi ve tek kullanım bu riski sınırlar; daha güçlü bir çözüm, uzun ve rastgele bir bağlantı (token) göndermektir.

**Şifre değiştirme (Profil):** mevcut şifre doğrulanır, yeni şifre iki kez yazılır ve eskisiyle aynı olamaz; değişince diğer oturumlar kapanır.

## E-posta doğrulama (sürüm 1.2)

Kod: `app/services/eposta_dogrulama.py` · Tablo: `eposta_dogrulama` (migration 009) · Testler: `tests/test_surum_1_2.py`

Yeni kayıt olan hasta, adresine gelen 6 haneli kodu girene kadar giriş yapamaz. Böylece başkasının adresiyle hesap açılamaz
ve şifre sıfırlama kodlarının gerçekten hesabın sahibine gittiği bilinir.

| Kural | Uygulama |
|---|---|
| E1 Kodun saklanması | `secrets` ile üretilir, yalnızca SHA-256 özeti saklanır (S2 ile aynı). |
| E2 Süre | 15 dakika geçerlidir; yeni kod istenince eskisi geçersiz olur. |
| E3 Kaba kuvvete karşı | Koda en fazla 5 hatalı deneme; aynı adrese 60 saniye içinde ikinci kod gönderilmez. |
| E4 Hesap numaralandırmaya karşı | "Kodu yeniden gönder" kayıtsız ya da zaten doğrulanmış adres için de aynı mesajı verir. |
| E5 Yanlış adresle kayıt | Doğrulanmamış ve randevusu olmayan bir hesap, son koddan 24 saat sonra aynı adresle yeniden kayda yer açar (adres sahibi kilitlenmez). |

- Doğru şifreyle giriş yapan ama adresi doğrulanmamış kullanıcıya oturum **açılmaz**; doğrulama ekranına yönlendirilir.
- "Şifremi unuttum" ile şifresini yenileyen kullanıcının adresi de doğrulanmış sayılır (kodu o adrese gelmiştir).
- Sürüm 1.2'den önce açılmış hesaplar doğrulanmış kabul edilir (migration'daki varsayılan değer), güncelleme kimseyi kilitlemez.

## KVKK: verilerimi indir ve hesabımı sil (sürüm 1.2)

Kod: `app/services/kvkk_servisi.py` · Arayüz: Profil > "Kişisel verilerim (KVKK)"

- **Verilerimi indir** (KVKK m.11, bilgi talep hakkı): profil, randevular ve durum geçmişleri, şikâyet kayıtları,
  bildirimler ve bekleme listesi okunaklı bir PDF olarak masaüstüne yazılır (`HRYS-verilerim-…pdf`; masaüstü OneDrive klasöründe olsa da Windows'a sorularak bulunur). Parola özeti,
  oturum ve kod özetleri dosyaya **girmez**.
- **Hesabımı sil:**

| Kural | Uygulama |
|---|---|
| V1 Kimlik | Mevcut şifre istenir; ayrıca onay kutusu işaretlenmeden düğme açılmaz. Yanlış şifre oturumu kapatmaz. |
| V2 Yakın randevu | 2 saatten az kalan randevu varsa (K7 ile aynı gerekçe) silme reddedilir; diğer gelecek randevular iptal edilir ve saatleri başka hastalara açılır. |
| V3 Tek işlem | Silme, anonimleştirme ve iptaller tek transaction'dadır; biri başarısız olursa hiçbir şey değişmez. Ayrıntı: [VERITABANI.md](VERITABANI.md#sürüm-12-tabloları). |

Kayıt satırı tamamen silinmez, **anonimleştirilir**: randevu ve muayene kayıtları (sağlık kurumunun saklama yükümlülüğü ve
istatistikler) kimliksiz olarak kalır; kişiyi tanımlayan ad, iletişim bilgileri, şikâyet metinleri ve bildirim içerikleri silinir.

## Rol tabanlı erişim

Yetki kontrolü **iş katmanında** yapılır, yalnızca arayüzde değil:

```python
@yetki(Rol.PERSONEL, Rol.YONETICI)
def durum_degistir(self, aktor, randevu_id, yeni, aciklama=None): ...
```

Sahiplik (nesne düzeyinde yetki) ayrıca kontrol edilir:
- Hasta yalnızca kendi randevularını ve geçmişini görür.
- Personel yalnızca kendi bölümünün randevularını yönetir.
- Yalnızca yönetici personel hesabı açabilir, doktor planını değiştirebilir ve doktoru pasif yapabilir (P1).

**Yetkisiz kullanıcı korumalı sayfaya giderse:**
- Giriş yapmamışsa giriş ekranına yönlendirilir.
- Rolü uygun değilse "Bu sayfaya erişim yetkiniz yok" mesajıyla ana sayfaya yönlendirilir (`Uygulama.git`).
- Servis doğrudan çağrılsa bile `YetkisizErisimHatasi` fırlatılır.

## OWASP Top 10 ile eşleştirme

| Risk | Önlem |
|---|---|
| A01 Erişim kontrolü ihlali | `@yetki` + sahiplik kontrolleri (K9, G1–G3). Testlerle doğrulanır. |
| A02 Kriptografik hatalar | PBKDF2 + tuz, token özeti, sabit zamanlı karşılaştırma |
| A03 Enjeksiyon | Tüm SQL sorguları parametreli. LLM isteminde kullanıcı metni `<belirti_metni>` içinde veri olarak işaretlenir. |
| A04 Güvensiz tasarım | Çakışma kontrolü veritabanında da (UNIQUE indeks). Durum makinesi geçersiz geçişleri engeller. |
| A05 Yanlış yapılandırma | Gizli anahtarlar `.env` / ortam değişkeninde, `.gitignore`'da |
| A07 Kimlik doğrulama hataları | Kilitleme, genel hata mesajı, oturum süreleri, parola politikası, güvenli şifre sıfırlama (S1–S5), e-posta doğrulama (E1–E5) |
| A09 Günlükleme eksikliği | Randevu durum geçmişi (kim, ne zaman), AI çağrı günlüğü, bildirim deneme kayıtları |

## Bilinen sınırlamalar

- Uygulama yerel SQLite kullanır. Cihaza fiziksel erişimi olan biri veritabanı dosyasını okuyabilir. Parolalar ve token'lar hash'li olsa da diğer kişisel veriler şifreli değildir. Gerçek kullanımda merkezi sunucu + TLS + disk şifrelemesi gerekir.
- İki aşamalı doğrulama (2FA) yok.
