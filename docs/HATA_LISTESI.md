# Düzeltilen Hata Listesi (Hafta 13)

Test yazarken, ölçüm yaparken ve arayüzü gerçek istemcide çalıştırırken bulunan gerçek hatalar.
- **#1–#3:** Önce hatayı **gösteren** bir test yazıldı (kırmızı), sonra kod düzeltildi (yeşil).
- **#8:** Ölçümle bulundu; düzeltmesi testle korunuyor.
- **#9:** Exe elle çalıştırılarak bulundu ve aynı yolla doğrulandı.
- **#5–#7:** Arayüz hataları. Otomatik birim testi yok; `tools/ekran_goruntusu.py` ile alınan ekran görüntüleriyle bulundu ve düzeltme yine ekran görüntüsüyle doğrulandı.
- **#10–#13 (sürüm 1.1):** #10 tarihe bağlı olarak kırılan bir testle, #11 ve #12 kullanıcının gönderdiği ekran görüntüleriyle, #13 dağıtım zip'inin boyutuyla bulundu. #11 ve #12 sonrası pencere açmadan çalışan arayüz duman testi eklendi (`tests/test_arayuz_duman.py`).
- **#15 (sürüm 1.2):** Arayüz duman testi yazılırken bulundu; servis testleri bunu göremezdi çünkü hata, servis hatasının arayüzde nasıl yorumlandığındaydı.

