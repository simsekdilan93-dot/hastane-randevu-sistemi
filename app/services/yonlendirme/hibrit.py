"""Hibrit yönlendirici: önce yapay zekâ, olmazsa kural tabanlı.

Karar tablosu:
  - Yapay zekâ hata verdi / çıktısı geçersiz     -> kural sonucu + "yapay zekâ kullanılamadı" notu
  - Yapay zekâ BELIRSIZ ya da güven < eşik        -> kural sonucu + "yapay zekâ emin değil" notu
  - Yapay zekâ geçerli ve emin                    -> yapay zekâ sonucu (kural önerisi alternatif olarak)
  - Acil uyarısı: kural VEYA yapay zekâ acil derse acil (güvenlik için bayraklar birleştirilir)
"""
from __future__ import annotations

from dataclasses import replace

from app.core.hatalar import DisServisHatasi
from app.models import YonlendirmeSonucu
from app.services.yonlendirme.kural import KuralTabanliYonlendirici
from app.services.yonlendirme.temel import YonlendirmeBaglami, YonlendirmeGirdisi, Yonlendirici
from app.services.yonlendirme.yapay_zeka import AiCiktiHatasi, YapayZekaYonlendirici


class HibritYonlendirici(Yonlendirici):
    ad = "hibrit"

    def __init__(self, ai: YapayZekaYonlendirici, kural: KuralTabanliYonlendirici | None = None,
                 min_guven: float = 0.5):
        self.ai = ai
        self.kural = kural or KuralTabanliYonlendirici()
        self.min_guven = min_guven

    def yonlendir(self, girdi: YonlendirmeGirdisi, baglam: YonlendirmeBaglami) -> YonlendirmeSonucu:
        kural_sonucu = self.kural.yonlendir(girdi, baglam)
        try:
            ai_sonucu = self.ai.yonlendir(girdi, baglam)
        except (DisServisHatasi, AiCiktiHatasi) as e:
            return replace(kural_sonucu, uyari_notu=f"Yapay zekâ kullanılamadı ({e}); kural tabanlı öneri gösteriliyor.")

        acil = kural_sonucu.acil_uyari or ai_sonucu.acil_uyari
        if ai_sonucu.bolum_id is None or ai_sonucu.guven < self.min_guven:
            return replace(kural_sonucu, acil_uyari=acil,
                           uyari_notu=f"Yapay zekâ emin olamadı (güven {ai_sonucu.guven:.0%}): "
                                      f"{ai_sonucu.gerekce} Kural tabanlı öneri gösteriliyor.")
        alternatifler = []
        if kural_sonucu.bolum_id and kural_sonucu.bolum_id != ai_sonucu.bolum_id:
            alternatifler.append((f"{kural_sonucu.bolum_adi} (kural tabanlı öneri)", kural_sonucu.guven))
        return replace(ai_sonucu, acil_uyari=acil, eslesen_belirtiler=kural_sonucu.eslesen_belirtiler,
                       alternatifler=alternatifler)
