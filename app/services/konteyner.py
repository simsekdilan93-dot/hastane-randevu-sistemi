"""Bileşim kökü (composition root).

Tüm servisler tek yerde oluşturulur ve birbirine bağlanır (bağımlılık enjeksiyonu).
Arayüz yalnızca bu nesneyi kullanır; testler aynı sınıfı bellek içi veritabanı
ve sahte sağlayıcılarla kurar.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Callable

from app.config import Ayarlar
from app.core.hatalar import DisServisHatasi
from app.data.migrator import Migrator
from app.data.veritabani import Veritabani
from app.integrations.bildirim_saglayicilar import BildirimSaglayici, saglayici_olustur
from app.integrations.llm_istemci import AnthropicIstemcisi, LLMIstemcisi
from app.services.parola_sifirlama import ParolaSifirlamaServisi
from app.services.eposta_dogrulama import EpostaDogrulamaServisi
from app.services.bekleme_servisi import BeklemeListesiServisi
from app.services.kvkk_servisi import KvkkServisi
from app.services.personel_yonetimi import PersonelYonetimServisi
from app.services.auth_servisi import AuthServisi
from app.services.belirti_servisi import BelirtiServisi
from app.services.bildirim_servisi import BildirimServisi, BildirimZamanlayici
from app.services.gecmis_servisi import GecmisServisi
from app.services.istatistik_servisi import IstatistikServisi
from app.services.randevu_servisi import RandevuServisi
from app.services.yonlendirme import HibritYonlendirici, KuralTabanliYonlendirici, YapayZekaYonlendirici

log = logging.getLogger("hrys")


class Konteyner:
    def __init__(self, ayarlar: Ayarlar | None = None, *, db: Veritabani | None = None,
                 saglayici: BildirimSaglayici | None = None, llm: LLMIstemcisi | None = None,
                 saat: Callable[[], datetime] = datetime.now):
        self.ayarlar = ayarlar or Ayarlar.ortamdan()
        self.db = db or Veritabani(self.ayarlar.veritabani_yolu)
        self.uygulanan_migrationlar = Migrator(self.db).guncelle()

        self.auth = AuthServisi(self.db, self.ayarlar, saat)
        self.randevu = RandevuServisi(self.db, self.ayarlar, saat)
        self.bildirim = BildirimServisi(self.db, self.ayarlar,
                                        saglayici or saglayici_olustur(self.ayarlar.bildirim_kanali), saat)
        self.randevu.dinleyici_ekle(self.bildirim)   # gözlemci kaydı: modül entegrasyonu
        self.zamanlayici = BildirimZamanlayici(self.bildirim)
        self.sifirlama = ParolaSifirlamaServisi(self.db, self.ayarlar, self.bildirim.saglayici, saat)
        self.eposta_dogrulama = EpostaDogrulamaServisi(self.db, self.ayarlar, self.bildirim.saglayici, saat)
        self.bekleme = BeklemeListesiServisi(self.db, self.bildirim.saglayici, saat)
        self.randevu.dinleyici_ekle(self.bekleme)   # iptal/taşıma -> bekleme listesi
        self.zamanlayici.ek_isler.append(self.bekleme.bildirimleri_gonder)
        self.kvkk = KvkkServisi(self.db, self.ayarlar, self.randevu, saat)
        self.personel_yonetimi = PersonelYonetimServisi(self.db, self.ayarlar, saat)

        kural = KuralTabanliYonlendirici()
        hibrit = None
        if self.ayarlar.ai_etkin:
            try:
                if llm is None and not AnthropicIstemcisi.kimlik_bilgisi_var_mi():
                    raise DisServisHatasi("kimlik bilgisi yok (ANTHROPIC_API_KEY ya da `ant auth login`)",
                                         tekrar_denenebilir=False)
                istemci = llm or AnthropicIstemcisi(self.ayarlar.ai_model)
                hibrit = HibritYonlendirici(YapayZekaYonlendirici(istemci), kural, self.ayarlar.ai_min_guven)
            except DisServisHatasi as e:
                log.warning("Yapay zekâ yönlendirme kapalı: %s", e.mesaj)
        self.belirti = BelirtiServisi(self.db, kural, hibrit, saat)
        self.gecmis = GecmisServisi(self.db)
        self.istatistik = IstatistikServisi(self.db, saat)

    def kapat(self) -> None:
        self.zamanlayici.durdur()
        self.db.kapat()