| # | Modül | Hata | Nasıl bulundu | Düzeltme | Testi |
|---|---|---|---|---|---|
| 1 | Bildirim | `Retry-After: 30` ile ertelenen bildirim hemen yeniden gönderiliyordu | Sahte SMS sunucusunun 429 + `Retry-After` senaryosu | `dt_yaz_sn` eklendi; bildirim zamanları saniye hassasiyetiyle saklanıyor | `test_rate_limit_retry_after_kullanilir` |
| 2 | Güvenlik | Bozuk (hex olmayan) parola özeti olan bir kullanıcı giriş yapmaya çalışınca uygulama `ValueError` ile çöküyordu | Sınır değer testi (bozuk veri) | `parola_dogrula` hatayı yakalar ve `False` döner. Giriş "e-posta veya parola hatalı" der | `test_bozuk_hash_dogrulanmaz` |
| 3 | Veritabanı (performans) | Çakışma sorgusu düşük seçicilikli `ix_randevu_durum` indeksini kullanıyordu | `EXPLAIN QUERY PLAN` incelemesi | Sorguya `durum <> 'iptal'` eklendi; `006` migration'ı ile indeks kaldırıldı | `test_migrationlar_sirali_ve_tekrar_calistirilabilir` (sürüm 6) |
| 4 | Arayüz / yetki | Belirti sayfası tüm rollere açıktı. Personel menüde görmese de rotayı elle yazarak açabiliyordu | Kod incelemesi (rota koruması) | `BelirtiGorunumu.roller = (Rol.HASTA,)` sınıf özniteliği olarak tanımlandı. Servis tarafında zaten B3 kontrolü vardı | `test_personel_belirti_kaydi_olusturamaz` (servis katmanı) |
| 5 | Arayüz (randevu) | Gün seçicide 7 Aralık **Pazartesi** "Paz" görünüyordu; Pazar da "Paz", Cuma ve Cumartesi ikisi de "Cum" | Arayüz duman testi ekran görüntüsü (`tools/ekran_goruntusu.py`) | Gün adının ilk 3 harfi yerine standart kısaltmalar (`GUN_KISA`: Pzt, Sal, Çar, Per, Cum, Cmt, Paz) | Ekran görüntüsü 06 |
| 6 | Arayüz (belirti) | "Değerlendir"e basınca öneri formun altına ekleniyor, kullanıcı kaydırmadan **sonucu göremiyordu** (acil uyarısı dahil!) | Ekran görüntüsünde sonuç yoktu | Sonuç alanına `ScrollKey` verildi; değerlendirme sonrası sayfa sonuca kaydırılır | Ekran görüntüleri 04, 05 |
| 7 | Arayüz (giriş) | Giriş kartı geniş pencerede sola yaslıydı, metin alanları düğmeden dardı | Ekran görüntüsü | Ortalama `Row(alignment=CENTER)` ile, alanlar `CrossAxisAlignment.STRETCH` ile | Ekran görüntüsü 01 |
| 8 | Performans (ilk açılış) | İlk açılışta örnek veri yüklenirken pencere ~13 sn boş kalıyordu (telefonda çok daha uzun) | Exe denemesinde günlükte "örnek veri yüklendi" satırının gecikmesi; ölçüm: hash başına 0,24 sn × 55 hesap | Sentetik hesaplar 10 000 turla oluşturulur; girişte güncel tura yükseltme eklendi (13 sn → 0,4 sn) | `test_dusuk_turlu_hash_basarili_giriste_guncel_ture_yukseltilir`, `test_yeniden_hashlenmeli` |
| 9 | Dağıtım (exe) | Tek dosyalık exe açılırken Flet istemcisini zip'ten çıkaramadı (`PermissionError: d3dcompiler_47.dll`); hatadan sonra süreç kapanmadan asılı kaldı | Derlenen exe'nin geçici veri klasörüyle çalıştırılması | Klasör (onedir) derlemesi: istemci derleme sırasında exe'nin yanına açılır, `FLET_VIEW_PATH` ile kullanılır. Başlatma hatası günlüğe yazılır, kullanıcıya ileti kutusu gösterilir ve süreç `os._exit` ile kapanır | Elle: `dist/HRYS/HRYS.exe` çalıştırıldı, günlükte "Flet View found via FLET_VIEW_PATH" ve "App session started" görüldü |
| 10 | Veri / test | Belirti kaydının zamanı veritabanının varsayılan değerinden (gerçek saat) geliyordu; diğer servisler gibi enjekte edilen saati kullanmıyordu | `test_gecmis_filtreleri` gerçek tarih testteki sabit tarihe (8 Aralık) denk gelince kırıldı; değişiklikler geri alınınca da kırık olduğu görüldü | `BelirtiServisi` saati `Konteyner`'den alır, kayıt zamanını kendisi yazar | `test_gecmis_filtreleri` (her gün aynı sonucu verir) |
| 11 | Arayüz (kayıt) | Dar pencerede kayıt formunda Cinsiyet yerine boş gri kutu görünüyordu | Kullanıcının ekran görüntüsü | `wrap=True` olan satırdaki `expand`'li açılır menü Flutter'da çizilemiyordu; öğeler alt alta alındı. Taşan onay metni de satır kaydıracak şekilde düzeltildi | `test_arayuz_duman.py` (sayfa kurulumu) + ekran görüntüsü 02 |
| 12 | Arayüz (bölüm ve il listeleri) | "Çocuk Sağlığı" ve "Üroloji" listenin sonunda görünüyordu | Kullanıcının ekran görüntüsü | SQLite `ORDER BY` baytlara göre sıralar; Türkçe alfabe sırası için `turkce_sirala_anahtari` eklendi | `test_bolumler_turkce_alfabe_sirasinda`, `test_turkce_siralama_anahtari` |
| 13 | Dağıtım (exe) | Dağıtım zip'i 66 MB'tan 126 MB'a çıktı | Derleme çıktısının boyutu; klasör boyutları tek tek incelendi | APK denemesi için kurulan `flet-cli`'nin PyInstaller hook'u istemciyi bir kez daha zip olarak ve kullanılmayan Pillow/Tk paketlerini ekliyordu; `hrys.spec` içinde dışarıda bırakıldı (68 MB) | Elle: yeni exe kuruldu ve açıldı, günlükte "App session started" görüldü |
| 14 | Şifremi unuttum | Ekranda gösterilen kod "Kod hatalı" hatası veriyordu | Kullanıcı bildirimi; `parola_sifirlama` tablosunda isteğin kullanıcıya bağlanmadığı (`kullanici_id` boş) görüldü | Adres "@" işaretinden önce fazladan nokta ile yazılmıştı; hesap bulunamayınca S1 gereği işe yaramayan bir kod gösteriliyordu. E-posta deseni noktayla biten/başlayan ve art arda noktalı adresleri reddediyor; kod gönderilince adres alanı kilitleniyor ve kodun gittiği adres gösteriliyor; hata mesajı adresi kontrol etmeyi hatırlatıyor | `test_noktali_yazim_hatasi_adres_reddedilir`, `test_sifremi_unuttum_kod_gonderilince_adres_kilitlenir` |
| 15 | KVKK (hesap silme) | Hesap silme penceresinde yanlış şifre yazan hasta oturumdan atılıp giriş ekranına gönderiliyordu | Arayüz duman testi yazılırken `guvenli()` sarmalayıcısının `KimlikDogrulamaHatasi`nı "oturum geçersiz" olarak yorumladığı görüldü | Yanlış şifre `DogrulamaHatasi` olarak bildiriliyor; oturum açık kalıyor, hesap silinmiyor | `test_hesap_silme_anonimlestirir`, `test_profil_kvkk_ve_tema` |

