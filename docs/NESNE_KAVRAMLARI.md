# Nesne Yönelimli Programlama Kavramları — Projede Nerede?

Bu belge, derste işlenen **kalıtım**, **kapsülleme**, **çok biçimlilik** ve **soyutlama** kavramlarının
HRYS projesinde nerede kullanıldığını tek yerde toplar. Her başlıkta önce projedeki **gerçek kod** (kısaltılmış),
altında **dosya ve satır**, en altta da **ne olduğu ve neden** yazılıdır.

**Canlı gösterim:** Aşağıdaki komut aynı kavramları projenin gerçek sınıflarıyla çalıştırıp ekrana yazar
(veritabanına dokunmaz, pencere açmaz). Çıktısı belgenin sonunda: [Çalıştırınca ne görünür?](#çalıştırınca-ne-görünür)

```bash
python tools/nesne_ornekleri.py
```

## Özet tablo

| Kavram | En iyi örnek | Dosya |
|---|---|---|
| Kalıtım | `Kullanici` → `Hasta` / `Personel` / `Yonetici` | [app/models/kullanici.py](../app/models/kullanici.py) |
| Kalıtım | `Varlik` → tüm modeller (`Kullanici`, `Randevu`, ...) | [app/models/varlik.py](../app/models/varlik.py) |
| Kalıtım | `BaseRepository` → `BolumRepository`, `RandevuRepository`, ... | [app/data/repositories/base.py](../app/data/repositories/base.py) |
| Kalıtım | `UygulamaHatasi` → `DogrulamaHatasi`, `CakismaHatasi`, ... | [app/core/hatalar.py](../app/core/hatalar.py) |
| Kapsülleme | `_parola_hash` + yalnızca okunur `parola_hash` property'si | [app/models/kullanici.py:35-45](../app/models/kullanici.py#L35-L45) |
| Kapsülleme | Randevu durumu yalnızca kurallı metotla değişir | [app/services/randevu_servisi.py:234](../app/services/randevu_servisi.py#L234) |
| Çok biçimlilik | `menu_ogeleri()` her kullanıcı türünde farklı | [app/models/kullanici.py](../app/models/kullanici.py) + [app/ui/uygulama.py:236](../app/ui/uygulama.py#L236) |
| Çok biçimlilik | `gonder()`: konsol / SMS / e-posta | [app/integrations/bildirim_saglayicilar.py](../app/integrations/bildirim_saglayicilar.py) |
| Çok biçimlilik | `yonlendir()`: kural / yapay zekâ / hibrit | [app/services/yonlendirme/](../app/services/yonlendirme/) |
| Soyutlama | `ABC` + `@abstractmethod` | `Varlik`, `BaseRepository`, `BildirimSaglayici`, `Yonlendirici`, `Gorunum` |

---

## 1. Kalıtım (Inheritance)

**Tanım:** Bir sınıfın (alt sınıf) başka bir sınıfın (üst sınıf) alanlarını ve metotlarını devralmasıdır.
Ortak kod bir kez yazılır; alt sınıf yalnızca kendine özgü olanı ekler ya da değiştirir. "**...bir ...dır**"
ilişkisidir: *Hasta bir Kullanıcıdır.*

### 1.1 Kullanıcı hiyerarşisi (en önemli örnek)

```python
# app/models/kullanici.py
@dataclass
class Kullanici(Varlik):                 # Kullanici, Varlik'tan türer
    eposta: str = ""
    ad: str = ""
    soyad: str = ""
    telefon: str | None = None
    aktif: bool = True
    ...

@dataclass
class Hasta(Kullanici):                  # Hasta, Kullanici'dan türer
    hasta_id: int | None = None
    dogum_tarihi: date | None = None     # yalnızca hastaya özgü alanlar
    cinsiyet: str | None = None
    ...

@dataclass
class Personel(Kullanici):               # Personel (doktor), Kullanici'dan türer
    personel_id: int | None = None
    bolum_id: int | None = None
    unvan: str = ""
    ...

@dataclass
class Yonetici(Kullanici):               # Yönetici, Kullanici'dan türer
    ...
```

📍 **Nerede:** [kullanici.py:27](../app/models/kullanici.py#L27) `Kullanici` ·
[:56](../app/models/kullanici.py#L56) `Hasta` · [:85](../app/models/kullanici.py#L85) `Personel` ·
[:111](../app/models/kullanici.py#L111) `Yonetici`

**Açıklama:**
- Hasta, doktor ve yöneticinin ortak bilgileri (e-posta, ad, soyad, telefon, parola, aktiflik) **yalnızca bir kez**
  `Kullanici` içinde yazıldı. `Hasta` sınıfında `eposta` alanı yoktur ama her hastanın e-postası vardır: **miras** gelir.
- Her alt sınıf yalnızca kendine özgü olanı ekler: hastada doğum tarihi, doktorda bölüm ve unvan.
- Veritabanında karşılığı: ortak alanlar `kullanici` tablosunda, role özgü alanlar `hasta` ve `personel`
  tablolarında (1–1 ilişki). Buna *tablo-başına-alt-tip* modeli denir.

### 1.2 `super()` ile üst sınıfın metodunu kullanma

```python
# app/models/kullanici.py
class Kullanici(Varlik):
    def menu_ogeleri(self) -> list[tuple[str, str]]:
        return [("/ana", "Ana Sayfa")]                       # herkesin menüsünde olan

class Hasta(Kullanici):
    def menu_ogeleri(self):
        return super().menu_ogeleri() + [                    # üst sınıfınkini al, üstüne ekle
            ("/belirti", "Şikâyetimi Yaz"),
            ("/randevu-al", "Randevu Al"),
            ...
        ]
```

📍 **Nerede:** [kullanici.py:50](../app/models/kullanici.py#L50) ve [:75](../app/models/kullanici.py#L75)

**Açıklama:** `super()` üst sınıfa (`Kullanici`) ulaşır. "Ana Sayfa" her alt sınıfta yeniden yazılmaz;
üst sınıftan alınıp genişletilir. Ana sayfa değişirse tek yerden değişir.

### 1.3 Tüm modellerin atası: `Varlik`

```python
# app/models/varlik.py
@dataclass
class Varlik(ABC):
    id: int | None = None

    @property
    def kayitli_mi(self) -> bool:
        return self.id is not None
```

📍 **Nerede:** [varlik.py](../app/models/varlik.py) · Türeyenler: `Kullanici`, `Randevu`
([randevu.py:51](../app/models/randevu.py#L51)), `Bolum`, `Belirti`, `Bildirim`, ...

**Açıklama:** Veritabanında kaydı olan her nesnenin bir `id`'si vardır. Bu alan ve `kayitli_mi` özelliği
her modelde tekrar yazılmadı; hepsi `Varlik`'tan miras alır. Böylece kalıtım **iki kat** olur:
`Varlik → Kullanici → Hasta`.

### 1.4 Veritabanı sınıfları: `BaseRepository`

```python
# app/data/repositories/base.py
class BaseRepository(ABC, Generic[T]):
    tablo: str = ""

    def getir(self, kimlik: int) -> T | None:           # ortak: bir kez yazıldı
        return self._tek(f"{self._secim_sql()} WHERE {self.tablo}.id = ?", (kimlik,))

    def tumu(self) -> list[T]:                           # ortak
        return self._liste(f"{self._secim_sql()} ORDER BY {self.tablo}.id")

# app/data/repositories/bolum_repo.py
class BolumRepository(BaseRepository[Bolum]):
    tablo = "bolum"

    def _nesneye(self, s) -> Bolum:                      # yalnızca kendine özgü kısım
        return Bolum(id=s["id"], kod=s["kod"], ad=s["ad"], ...)
```

📍 **Nerede:** [base.py:47](../app/data/repositories/base.py#L47) ·
[bolum_repo.py:10](../app/data/repositories/bolum_repo.py#L10) · ayrıca `KullaniciRepository`, `RandevuRepository`,
`BildirimRepository`, `BeklemeListesiRepository`, ...

**Açıklama:** "Kimliğe göre getir", "hepsini getir", "sil" gibi işlemler on farklı tablo için on kez yazılmadı.
Alt sınıf yalnızca **tablo adını** ve **satırı nesneye çevirmeyi** (`_nesneye`) söyler. `Generic[T]` sayesinde
`BolumRepository().getir(...)` bir `Bolum`, `RandevuRepository().getir(...)` bir `Randevu` döndürür.

### 1.5 Hata sınıfları

```python
# app/core/hatalar.py
class UygulamaHatasi(Exception):              # Python'un Exception sınıfından türer
    def __init__(self, mesaj: str):
        super().__init__(mesaj)
        self.mesaj = mesaj

class DogrulamaHatasi(UygulamaHatasi): ...       # "girdi geçersiz"
class KimlikDogrulamaHatasi(UygulamaHatasi): ... # "giriş başarısız"
class CakismaHatasi(UygulamaHatasi): ...         # "bu saat dolu"
class EpostaDogrulanmamisHatasi(KimlikDogrulamaHatasi):   # üç katlı kalıtım
    ...
```

📍 **Nerede:** [hatalar.py](../app/core/hatalar.py)

**Açıklama:** Hataların da bir hiyerarşisi var. `EpostaDogrulanmamisHatasi` → `KimlikDogrulamaHatasi` →
`UygulamaHatasi` → `Exception`. Bu hiyerarşi, aşağıda [3.5](#35-hatalar-tek-except-ile-yakalanır)'te çok
biçimliliğe zemin hazırlar.

### 1.6 Ekranlar: `Gorunum`

```python
# app/ui/uygulama.py
class Gorunum(ABC):
    """Tüm sayfaların atası."""
    baslik: str = ""
    roller: tuple[Rol, ...] | None = ()

    def __init__(self, app, **parametreler):
        self.app = app
        self.parametreler = parametreler

    @property
    def aktor(self) -> Kullanici:                 # giriş yapan kullanıcı: her sayfada hazır
        return self.app.aktor()

# app/ui/gorunumler/randevu.py
class RandevuAlGorunumu(Gorunum):
    baslik = "Randevu Al"
    roller = (Rol.HASTA,)
    ...
```

📍 **Nerede:** [uygulama.py:79](../app/ui/uygulama.py#L79) · 15 sayfa bundan türer, ör.
[randevu.py:16](../app/ui/gorunumler/randevu.py#L16), [ana.py:32](../app/ui/gorunumler/ana.py#L32),
[doktorlar.py:46](../app/ui/gorunumler/doktorlar.py#L46)

**Açıklama:** Her sayfa `app`, `parametreler` ve `aktor`'ü miras alır. Sayfa yalnızca başlığını, kimlerin
açabileceğini (`roller`) ve içeriğini (`olustur`) tanımlar.

---

## 2. Kapsülleme (Encapsulation)

**Tanım:** Nesnenin verisini ve o veri üzerinde çalışan metotları bir arada tutmak; iç veriyi dışarıdan
**doğrudan** değiştirilemez hâle getirip yalnızca **kontrollü yollarla** erişim vermektir. Amaç, nesnenin
tutarsız bir duruma düşmesini engellemektir.

> **Python'da kapsülleme:** Python'da Java'daki gibi `private` anahtar sözcüğü yoktur. Bunun yerine:
> - `_ad` (tek alt çizgi): "Bu iç veridir, sınıf dışından kullanma" anlaşması.
> - `@property`: alanı **metot gibi** kontrol ederek dışarı açar; `setter` yazılmazsa **yalnızca okunur** olur.

### 2.1 Parola hash'i: gizli ve yalnızca okunur

```python
# app/models/kullanici.py
class Kullanici(Varlik):
    # Kapsülleme: parola hash'i dışarıya açık bir alan değildir, repr'de görünmez.
    _parola_hash: str = field(default="", repr=False)

    @property
    def parola_hash(self) -> str:     # okuma izni var
        return self._parola_hash      # setter YOK -> dışarıdan değiştirilemez
```

📍 **Nerede:** [kullanici.py:35-45](../app/models/kullanici.py#L35-L45)

**Açıklama:**
- `_parola_hash` alt çizgiyle başlar: sınıfın iç verisidir.
- Dışarıya `parola_hash` **property**'si ile açılır. `setter` tanımlanmadığı için
  `hasta.parola_hash = "..."` yazmak **hata verir** (`property 'parola_hash' of 'Hasta' object has no setter`).
- `repr=False`: nesne yazdırıldığında ya da günlüğe düştüğünde hash **görünmez**.
- Parola yalnızca `AuthServisi` üzerinden, kurallar (eski şifre doğru mu, yeni şifre yeterince güçlü mü)
  kontrol edilerek değişir.

### 2.2 Hesaplanan özellikler: `tam_ad`, `yas`

```python
# app/models/kullanici.py
@property
def tam_ad(self) -> str:
    return f"{self.ad} {self.soyad}".strip()

# Hasta
@property
def yas(self) -> int | None:
    if not self.dogum_tarihi:
        return None
    bugun = date.today()
    return bugun.year - self.dogum_tarihi.year - (...)
```

📍 **Nerede:** [kullanici.py:40](../app/models/kullanici.py#L40) · [kullanici.py:67](../app/models/kullanici.py#L67)

**Açıklama:** Yaş ayrı bir alan olarak **saklanmaz**, her istendiğinde doğum tarihinden hesaplanır. Dışarıdan
`hasta.yas` bir alan gibi okunur ama içeride bir metot çalışır. Böylece "yaş" ile "doğum tarihi" birbiriyle
**asla çelişemez** ve yaş elle değiştirilemez.

### 2.3 Randevu durumu yalnızca kurallı yoldan değişir

```python
# app/models/randevu.py — durum makinesi: hangi durumdan hangisine geçilebilir
GECISLER = {
    RandevuDurumu.PLANLANDI: {ONAYLANDI, GELDI, IPTAL, GELMEDI},
    RandevuDurumu.GELDI:     {TAMAMLANDI},
    RandevuDurumu.IPTAL:     set(),          # iptal edilmiş randevu geri açılamaz
    ...
}

class RandevuDurumu(str, Enum):
    def gecebilir_mi(self, yeni) -> bool:
        return yeni in GECISLER[self]

# app/services/randevu_servisi.py
def _durum_uygula(self, bag, aktor, r, yeni, aciklama, ...):   # _ : iç metot
    if not r.durum.gecebilir_mi(yeni):                          # kural kontrolü
        raise IsKuraliHatasi(...)
    ...                                                          # durum + geçmiş kaydı birlikte yazılır

@yetki(Rol.HASTA, Rol.PERSONEL, Rol.YONETICI)
def iptal_et(self, aktor, randevu_id, neden): ...               # dışarıya açık, önce yetki kontrolü
```

📍 **Nerede:** [randevu.py:10-47](../app/models/randevu.py#L10-L47) ·
[randevu_servisi.py:234](../app/services/randevu_servisi.py#L234) (`_durum_uygula`) ·
[:236](../app/services/randevu_servisi.py#L236) (kural kontrolü)

**Açıklama:** Bir randevunun durumunu "tamamlandı"dan "planlandı"ya çevirmek gibi saçma bir değişiklik yapılamaz.
Dışarıdaki kod `iptal_et` ya da `durum_degistir` gibi **açık** metotları çağırır; bunlar önce yetkiyi, sonra
geçişin kurala uygunluğunu denetler ve iç metot `_durum_uygula`'yı çalıştırır. Durumu değiştirmenin başka yolu yoktur.

### 2.4 Gizli anahtarlar ve iç listeler

```python
# app/integrations/bildirim_saglayicilar.py
class HttpSmsSaglayici(BildirimSaglayici):
    def __init__(self, ...):
        self._api_anahtari = api_anahtari or _env("SMS_API_KEY")    # sınıfın içinde kalır

class SmtpEpostaSaglayici(BildirimSaglayici):
    def __init__(self, ...):
        self._parola = _env("SMTP_PAROLA")

# app/services/randevu_servisi.py
def dinleyici_ekle(self, dinleyici: RandevuDinleyici) -> None:
    self._dinleyiciler.append(dinleyici)          # liste doğrudan değil, metotla genişletilir
```

📍 **Nerede:** [bildirim_saglayicilar.py:76](../app/integrations/bildirim_saglayicilar.py#L76) ·
[:117](../app/integrations/bildirim_saglayicilar.py#L117) · [randevu_servisi.py:63](../app/services/randevu_servisi.py#L63)

**Açıklama:** SMS API anahtarı ve e-posta parolası nesnenin iç verisidir; yalnızca o sınıfın `gonder()` metodu
kullanır. Randevu servisinin dinleyici listesi de dışarıdan elle değiştirilmez, `dinleyici_ekle()` ile eklenir.

---

## 3. Çok Biçimlilik (Polymorphism)

**Tanım:** "Çok biçim": **aynı metot çağrısının**, nesnenin gerçek türüne göre **farklı davranması**dır.
Alt sınıflar üst sınıfın metodunu **ezer (override)**; çağıran kod nesnenin hangi alt sınıftan olduğunu bilmez
ve `if tür == ... elif ...` yazmak zorunda kalmaz.

### 3.1 Menü: her kullanıcı türü kendi menüsünü verir (en anlaşılır örnek)

```python
# app/models/kullanici.py — üç sınıf, aynı adlı metot, üç farklı sonuç
class Hasta(Kullanici):
    def menu_ogeleri(self):
        return super().menu_ogeleri() + [("/belirti", "Şikâyetimi Yaz"), ("/randevu-al", "Randevu Al"), ...]

class Personel(Kullanici):
    def menu_ogeleri(self):
        return super().menu_ogeleri() + [("/personel", "Günlük Randevular"), ("/sira", "Sıra Panosu"), ...]

class Yonetici(Kullanici):
    def menu_ogeleri(self):
        return super().menu_ogeleri() + [..., ("/doktorlar", "Doktorlar"), ("/bildirimler", "Bildirimler")]

# app/ui/uygulama.py — çağıran taraf: TEK satır, hiç if yok
return self._kullanici.menu_ogeleri() + [("/profil", "Profil")]
```

📍 **Nerede:** [kullanici.py:75](../app/models/kullanici.py#L75), [:101](../app/models/kullanici.py#L101),
[:115](../app/models/kullanici.py#L115) · çağrı: [uygulama.py:236](../app/ui/uygulama.py#L236)

**Açıklama:** Arayüz, giriş yapan kişinin hasta mı doktor mu olduğunu **sormaz**; sadece `menu_ogeleri()` der.
Hasta giriş yaptıysa hastanın, yönetici giriş yaptıysa yöneticinin metodu çalışır. Yeni bir rol eklemek için
arayüze dokunmak gerekmez; yeni sınıf kendi `menu_ogeleri()`'ni yazar.

### 3.2 `tam_ad`: doktorda unvan da eklenir

```python
class Kullanici(Varlik):
    @property
    def tam_ad(self) -> str:
        return f"{self.ad} {self.soyad}".strip()                  # "Deniz Örnek"

class Personel(Kullanici):
    @property
    def tam_ad(self) -> str:                                      # override
        return f"{self.unvan} {self.ad} {self.soyad}".strip()     # "Prof. Dr. Derya Toprak"
```

📍 **Nerede:** [kullanici.py:40](../app/models/kullanici.py#L40) · [kullanici.py:98](../app/models/kullanici.py#L98)

**Açıklama:** Ekranlar her yerde `kullanici.tam_ad` yazar; doktorsa unvanlı ad, hastaysa düz ad görünür.

### 3.3 Bildirim gönderme: konsol, SMS ya da e-posta

```python
# app/integrations/bildirim_saglayicilar.py
class BildirimSaglayici(ABC):
    kanal: str = ""
    @abstractmethod
    def gonder(self, alici: str, konu: str, mesaj: str) -> str: ...

class KonsolSaglayici(BildirimSaglayici):
    kanal = "konsol"
    def gonder(self, alici, konu, mesaj):      # günlüğe yazar (demo)
        ...

class HttpSmsSaglayici(BildirimSaglayici):
    kanal = "sms"
    def gonder(self, alici, konu, mesaj):      # SMS API'sine HTTP isteği atar
        ...

class SmtpEpostaSaglayici(BildirimSaglayici):
    kanal = "eposta"
    def gonder(self, alici, konu, mesaj):      # e-posta sunucusuna bağlanır
        ...

# app/services/bildirim_servisi.py — hangisi olduğunu bilmez
b.dis_kimlik = self.saglayici.gonder(b.alici, konu, b.mesaj)
```

📍 **Nerede:** [bildirim_saglayicilar.py:39](../app/integrations/bildirim_saglayicilar.py#L39) (soyut),
[:48](../app/integrations/bildirim_saglayicilar.py#L48) konsol, [:62](../app/integrations/bildirim_saglayicilar.py#L62) SMS,
[:110](../app/integrations/bildirim_saglayicilar.py#L110) e-posta · çağrı:
[bildirim_servisi.py:114](../app/services/bildirim_servisi.py#L114) · hangisinin seçileceği:
[`saglayici_olustur`, :141](../app/integrations/bildirim_saglayicilar.py#L141)

**Açıklama:** Bildirim servisi yalnızca `gonder()` çağırır. `.env` dosyasında kanal `sms` ise SMS, `eposta` ise
e-posta, hiçbiri yoksa konsol sağlayıcısı çalışır. Testlerde de sahte bir sağlayıcı verilir; bildirim servisinin
kodu hiç değişmez. (Tasarım deseni adı: **Strateji**.)

### 3.4 Belirtiden bölüm önerme: kural, yapay zekâ, hibrit

```python
# app/services/yonlendirme/temel.py
class Yonlendirici(ABC):
    @abstractmethod
    def yonlendir(self, girdi, baglam) -> YonlendirmeSonucu: ...

class KuralTabanliYonlendirici(Yonlendirici):    # kelime eşleştirme + puanlama
    def yonlendir(self, girdi, baglam): ...

class YapayZekaYonlendirici(Yonlendirici):       # Claude API'ye sorar
    def yonlendir(self, girdi, baglam): ...

class HibritYonlendirici(Yonlendirici):          # ikisini birleştirir, yapay zekâ olmazsa kurala döner
    def yonlendir(self, girdi, baglam):
        kural_sonucu = self.kural.yonlendir(girdi, baglam)
        ai_sonucu = self.ai.yonlendir(girdi, baglam)
        ...

# app/services/belirti_servisi.py — çağıran taraf
yonlendirici: Yonlendirici = self.ai_yonlendirici if (yapay_zeka and self.ai_yonlendirici) else self.kural
sonuc = yonlendirici.yonlendir(girdi, baglam)
```

📍 **Nerede:** [temel.py:46](../app/services/yonlendirme/temel.py#L46) ·
[kural.py:40](../app/services/yonlendirme/kural.py#L40) · [yapay_zeka.py:106](../app/services/yonlendirme/yapay_zeka.py#L106) ·
[hibrit.py:20](../app/services/yonlendirme/hibrit.py#L20) · çağrı: [belirti_servisi.py:71](../app/services/belirti_servisi.py#L71)

**Açıklama:** Belirti ekranındaki "Yapay zekâ ile değerlendir" anahtarı yalnızca **hangi nesnenin** kullanılacağını
değiştirir; `yonlendir(...)` çağrısı aynıdır. `HibritYonlendirici` ayrıca **nesne birleştirme (composition)**
örneğidir: içinde bir kural ve bir yapay zekâ yönlendiricisi tutar.

### 3.5 Hatalar tek `except` ile yakalanır

```python
# app/ui/uygulama.py — guvenli(): her servis çağrısını sarar
try:
    sonuc = islem(*args, **kwargs)
except KimlikDogrulamaHatasi as e:     # özel durum: oturum düştü -> giriş ekranına
    self.token = None
    self.git("/giris")
    self.mesaj(e.mesaj, hata=True)
except UygulamaHatasi as e:            # GERİ KALAN TÜM iş kuralı hataları
    self.mesaj(e.mesaj, hata=True)
```

📍 **Nerede:** [uygulama.py:169](../app/ui/uygulama.py#L169) · hata sınıfları: [hatalar.py](../app/core/hatalar.py)

**Açıklama:** `DogrulamaHatasi`, `CakismaHatasi`, `IsKuraliHatasi`... hepsi bir `UygulamaHatasi`dır. Arayüz her birini
ayrı ayrı yakalamaz; tek `except UygulamaHatasi` hepsini yakalar ve mesajını gösterir. Yeni bir hata türü eklendiğinde
arayüz değişmez. Burada **sıra önemlidir**: daha özel olan (`KimlikDogrulamaHatasi`) önce yazılır.

### 3.6 Sayfalar: `olustur()` her sayfada farklı

```python
# app/ui/uygulama.py
self.aktif_gorunum = sinif(self, **parametreler)     # hangi sayfa sınıfı olduğu önemli değil
...
icerik = self.aktif_gorunum.olustur()                # her sayfa kendi içeriğini üretir
```

📍 **Nerede:** [uygulama.py:220](../app/ui/uygulama.py#L220) · [uygulama.py:304](../app/ui/uygulama.py#L304)

**Açıklama:** Uygulama kabuğu 15 farklı sayfayı aynı iki satırla açar. Giriş sayfası da istatistik sayfası da
`olustur()` metodunu kendi biçimiyle yazar.

### 3.7 Gözlemci (Observer): "ördek tiplemesi" ile çok biçimlilik

```python
# app/services/randevu_servisi.py
class RandevuDinleyici(Protocol):            # bir arayüz: "bu metotlara sahip ol" der
    def randevu_olusturuldu(self, bag, randevu) -> None: ...
    def randevu_iptal_edildi(self, bag, randevu) -> None: ...
    def randevu_tasindi(self, bag, eski, yeni) -> None: ...

# randevu oluşturulunca:
for dinleyici in self._dinleyiciler:
    dinleyici.randevu_olusturuldu(bag, randevu)

# app/services/konteyner.py — kimler dinliyor?
self.randevu.dinleyici_ekle(self.bildirim)   # BildirimServisi: onay ve hatırlatma mesajı kuyruğa alır
self.randevu.dinleyici_ekle(self.bekleme)    # BeklemeListesiServisi: yer açılınca sıradakine haber verir
```

📍 **Nerede:** [randevu_servisi.py:35](../app/services/randevu_servisi.py#L35) ·
döngü: [:184](../app/services/randevu_servisi.py#L184) · kayıt: [konteyner.py:47](../app/services/konteyner.py#L47)

**Açıklama:** Randevu servisi bildirim ya da bekleme listesi modülünü **tanımaz**; yalnızca "dinleyicilere haber ver"
der. Aynı `randevu_iptal_edildi(...)` çağrısı bildirim servisinde "iptal mesajı gönder", bekleme listesi servisinde
"sıradaki hastaya yer açıldı de" anlamına gelir. `Protocol`, kalıtım zorunlu tutmadan "şu metotlara sahip olan her nesne
olur" demektir (Python'da *duck typing*: "ördek gibi yürüyorsa ördektir").

---

## 4. Soyutlama (Abstraction)

**Tanım:** Ayrıntıyı gizleyip yalnızca **ne yapılacağını** tanımlamaktır. Python'da `ABC` (Abstract Base Class) ve
`@abstractmethod` ile yapılır: soyut metodu olan sınıftan **doğrudan nesne oluşturulamaz**; alt sınıf o metodu
yazmak **zorundadır**.

| Soyut sınıf | Zorunlu metot | Alt sınıflar | Dosya |
|---|---|---|---|
| `BildirimSaglayici` | `gonder()` | Konsol, SMS, e-posta | [bildirim_saglayicilar.py:39](../app/integrations/bildirim_saglayicilar.py#L39) |
| `Yonlendirici` | `yonlendir()` | Kural, yapay zekâ, hibrit | [temel.py:46](../app/services/yonlendirme/temel.py#L46) |
| `BaseRepository` | `_nesneye()` | 10 repository | [base.py:47](../app/data/repositories/base.py#L47) |
| `Gorunum` | `olustur()` | 15 sayfa | [uygulama.py:79](../app/ui/uygulama.py#L79) |
| `LLMIstemcisi` | yapay zekâ çağrısı | gerçek Claude istemcisi, testteki sahte istemci | [llm_istemci.py:18](../app/integrations/llm_istemci.py#L18) |

```python
BildirimSaglayici()
# TypeError: Can't instantiate abstract class BildirimSaglayici with abstract method gonder
```

**Açıklama:** "Bildirim sağlayıcısı" tek başına bir şey ifade etmez, ancak SMS ya da e-posta olarak somutlaşır.
Soyut sınıf bir **sözleşmedir**: yeni bir sağlayıcı (ör. WhatsApp) yazan, `gonder()`'i yazmayı unutursa Python
nesneyi oluştururken hata verir.

---

## 5. Diğer nesne yönelimli öğeler (sorulursa)

| Konu | Projede | Dosya |
|---|---|---|
| **Sınıf ve nesne** | `Hasta(ad="Deniz", ...)` bir nesnedir; `Hasta` onun sınıfıdır | [kullanici.py](../app/models/kullanici.py) |
| **Kurucu (`__init__`)** | `@dataclass` alanlardan otomatik üretir; `__post_init__` rolü atar | [kullanici.py:63](../app/models/kullanici.py#L63) |
| **Metotlu Enum** | `RandevuDurumu.etiket`, `aktif_mi`, `gecebilir_mi` | [randevu.py:10](../app/models/randevu.py#L10) |
| **Nesne birleştirme (composition)** | `HibritYonlendirici` içinde iki yönlendirici; `Konteyner` tüm servisleri bir araya getirir | [hibrit.py](../app/services/yonlendirme/hibrit.py), [konteyner.py](../app/services/konteyner.py) |
| **Dekoratör** | `@yetki(Rol.YONETICI)`: metodu çalıştırmadan önce rolü kontrol eder | [yetki.py](../app/services/yetki.py) |
| **Generic sınıf** | `BaseRepository[T]` | [base.py:47](../app/data/repositories/base.py#L47) |

Tasarım desenleri ve katmanların ayrıntısı: [MIMARI.md](MIMARI.md).

---

## Çalıştırınca ne görünür?

`python tools/nesne_ornekleri.py` çıktısı (kod: [tools/nesne_ornekleri.py](../tools/nesne_ornekleri.py)):

```text
============================================================
1) KALITIM: Hasta, Kullanici'dan; Kullanici, Varlik'tan türer
============================================================
Hasta sınıfının ataları (MRO): Hasta -> Kullanici -> Varlik
hasta bir Kullanici mi? True
hasta bir Varlik mi?    True
Hasta sınıfında 'eposta' yazılmadı ama var (Kullanici'dan miras): hasta@ornek.test
Varlik'tan miras gelen özellik -> kayitli_mi: False (id henüz yok)

============================================================
2) KAPSÜLLEME: parola hash'i gizli ve yalnızca okunur
============================================================
Okuma (property ile) serbest: gizli-hash-degeri
Dışarıdan değiştirme ENGELLENDİ -> property 'parola_hash' of 'Hasta' object has no setter
Nesne yazdırılınca hash görünmez (repr=False):
   Hasta(id=None, eposta='hasta@ornek.test', ad='Deniz', soyad='Örnek', telefon=None, aktif=True, eposta_dogrulan ...
Yaş saklanmaz, doğum tarihinden hesaplanır (property): 36

============================================================
3) ÇOK BİÇİMLİLİK: aynı çağrı, nesneye göre farklı sonuç
============================================================
Hasta     | tam_ad = 'Deniz Örnek'                | menü: Ana Sayfa, Şikâyetimi Yaz, Randevu Al, Randevularım, Geçmişim
Personel  | tam_ad = 'Prof. Dr. Derya Toprak'     | menü: Ana Sayfa, Günlük Randevular, Sıra Panosu, Hasta Geçmişi, İstatistikler
Yonetici  | tam_ad = 'Sistem Yöneticisi'          | menü: Ana Sayfa, Tüm Randevular, Sıra Panosu, Hasta Geçmişi, İstatistikler, Doktorlar, Bildirimler

Hata sınıfları da çok biçimli: hepsi tek bir 'except UygulamaHatasi' ile yakalanır
  yakalandı: DogrulamaHatasi        -> E-posta geçersiz.
  yakalandı: CakismaHatasi          -> Bu saat az önce doldu.
  yakalandı: YetkisizErisimHatasi   -> Bu işlem için yetkiniz yok.

BildirimSaglayici.gonder() -> KonsolSaglayici çalıştı, kanal=konsol, kimlik=konsol-96e9c06...

============================================================
4) SOYUTLAMA: soyut sınıftan doğrudan nesne oluşturulamaz
============================================================
BildirimSaglayici() -> Can't instantiate abstract class BildirimSaglayici with abstract method gonder
Yonlendirici() -> Can't instantiate abstract class Yonlendirici with abstract method yonlendir
```

---

## Sözlü için kısa cevaplar

**"Projende kalıtım nerede?"**
> `Hasta`, `Personel` ve `Yonetici` sınıfları `Kullanici`'dan türüyor. E-posta, ad, soyad, parola gibi ortak alanlar
> bir kez `Kullanici`'da yazıldı; hasta yalnızca doğum tarihini, doktor bölümünü ve unvanını ekliyor. `Kullanici` da
> `Varlik`'tan türüyor, oradan `id` alanını alıyor.

**"Kapsülleme nerede?"**
> Parola hash'i `_parola_hash` adıyla sınıfın içinde. Dışarıya yalnızca okunabilir bir `property` ile açılıyor;
> setter olmadığı için dışarıdan değiştirilemiyor ve nesne yazdırılınca görünmüyor. Randevu durumu da yalnızca
> kuralları kontrol eden servis metoduyla değişebiliyor.

**"Çok biçimlilik nerede?"**
> Her kullanıcı türü `menu_ogeleri()` metodunu eziyor. Arayüz tek satırla bu metodu çağırıyor; hasta girerse hasta
> menüsü, yönetici girerse yönetici menüsü geliyor, hiç `if` yok. Bildirimde de aynısı var: `gonder()` çağrısı
> ayara göre SMS, e-posta ya da konsol sağlayıcısında çalışıyor.

**"Override ile overload farkı?"**
> *Override (ezme):* alt sınıfın, üst sınıftaki **aynı imzalı** metodu yeniden yazması (`Hasta.menu_ogeleri`).
> Çok biçimliliğin temelidir. *Overload (aşırı yükleme):* aynı adlı, farklı parametreli birden çok metot. Python
> bunu Java gibi desteklemez; bunun yerine varsayılan parametre kullanılır (ör. `doktorlar(aktor, sehir_id=None, bolum_id=None)`).

**"Soyut sınıf ile normal sınıf farkı?"**
> Soyut sınıftan nesne oluşturulamaz; yalnızca alt sınıfların uyması gereken sözleşmeyi tanımlar.
> `BildirimSaglayici()` yazınca Python hata veriyor, `KonsolSaglayici()` ise çalışıyor.
