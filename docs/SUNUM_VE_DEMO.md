# Final Sunumu ve Demo (Hafta 15)

**Sürüm etiketi:** `v1.0.0` · **Süre hedefi:** 10 dk sunum + 5 dk demo + sorular

## Sunum akışı (slayt başlıkları)

| # | Başlık | Söylenecek ana fikir | Süre |
|---|---|---|---|
| 1 | Problem | Hasta hangi polikliniğe gideceğini bilmiyor, yanlış bölüme randevu alıyor; randevu çakışmaları ve gelmeyen hastalar kapasiteyi boşa harcıyor | 1 dk |
| 2 | Çözüm | Belirtiden bölüm önerisi + çakışmasız randevu + hatırlatma + istatistik; tek koddan masaüstü ve mobil | 1 dk |
| 3 | Mimari | Katmanlı yapı (ui → services → data); soyut sınıflar sayesinde değiştirilebilir parçalar (yönlendirici, bildirim sağlayıcı, yapay zekâ istemcisi) | 1,5 dk |
| 4 | Veri modeli | ER diyagramı; kısmi UNIQUE indeks ile çakışma kısıtı; migration'lar | 1 dk |
| 5 | Güvenlik | PBKDF2 + tuz, token özeti, hesap kilidi, servis katmanında yetki (menüyü gizlemek yetmez) | 1 dk |
| 6 | Yönlendirme | Kural tabanlı puanlama → yapay zekâ (JSON şema + doğrulama) → her zaman kurala geri dönüş; acil uyarısı | 1,5 dk |
| 7 | Bildirim | Kuyruk + zamanlayıcı + yeniden deneme; API anahtarı `.env` içinde | 0,5 dk |
| 8 | İstatistik | Doluluk formülü; eksik veri uyarısı; 0'dan başlayan grafikler | 0,5 dk |
| 9 | Test ve kalite | 198 test, 13 düzeltilen hata (testle, ölçümle, ekran görüntüsüyle ve exe'yi çalıştırarak bulundu) | 1 dk |
| 10 | Yapay zekâ kullanımı | Geliştirmede yapay zekâ asistanı kullanıldı; çıktısı doğrulanmadan kabul edilmedi (yakalanan hatalar) | 0,5 dk |
| 11 | Sınırlamalar ve gelecek | Merkezi sunucu, gerçek SMS sağlayıcısı, arayüz testleri | 0,5 dk |

Slaytlarda kullanılacak görseller:
- `docs/ekranlar/`: ekran görüntüleri
- `docs/MIMARI.md`: katman diyagramı
- `docs/ER_DIYAGRAMI.md`: ER diyagramı

## Demo senaryosu (5 dk)

**Hazırlık:**
- Uygulama açık, giriş ekranında.
- İstenirse `python -m app.data.seed --sifirla` ile temiz veri yüklenmiş olsun.

| # | Adım | Gösterilen |
|---|---|---|
| 1 | Hasta girişi (demo düğmesi) → ana sayfa | Rol tabanlı menü |
| 2 | Belirti: *"İki gündür boğazım ağrıyor, yutkunurken zorlanıyorum, ateşim var"* | KBB önerisi, güven, gerekçe, alternatifler, "tanı değildir" notu |
| 3 | Belirti: *"Göğsümde sıkışma var, nefes alamıyorum"* | Kırmızı acil uyarısı |
| 4 | 2. adımdaki sonuçtan "İlk boş" → randevu | Slot modeli; randevu belirti kaydına bağlanır |
| 5 | Randevularım → aynı randevu → ayrıntı | Durum geçmişi |
| 6 | Çıkış → doktor girişi → Günlük randevular → hasta "Geldi" → "Tamamlandı" | Durum makinesi |
| 7 | Sıra panosu | Hasta adı yerine randevu numarası (KVKK) |
| 8 | Yönetici girişi → İstatistikler → 30 gün → CSV | Toplulaştırma, eksik veri uyarısı, dışa aktarma |
| 9 | Bildirimler sayfası | Bildirim kuyruğu ve yapay zekâ çağrı günlüğü |
| 10 | (Varsa) telefonda APK ya da dar pencere | Mobil düzen (çekmece menü) |

**Yedek plan:** Canlı demo aksarsa `docs/ekranlar/` altındaki ekran görüntüleriyle aynı akış anlatılır.

## Savunma için hazır tutulacaklar
- [SOZLU_HAZIRLIK.md](SOZLU_HAZIRLIK.md): haftalara göre soru ve cevaplar.
- Kodda gösterilecek "en önemli 5 yer":
  1. `RandevuServisi.randevu_al`: transaction + çakışma kontrolü
  2. `001_cekirdek_sema.sql` → `ux_randevu_doktor_slot`: kısmi UNIQUE indeks
  3. `app/core/guvenlik.py`: PBKDF2, tuz, sabit zamanlı karşılaştırma
  4. `yonlendirme/yapay_zeka.py` → `cikti_dogrula` ve `hibrit.py`: doğrulama ve geri dönüş
  5. `app/services/yetki.py`: `@yetki` dekoratörü
- Terminalde `python -m pytest` çalıştırıp 198 testin geçtiğini göstermek.

## Teslim kontrol listesi
- [ ] `git tag v1.0.0` oluşturuldu ve uzak depoya gönderildi (`git push --tags`)
- [ ] `dist/HRYS-windows.zip` GitHub Release'e eklendi (exe depoya değil Release'e konur)
- [ ] (Varsa) APK Release'e eklendi
- [ ] README'deki kurulum adımları temiz bir bilgisayarda denendi
- [ ] Sunum slaytları hazır