## Ayrıntılar

### Hata #1 — Saniyelerin kaybolması
- **Belirti:** SMS sağlayıcısı "30 saniye sonra dene" (`429`, `Retry-After: 30`) dediğinde bildirim bir sonraki turda hemen tekrar deneniyordu. Sağlayıcı da yine 429 döndürüyordu.
- **Kök neden:** Tüm tarihler `dt_yaz()` ile `YYYY-MM-DD HH:MM` biçiminde, yani **dakika** hassasiyetiyle yazılıyordu. `08:00:30` değeri `08:00` olarak saklanıyor ve "zamanı gelmiş" sayılıyordu.
- **Neden diğer yerlerde sorun değil?** Randevu slotları zaten dakika katlarında olduğu için dakika hassasiyeti yeterli.
- **Ders:** Bir yardımcı fonksiyonu her yerde kullanmak, farklı hassasiyet gerektiren yerleri gözden kaçırabilir.

### Hata #2 — Bozuk veri ile çökme
- **Kök neden:** `bytes.fromhex()` geçersiz girdide `ValueError` fırlatır. Bu hata yakalanmıyor ve "beklenmeyen hata" olarak arayüze kadar çıkıyordu.
- **Neden önemli?** Saldırgan, veritabanı elle bozulmuşsa ya da eski biçimde bir kayıt varsa giriş ekranını çökertebilirdi. Kimlik doğrulama kodu asla çökmemelidir; şüphede "hayır" demelidir (**güvenli varsayılan**, fail-safe).

### Hata #3 — Yanlış indeks seçimi
Ayrıntısı [VERITABANI.md](VERITABANI.md#ölçümle-bulunan-bir-performans-sorunu-explain-query-plan) dosyasında. Uygulanmış bir migration değiştirilmedi; düzeltme yeni bir migration olarak eklendi.

### Hata #4 — Rota koruması açığı
- Menü öğesini gizlemek erişim kontrolü **değildir**.
- `Uygulama.git()` her rota değişiminde görünümün `roller` özniteliğini kontrol eder.
- Bu sayfanın `roller` özniteliği yanlış tanımlandığı için kontrol hiçbir şeyi engellemiyordu.
- Asıl güvence servis katmanındaki `@yetki` / B3 kontrolüydü; bu yüzden veri sızmadı. Bu durum **derinlemesine savunmanın** (defense in depth) neden gerekli olduğunu gösteriyor.

### Hata #6 — Neden önemli?
Hata #6 yalnızca bir görünüm sorunu değil, bir **güvenlik** sorunuydu. Acil belirti giren kullanıcı, kırmızı "112'yi arayın" uyarısını ekranın altında kalan alanda göremeyebilirdi. Birim testleri bunu yakalayamazdı: servis doğru sonucu döndürüyordu. Hata ancak arayüz gerçekten çalıştırılıp bakıldığında görüldü.
