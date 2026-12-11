"""KVKK hakları (6698 sayılı Kanun, md. 11): verilerimi indir ve hesabımı sil (sürüm 1.2).

Veri indirme: hastanın kendisine ait profil, randevu, şikâyet kaydı, bildirim ve bekleme listesi
verileri okunaklı bir PDF olarak masaüstüne kaydedilir (biçimlendirme: veri_raporu_pdf.py).

Hesap silme = anonimleştirme. Kimliği belirleyen bilgiler (ad, e-posta, telefon, doğum günü/ayı,
cinsiyet, il, şikâyet metinleri, bildirim alıcı/metinleri) geri döndürülemez şekilde silinir.
Randevu satırları kişiyle ilişkilendirilemeyecek biçimde kalır: doktorun takvimi, istatistikler ve
hekimin muayene notları (tıbbi kayıt saklama yükümlülüğü) bozulmaz.
  V1  Silme için mevcut şifre istenir.
  V2  Gelecekteki aktif randevular iptal edilir (boşalan saatler bekleme listesine bildirilir).
      Randevuya `hasta_iptal_min_saat` saatten az kaldıysa silme reddedilir (önce hastane aranmalı).
  V3  Tüm oturumlar, doğrulama/şifre kodları ve bekleyen bildirimler silinir; işlem tek transaction'dır.
"""
from __future__ import annotations

import ctypes
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

from app.config import Ayarlar
from app.core.guvenlik import parola_dogrula, parola_hashle, token_uret
from app.core.hatalar import DogrulamaHatasi, IsKuraliHatasi
from app.data.repositories import BelirtiKaydiRepository, KullaniciRepository, OturumRepository, RandevuRepository
from app.data.repositories.bekleme_repo import BeklemeListesiRepository
from app.data.veritabani import Veritabani
from app.models import Hasta, RandevuDurumu, Rol
from app.services.randevu_servisi import RandevuServisi
from app.services.veri_raporu_pdf import pdf_olustur
from app.services.yetki import yetki


def _metin(deger):
    if isinstance(deger, datetime):
        return deger.strftime("%Y-%m-%d %H:%M")
    if hasattr(deger, "value"):
        return deger.value
    return deger


_MASAUSTU_KIMLIGI = uuid.UUID("{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}")   # Windows FOLDERID_Desktop


def masaustu_klasoru() -> Path | None:
    """Kullanıcının gerçek masaüstü klasörü.

    Windows'ta masaüstü OneDrive'a taşınmış olabilir (ör. OneDrive/Desktop); bu yüzden
    yol tahmin edilmez, Windows'a sorulur (SHGetKnownFolderPath). Bulunamazsa ~/Desktop denenir.
    """
    if sys.platform == "win32":
        try:
            kimlik = (ctypes.c_ubyte * 16).from_buffer_copy(_MASAUSTU_KIMLIGI.bytes_le)
            yol_ptr = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(kimlik), 0, None, ctypes.byref(yol_ptr)) == 0:
                yol = Path(yol_ptr.value)
                ctypes.windll.ole32.CoTaskMemFree(yol_ptr)
                if yol.is_dir():
                    return yol
        except (OSError, AttributeError, ValueError):
            pass
    yol = Path.home() / "Desktop"
    return yol if yol.is_dir() else None


