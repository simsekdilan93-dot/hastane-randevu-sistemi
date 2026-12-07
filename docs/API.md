# Servis Katmanı Referansı (Hafta 14)

Arayüz yalnızca bu servisleri çağırır. Servislere `Konteyner` üzerinden erişilir:

```python
from app.config import Ayarlar
from app.services.konteyner import Konteyner

k = Konteyner(Ayarlar.ortamdan())   # migration'lar uygulanır
token, kullanici = k.auth.giris("hasta@ornek.test", "Hasta123!")
aktor = k.auth.dogrula(token)        # her işlemden önce: oturum geçerli mi?
```

**Kurallar**
- İlk parametresi `aktor` olan metotlar `@yetki(...)` ile korunur. Yetkisiz rolde `YetkisizErisimHatasi` fırlatılır.
- İş kuralı ihlali → `IsKuraliHatasi`
- Çakışma → `CakismaHatasi`
- Geçersiz girdi → `DogrulamaHatasi`
- Kayıt yok → `BulunamadiHatasi`

Hepsi `UygulamaHatasi` sınıfından türer ve `.mesaj` alanı kullanıcıya gösterilebilir Türkçe metindir (`app/core/hatalar.py`).

## `k.auth` — AuthServisi (Hafta 5)
| Metot | Yetki | Açıklama |
|---|---|---|
| `kayit_ol(*, eposta, parola, parola_tekrar, ad, soyad, dogum_tarihi, cinsiyet=None, telefon=None)` | herkes | Hasta kaydı. Parola politikası ve e-posta tekilliği kontrol edilir. |
| `personel_olustur(aktor, *, eposta, parola, ad, soyad, bolum_id, unvan, telefon=None)` | Yönetici | Personel hesabı açar |
| `giris(eposta, parola) → (token, kullanici)` | herkes | Kilit, genel hata mesajı, girişte yeniden hash'leme |
| `dogrula(token) → Kullanici` | — | Boşta kalma ve mutlak süre kontrolü; doğru alt sınıfı (`Hasta` / `Personel` / `Yonetici`) döndürür |
| `cikis(token)` | — | Oturumu siler |
| `parola_degistir(token, eski, yeni) → yeni_token` | oturum | Diğer tüm oturumları kapatır |

## `k.randevu` — RandevuServisi (Hafta 6)
| Metot | Yetki | Açıklama |
|---|---|---|
| `bolumler()`, `bolum_doktorlari(bolum_id)` | — | Katalog |
| `musait_slotlar(personel_id, gun) → [Slot]` | — | Çalışma planından üretilir; `Slot.dolu` bilgisi içerir |
| `ilk_musait_slot(bolum_id, gun_sayisi=14) → Slot \| None` | — | Yönlendirme ekranındaki "İlk boş" düğmesi |
| `randevu_al(aktor, *, personel_id, baslangic, hasta_id=None, belirti_kaydi_id=None, notlar=None)` | Hasta, Personel, Yönetici | K1–K9 kuralları. Personel kendi bölümüne hasta adına randevu verebilir. |
| `iptal_et(aktor, randevu_id, neden=None)` | Hasta, Personel, Yönetici | K7 (2 saat kuralı). Dinleyicilere haber verir. |
| `durum_degistir(aktor, randevu_id, yeni, aciklama=None)` | Personel, Yönetici | Durum makinesi + geçmiş kaydı |
| `not_ekle(aktor, randevu_id, notlar)` | Personel, Yönetici | |
| `randevularim(aktor)` | Hasta | |
| `gunluk_liste(aktor, gun, personel_id=None, bolum_id=None)` | Personel, Yönetici | |
| `detay(aktor, randevu_id) → (Randevu, [DurumDegisikligi])` | sahiplik kontrolü | |
| `dinleyici_ekle(RandevuDinleyici)` | — | Gözlemci deseni (bildirim modülü buraya bağlanır) |

Yardımcı fonksiyon: `slotlari_uret(plan, gun)` (saf fonksiyon; birim testli).

## `k.belirti` — BelirtiServisi (Hafta 7 ve 10)
| Metot | Yetki | Açıklama |
|---|---|---|
| `belirtiler() → [Belirti]` | — | Katalog (çipler) |
| `ai_kullanilabilir` (özellik) | — | API anahtarı var mı? |
| `degerlendir(aktor, *, metin="", secili_belirti_idleri=None, siddet=5, sure_gun=1, yapay_zeka=False) → (BelirtiKaydi, YonlendirmeSonucu)` | Hasta | B1–B5. Kural tabanlı ya da hibrit (yapay zekâ + geri dönüş). |
| `kayitlarim(aktor)` | Hasta | |

## `k.bildirim` — BildirimServisi (Hafta 9)
| Metot | Yetki | Açıklama |
|---|---|---|
| `hatirlatma_zamani(baslangic) → datetime \| None` | — | 24 saat önce / 2 saat önce / yok |
| `bekleyenleri_isle() → {"gonderildi", "yeniden", "basarisiz", "atlandi"}` | — | Zamanlayıcının çağırdığı iş |
| `son_bildirimler(aktor, limit=100)` | Yönetici | |
| `randevu_bildirimleri(randevu_id)` | — | |

`k.zamanlayici` (`BildirimZamanlayici`): `baslat()` / `durdur()`. Arka plan iş parçacığı, 30 saniye aralıkla.

## `k.gecmis` — GecmisServisi (Hafta 11)
| Metot | Yetki | Açıklama |
|---|---|---|
| `hasta_listesi(aktor, arama="")` | Personel, Yönetici | Personel yalnızca kendi bölümünün hastalarını görür |
| `gecmis(aktor, hasta_id=None, filtre=None) → ([GecmisOgesi], GecmisOzeti)` | Hasta (kendi), Personel (G2), Yönetici | Zaman çizelgesi |

## `k.istatistik` — IstatistikServisi (Hafta 12)
| Metot | Yetki | Açıklama |
|---|---|---|
| `rapor(aktor, bas, bit, bolum_id=None) → IstatistikRaporu` | Personel (kendi bölümü), Yönetici | Doluluk, iptal, gelmeme, saat/gün dağılımı, güncellenmemiş sayısı |
| `sira_panosu(aktor, bolum_id=None, gun=None) → [DoktorSirasi]` | Personel, Yönetici | |
| `rapor_csv(aktor, rapor, yol)`, `randevular_csv(aktor, bas, bit, yol, bolum_id=None)` | Personel, Yönetici | UTF-8 BOM, `;` |

Yardımcı fonksiyon: `oran(pay, payda)` (payda 0 ise 0).

## Genişletme noktaları (soyut sınıflar)
| Arayüz | Uygulamalar | Yeni bir tane eklemek için |
|---|---|---|
| `Yonlendirici` | `KuralTabanliYonlendirici`, `YapayZekaYonlendirici`, `HibritYonlendirici` | `yonlendir(girdi, baglam)` yazın |
| `BildirimSaglayici` | `KonsolSaglayici`, `HttpSmsSaglayici`, `SmtpEpostaSaglayici` | `gonder(alici, konu, mesaj)` yazın; `saglayici_olustur`'a ekleyin |
| `LLMIstemcisi` | `AnthropicIstemcisi`, `SahteLLMIstemcisi` | `json_tamamla(sistem, kullanici, sema)` yazın |
| `Gorunum` (arayüz) | `app/ui/gorunumler/*` | `olustur()` yazın, `roller` belirleyin, `main.ROTALAR`'a ekleyin |
