# Modeller (varlık sınıfları)

Kullanıcı, randevu, bölüm gibi nesnelerin sınıfları. Kalıtım burada başlar.

8 dosya · 416 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`app/models/__init__.py`](#appmodels__init__py) — Model sınıflarını tek yerden dışa açar (`from app.models import Hasta`).
- [`app/models/bekleme.py`](#appmodelsbeklemepy) — Bekleme listesi kaydı ve durumları (bekliyor, bildirildi, tamamlandı, çıktı).
- [`app/models/belirti.py`](#appmodelsbelirtipy) — Belirti, şikâyet kaydı ve yönlendirme sonucu sınıfları.
- [`app/models/bildirim.py`](#appmodelsbildirimpy) — Bildirim (onay, hatırlatma, iptal) ve gönderim durumları.
- [`app/models/bolum.py`](#appmodelsbolumpy) — Bölüm (poliklinik), şehir, hastane ve doktor çalışma planı.
- [`app/models/kullanici.py`](#appmodelskullanicipy) — Kullanıcı hiyerarşisi: Kullanici -> Hasta / Personel / Yonetici.
- [`app/models/randevu.py`](#appmodelsrandevupy) — Randevu, randevu durumları ve durum makinesi (hangi durumdan hangisine geçilebilir).
- [`app/models/varlik.py`](#appmodelsvarlikpy) — Tüm varlık (entity) sınıflarının ortak atası.

---

## `app/models/__init__.py`

**Ne işe yarar:** Model sınıflarını tek yerden dışa açar (`from app.models import Hasta`).

**Dosya:** [`app/models/__init__.py`](../../app/models/__init__.py) · 13 satır

````python
from app.models.belirti import Belirti, BelirtiKaydi, YonlendirmeSonucu, YonlendirmeYontemi
from app.models.bildirim import Bildirim, BildirimDurumu, BildirimTuru
from app.models.bolum import Bolum, CalismaPlani, Hastane, Sehir
from app.models.kullanici import Hasta, Kullanici, Personel, Rol, Yonetici
from app.models.randevu import DurumDegisikligi, Randevu, RandevuDurumu, Slot
from app.models.varlik import Varlik

__all__ = [
    "Belirti", "BelirtiKaydi", "YonlendirmeSonucu", "YonlendirmeYontemi",
    "Bildirim", "BildirimDurumu", "BildirimTuru", "Bolum", "CalismaPlani",
    "Hasta", "Kullanici", "Personel", "Rol", "Yonetici",
    "DurumDegisikligi", "Randevu", "RandevuDurumu", "Slot", "Varlik",
]
````

---

## `app/models/bekleme.py`

**Ne işe yarar:** Bekleme listesi kaydı ve durumları (bekliyor, bildirildi, tamamlandı, çıktı).

**İçinde:** Sınıflar: `BeklemeDurumu`, `BeklemeKaydi`

**Dosya:** [`app/models/bekleme.py`](../../app/models/bekleme.py) · 33 satır

````python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


class BeklemeDurumu(str, Enum):
    BEKLIYOR = "bekliyor"        # sırada
    BILDIRILDI = "bildirildi"    # bir saat açıldı, hastaya haber verildi
    TAMAMLANDI = "tamamlandi"    # hasta o bölümden randevu aldı
    CIKTI = "cikti"              # hasta listeden kendisi çıktı


@dataclass
class BeklemeKaydi(Varlik):
    """Bekleme listesi satırı: boş saat bulamayan hasta, o bölümde yer açılınca bilgilendirilir."""

    hasta_id: int = 0
    bolum_id: int = 0
    sehir_id: int = 0
    personel_id: int | None = None          # None: doktor fark etmez
    olusturma: datetime | None = None
    durum: BeklemeDurumu = BeklemeDurumu.BEKLIYOR
    acilan_personel_id: int | None = None
    acilan_baslangic: datetime | None = None
    bolum_adi: str | None = None
    sehir_adi: str | None = None
    doktor_adi: str | None = None
    acilan_doktor_adi: str | None = None
    sira: int | None = None                 # listede kaçıncı (yalnızca 'bekliyor' için)
````

---

## `app/models/belirti.py`

**Ne işe yarar:** Belirti, şikâyet kaydı ve yönlendirme sonucu sınıfları.

**İçinde:** Sınıflar: `Belirti`, `YonlendirmeYontemi`, `YonlendirmeSonucu`, `BelirtiKaydi`

**Dosya:** [`app/models/belirti.py`](../../app/models/belirti.py) · 57 satır

````python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


@dataclass
class Belirti(Varlik):
    """Belirti kataloğu öğesi (ör. 'Göğüs ağrısı')."""

    kod: str = ""
    ad: str = ""
    anahtar_kelimeler: list[str] = field(default_factory=list)
    kirmizi_bayrak: bool = False  # acil durum işareti


class YonlendirmeYontemi(str, Enum):
    KURAL = "kural"
    YAPAY_ZEKA = "yapay_zeka"


@dataclass
class YonlendirmeSonucu:
    """Bir yönlendiricinin (kural ya da yapay zekâ) ürettiği öneri.

    Bu bir TANI değildir; yalnızca hangi polikliniğe başvurulabileceğine dair önyönlendirmedir.
    """

    bolum_id: int | None
    bolum_adi: str
    guven: float                     # 0..1
    gerekce: str
    yontem: YonlendirmeYontemi
    acil_uyari: bool = False
    eslesen_belirtiler: list[str] = field(default_factory=list)
    alternatifler: list[tuple[str, float]] = field(default_factory=list)
    uyari_notu: str | None = None    # ör. "Yapay zekâ emin olamadı, kural tabanlı öneri gösteriliyor"


@dataclass
class BelirtiKaydi(Varlik):
    hasta_id: int = 0
    serbest_metin: str = ""
    siddet: int = 5          # 1..10
    sure_gun: int = 1
    secili_belirti_idleri: list[int] = field(default_factory=list)
    onerilen_bolum_id: int | None = None
    yontem: str = YonlendirmeYontemi.KURAL.value
    guven: float = 0.0
    gerekce: str = ""
    acil_uyari: bool = False
    olusturma: datetime | None = None
    onerilen_bolum_adi: str | None = None
    belirti_adlari: list[str] = field(default_factory=list)
````

---

## `app/models/bildirim.py`

**Ne işe yarar:** Bildirim (onay, hatırlatma, iptal) ve gönderim durumları.

**İçinde:** Sınıflar: `BildirimTuru`, `BildirimDurumu`, `Bildirim`

**Dosya:** [`app/models/bildirim.py`](../../app/models/bildirim.py) · 35 satır

````python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


class BildirimTuru(str, Enum):
    ONAY = "onay"
    HATIRLATMA = "hatirlatma"
    IPTAL = "iptal"


class BildirimDurumu(str, Enum):
    BEKLIYOR = "bekliyor"
    GONDERILDI = "gonderildi"
    BASARISIZ = "basarisiz"
    IPTAL = "iptal"


@dataclass
class Bildirim(Varlik):
    randevu_id: int = 0
    tur: BildirimTuru = BildirimTuru.ONAY
    kanal: str = "konsol"
    alici: str = ""
    mesaj: str = ""
    planlanan_zaman: datetime | None = None
    durum: BildirimDurumu = BildirimDurumu.BEKLIYOR
    deneme_sayisi: int = 0
    son_hata: str | None = None
    gonderim_zamani: datetime | None = None
    dis_kimlik: str | None = None  # sağlayıcının döndürdüğü mesaj id'si
````

---

## `app/models/bolum.py`

**Ne işe yarar:** Bölüm (poliklinik), şehir, hastane ve doktor çalışma planı.

**İçinde:** Sınıflar: `Bolum`, `Sehir`, `Hastane`, `CalismaPlani`

**Dosya:** [`app/models/bolum.py`](../../app/models/bolum.py) · 43 satır

````python
from __future__ import annotations

from dataclasses import dataclass

from app.models.varlik import Varlik


@dataclass
class Bolum(Varlik):
    """Hastane polikliniği (Kardiyoloji, Dahiliye ...)."""

    kod: str = ""
    ad: str = ""
    aciklama: str = ""
    aktif: bool = True


@dataclass
class Sehir(Varlik):
    """İl. id = plaka kodu (01 Adana ... 81 Düzce)."""

    ad: str = ""


@dataclass
class Hastane(Varlik):
    sehir_id: int = 0
    ad: str = ""
    sehir_adi: str | None = None


@dataclass
class CalismaPlani(Varlik):
    """Bir personelin haftanın belirli bir günündeki çalışma saatleri.

    Randevu slotları bu plandan üretilir (ör. 09:00-12:00, 15 dk -> 12 slot).
    """

    personel_id: int = 0
    haftanin_gunu: int = 0  # 0 = Pazartesi ... 6 = Pazar
    baslangic: str = "09:00"
    bitis: str = "17:00"
    slot_dakika: int = 15
````

---

## `app/models/kullanici.py`

**Ne işe yarar:** Kullanıcı hiyerarşisi: Kullanici -> Hasta / Personel / Yonetici.

**İçinde:** Sınıflar: `Rol`, `Kullanici`, `Hasta`, `Personel`, `Yonetici`

**Dosya:** [`app/models/kullanici.py`](../../app/models/kullanici.py) · 123 satır

````python
"""Kullanıcı hiyerarşisi: Kullanici -> Hasta / Personel / Yonetici.

Veritabanında 'tablo-başına-alt-tip' modeli kullanılır: ortak alanlar
`kullanici` tablosunda, role özgü alanlar `hasta` ve `personel` tablolarında
(1-1 ilişki) tutulur.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from app.models.varlik import Varlik


class Rol(str, Enum):
    HASTA = "hasta"
    PERSONEL = "personel"
    YONETICI = "yonetici"

    @property
    def etiket(self) -> str:
        return {"hasta": "Hasta", "personel": "Sağlık Personeli", "yonetici": "Yönetici"}[self.value]


@dataclass
class Kullanici(Varlik):
    eposta: str = ""
    ad: str = ""
    soyad: str = ""
    telefon: str | None = None
    aktif: bool = True
    eposta_dogrulandi: bool = True   # yeni hasta kaydı kod girilene kadar False (009)
    # Kapsülleme: parola hash'i dışarıya açık bir alan değildir, repr'de görünmez.
    _parola_hash: str = field(default="", repr=False)

    rol: Rol = field(init=False, default=Rol.HASTA)

    @property
    def tam_ad(self) -> str:
        return f"{self.ad} {self.soyad}".strip()

    @property
    def parola_hash(self) -> str:
        return self._parola_hash

    def yetkili_mi(self, *roller: Rol) -> bool:
        return self.rol in roller

    def menu_ogeleri(self) -> list[tuple[str, str]]:
        """(rota, başlık) listesi. Alt sınıflar kendi menüsünü döndürür (çok biçimlilik)."""
        return [("/ana", "Ana Sayfa")]


@dataclass
class Hasta(Kullanici):
    hasta_id: int | None = None
    dogum_tarihi: date | None = None
    cinsiyet: str | None = None  # K / E / D (belirtmek istemiyor)
    sehir_id: int | None = None   # randevu ekranında varsayılan il
    sehir_adi: str | None = None

    def __post_init__(self):
        self.rol = Rol.HASTA

    @property
    def yas(self) -> int | None:
        if not self.dogum_tarihi:
            return None
        bugun = date.today()
        return bugun.year - self.dogum_tarihi.year - (
            (bugun.month, bugun.day) < (self.dogum_tarihi.month, self.dogum_tarihi.day)
        )

    def menu_ogeleri(self):
        return super().menu_ogeleri() + [
            ("/belirti", "Şikâyetimi Yaz"),
            ("/randevu-al", "Randevu Al"),
            ("/randevularim", "Randevularım"),
            ("/gecmis", "Geçmişim"),
        ]


@dataclass
class Personel(Kullanici):
    personel_id: int | None = None
    bolum_id: int | None = None
    unvan: str = ""
    bolum_adi: str | None = None
    hastane_id: int | None = None
    hastane_adi: str | None = None
    sehir_id: int | None = None   # hastanenin ili (JOIN ile)

    def __post_init__(self):
        self.rol = Rol.PERSONEL

    @property
    def tam_ad(self) -> str:
        return f"{self.unvan} {self.ad} {self.soyad}".strip()

    def menu_ogeleri(self):
        return super().menu_ogeleri() + [
            ("/personel", "Günlük Randevular"),
            ("/sira", "Sıra Panosu"),
            ("/gecmis", "Hasta Geçmişi"),
            ("/istatistik", "İstatistikler"),
        ]


@dataclass
class Yonetici(Kullanici):
    def __post_init__(self):
        self.rol = Rol.YONETICI

    def menu_ogeleri(self):
        return super().menu_ogeleri() + [
            ("/personel", "Tüm Randevular"),
            ("/sira", "Sıra Panosu"),
            ("/gecmis", "Hasta Geçmişi"),
            ("/istatistik", "İstatistikler"),
            ("/doktorlar", "Doktorlar"),
            ("/bildirimler", "Bildirimler"),
        ]
````

---

## `app/models/randevu.py`

**Ne işe yarar:** Randevu, randevu durumları ve durum makinesi (hangi durumdan hangisine geçilebilir).

**İçinde:** Sınıflar: `RandevuDurumu`, `Randevu`, `DurumDegisikligi`, `Slot`

**Dosya:** [`app/models/randevu.py`](../../app/models/randevu.py) · 90 satır

````python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from app.models.varlik import Varlik


class RandevuDurumu(str, Enum):
    """Randevu yaşam döngüsü. Geçişler bir durum makinesiyle sınırlandırılır."""

    PLANLANDI = "planlandi"
    ONAYLANDI = "onaylandi"
    GELDI = "geldi"          # hasta geldi, sırada bekliyor
    TAMAMLANDI = "tamamlandi"
    IPTAL = "iptal"
    GELMEDI = "gelmedi"

    @property
    def etiket(self) -> str:
        return {
            "planlandi": "Planlandı", "onaylandi": "Onaylandı", "geldi": "Geldi (Sırada)",
            "tamamlandi": "Tamamlandı", "iptal": "İptal", "gelmedi": "Gelmedi",
        }[self.value]

    @property
    def aktif_mi(self) -> bool:
        """Slotu meşgul eden durumlar."""
        return self in (RandevuDurumu.PLANLANDI, RandevuDurumu.ONAYLANDI, RandevuDurumu.GELDI)

    @property
    def son_durum_mu(self) -> bool:
        return not GECISLER[self]

    def gecebilir_mi(self, yeni: "RandevuDurumu") -> bool:
        return yeni in GECISLER[self]


GECISLER: dict[RandevuDurumu, set[RandevuDurumu]] = {
    RandevuDurumu.PLANLANDI: {RandevuDurumu.ONAYLANDI, RandevuDurumu.GELDI, RandevuDurumu.IPTAL, RandevuDurumu.GELMEDI},
    RandevuDurumu.ONAYLANDI: {RandevuDurumu.GELDI, RandevuDurumu.IPTAL, RandevuDurumu.GELMEDI},
    RandevuDurumu.GELDI: {RandevuDurumu.TAMAMLANDI},
    RandevuDurumu.TAMAMLANDI: set(),
    RandevuDurumu.IPTAL: set(),
    RandevuDurumu.GELMEDI: set(),
}


@dataclass
class Randevu(Varlik):
    hasta_id: int = 0
    personel_id: int = 0
    bolum_id: int = 0
    baslangic: datetime | None = None
    bitis: datetime | None = None
    durum: RandevuDurumu = RandevuDurumu.PLANLANDI
    notlar: str | None = None
    iptal_nedeni: str | None = None
    belirti_kaydi_id: int | None = None
    olusturma: datetime | None = None
    # Okuma kolaylığı için JOIN ile doldurulan alanlar (tabloda yok)
    hasta_adi: str | None = None
    personel_adi: str | None = None
    bolum_adi: str | None = None
    hastane_adi: str | None = None

    def cakisir_mi(self, bas: datetime, bit: datetime) -> bool:
        """[bas, bit) aralığı bu randevuyla kesişiyor mu?"""
        return self.baslangic < bit and bas < self.bitis


@dataclass
class DurumDegisikligi(Varlik):
    randevu_id: int = 0
    eski_durum: str | None = None
    yeni_durum: str = ""
    degistiren_id: int | None = None
    aciklama: str | None = None
    zaman: datetime | None = None


@dataclass
class Slot:
    """Takvimdeki tek bir zaman dilimi (veritabanında saklanmaz, plandan üretilir)."""

    personel_id: int
    baslangic: datetime
    bitis: datetime
    dolu: bool = False
````

---

## `app/models/varlik.py`

**Ne işe yarar:** Tüm varlık (entity) sınıflarının ortak atası.

**İçinde:** Sınıflar: `Varlik`

**Dosya:** [`app/models/varlik.py`](../../app/models/varlik.py) · 22 satır

````python
"""Tüm varlık (entity) sınıflarının ortak atası."""
from __future__ import annotations

from abc import ABC
from dataclasses import asdict, dataclass


@dataclass
class Varlik(ABC):
    """Veritabanında birincil anahtarı (id) olan her nesne bu sınıftan türer.

    id None ise nesne henüz veritabanına kaydedilmemiştir.
    """

    id: int | None = None

    @property
    def kayitli_mi(self) -> bool:
        return self.id is not None

    def sozluk(self) -> dict:
        return asdict(self)
````