class KvkkServisi:
    def __init__(self, db: Veritabani, ayarlar: Ayarlar, randevu: RandevuServisi,
                 saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.randevu = randevu
        self.saat = saat

    # ------------------------------------------------------------ veri indirme
    @yetki(Rol.HASTA)
    def veri_disa_aktar(self, aktor: Hasta) -> dict:
        with self.db.islem(yazma=False) as bag:
            h = KullaniciRepository(bag).hasta_profili(aktor.hasta_id)
            rrepo = RandevuRepository(bag)
            randevular = rrepo.hastanin(aktor.hasta_id)
            kayitlar = BelirtiKaydiRepository(bag).hastanin(aktor.hasta_id)
            bildirimler = bag.execute(
                "SELECT b.randevu_id, b.tur, b.kanal, b.alici, b.mesaj, b.planlanan_zaman, b.durum, b.gonderim_zamani"
                " FROM bildirim b JOIN randevu r ON r.id = b.randevu_id WHERE r.hasta_id = ? ORDER BY b.id",
                (aktor.hasta_id,)).fetchall()
            bekleme = BeklemeListesiRepository(bag).hastanin(aktor.hasta_id, yalnizca_aktif=False)
            gecmisler = {r.id: rrepo.durum_gecmisi(r.id) for r in randevular}
        return {
            "aciklama": "HRYS kişisel veri dökümü (KVKK md. 11). Tarihler yerel saattir.",
            "olusturma": _metin(self.saat()),
            "profil": {"ad": h.ad, "soyad": h.soyad, "eposta": h.eposta, "telefon": h.telefon,
                       "dogum_tarihi": h.dogum_tarihi.isoformat() if h.dogum_tarihi else None,
                       "cinsiyet": h.cinsiyet, "il": h.sehir_adi},
            "randevular": [{
                "no": r.id, "baslangic": _metin(r.baslangic), "bolum": r.bolum_adi, "doktor": r.personel_adi,
                "hastane": r.hastane_adi, "durum": _metin(r.durum), "iptal_nedeni": r.iptal_nedeni,
                "hekim_notu": r.notlar,
                "durum_gecmisi": [{"zaman": _metin(g.zaman), "eski": g.eski_durum, "yeni": g.yeni_durum,
                                   "aciklama": g.aciklama} for g in gecmisler[r.id]],
            } for r in randevular],
            "sikayet_kayitlari": [{
                "zaman": _metin(k.olusturma), "metin": k.serbest_metin, "siddet": k.siddet, "sure_gun": k.sure_gun,
                "belirtiler": k.belirti_adlari, "onerilen_bolum": k.onerilen_bolum_adi, "yontem": k.yontem,
                "acil_uyari": k.acil_uyari,
            } for k in kayitlar],
            "bildirimler": [dict(b) for b in bildirimler],
            "bekleme_listesi": [{"bolum": b.bolum_adi, "il": b.sehir_adi, "durum": _metin(b.durum),
                                 "olusturma": _metin(b.olusturma)} for b in bekleme],
        }

    def dosyaya_yaz(self, aktor: Hasta, klasor: Path | None = None) -> Path:
        """Dökümü PDF olarak yazar (varsayılan: masaüstü; yoksa veritabanının klasörü)."""
        veri = self.veri_disa_aktar(aktor)
        klasor = klasor or masaustu_klasoru() or Path(self.ayarlar.veritabani_yolu).parent
        return pdf_olustur(veri, klasor / f"HRYS-verilerim-{self.saat():%Y%m%d-%H%M}.pdf")

    # ------------------------------------------------------------ hesap silme
    @yetki(Rol.HASTA)
    def hesap_sil(self, aktor: Hasta, parola: str) -> None:
        if not parola_dogrula(parola or "", aktor.parola_hash):                              # V1
            raise DogrulamaHatasi("Şifre hatalı. Hesap silinmedi.")  # oturumu kapatmaz
        simdi = self.saat()
        with self.db.islem() as bag:
            rrepo = RandevuRepository(bag)
            gelecek = [r for r in rrepo.hastanin(aktor.hasta_id) if r.durum.aktif_mi and r.baslangic > simdi]
            yakin = [r for r in gelecek if r.baslangic - simdi < timedelta(hours=self.ayarlar.hasta_iptal_min_saat)]
            if yakin:                                                                          # V2
                raise IsKuraliHatasi(f"{yakin[0].baslangic:%d.%m.%Y %H:%M} randevunuza "
                                     f"{self.ayarlar.hasta_iptal_min_saat} saatten az kaldı. Hesabınızı silmeden "
                                     "önce lütfen hastaneyi arayın.")
            for r in gelecek:
                self.randevu._durum_uygula(bag, aktor, r, RandevuDurumu.IPTAL, "Hasta hesabını sildi (KVKK)",
                                           iptal_nedeni="Hasta hesabını sildi")
            randevu_idleri = "SELECT id FROM randevu WHERE hasta_id = ?"
            p = (aktor.hasta_id,)
            bag.execute(f"UPDATE bildirim SET durum = 'iptal' WHERE durum = 'bekliyor' AND randevu_id IN ({randevu_idleri})", p)
            bag.execute(f"UPDATE bildirim SET alici = '[silindi]', mesaj = '[silindi]' WHERE randevu_id IN ({randevu_idleri})", p)
            kayit_idleri = "SELECT id FROM belirti_kaydi WHERE hasta_id = ?"
            bag.execute(f"UPDATE ai_gunlugu SET girdi_ozeti = '[silindi]', ham_cikti = NULL"
                        f" WHERE belirti_kaydi_id IN ({kayit_idleri})", p)
            bag.execute("UPDATE belirti_kaydi SET serbest_metin = '' WHERE hasta_id = ?", p)
            bag.execute("UPDATE bekleme_listesi SET durum = 'cikti' WHERE hasta_id = ?"
                        " AND durum IN ('bekliyor', 'bildirildi')", p)
            bag.execute("DELETE FROM parola_sifirlama WHERE kullanici_id = ? OR eposta = ?", (aktor.id, aktor.eposta))
            bag.execute("DELETE FROM eposta_dogrulama WHERE kullanici_id = ?", (aktor.id,))
            OturumRepository(bag).kullanici_oturumlarini_sil(aktor.id)                         # V3
            # Parola yerine rastgele bir değerin hash'i: hesaba bir daha giriş yapılamaz
            KullaniciRepository(bag).anonimlestir(aktor.id, parola_hashle(token_uret(), 1_000), simdi)
