"""Randevu İstatistikleri ve Sıra Panosu (Hafta 12).

Metrikler ve formülleri:
  - Toplam randevu      : aralıktaki tüm randevular (iptaller dahil)
  - İptal oranı         : iptal / toplam
  - Gelmeme oranı       : gelmedi / (tamamlandi + gelmedi + geldi)  -> yalnızca sonuçlanmış randevular
  - Doluluk oranı       : iptal edilmemiş randevu / çalışma planından üretilebilecek slot sayısı
  - Saat/gün dağılımı   : iptal edilmemiş randevuların saat ve haftanın gününe göre sayısı
  - Güncellenmemiş      : saati geçmiş ama durumu hâlâ planlandı/onaylandı olan randevular
                          (eksik veri; oranları yanıltmaması için ayrıca gösterilir)
Sıra panosu: bugün, her doktor için 'geldi' durumundaki hastalar randevu saatine göre sıralanır;
tahmini bekleme = sıradaki konum x slot süresi.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable

from app.core.hatalar import DogrulamaHatasi
from app.data.repositories import CalismaPlaniRepository, KullaniciRepository, RandevuRepository
from app.data.repositories.istatistik_repo import IstatistikRepository
from app.data.veritabani import Veritabani
from app.models import Kullanici, Personel, Randevu, RandevuDurumu, Rol
from app.services.randevu_servisi import slotlari_uret
from app.services.yetki import yetki

GUN_ADLARI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def oran(pay: int, payda: int) -> float:
    """Sıfıra bölme hatasına karşı korumalı oran."""
    return round(pay / payda, 3) if payda else 0.0


@dataclass
class BolumIstatistigi:
    bolum_id: int
    bolum: str
    toplam: int
    dolu: int
    iptal: int
    gelmedi: int
    tamamlandi: int
    kapasite: int
    doluluk: float


@dataclass
class IstatistikRaporu:
    bas: date
    bit: date
    toplam: int
    durumlar: dict[str, int]
    iptal_orani: float
    gelmeme_orani: float
    doluluk: float
    guncellenmemis: int
    bolumler: list[BolumIstatistigi]
    saatler: dict[int, int]
    gunler: dict[str, int]
    trend: dict[str, int]


@dataclass
class DoktorSirasi:
    personel_id: int
    doktor: str
    bolum: str
    bekleyenler: list[tuple[Randevu, int]] = field(default_factory=list)  # (randevu, tahmini bekleme dk)
    sonraki: list[Randevu] = field(default_factory=list)
    tamamlanan: int = 0
    gelmedi: int = 0


class IstatistikServisi:
    def __init__(self, db: Veritabani, saat: Callable[[], datetime] = datetime.now):
        self.db = db
        self.saat = saat

    @staticmethod
    def _bolum_kisiti(aktor: Kullanici, bolum_id: int | None) -> int | None:
        return aktor.bolum_id if isinstance(aktor, Personel) else bolum_id

    def _kapasite(self, bag, bolum_id: int, bas: date, bit: date) -> int:
        """Çalışma planına göre aralıktaki toplam slot sayısı."""
        toplam = 0
        prepo = CalismaPlaniRepository(bag)
        for doktor in KullaniciRepository(bag).bolum_personeli(bolum_id):
            planlar = {p.haftanin_gunu: p for p in prepo.personel_plani(doktor.personel_id)}
            gun = bas
            while gun <= bit:
                if gun.weekday() in planlar:
                    toplam += len(slotlari_uret(planlar[gun.weekday()], gun))
                gun += timedelta(days=1)
        return toplam

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def rapor(self, aktor: Kullanici, bas: date, bit: date, bolum_id: int | None = None) -> IstatistikRaporu:
        if bas > bit:
            raise DogrulamaHatasi("Başlangıç tarihi bitişten sonra olamaz.")
        if (bit - bas).days > 366:
            raise DogrulamaHatasi("En fazla 1 yıllık aralık seçilebilir.")
        bolum_id = self._bolum_kisiti(aktor, bolum_id)
        with self.db.islem(yazma=False) as bag:
            repo = IstatistikRepository(bag)
            durumlar = repo.durum_dagilimi(bas, bit, bolum_id)
            bolumler = []
            for s in repo.bolum_bazinda(bas, bit, bolum_id):
                kapasite = self._kapasite(bag, s["bolum_id"], bas, bit)
                bolumler.append(BolumIstatistigi(
                    bolum_id=s["bolum_id"], bolum=s["bolum"], toplam=s["toplam"], dolu=s["dolu"] or 0,
                    iptal=s["iptal"] or 0, gelmedi=s["gelmedi"] or 0, tamamlandi=s["tamamlandi"] or 0,
                    kapasite=kapasite, doluluk=oran(s["dolu"] or 0, kapasite)))
            saatler = repo.saat_dagilimi(bas, bit, bolum_id)
            gunler = {GUN_ADLARI[g]: repo.gun_dagilimi(bas, bit, bolum_id).get(g, 0) for g in range(7)}
            trend = repo.gunluk_trend(bas, bit, bolum_id)
            guncellenmemis = repo.guncellenmemis_gecmis(self.saat().strftime("%Y-%m-%d %H:%M"), bas, bit, bolum_id)

        toplam = sum(durumlar.values())
        sonuclanan = durumlar.get("tamamlandi", 0) + durumlar.get("gelmedi", 0) + durumlar.get("geldi", 0)
        return IstatistikRaporu(
            bas=bas, bit=bit, toplam=toplam, durumlar=durumlar,
            iptal_orani=oran(durumlar.get("iptal", 0), toplam),
            gelmeme_orani=oran(durumlar.get("gelmedi", 0), sonuclanan),
            doluluk=oran(sum(b.dolu for b in bolumler), sum(b.kapasite for b in bolumler)),
            guncellenmemis=guncellenmemis, bolumler=bolumler, saatler=saatler, gunler=gunler, trend=trend)

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def sira_panosu(self, aktor: Kullanici, bolum_id: int | None = None, gun: date | None = None) -> list[DoktorSirasi]:
        gun = gun or self.saat().date()
        simdi = self.saat()
        bolum_id = self._bolum_kisiti(aktor, bolum_id)
        with self.db.islem(yazma=False) as bag:
            randevular = RandevuRepository(bag).filtrele(bolum_id=bolum_id, bas=gun, bit=gun)
            planlar = CalismaPlaniRepository(bag)
            siralar: dict[int, DoktorSirasi] = {}
            for r in randevular:
                s = siralar.setdefault(r.personel_id, DoktorSirasi(r.personel_id, r.personel_adi, r.bolum_adi))
                if r.durum is RandevuDurumu.GELDI:
                    s.bekleyenler.append((r, 0))
                elif r.durum in (RandevuDurumu.PLANLANDI, RandevuDurumu.ONAYLANDI) and r.bitis >= simdi:
                    s.sonraki.append(r)
                elif r.durum is RandevuDurumu.TAMAMLANDI:
                    s.tamamlanan += 1
                elif r.durum is RandevuDurumu.GELMEDI:
                    s.gelmedi += 1
            for s in siralar.values():
                plan = planlar.personel_gunu(s.personel_id, gun.weekday())
                slot_dk = plan.slot_dakika if plan else 15
                s.bekleyenler = [(r, i * slot_dk) for i, (r, _) in
                                 enumerate(sorted(s.bekleyenler, key=lambda x: x[0].baslangic))]
                s.sonraki = s.sonraki[:5]
        return sorted(siralar.values(), key=lambda s: (s.bolum, s.doktor))

    # ------------------------------------------------------------ dışa aktarma
    @staticmethod
    def _yaz(yol: Path, basliklar: list[str], satirlar: list[list]) -> Path:
        yol = Path(yol)
        yol.parent.mkdir(parents=True, exist_ok=True)
        # utf-8-sig: Excel Türkçe karakterleri doğru göstersin; ';' Türkçe Excel'in varsayılan ayıracı
        with yol.open("w", newline="", encoding="utf-8-sig") as f:
            yazici = csv.writer(f, delimiter=";")
            yazici.writerow(basliklar)
            yazici.writerows(satirlar)
        return yol

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def rapor_csv(self, aktor: Kullanici, rapor: IstatistikRaporu, yol: Path) -> Path:
        satirlar = [[b.bolum, b.toplam, b.dolu, b.iptal, b.gelmedi, b.tamamlandi, b.kapasite,
                     f"{b.doluluk:.1%}"] for b in rapor.bolumler]
        satirlar.append(["TOPLAM", rapor.toplam, sum(b.dolu for b in rapor.bolumler),
                         rapor.durumlar.get("iptal", 0), rapor.durumlar.get("gelmedi", 0),
                         rapor.durumlar.get("tamamlandi", 0), sum(b.kapasite for b in rapor.bolumler),
                         f"{rapor.doluluk:.1%}"])
        return self._yaz(yol, ["Bölüm", "Toplam", "Dolu", "İptal", "Gelmedi", "Tamamlandı", "Kapasite", "Doluluk"],
                         satirlar)

    @yetki(Rol.PERSONEL, Rol.YONETICI)
    def randevular_csv(self, aktor: Kullanici, bas: date, bit: date, yol: Path, bolum_id: int | None = None) -> Path:
        bolum_id = self._bolum_kisiti(aktor, bolum_id)
        with self.db.islem(yazma=False) as bag:
            randevular = RandevuRepository(bag).filtrele(bolum_id=bolum_id, bas=bas, bit=bit)
        satirlar = [[r.id, f"{r.baslangic:%Y-%m-%d}", f"{r.baslangic:%H:%M}", r.bolum_adi, r.personel_adi,
                     r.hasta_adi, r.durum.etiket] for r in randevular]
        return self._yaz(yol, ["No", "Tarih", "Saat", "Bölüm", "Doktor", "Hasta", "Durum"], satirlar)
