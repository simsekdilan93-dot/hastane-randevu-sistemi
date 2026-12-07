"""Personel ekranları: günlük randevu listesi ve sıra panosu (Hafta 6 + 12)."""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta

import flet as ft

from app.models import Personel, Randevu, RandevuDurumu, Rol, Yonetici
from app.ui.bilesenler import baslik, bos_durum, kart, rozet
from app.ui.gorunumler.ortak import secenekler, tarih_metni, tarih_secici
from app.ui.uygulama import Gorunum

AKSIYONLAR = [
    (RandevuDurumu.ONAYLANDI, "Onayla", ft.Icons.THUMB_UP_OUTLINED),
    (RandevuDurumu.GELDI, "Geldi", ft.Icons.LOGIN),
    (RandevuDurumu.TAMAMLANDI, "Tamamlandı", ft.Icons.CHECK),
    (RandevuDurumu.GELMEDI, "Gelmedi", ft.Icons.PERSON_OFF),
    (RandevuDurumu.IPTAL, "İptal", ft.Icons.CANCEL_OUTLINED),
]


class PersonelGorunumu(Gorunum):
    baslik = "Günlük Randevular"
    roller = (Rol.PERSONEL, Rol.YONETICI)

    def olustur(self) -> ft.Control:
        a = self.aktor
        gun = self.parametreler.get("gun") or date.today()
        bolum_id = self.parametreler.get("bolum_id")
        liste = self.app.k.randevu.gunluk_liste(a, gun, bolum_id=bolum_id)

        def git(yeni_gun=None, yeni_bolum=bolum_id):
            self.app.git("/personel", gun=yeni_gun or gun, bolum_id=yeni_bolum)

        ust = ft.Row([
            ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Önceki gün", on_click=lambda e: git(gun - timedelta(days=1))),
            tarih_secici(self.app.page, "Gün", gun, lambda d: git(d), ilk=date.today() - timedelta(days=365)),
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Sonraki gün", on_click=lambda e: git(gun + timedelta(days=1))),
            ft.TextButton("Bugün", on_click=lambda e: git(date.today())),
        ], wrap=True)
        if isinstance(a, Yonetici):
            ust.controls.append(ft.Dropdown(
                label="Bölüm", width=230, value=str(bolum_id) if bolum_id else "",
                options=secenekler([(b.id, b.ad) for b in self.app.k.randevu.bolumler()], bos="Tüm bölümler"),
                on_select=lambda e: git(gun, int(e.control.value) if e.control.value else None)))

        aktif = [r for r in liste if r.durum is not RandevuDurumu.IPTAL]
        govde: list[ft.Control] = [
            baslik("Günlük Randevular", f"{tarih_metni(gun)} · {len(aktif)} randevu"
                   + (f" · {a.bolum_adi}" if isinstance(a, Personel) else "")),
            ust,
        ]
        if not liste:
            govde.append(bos_durum("Bu gün için randevu yok.", ft.Icons.EVENT_BUSY))
        bugun_mu = gun <= date.today()
        for r in liste:
            dugmeler = [ft.OutlinedButton(etiket, icon=ikon, on_click=lambda e, r=r, y=y: self._degistir(r, y))
                        for y, etiket, ikon in AKSIYONLAR
                        if r.durum.gecebilir_mi(y) and (bugun_mu or y in (RandevuDurumu.ONAYLANDI, RandevuDurumu.IPTAL))]
            govde.append(kart(ft.Column([
                ft.Row([ft.Text(f"{r.baslangic:%H:%M}", size=18, weight=ft.FontWeight.BOLD),
                        ft.Column([ft.Text(r.hasta_adi, weight=ft.FontWeight.W_600),
                                   ft.Text(f"{r.personel_adi} · {r.bolum_adi}", size=12,
                                           color=ft.Colors.ON_SURFACE_VARIANT)], spacing=0, expand=True),
                        rozet(r.durum.value)]),
                *([ft.Text(f"Not: {r.notlar}", size=12)] if r.notlar else []),
                ft.Row([*dugmeler,
                        ft.TextButton("Geçmiş", icon=ft.Icons.HISTORY,
                                      on_click=lambda e, r=r: self.app.git("/gecmis", hasta_id=r.hasta_id)),
                        ft.TextButton("Not", icon=ft.Icons.EDIT_NOTE, on_click=lambda e, r=r: self._not(r))],
                       wrap=True, spacing=4),
            ], spacing=6), padding=12))
        return ft.Column(govde, spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)

    def _degistir(self, r: Randevu, yeni: RandevuDurumu):
        if yeni is RandevuDurumu.IPTAL:
            neden = ft.TextField(label="İptal nedeni (zorunlu)", autofocus=True)

            def iptal(_):
                self.app.page.pop_dialog()
                if self.app.guvenli(self.app.k.randevu.iptal_et, self.aktor, r.id, neden.value,
                                    basari="Randevu iptal edildi; hastaya bildirim gönderilecek."):
                    self.app.yenile()
            self.app.page.show_dialog(ft.AlertDialog(
                title=ft.Text(f"{r.hasta_adi} — {r.baslangic:%H:%M}"), content=neden,
                actions=[ft.TextButton("Vazgeç", on_click=lambda e: self.app.page.pop_dialog()),
                         ft.FilledButton("İptal et", on_click=iptal)]))
            return
        if self.app.guvenli(self.app.k.randevu.durum_degistir, self.aktor, r.id, yeni,
                            basari=f"Durum: {yeni.etiket}"):
            self.app.yenile()

    def _not(self, r: Randevu):
        alan = ft.TextField(label="Not (hasta görmez)", value=r.notlar or "", multiline=True, min_lines=2)

        def kaydet(_):
            self.app.page.pop_dialog()
            self.app.guvenli(self.app.k.randevu.not_ekle, self.aktor, r.id, alan.value or "", basari="Not kaydedildi.")
            self.app.yenile()
        self.app.page.show_dialog(ft.AlertDialog(title=ft.Text("Randevu notu"), content=alan, actions=[
            ft.TextButton("Vazgeç", on_click=lambda e: self.app.page.pop_dialog()),
            ft.FilledButton("Kaydet", on_click=kaydet)]))


