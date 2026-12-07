"""Belirti Girişi ve Temel Yönlendirme servisi (Çekirdek Modül B + Hafta 10 entegrasyonu).

İş kuralları:
  B1  Serbest metin ya da en az bir seçili belirti zorunludur.
  B2  Serbest metin en fazla 1000 karakter; şiddet 1-10; süre 0-3650 gün.
  B3  Yalnızca hasta kendi adına belirti kaydı oluşturabilir.
  B4  Her değerlendirme (öneri + gerekçe + yöntem + güven) geçmiş için saklanır.
  B5  Sonuçla birlikte her zaman "tanı değildir" bilgilendirmesi gösterilir.
"""
from __future__ import annotations

from datetime import datetime
from typing import Callable

from app.core import dogrulama as d
from app.core.hatalar import DogrulamaHatasi
from app.data.repositories import (AiGunluguRepository, BelirtiKaydiRepository, BelirtiRepository,
                                   BolumRepository)
from app.data.veritabani import Veritabani
from app.models import Belirti, BelirtiKaydi, Hasta, Rol, YonlendirmeSonucu
from app.services.yetki import yetki
from app.services.yonlendirme import (HibritYonlendirici, KuralTabanliYonlendirici, YonlendirmeBaglami,
                                      YonlendirmeGirdisi, Yonlendirici)


class BelirtiServisi:
    def __init__(self, db: Veritabani, kural: KuralTabanliYonlendirici | None = None,
                 ai_yonlendirici: HibritYonlendirici | None = None,
                 saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.saat = saat  # kayıt zamanı da enjekte edilen saatten gelir (randevularla tutarlı, test edilebilir)
        self.kural = kural or KuralTabanliYonlendirici()
        self.ai_yonlendirici = ai_yonlendirici  # None ise yapay zekâ kapalı

    @property
    def ai_kullanilabilir(self) -> bool:
        return self.ai_yonlendirici is not None

    def belirtiler(self) -> list[Belirti]:
        with self.db.islem(yazma=False) as bag:
            return BelirtiRepository(bag).tumu()

    def _baglam(self, bag) -> YonlendirmeBaglami:
        brepo = BelirtiRepository(bag)
        return YonlendirmeBaglami(bolumler=BolumRepository(bag).aktifler(), belirtiler=brepo.tumu(),
                                  kurallar=brepo.kurallar())

    @yetki(Rol.HASTA)
    def degerlendir(self, aktor: Hasta, *, metin: str = "", secili_belirti_idleri: list[int] | None = None,
                    siddet: int = 5, sure_gun: int = 1, yapay_zeka: bool = False
                    ) -> tuple[BelirtiKaydi, YonlendirmeSonucu]:
        metin = (metin or "").strip()
        secili = list(dict.fromkeys(secili_belirti_idleri or []))
        if not metin and not secili:                                               # B1
            raise DogrulamaHatasi("Şikâyetinizi yazın ya da listeden en az bir belirti seçin.")
        if len(metin) > 1000:                                                      # B2
            raise DogrulamaHatasi("Açıklama en fazla 1000 karakter olabilir.")
        d.aralik(siddet, 1, 10, "Şiddet")
        d.aralik(sure_gun, 0, 3650, "Süre (gün)")

        girdi = YonlendirmeGirdisi(metin=metin, secili_belirti_idleri=secili, siddet=siddet,
                                   sure_gun=sure_gun, yas=aktor.yas)
        with self.db.islem(yazma=False) as bag:
            baglam = self._baglam(bag)
            gecerli_idler = {b.id for b in baglam.belirtiler}
        if not set(secili) <= gecerli_idler:
            raise DogrulamaHatasi("Geçersiz belirti seçimi.")

        # LLM çağrısı transaction DIŞINDA yapılır: ağ beklerken veritabanı kilitli kalmasın
        yonlendirici: Yonlendirici = self.ai_yonlendirici if (yapay_zeka and self.ai_yonlendirici) else self.kural
        sonuc = yonlendirici.yonlendir(girdi, baglam)

        kayit = BelirtiKaydi(hasta_id=aktor.hasta_id, serbest_metin=metin, siddet=siddet, sure_gun=sure_gun,
                             secili_belirti_idleri=secili, onerilen_bolum_id=sonuc.bolum_id,
                             yontem=sonuc.yontem.value, guven=sonuc.guven,
                             gerekce=sonuc.gerekce + (f" [{sonuc.uyari_notu}]" if sonuc.uyari_notu else ""),
                             acil_uyari=sonuc.acil_uyari, olusturma=self.saat())
        with self.db.islem() as bag:                                               # B4
            BelirtiKaydiRepository(bag).ekle(kayit)
            ai_kaydi = self.ai_yonlendirici.ai.son_kayit if yonlendirici is self.ai_yonlendirici else None
            if ai_kaydi:
                AiGunluguRepository(bag).ekle(belirti_kaydi_id=kayit.id, **ai_kaydi.__dict__)
                self.ai_yonlendirici.ai.son_kayit = None
            kayit = BelirtiKaydiRepository(bag).getir(kayit.id)
        return kayit, sonuc

    @yetki(Rol.HASTA)
    def kayitlarim(self, aktor: Hasta) -> list[BelirtiKaydi]:
        with self.db.islem(yazma=False) as bag:
            return BelirtiKaydiRepository(bag).hastanin(aktor.hasta_id)
