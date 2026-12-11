# Test Raporu (Hafta 13)

**Araç:** pytest · **Komut:** `python -m pytest` · **Sonuç:** **243 test, 243 geçti, 0 kaldı** (~5–10 sn)

## Test dağılımı

| Dosya | Test sayısı | Kapsam |
|---|---|---|
| `test_guvenlik_ve_auth.py` | 33 | Parola hash, girişte yeniden hash'leme, token, kayıt, giriş, hesap kilidi, oturum süreleri, rol yetkisi |
| `test_randevu.py` | 30 | Slot üretimi, durum makinesi, K1–K9 iş kuralları, çakışma, iptal |
| `test_yonlendirme.py` | 41 | Metin normalleştirme, kural tabanlı puanlama, acil uyarı, yapay zekâ çıktı doğrulama, hibrit geri dönüş, kimlik bilgisi algılama, KVKK |
| `test_bildirim.py` | 18 | Hatırlatma zamanlaması, yeniden deneme, gerçek HTTP ile sahte SMS sunucusu |
| `test_gecmis_istatistik.py` | 23 | Geçmiş erişim kuralları (G1–G3), filtreler, metrikler, sıra panosu, CSV |
| `test_veritabani_ve_entegrasyon.py` | 11 | Migration, FK / CHECK / CASCADE / RESTRICT, transaction geri alma, sentetik veri, uçtan uca akış |
| `test_sehir_ve_poliklinik.py` | 25 | 81 il ve hastane, her ilde her poliklinik, `tamamla` tekrar çalıştırılabilirlik, il filtresi (doktor, ilk boş saat, istatistik), Türkçe sıralama, yeni polikliniklere yönlendirme, iptal nedeni |
| `test_arayuz_duman.py` | 12 | Her rolün her sayfası (masaüstü ve telefon genişliği), iptal penceresi; düğmelere basılarak baştan sona "Şifremi unuttum", kayıt sonrası e-posta doğrulama, saat değiştirme, KVKK silme penceresi ve koyu tema, yöneticinin doktor ekleyip planını düzenlemesi; pencere açılmaz |
| `test_parola_sifirlama.py` | 21 | Şifremi unuttum kuralları S1–S5 (hesap numaralandırma, kod özeti, süre, deneme sınırı, bekleme, oturum kapatma), SMS kanalı, Profil'den şifre değiştirme |
| `test_surum_1_2.py` | 29 | E-posta doğrulama (E1–E5), resmî tatil ve arife (K10), saat değiştirme (K11), bekleme listesi (B1–B4), KVKK veri indirme (PDF, masaüstü) ve hesap silme (V1–V3), doktor yönetimi (P1–P4) |

## Birim testleri ve entegrasyon testleri

| Tür | Ne test eder | Örnek |
|---|---|---|
| **Birim** | Tek bir fonksiyon ya da sınıf, dış bağımlılık olmadan | `test_normallestirme`, `test_slot_uretimi`, `test_durum_makinesi`, `test_oran_sifira_bolme`, `test_gecersiz_cikti_reddedilir` |
| **Entegrasyon** | Servis + repository + gerçek SQLite (bellek içi) birlikte | `test_check_kisitlari`, `test_iptalde_bekleyen_hatirlatma_iptal_olur...`, `test_sms_basarili_istek_ve_yanit_ayristirma` (gerçek HTTP) |
| **Uçtan uca** | Kullanıcının tüm yolculuğu | `test_uctan_uca_hasta_akisi`: kayıt → giriş → belirti → öneri → ilk boş slot → randevu → bildirim → doktor kabul → tamamlandı → geçmiş → istatistik |

## Test edilebilirlik için yapılan tasarım kararları
- **Enjekte edilebilir saat:** Servisler `datetime.now()` çağırmaz, `Konteyner`'den gelen `saat()` fonksiyonunu kullanır. Testlerde `SabitSaat` (2026-12-07 08:00 Pazartesi) kullanılır, böylece "2 saat kala iptal" ya da "24 saat önce hatırlatma" gibi kurallar her gün aynı sonucu verir.
- **Bellek içi veritabanı:** Her test `:memory:` SQLite ile temiz bir veritabanı alır, testler birbirini etkilemez. Migration'lar da her seferinde gerçekten çalışır.
- **Sahte dış servisler:** `SahteLLMIstemcisi` (hazır yanıt ya da hata) ve kayıt tutan sahte bildirim sağlayıcısı. Yapay zekâ testleri internet ve API anahtarı gerektirmez.
- **Yerel HTTP sunucusu:** SMS sağlayıcısı taklit edilmez. `http.server` ile gerçek bir sunucuya gerçek istek atılır, böylece başlıklar, JSON gövdesi ve zaman aşımı gerçekten denenir.
- **Hızlı parola hash'i:** Testlerde PBKDF2 iterasyonu 1000'e düşürülür (üretimde 600 000). Bu değer ayar ile verilir, kod aynı kalır.

