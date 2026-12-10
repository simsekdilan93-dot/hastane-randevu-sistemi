"""Kayıt sonrası e-posta doğrulama (sürüm 1.2).

Neden: Kayıtta adres yanlış yazılırsa (ör. "ali.@gmail.com") hesap açılıyor ama şifre yenileme
kodu hiçbir zaman sahibine ulaşmıyordu (Hata #14). Artık yeni hasta hesabı, adrese gönderilen
6 haneli kod girilene kadar giriş yapamaz.

Kurallar (şifremi unuttum ile aynı güvenlik ayarları):
  E1  Kod kriptografik rastgele 6 hanedir; yalnızca SHA-256 özeti saklanır.
  E2  Kod `sifirlama_kod_dakika` dakika geçerlidir; yeni kod istenince eskisi geçersizleşir.
  E3  Bir koda en fazla `sifirlama_max_deneme` hatalı deneme; yeni kod için `sifirlama_bekleme_sn` bekleme.
  E4  "Doğrulanmamış hesap var mı?" yanıttan anlaşılmaz: yeniden gönderimde her zaman aynı mesaj döner.
  E5  Doğrulanmamış bir hesap 24 saat içinde doğrulanmazsa aynı adresle yeniden kayıt olunabilir
      (adres yanlışlıkla başkası tarafından yazıldıysa gerçek sahibi kilitli kalmasın).
"""
from __future__ import annotations

import hmac
import logging
import secrets
from datetime import datetime, timedelta
from typing import Callable

from app.config import Ayarlar
from app.core import dogrulama as d
from app.core.guvenlik import token_ozeti
from app.core.hatalar import DisServisHatasi, DogrulamaHatasi, IsKuraliHatasi
from app.data.repositories import KullaniciRepository
from app.data.repositories.dogrulama_repo import EpostaDogrulamaRepository
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import BildirimSaglayici
from app.services.parola_sifirlama import KodGonderimSonucu

log = logging.getLogger("hrys.dogrulama")

GONDERIM_MESAJI = ("Doğrulama kodu {eposta} adresine gönderildi. Kod {dakika} dakika geçerlidir. "
                   "Gelen kutunuzda yoksa istenmeyen (spam) klasörüne bakın.")
GECERSIZ_KOD = "Kod hatalı ya da süresi dolmuş. Gerekirse yeni kod isteyin."
YENIDEN_KAYIT_SAAT = 24


def _ozet(kullanici_id: int, kod: str) -> str:
    return token_ozeti(f"dogrulama:{kullanici_id}:{kod}")


class EpostaDogrulamaServisi:
    def __init__(self, db: Veritabani, ayarlar: Ayarlar, saglayici: BildirimSaglayici,
                 saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.ayarlar = ayarlar
        self.saglayici = saglayici
        self.saat = saat

    @property
    def demo_modu(self) -> bool:
        return self.saglayici.kanal == "konsol"

    def yeniden_kayit_olabilir_mi(self, bag, kullanici_id: int) -> bool:
        """E5: Son kod isteğinden bu yana 24 saat geçtiyse doğrulanmamış hesap yeni kayda yer açar."""
        son = EpostaDogrulamaRepository(bag).son_istek_zamani(kullanici_id)
        return son is None or self.saat() - son >= timedelta(hours=YENIDEN_KAYIT_SAAT)

    def kod_gonder(self, eposta: str) -> KodGonderimSonucu:
        eposta = d.eposta(eposta)
        simdi = self.saat()
        kod = None
        with self.db.islem() as bag:
            kullanici = KullaniciRepository(bag).eposta_ile(eposta)
            if kullanici is not None and not kullanici.eposta_dogrulandi:
                repo = EpostaDogrulamaRepository(bag)
                son = repo.son_istek_zamani(kullanici.id)
                if son and simdi - son < timedelta(seconds=self.ayarlar.sifirlama_bekleme_sn):        # E3
                    kalan = self.ayarlar.sifirlama_bekleme_sn - int((simdi - son).total_seconds())
                    raise IsKuraliHatasi(f"Yeni kod istemek için {kalan} saniye bekleyin.")
                kod = f"{secrets.randbelow(10**6):06d}"                                              # E1
                repo.ekle(kullanici.id, _ozet(kullanici.id, kod), simdi,
                          simdi + timedelta(minutes=self.ayarlar.sifirlama_kod_dakika))              # E2
        if kod:
            try:
                self.saglayici.gonder(eposta, "HRYS e-posta doğrulama kodu",
                                      f"HRYS hesabınızı doğrulama kodunuz: {kod}. "
                                      f"{self.ayarlar.sifirlama_kod_dakika} dakika geçerlidir.")
            except DisServisHatasi as e:
                log.error("Doğrulama kodu gönderilemedi: %s", e.mesaj)
        # E4: hesap yoksa ya da zaten doğrulanmışsa da aynı mesaj döner
        return KodGonderimSonucu(GONDERIM_MESAJI.format(eposta=eposta, dakika=self.ayarlar.sifirlama_kod_dakika),
                                 kod if self.demo_modu else None)

    def dogrula(self, eposta: str, kod: str) -> None:
        eposta = d.eposta(eposta)
        kod = (kod or "").strip()
        simdi = self.saat()
        hata: Exception | None = None
        with self.db.islem() as bag:
            krepo = KullaniciRepository(bag)
            kullanici = krepo.eposta_ile(eposta)
            if kullanici is not None and kullanici.eposta_dogrulandi:
                return                                         # zaten doğrulanmış: yapılacak bir şey yok
            repo = EpostaDogrulamaRepository(bag)
            kayit = repo.gecerli(kullanici.id, simdi) if kullanici else None
            if kayit is None:
                hata = DogrulamaHatasi(GECERSIZ_KOD)
            elif kayit["deneme"] >= self.ayarlar.sifirlama_max_deneme:                           # E3
                hata = DogrulamaHatasi("Çok fazla hatalı deneme. Lütfen yeni kod isteyin.")
            elif not hmac.compare_digest(kayit["kod_ozeti"], _ozet(kullanici.id, kod)):
                repo.deneme_artir(kayit["id"])
                hata = DogrulamaHatasi(GECERSIZ_KOD)
            else:
                krepo.eposta_dogrulandi_isaretle(kullanici.id)
                repo.kullanildi_isaretle(kullanici.id)
        # Deneme sayacı COMMIT edildikten sonra hata fırlatılır
        if hata:
            raise hata
