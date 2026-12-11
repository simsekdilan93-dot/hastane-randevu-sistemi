"""Nesne yönelimli programlama kavramlarını projenin GERÇEK sınıflarıyla gösterir.

Kullanım:  python tools/nesne_ornekleri.py
Veritabanına dokunmaz, pencere açmaz; yalnızca ekrana yazar.
Açıklamalar: docs/NESNE_KAVRAMLARI.md
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.core.hatalar import CakismaHatasi, DogrulamaHatasi, UygulamaHatasi, YetkisizErisimHatasi  # noqa: E402
from app.integrations.bildirim_saglayicilar import BildirimSaglayici, KonsolSaglayici  # noqa: E402
from app.models import Hasta, Kullanici, Personel, Yonetici  # noqa: E402
from app.models.varlik import Varlik  # noqa: E402
from app.services.yonlendirme.temel import Yonlendirici  # noqa: E402


def baslik(metin: str) -> None:
    print("\n" + "=" * 60 + f"\n{metin}\n" + "=" * 60)


hasta = Hasta(ad="Deniz", soyad="Örnek", eposta="hasta@ornek.test", dogum_tarihi=date(1990, 5, 1),
              _parola_hash="gizli-hash-degeri")
doktor = Personel(ad="Derya", soyad="Toprak", unvan="Prof. Dr.", eposta="doktor@ornek.test", bolum_adi="Kardiyoloji")
yonetici = Yonetici(ad="Sistem", soyad="Yöneticisi", eposta="yonetici@ornek.test")

# ---------------------------------------------------------------------------------
baslik("1) KALITIM: Hasta, Kullanici'dan; Kullanici, Varlik'tan türer")
print("Hasta sınıfının ataları (MRO):", " -> ".join(c.__name__ for c in Hasta.__mro__[:3]))
print("hasta bir Kullanici mi?", isinstance(hasta, Kullanici))
print("hasta bir Varlik mi?   ", isinstance(hasta, Varlik))
print("Hasta sınıfında 'eposta' yazılmadı ama var (Kullanici'dan miras):", hasta.eposta)
print("Varlik'tan miras gelen özellik -> kayitli_mi:", hasta.kayitli_mi, "(id henüz yok)")

# ---------------------------------------------------------------------------------
baslik("2) KAPSÜLLEME: parola hash'i gizli ve yalnızca okunur")
print("Okuma (property ile) serbest:", hasta.parola_hash)
try:
    hasta.parola_hash = "baskasi-degistirdi"
except AttributeError as e:
    print("Dışarıdan değiştirme ENGELLENDİ ->", e)
print("Nesne yazdırılınca hash görünmez (repr=False):")
print("  ", repr(hasta)[:110], "...")
print("Yaş saklanmaz, doğum tarihinden hesaplanır (property):", hasta.yas)

# ---------------------------------------------------------------------------------
baslik("3) ÇOK BİÇİMLİLİK: aynı çağrı, nesneye göre farklı sonuç")
for kullanici in (hasta, doktor, yonetici):          # if/elif YOK: her nesne kendi metodunu çalıştırır
    menu = [b for _, b in kullanici.menu_ogeleri()]
    print(f"{type(kullanici).__name__:9} | tam_ad = {kullanici.tam_ad!r:28} | menü: {', '.join(menu)}")

print("\nHata sınıfları da çok biçimli: hepsi tek bir 'except UygulamaHatasi' ile yakalanır")
for hata in (DogrulamaHatasi("E-posta geçersiz."), CakismaHatasi("Bu saat az önce doldu."),
             YetkisizErisimHatasi("Bu işlem için yetkiniz yok.")):
    try:
        raise hata
    except UygulamaHatasi as e:
        print(f"  yakalandı: {type(e).__name__:22} -> {e.mesaj}")

saglayici: BildirimSaglayici = KonsolSaglayici()      # SMS ya da e-posta sağlayıcısı da olabilirdi
kimlik = saglayici.gonder("hasta@ornek.test", "Randevu", "Randevunuz oluşturuldu.")
print(f"\nBildirimSaglayici.gonder() -> {type(saglayici).__name__} çalıştı, kanal={saglayici.kanal}, kimlik={kimlik[:14]}...")

# ---------------------------------------------------------------------------------
baslik("4) SOYUTLAMA: soyut sınıftan doğrudan nesne oluşturulamaz")
for soyut in (BildirimSaglayici, Yonlendirici):
    try:
        soyut()
    except TypeError as e:
        print(f"{soyut.__name__}() ->", e)
print("\nBitti. Açıklamalar: docs/NESNE_KAVRAMLARI.md")
