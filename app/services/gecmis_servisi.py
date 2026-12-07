"""Hasta Geçmişi Modülü (Hafta 11).

Randevular, durum değişiklikleri ve belirti yönlendirmeleri tek bir zaman
çizelgesinde birleştirilir.

Erişim kuralları (en az yetki ilkesi):
  G1  Hasta yalnızca KENDİ geçmişini görür.
  G2  Personel yalnızca kendi bölümünde randevusu olmuş hastaların geçmişini görür ve bu
      geçmişin de yalnızca kendi bölümüyle ilgili kısmını (bölümündeki randevular, bölümüne
      yönlendirilen ya da bölümündeki bir randevuya bağlı belirti kayıtları) görür.
  G3  Yönetici tüm geçmişi görür.
Filtreler: tarih aralığı, kayıt türü (randevu / yönlendirme), randevu durumu, bölüm.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from app.core.hatalar import BulunamadiHatasi, DogrulamaHatasi, YetkisizErisimHatasi
from app.data.repositories import BelirtiKaydiRepository, KullaniciRepository, RandevuRepository
from app.data.veritabani import Veritabani
from app.models import Hasta, Kullanici, Personel, RandevuDurumu, Rol
from app.services.yetki import rol_kontrol, yetki


@dataclass
class GecmisFiltresi:
    bas: date | None = None
    bit: date | None = None
    tur: str | None = None            # None | 'randevu' | 'yonlendirme'
    durum: str | None = None          # randevu durumu
    bolum_id: int | None = None

    def dogrula(self) -> None:
        if self.bas and self.bit and self.bas > self.bit:
            raise DogrulamaHatasi("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
        if self.tur not in (None, "randevu", "yonlendirme"):
            raise DogrulamaHatasi("Geçersiz kayıt türü.")
        if self.durum and self.durum not in {d.value for d in RandevuDurumu}:
            raise DogrulamaHatasi("Geçersiz randevu durumu.")


@dataclass
class GecmisOgesi:
    zaman: datetime
    tur: str                 # 'randevu' | 'yonlendirme'
    baslik: str
    detay: str
    bolum_adi: str | None = None
    durum: str | None = None
    kaynak_id: int | None = None
    alt_satirlar: list[str] = field(default_factory=list)


@dataclass
class GecmisOzeti:
    toplam_randevu: int = 0
    tamamlanan: int = 0
    iptal: int = 0
    gelmedi: int = 0
    yonlendirme: int = 0
    acil_uyari: int = 0


class GecmisServisi:
    def __init__(self, db: Veritabani):
        self.db = db

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def hasta_listesi(self, aktor: Kullanici, arama: str = "") -> list[Hasta]:
        with self.db.islem(yazma=False) as bag:
            hastalar = KullaniciRepository(bag).hasta_ara(arama.strip(), limit=200)
            if isinstance(aktor, Personel):                                        # G2
                izinli = {r[0] for r in bag.execute(
                    "SELECT DISTINCT hasta_id FROM randevu WHERE bolum_id = ?", (aktor.bolum_id,))}
                hastalar = [h for h in hastalar if h.hasta_id in izinli]
            return hastalar

    def _hedef_hasta(self, bag, aktor: Kullanici, hasta_id: int | None) -> int:
        if isinstance(aktor, Hasta):                                               # G1
            if hasta_id not in (None, aktor.hasta_id):
                raise YetkisizErisimHatasi("Yalnızca kendi geçmişinizi görüntüleyebilirsiniz.")
            return aktor.hasta_id
        if hasta_id is None:
            raise DogrulamaHatasi("Hasta seçin.")
        if KullaniciRepository(bag).hasta_profili(hasta_id) is None:
            raise BulunamadiHatasi("Hasta bulunamadı.")
        if isinstance(aktor, Personel):                                            # G2
            var = bag.execute("SELECT 1 FROM randevu WHERE hasta_id = ? AND bolum_id = ? LIMIT 1",
                              (hasta_id, aktor.bolum_id)).fetchone()
            if not var:
                raise YetkisizErisimHatasi("Bu hastanın bölümünüzde kaydı yok; geçmişini göremezsiniz.")
        return hasta_id

    def gecmis(self, aktor: Kullanici, hasta_id: int | None = None,
               filtre: GecmisFiltresi | None = None) -> tuple[list[GecmisOgesi], GecmisOzeti]:
        rol_kontrol(aktor)
        filtre = filtre or GecmisFiltresi()
        filtre.dogrula()
        bolum_kisiti = aktor.bolum_id if isinstance(aktor, Personel) else None
        bolum_id = bolum_kisiti or filtre.bolum_id
        if bolum_kisiti and filtre.bolum_id and filtre.bolum_id != bolum_kisiti:
            raise YetkisizErisimHatasi("Yalnızca kendi bölümünüzün kayıtlarını filtreleyebilirsiniz.")

        ogeler: list[GecmisOgesi] = []
        with self.db.islem(yazma=False) as bag:
            hid = self._hedef_hasta(bag, aktor, hasta_id)
            rrepo = RandevuRepository(bag)
            randevular = rrepo.filtrele(hasta_id=hid, bolum_id=bolum_id, bas=filtre.bas, bit=filtre.bit,
                                        durumlar=[filtre.durum] if filtre.durum else None)
            kayitlar = BelirtiKaydiRepository(bag).hastanin(hid, filtre.bas, filtre.bit)

            if filtre.tur in (None, "randevu"):
                for r in randevular:
                    gecmis = rrepo.durum_gecmisi(r.id)
                    alt = [f"{g.zaman:%d.%m.%Y %H:%M}  {(g.eski_durum or '-')} → {g.yeni_durum}"
                           + (f"  ({g.aciklama})" if g.aciklama else "") for g in gecmis]
                    detay = f"{r.personel_adi}"
                    if r.iptal_nedeni:
                        detay += f" · İptal nedeni: {r.iptal_nedeni}"
                    if r.notlar and not isinstance(aktor, Hasta):
                        detay += f" · Not: {r.notlar}"
                    ogeler.append(GecmisOgesi(zaman=r.baslangic, tur="randevu", baslik=f"Randevu — {r.bolum_adi}",
                                              detay=detay, bolum_adi=r.bolum_adi, durum=r.durum.value,
                                              kaynak_id=r.id, alt_satirlar=alt))

            if filtre.tur in (None, "yonlendirme") and not filtre.durum:
                bagli_kayitlar = {r.belirti_kaydi_id for r in randevular if r.belirti_kaydi_id}
                for k in kayitlar:
                    if bolum_id and k.onerilen_bolum_id != bolum_id and k.id not in bagli_kayitlar:
                        continue  # G2 / bölüm filtresi
                    belirtiler = ", ".join(k.belirti_adlari) or "-"
                    ogeler.append(GecmisOgesi(
                        zaman=k.olusturma, tur="yonlendirme",
                        baslik=f"Belirti yönlendirmesi → {k.onerilen_bolum_adi or 'Belirsiz'}",
                        detay=f"Şikâyet: {k.serbest_metin or '-'} · Belirtiler: {belirtiler} · "
                              f"Şiddet {k.siddet}/10 · {k.sure_gun} gün · "
                              f"{'Yapay zekâ' if k.yontem == 'yapay_zeka' else 'Kural'} (güven %{k.guven * 100:.0f})",
                        bolum_adi=k.onerilen_bolum_adi, durum="acil" if k.acil_uyari else None, kaynak_id=k.id,
                        alt_satirlar=[f"Gerekçe: {k.gerekce}"]))

        ogeler.sort(key=lambda o: o.zaman, reverse=True)
        ozet = GecmisOzeti(
            toplam_randevu=sum(1 for o in ogeler if o.tur == "randevu"),
            tamamlanan=sum(1 for o in ogeler if o.durum == "tamamlandi"),
            iptal=sum(1 for o in ogeler if o.durum == "iptal"),
            gelmedi=sum(1 for o in ogeler if o.durum == "gelmedi"),
            yonlendirme=sum(1 for o in ogeler if o.tur == "yonlendirme"),
            acil_uyari=sum(1 for o in ogeler if o.durum == "acil"))
        return ogeler, ozet