## Sınır değer ve hata senaryoları (örnekler)
| Senaryo | Beklenen | Test |
|---|---|---|
| 5. hatalı giriş | Hesap 5 dk kilitli, süre sonunda açılır | `test_bes_hatali_denemede_hesap_kilitlenir...` |
| 30 dk boşta kalma / 8 saat mutlak süre | Oturum geçersiz | `test_bosta_kalan_oturum_kapanir`, `test_mutlak_oturum_suresi_dolar` |
| Aynı slota ikinci randevu | `CakismaHatasi` | `test_K3_ayni_slot_iki_hastaya_verilemez`, `test_K3_veritabani_unique_indeksi_son_savunma_hatti` |
| Randevuya 2 saatten az kala hasta iptali | `IsKuraliHatasi` | `test_K7_hasta_son_iki_saatte_iptal_edemez_personel_edebilir` |
| Şiddet 11, metin 1001 karakter | Doğrulama hatası | `test_belirti_dogrulama` |
| Yapay zekâ `"guven": 1.5`, ilaç öneren gerekçe, bilinmeyen bölüm kodu | Çıktı reddedilir, kural tabanlıya dönülür | `test_gecersiz_cikti_reddedilir`, `test_ai_basarisizsa_kurala_doner` |
| SMS 503 → 503 → 503 | 1, 2, 4 dk sonra yeniden dener, sonra `basarisiz` | `test_gecici_hatada_ustel...`, `test_max_deneme_sonrasi_basarisiz` |
| SMS 401 | Yeniden denemez, hemen `basarisiz` | `test_kalici_hatada_hemen_basarisiz` |
| Payda 0 olan oran | 0 (sıfıra bölme yok) | `test_oran_sifira_bolme` |
| 29 Ekim'de ya da Kurban Bayramı arifesinde 14:00'e randevu | `IsKuraliHatasi` ("resmî tatil" / "arife") | `test_resmi_tatilde_randevu_verilmez` |
| Taşınacak yeni saat doluysa | Eski randevu yerinde kalır (tek işlem) | `test_tasima_basarisizsa_eski_randevu_kalir` |
| 2 saatten az kalan randevusu olan hasta hesabını siler | `IsKuraliHatasi`, hiçbir veri değişmez | `test_yakin_randevusu_olan_hesap_silinemez` |
| Doktor planı gelecekteki bir randevuyu dışarıda bırakıyor | Plan kaydedilmez | `test_plan_degisikligi_ve_pasif_yapma_gelecek_randevuyu_korur` |
| Kelimenin ortasında eşleşme ("kateşimiz" içinde "ateş") | Yanlış pozitif yok | `test_kelime_basi_eslesmesi_yanlis_pozitif_vermez` |

## Bulunan hatalar
Testlerin bulduğu ve düzeltilen hatalar [HATA_LISTESI.md](HATA_LISTESI.md) dosyasında.

## Test edilmeyenler (dürüst sınırlamalar)
- **Arayüz (Flet görünümleri):** Görsel sonuç otomatik doğrulanmaz. `test_arayuz_duman.py` sayfaları sahte bir `page` ile kurar ve bazı düğmelere basar; ayrıca `tools/ekran_goruntusu.py` her rolle giriş yapıp tüm sayfaları açar, hata olup olmadığını kaydeder ve ekran görüntüsü alır (duman testi). İş mantığı servis katmanında olduğu için arayüz ince tutuldu.
- **Gerçek Claude API çağrısı:** Ücretli ve deterministik olmadığı için otomatik testlerde yok. Sözleşme (istem, şema, doğrulama) sahte istemciyle test edilir. Gerçek çağrı `ANTHROPIC_API_KEY` tanımlıyken elle denenir.
- **Gerçek SMS / SMTP sağlayıcısı:** Ücretli. Yerel sahte sunucuyla protokol düzeyinde test edilir.
- **Eşzamanlı çoklu süreç yazma:** `BEGIN IMMEDIATE` ve UNIQUE indeks ile tasarım düzeyinde önlem alındı, ancak çok süreçli yük testi yapılmadı.

## Çalıştırma
```bash
python -m pytest              # tümü
python -m pytest -k randevu   # yalnızca randevu testleri
python -m pytest -v           # test adlarıyla ayrıntılı
```
