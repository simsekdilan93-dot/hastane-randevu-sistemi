# Vize İlerleme Raporu (Hafta 8)

**Proje:** Hastane Randevu ve Belirtiden Bölüm Yönlendirme Sistemi (HRYS)
**Ara sürüm etiketi:** `v0.5.0`

## 1. Vize kapsamı (Hafta 3–7): durum

| Hafta | Teslim | Durum | Kanıt |
|---|---|---|---|
| 3 | Depo, README, .gitignore, ER diyagramı, mimari şema, klasör yapısı | ✅ | [MIMARI.md](MIMARI.md), [ER_DIYAGRAMI.md](ER_DIYAGRAMI.md) |
| 4 | Şema + migration, ilişki/kısıt/indeks, sentetik veri, CRUD | ✅ | [VERITABANI.md](VERITABANI.md), `app/data/` |
| 5 | Kayıt/giriş, parola hash, oturum, rol tabanlı erişim, güvenlik notu | ✅ | [GUVENLIK_NOTU.md](GUVENLIK_NOTU.md), `auth_servisi.py` |
| 6 | Çakışmasız randevu, slot modeli, durumlar | ✅ | [MODULLER.md § Modül A](MODULLER.md) |
| 7 | Belirti modeli, kural tabanlı eşleştirme, bilgilendirme metni | ✅ | [MODULLER.md § Modül B](MODULLER.md) |

Vize sonrası planlanan modüller (bildirim, yapay zekâ, geçmiş, istatistik, test, dağıtım) de tamamlandı; final durumu README'de özetlendi.

## 2. Çalışan özellikler (demo ile gösterilebilir)
- Hasta kaydı (KVKK onayı, parola kuralları) ve giriş (hesap kilidi, oturum süresi)
- Rol tabanlı menü ve sayfa koruması: hasta / doktor / yönetici
- Belirti girişi (serbest metin + belirti çipleri + şiddet + süre) → bölüm önerisi, güven yüzdesi, gerekçe, alternatifler
- Acil belirtide kırmızı uyarı (112 / acil servis)
- Bölüm → gün → doktor → slot seçerek randevu alma; dolu ve geçmiş slotlar seçilemez
- Randevularım: iptal (2 saat kuralı)
- Doktor: günlük liste, geldi / tamamlandı / gelmedi işaretleme, not

## 3. Demo senaryosu (5 dakika)

Uygulama ilk açılışta sentetik verilerle dolar. Demo hesapları giriş ekranındaki "Demo hesapları" bölümündedir.

| Adım | Rol | Eylem | Gösterilen kavram |
|---|---|---|---|
| 1 | — | Yanlış parolayla giriş dene | Genel hata mesajı (hesap var mı sızdırılmaz) |
| 2 | Hasta (`hasta@ornek.test` / `Hasta123!`) | Giriş yap | Rol tabanlı menü |
| 3 | Hasta | Belirti: *"İki gündür boğazım ağrıyor, yutkunurken zorlanıyorum, ateşim var"* → Değerlendir | Kural tabanlı eşleştirme → **KBB**, güven, gerekçe, "tanı değildir" notu |
| 4 | Hasta | Belirti: *"Göğsümde sıkışma var, nefes alamıyorum"* | **Acil uyarısı** (kırmızı bayrak) |
| 5 | Hasta | 3. adımdaki sonuçta "İlk boş" → randevu al | Slot modeli, belirti kaydının randevuya bağlanması |
| 6 | Hasta | Aynı bölümden aynı güne ikinci randevu dene | İş kuralı K5 (hata mesajı) |
| 7 | — | Terminalde `python -m pytest -k "hasta_istatistik_goremez or hasta_personel_hesabi_acamaz"` | Menüde görünmeyen işlem **servis katmanında** da engellenir (menüyü gizlemek erişim kontrolü değildir) |
| 8 | Doktor (`doktor@ornek.test` / `Doktor123!`) | Günlük randevular → hastayı "Geldi" → "Tamamlandı" | Durum makinesi, durum geçmişi |
| 9 | Doktor | Hasta geçmişi | Yalnızca **kendi bölümüyle ilgili** kayıtlar (G2) |
| 10 | Yönetici (`yonetici@ornek.test` / `Yonetici123!`) | İstatistikler → 30 gün → CSV dışa aktar | Toplulaştırma, eksik veri uyarısı |

Ekran görüntüleri: [`docs/ekranlar/`](ekranlar/).

## 4. Karşılaşılan zorluklar ve çözümler

| Zorluk | Çözüm |
|---|---|
| Aynı slota iki kişinin aynı anda randevu alması (yarış durumu) | `BEGIN IMMEDIATE` transaction + kısmi UNIQUE indeks (iki katmanlı savunma) |
| İptal edilen slotun yeniden alınabilmesi | UNIQUE indeks `WHERE durum <> 'iptal'` koşullu (kısmi indeks) |
| Türkçe karakterli serbest metinde eşleştirme ("GÖĞSÜM" ve "gogsum") | Türkçeye özgü küçük harf dönüşümü + karakter sadeleştirme |
| Kelime içinde yanlış eşleşme ("kateşimiz" içinde "ateş") | Yalnızca kelime başında eşleştirme |
| Masaüstü ve mobilde aynı kod | Flet (Flutter) + genişliğe duyarlı düzen (≥900 px yan menü, dar ekranda çekmece menü) |

## 5. Riskler ve sonraki adımlar (vize anındaki plan)
- **SMS / e-posta API:** Ücretli sağlayıcı yerine soyut sağlayıcı arayüzü + konsol sağlayıcısı ile demo; gerçek sağlayıcı yapılandırmayla açılır.
- **Yapay zekâ:** API anahtarı olmadan da çalışması için kural tabanlı geri dönüş zorunlu tutulacak.
- **Mobil:** APK derlemesi için Flutter SDK gerekiyor; masaüstü exe öncelikli.

## 6. Git geçmişi hakkında not
Proje bir yapay zekâ kodlama asistanıyla yoğun bir geliştirme oturumunda yazıldı (bkz. [AI_KULLANIM_GUNLUGU.md](AI_KULLANIM_GUNLUGU.md)). Depodaki commit'ler, haftalık teslimlerin izlenebilmesi için **dosyaların ait olduğu haftalara göre gruplanarak** oluşturuldu.
- Commit tarihleri geriye alınmadı.
- `v0.5.0` etiketi, Hafta 3–7 dosyalarının eklendiği commit'i işaret eder.
- O commit'teki dosyalar son hâlleriyledir. Hafta 13'te düzeltilen hataların düzeltmeleri de bu dosyalarda bulunur.
