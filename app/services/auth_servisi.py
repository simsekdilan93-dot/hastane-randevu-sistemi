"""Kimlik doğrulama: kayıt, giriş, oturum (token) yönetimi, çıkış."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

from app.config import Ayarlar
from app.core import dogrulama as d
from app.core.guvenlik import parola_dogrula, parola_hashle, token_ozeti, token_uret, yeniden_hashlenmeli
from app.core.hatalar import DogrulamaHatasi, EpostaDogrulanmamisHatasi, KimlikDogrulamaHatasi
from app.data.repositories import BolumRepository, KullaniciRepository, OturumRepository, SehirRepository
from app.data.repositories.base import dt_oku
from app.data.repositories.dogrulama_repo import EpostaDogrulamaRepository
from app.data.veritabani import Veritabani
from app.models import Hasta, Kullanici, Personel, Rol
from app.services.yetki import yetki

GENEL_GIRIS_HATASI = "E-posta veya şifre hatalı."


class AuthServisi:
    def __init__(self, db: Veritabani, ayarlar: Ayarlar, saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.saat = saat

    # ------------------------------------------------------------------ kayıt
    def kayit_ol(self, *, eposta: str, parola: str, parola_tekrar: str, ad: str, soyad: str,
                 dogum_tarihi: str, cinsiyet: str | None = None, telefon: str | None = None,
                 sehir_id: int | None = None) -> Hasta:
        """Yalnızca hasta kendini kaydedebilir; personel hesabını yönetici açar."""
        eposta = d.eposta(eposta)
        d.parola_politikasi(parola)
        if parola != parola_tekrar:
            raise DogrulamaHatasi("Şifreler eşleşmiyor.")
        dt = d.tarih(dogum_tarihi, "Doğum tarihi")
        if dt > self.saat().date() or dt.year < 1900:
            raise DogrulamaHatasi("Doğum tarihi geçersiz.")
        if cinsiyet not in (None, "", "K", "E", "D"):
            raise DogrulamaHatasi("Cinsiyet K, E ya da D olmalıdır.")
        hasta = Hasta(eposta=eposta, ad=d.zorunlu(ad, "Ad"), soyad=d.zorunlu(soyad, "Soyad"),
                      telefon=d.telefon(telefon), dogum_tarihi=dt, cinsiyet=cinsiyet or None,
                      sehir_id=sehir_id or None, eposta_dogrulandi=False)   # kod girilene kadar giriş yok
        parola_hash = parola_hashle(parola, self.ayarlar.parola_iterasyon)
        with self.db.islem() as bag:
            repo = KullaniciRepository(bag)
            if hasta.sehir_id and not SehirRepository(bag).var_mi(hasta.sehir_id):
                raise DogrulamaHatasi("Geçersiz il.")
            mevcut = repo.eposta_ile(eposta)
            if mevcut:
                if not self._eski_dogrulanmamis_hesap_mi(bag, mevcut):
                    raise DogrulamaHatasi("Bu e-posta adresiyle kayıtlı bir hesap var.")
                repo.kullanici_sil(mevcut.id)          # E5: hiç kullanılmamış hesap yeni kayda yer açar
            return repo.hasta_ekle(hasta, parola_hash, olusturma=self.saat())

    def _eski_dogrulanmamis_hesap_mi(self, bag, k: Kullanici) -> bool:
        """24 saattir doğrulanmamış ve hiç randevusu olmayan hasta hesabı (bkz. eposta_dogrulama.py E5)."""
        if k.eposta_dogrulandi or not isinstance(k, Hasta):
            return False
        randevu_var = bag.execute("SELECT 1 FROM randevu WHERE hasta_id = ? LIMIT 1", (k.hasta_id,)).fetchone()
        zamanlar = [z for z in (KullaniciRepository(bag).olusturma_zamani(k.id),
                                EpostaDogrulamaRepository(bag).son_istek_zamani(k.id)) if z]
        return not randevu_var and (not zamanlar or self.saat() - max(zamanlar) >= timedelta(hours=24))

    @yetki(Rol.YONETICI)
    def personel_olustur(self, aktor: Kullanici, *, eposta: str, parola: str, ad: str, soyad: str,
                         bolum_id: int, unvan: str, telefon: str | None = None) -> Personel:
        eposta = d.eposta(eposta)
        d.parola_politikasi(parola)
        p = Personel(eposta=eposta, ad=d.zorunlu(ad, "Ad"), soyad=d.zorunlu(soyad, "Soyad"),
                     telefon=d.telefon(telefon), bolum_id=bolum_id, unvan=d.zorunlu(unvan, "Unvan"))
        with self.db.islem() as bag:
            if KullaniciRepository(bag).eposta_ile(eposta):
                raise DogrulamaHatasi("Bu e-posta adresiyle kayıtlı bir hesap var.")
            if not BolumRepository(bag).getir(bolum_id):
                raise DogrulamaHatasi("Bölüm bulunamadı.")
            return KullaniciRepository(bag).personel_ekle(p, parola_hashle(parola, self.ayarlar.parola_iterasyon))

    # ------------------------------------------------------------------ giriş
    def giris(self, eposta: str, parola: str) -> tuple[str, Kullanici]:
        """Başarılıysa (token, kullanici) döner. Token istemcide tutulur, veritabanında özeti saklanır."""
        if not eposta or not parola:
            raise KimlikDogrulamaHatasi(GENEL_GIRIS_HATASI)
        simdi = self.saat()
        with self.db.islem() as bag:
            repo = KullaniciRepository(bag)
            kullanici = repo.eposta_ile(eposta.strip().lower())
            if kullanici is None:
                # Hesap yoksa da aynı mesaj: saldırgan hangi e-postaların kayıtlı olduğunu öğrenemez
                parola_dogrula(parola, parola_hashle("sahte", 1_000))  # süre farkını azalt
                raise KimlikDogrulamaHatasi(GENEL_GIRIS_HATASI)
            bilgi = repo.giris_bilgisi(kullanici.id)
            kilit = dt_oku(bilgi["kilit_bitis"])
            if kilit and kilit > simdi:
                kalan = int((kilit - simdi).total_seconds() // 60) + 1
                raise KimlikDogrulamaHatasi(f"Çok fazla hatalı deneme. Hesap {kalan} dakika kilitli.")
            if not kullanici.aktif:
                raise KimlikDogrulamaHatasi("Hesabınız pasif durumda.")
            if not parola_dogrula(parola, kullanici.parola_hash):
                sayi = (bilgi["basarisiz_giris"] or 0) + 1
                yeni_kilit = None
                if sayi >= self.ayarlar.max_basarisiz_giris:
                    yeni_kilit = simdi + timedelta(minutes=self.ayarlar.kilit_dakika)
                    sayi = 0
                repo.basarisiz_giris_kaydet(kullanici.id, sayi, yeni_kilit)
                hata = KimlikDogrulamaHatasi(
                    f"Çok fazla hatalı deneme. Hesap {self.ayarlar.kilit_dakika} dakika kilitlendi."
                    if yeni_kilit else GENEL_GIRIS_HATASI)
                hata_firlat = hata
            elif not kullanici.eposta_dogrulandi:
                # Yalnızca şifre doğruysa söylenir: hesabın varlığı şifresiz öğrenilemez
                hata_firlat = EpostaDogrulanmamisHatasi(
                    "E-posta adresiniz henüz doğrulanmadı. Adresinize gönderilen kodu girin.", kullanici.eposta)
            else:
                hata_firlat = None
                repo.basarili_giris_kaydet(kullanici.id, simdi)
                if yeniden_hashlenmeli(kullanici.parola_hash, self.ayarlar.parola_iterasyon):
                    # Düz parola yalnızca şu an elimizde: zayıf (az turlu) hash'i güncel tura yükselt
                    repo.parola_guncelle(kullanici.id, parola_hashle(parola, self.ayarlar.parola_iterasyon))
                token = token_uret()
                OturumRepository(bag).suresi_dolanlari_sil(simdi)
                OturumRepository(bag).ekle(token_ozeti(token), kullanici.id, simdi,
                                           simdi + timedelta(hours=self.ayarlar.oturum_mutlak_saat))
        # Sayaç güncellemesi COMMIT edildikten sonra hata fırlatılır (yoksa ROLLBACK ile kaybolurdu)
        if hata_firlat:
            raise hata_firlat
        return token, kullanici

    def dogrula(self, token: str | None) -> Kullanici:
        """Token'ı doğrular; boşta kalma ve mutlak süre aşımını kontrol eder."""
        if not token:
            raise KimlikDogrulamaHatasi("Oturum bulunamadı. Lütfen giriş yapın.")
        simdi = self.saat()
        ozet = token_ozeti(token)
        with self.db.islem() as bag:
            orepo = OturumRepository(bag)
            oturum = orepo.getir(ozet)
            gecersiz = None
            if oturum is None:
                gecersiz = "Oturum geçersiz. Lütfen tekrar giriş yapın."
            elif dt_oku(oturum["bitis"]) <= simdi:
                gecersiz = "Oturum süresi doldu. Lütfen tekrar giriş yapın."
            elif dt_oku(oturum["son_etkinlik"]) + timedelta(minutes=self.ayarlar.oturum_bosta_dakika) <= simdi:
                gecersiz = "Uzun süre işlem yapılmadığı için oturum kapandı."
            if gecersiz:
                if oturum is not None:
                    orepo.sil(ozet)
                kullanici = None
            else:
                orepo.etkinlik_guncelle(ozet, simdi)
                kullanici = KullaniciRepository(bag).getir(oturum["kullanici_id"])
        if gecersiz:
            raise KimlikDogrulamaHatasi(gecersiz)
        if kullanici is None or not kullanici.aktif:
            raise KimlikDogrulamaHatasi("Hesap bulunamadı ya da pasif.")
        return kullanici

    def cikis(self, token: str | None) -> None:
        if token:
            with self.db.islem() as bag:
                OturumRepository(bag).sil(token_ozeti(token))

    @yetki(Rol.HASTA)
    def sehir_sec(self, aktor: Kullanici, sehir_id: int | None) -> None:
        """Hastanın varsayılan ili (randevu ekranı ve 'en erken boş saat' bu ile göre çalışır)."""
        with self.db.islem() as bag:
            if sehir_id and not SehirRepository(bag).var_mi(sehir_id):
                raise DogrulamaHatasi("Geçersiz il.")
            KullaniciRepository(bag).hasta_sehri_guncelle(aktor.hasta_id, sehir_id or None)

    def parola_degistir(self, token: str, eski: str, yeni: str, yeni_tekrar: str | None = None) -> str:
        """Parola değişince tüm oturumlar kapatılır, yeni token döner."""
        aktor = self.dogrula(token)
        if not parola_dogrula(eski, aktor.parola_hash):
            raise KimlikDogrulamaHatasi("Mevcut şifre hatalı.")
        d.parola_politikasi(yeni)
        if yeni_tekrar is not None and yeni != yeni_tekrar:
            raise DogrulamaHatasi("Yeni şifreler eşleşmiyor.")
        if parola_dogrula(yeni, aktor.parola_hash):
            raise DogrulamaHatasi("Yeni şifre mevcut şifreyle aynı olamaz.")
        simdi = self.saat()
        yeni_token = token_uret()
        with self.db.islem() as bag:
            KullaniciRepository(bag).parola_guncelle(aktor.id, parola_hashle(yeni, self.ayarlar.parola_iterasyon))
            orepo = OturumRepository(bag)
            orepo.kullanici_oturumlarini_sil(aktor.id)
            orepo.ekle(token_ozeti(yeni_token), aktor.id, simdi,
                       simdi + timedelta(hours=self.ayarlar.oturum_mutlak_saat))
        return yeni_token
