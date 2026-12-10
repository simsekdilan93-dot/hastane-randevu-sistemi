"""Şifremi unuttum: e-posta/SMS ile tek kullanımlık kod ve yeni şifre.

Kurallar (OWASP Forgot Password Cheat Sheet'e göre):
  S1  Yanıt, e-postanın kayıtlı olup olmadığını belli etmez (aynı mesaj; kayıtsız adres için de
      kod üretilir ama o kod hiçbir şifreyi değiştiremez).
  S2  Kod 6 hanelidir, kriptografik rastgele üretilir, yalnızca SHA-256 özeti saklanır.
  S3  Kod `sifirlama_kod_dakika` sonra geçersiz olur; yeni kod istenince eskisi geçersizleşir.
  S4  Bir koda en fazla `sifirlama_max_deneme` hatalı deneme yapılabilir (6 hane kaba kuvvetle
      denenemesin diye); aynı adrese `sifirlama_bekleme_sn` içinde ikinci kod gönderilmez.
  S5  Şifre yenilenince tüm oturumlar kapanır ve varsa hesap kilidi kalkar.
"""
from __future__ import annotations

import hmac
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

from app.config import Ayarlar
from app.core import dogrulama as d
from app.core.guvenlik import parola_hashle, token_ozeti
from app.core.hatalar import DisServisHatasi, DogrulamaHatasi, IsKuraliHatasi
from app.data.repositories import KullaniciRepository, OturumRepository
from app.data.repositories.sifirlama_repo import ParolaSifirlamaRepository
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import BildirimSaglayici

log = logging.getLogger("hrys.sifirlama")

GENEL_GONDERIM_MESAJI = ("Bu e-posta adresiyle kayıtlı bir hesap varsa doğrulama kodu gönderildi. "
                         "Kod {dakika} dakika geçerlidir.")
# Hesabın varlığını belli etmeden (S1) en sık nedeni hatırlatır: adresteki yazım hatası
GECERSIZ_KOD = ("Kod hatalı ya da süresi dolmuş. E-posta adresini kayıt olurken yazdığınız gibi girdiğinizden "
                "emin olun; gerekirse yeni kod isteyin.")


@dataclass
class KodGonderimSonucu:
    mesaj: str
    # Yalnızca 'konsol' (demo) kanalında dolu: bildirim gerçekten gönderilmediği için kod ekranda
    # gösterilir. Kayıtsız adreslerde de (geçersiz) bir kod döner; demo modunda bile S1 korunur.
    demo_kodu: str | None = None


def _kod_ozeti(eposta: str, kod: str) -> str:
    return token_ozeti(f"{eposta}:{kod}")


class ParolaSifirlamaServisi:
    def __init__(self, db: Veritabani, ayarlar: Ayarlar, saglayici: BildirimSaglayici,
                 saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.saglayici = saglayici
        self.saat = saat

    @property
    def demo_modu(self) -> bool:
        return self.saglayici.kanal == "konsol"

    def kod_gonder(self, eposta: str) -> KodGonderimSonucu:
        eposta = d.eposta(eposta)
        simdi = self.saat()
        with self.db.islem() as bag:
            repo = ParolaSifirlamaRepository(bag)
            son = repo.son_istek_zamani(eposta)
            if son and simdi - son < timedelta(seconds=self.ayarlar.sifirlama_bekleme_sn):   # S4
                kalan = self.ayarlar.sifirlama_bekleme_sn - int((simdi - son).total_seconds())
                raise IsKuraliHatasi(f"Yeni kod istemek için {kalan} saniye bekleyin.")
            kullanici = KullaniciRepository(bag).eposta_ile(eposta)
            if kullanici is not None and not kullanici.aktif:
                kullanici = None
            kod = f"{secrets.randbelow(10**6):06d}"                                              # S2
            repo.ekle(eposta, kullanici.id if kullanici else None, _kod_ozeti(eposta, kod), simdi,
                      simdi + timedelta(minutes=self.ayarlar.sifirlama_kod_dakika))              # S3

        if kullanici is not None:
            alici = kullanici.telefon if self.saglayici.kanal == "sms" else kullanici.eposta
            if alici:
                try:
                    self.saglayici.gonder(alici, "HRYS şifre yenileme kodu",
                                          f"Şifre yenileme kodunuz: {kod}. {self.ayarlar.sifirlama_kod_dakika} "
                                          "dakika geçerlidir. Bu isteği siz yapmadıysanız dikkate almayın.")
                except DisServisHatasi as e:
                    # Kullanıcıya farklı bir mesaj göstermek hesabın varlığını belli ederdi (S1)
                    log.error("Şifre yenileme kodu gönderilemedi: %s", e.mesaj)
            else:
                log.warning("Şifre yenileme: kullanıcı %s için %s alıcısı yok", kullanici.id, self.saglayici.kanal)
        return KodGonderimSonucu(GENEL_GONDERIM_MESAJI.format(dakika=self.ayarlar.sifirlama_kod_dakika),
                                 kod if self.demo_modu else None)

    def sifirla(self, eposta: str, kod: str, yeni: str, yeni_tekrar: str) -> None:
        eposta = d.eposta(eposta)
        kod = (kod or "").strip()
        # Önce yeni şifre denetlenir: yazım hatası yüzünden deneme hakkı harcanmasın
        d.parola_politikasi(yeni)
        if yeni != yeni_tekrar:
            raise DogrulamaHatasi("Şifreler eşleşmiyor.")
        simdi = self.saat()
        hata: Exception | None = None
        with self.db.islem() as bag:
            repo = ParolaSifirlamaRepository(bag)
            kayit = repo.gecerli(eposta, simdi)
            if kayit is None:
                hata = DogrulamaHatasi(GECERSIZ_KOD)
            elif kayit["deneme"] >= self.ayarlar.sifirlama_max_deneme:                           # S4
                hata = DogrulamaHatasi("Çok fazla hatalı deneme. Lütfen yeni kod isteyin.")
            elif not hmac.compare_digest(kayit["kod_ozeti"], _kod_ozeti(eposta, kod)):
                repo.deneme_artir(kayit["id"])
                hata = DogrulamaHatasi(GECERSIZ_KOD)
            elif kayit["kullanici_id"] is None:                                                   # S1
                hata = DogrulamaHatasi(GECERSIZ_KOD)
            else:
                krepo = KullaniciRepository(bag)
                krepo.parola_guncelle(kayit["kullanici_id"], parola_hashle(yeni, self.ayarlar.parola_iterasyon))
                krepo.basarisiz_giris_kaydet(kayit["kullanici_id"], 0, None)                     # S5
                # Kod e-postaya ulaştı: adresin sahibi olduğu kanıtlandı (doğrulanmamış hesap da açılır)
                krepo.eposta_dogrulandi_isaretle(kayit["kullanici_id"])
                OturumRepository(bag).kullanici_oturumlarini_sil(kayit["kullanici_id"])
                repo.kullanildi_isaretle(eposta)
        # Deneme sayacı COMMIT edildikten sonra hata fırlatılır (yoksa geri alınırdı)
        if hata:
            raise hata