class SiraPanosuGorunumu(Gorunum):
    """Bugünün bekleme sırası. 20 saniyede bir otomatik yenilenir."""

    baslik = "Sıra Panosu"
    roller = (Rol.PERSONEL, Rol.YONETICI)
    YENILEME_SN = 20

    def __init__(self, app, **p):
        super().__init__(app, **p)
        self._aktif = True
        self._alan = ft.Column(spacing=12)
        self._zaman = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)

    def kapat(self) -> None:
        self._aktif = False

    def _doldur(self) -> None:
        siralar = self.app.k.istatistik.sira_panosu(self.aktor, self.parametreler.get("bolum_id"))
        self._zaman.value = f"Son güncelleme: {datetime.now():%H:%M:%S} · {self.YENILEME_SN} sn'de bir yenilenir"
        if not siralar:
            self._alan.controls = [bos_durum("Bugün için randevu yok.", ft.Icons.EVENT_BUSY)]
            return
        kartlar = []
        for s in siralar:
            siradaki = s.bekleyenler[0][0] if s.bekleyenler else None
            kartlar.append(ft.Container(kart(ft.Column([
                ft.Text(s.doktor, size=16, weight=ft.FontWeight.BOLD),
                ft.Text(s.bolum, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(ft.Column([
                    ft.Text("SIRADAKİ HASTA", size=11, color=ft.Colors.ON_PRIMARY_CONTAINER),
                    ft.Text(f"#{siradaki.id} · {siradaki.baslangic:%H:%M}" if siradaki else "Bekleyen yok",
                            size=22, weight=ft.FontWeight.BOLD),
                ], spacing=0), bgcolor=ft.Colors.PRIMARY_CONTAINER, padding=12, border_radius=10),
                ft.Text(f"Bekleyen: {len(s.bekleyenler)}  ·  Tamamlanan: {s.tamamlanan}  ·  Gelmedi: {s.gelmedi}",
                        size=13),
                *[ft.Text(f"{i + 1}. #{r.id} ({r.baslangic:%H:%M}) — tahmini {dk} dk", size=13)
                  for i, (r, dk) in enumerate(s.bekleyenler[1:6], start=1)],
                ft.Text("Sonraki randevular: " + (", ".join(f"{r.baslangic:%H:%M}" for r in s.sonraki) or "—"),
                        size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ], spacing=6)), col={"xs": 12, "md": 6, "lg": 4}))
        # Hasta adları panoda gösterilmez (KVKK: bekleme salonundaki ekranda yalnızca randevu numarası)
        self._alan.controls = [ft.ResponsiveRow(kartlar)]

    async def _otomatik_yenile(self):
        while self._aktif:
            await asyncio.sleep(self.YENILEME_SN)
            if not self._aktif or self.app.aktif_gorunum is not self:
                break
            try:
                self._doldur()
                self.app.page.update()
            except Exception:  # oturum düştüyse döngüyü bitir
                break

    def olustur(self) -> ft.Control:
        self._doldur()
        self.app.page.run_task(self._otomatik_yenile)
        return ft.Column([
            ft.Row([baslik("Sıra Panosu", "Bugün"), ft.IconButton(ft.Icons.REFRESH, tooltip="Şimdi yenile",
                                                                  on_click=lambda e: (self._doldur(), self.app.page.update()))],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            self._zaman, self._alan,
        ], spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
