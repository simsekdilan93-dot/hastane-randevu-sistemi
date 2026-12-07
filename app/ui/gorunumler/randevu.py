"""Randevu alma ve hastanın randevuları (Hafta 6)."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import flet as ft

from app.models import Randevu, Rol
from app.ui.bilesenler import baslik, bilgi_kutusu, bos_durum, kart, rozet
from app.ui.gorunumler.ortak import GUN_KISA, secenekler, tarih_metni
from app.ui.uygulama import Gorunum


class RandevuAlGorunumu(Gorunum):
    baslik = "Randevu Al"
    roller = (Rol.HASTA,)
    GUN_SAYISI = 14

    def olustur(self) -> ft.Control:
        rs = self.app.k.randevu
        bolumler = rs.bolumler()
        durum = {"bolum_id": self.parametreler.get("bolum_id"), "doktor_id": None, "gun": date.today()}
        kayit_id = self.parametreler.get("belirti_kaydi_id")

        doktor_dd = ft.Dropdown(label="Doktor", options=[], expand=True, value="")
        gunler_satiri = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=6)
        slot_alani = ft.Column(spacing=10)

        def doktorlari_yukle():
            doktorlar = rs.bolum_doktorlari(durum["bolum_id"]) if durum["bolum_id"] else []
            doktor_dd.options = secenekler([(d.personel_id, d.tam_ad) for d in doktorlar], bos="Fark etmez")
            doktor_dd.value, durum["doktor_id"] = "", None
            return doktorlar

        def slotlari_goster():
            slot_alani.controls.clear()
            if not durum["bolum_id"]:
                slot_alani.controls.append(bilgi_kutusu("Önce bir bölüm seçin."))
                return
            doktorlar = [d for d in rs.bolum_doktorlari(durum["bolum_id"])
                         if not durum["doktor_id"] or d.personel_id == durum["doktor_id"]]
            herhangi = False
            for d in doktorlar:
                slotlar = rs.musait_slotlar(d.personel_id, durum["gun"])
                if not slotlar:
                    continue
                herhangi = True
                dugmeler = [ft.Container(
                    ft.OutlinedButton(s.baslangic.strftime("%H:%M"), disabled=s.dolu,
                                      tooltip="Dolu" if s.dolu else "Seçmek için tıklayın",
                                      on_click=lambda e, s=s, d=d: sec(s, d)),
                    col={"xs": 4, "sm": 3, "md": 2}) for s in slotlar]
                bos = sum(1 for s in slotlar if not s.dolu)
                slot_alani.controls.append(kart(ft.Column([
                    ft.Text(f"{d.tam_ad}  ·  {bos} boş", weight=ft.FontWeight.BOLD),
                    ft.ResponsiveRow(dugmeler, spacing=6, run_spacing=6),
                ])))
            if not herhangi:
                slot_alani.controls.append(bos_durum(f"{tarih_metni(durum['gun'])} için uygun slot yok.",
                                                     ft.Icons.EVENT_BUSY))

        def gunleri_ciz():
            gunler_satiri.controls = []
            for i in range(self.GUN_SAYISI):
                g = date.today() + timedelta(days=i)
                secili = g == durum["gun"]
                gunler_satiri.controls.append(ft.Container(
                    ft.Column([ft.Text(GUN_KISA[g.weekday()], size=12), ft.Text(str(g.day), size=18,
                                                                                    weight=ft.FontWeight.BOLD)],
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0),
                    width=58, padding=8, border_radius=10, ink=True,
                    bgcolor=ft.Colors.PRIMARY if secili else ft.Colors.SURFACE_CONTAINER_HIGH,
                    on_click=lambda e, g=g: gun_sec(g), tooltip=tarih_metni(g)))
                if secili:
                    for c in gunler_satiri.controls[-1].content.controls:
                        c.color = ft.Colors.ON_PRIMARY

        def gun_sec(g):
            durum["gun"] = g
            gunleri_ciz()
            slotlari_goster()
            self.app.page.update()

        def bolum_sec(e):
            durum["bolum_id"] = int(e.control.value) if e.control.value else None
            doktorlari_yukle()
            slotlari_goster()
            self.app.page.update()

        def doktor_sec(e):
            durum["doktor_id"] = int(e.control.value) if e.control.value else None
            slotlari_goster()
            self.app.page.update()

        def sec(slot, doktor):
            def al():
                r = self.app.guvenli(rs.randevu_al, self.aktor, personel_id=doktor.personel_id,
                                     baslangic=slot.baslangic, belirti_kaydi_id=kayit_id)
                if r:
                    self.app.mesaj(f"Randevunuz oluşturuldu (#{r.id}). Onay bildirimi gönderilecek.")
                    self.app.git("/randevularim")
                else:
                    slotlari_goster()
                    self.app.page.update()
            self.app.onayla("Randevuyu onayla",
                            f"{doktor.bolum_adi}\n{doktor.tam_ad}\n{tarih_metni(slot.baslangic)} saat "
                            f"{slot.baslangic:%H:%M}", al, "Randevu al")

        bolum_dd = ft.Dropdown(label="Bölüm (poliklinik)", options=secenekler([(b.id, b.ad) for b in bolumler]),
                               value=str(durum["bolum_id"]) if durum["bolum_id"] else None, on_select=bolum_sec,
                               expand=True, enable_filter=True)
        doktor_dd.on_select = doktor_sec
        doktorlari_yukle()
        gunleri_ciz()
        slotlari_goster()

        ust = [baslik("Randevu Al", "Bölüm, gün ve saat seçin.")]
        if kayit_id:
            ust.append(bilgi_kutusu("Belirti değerlendirmenizden gelen bölüm seçildi. Randevu bu değerlendirmeyle "
                                    "ilişkilendirilecek.", "basari"))
        return ft.Column([
            *ust,
            ft.ResponsiveRow([ft.Container(bolum_dd, col={"xs": 12, "md": 6}),
                              ft.Container(doktor_dd, col={"xs": 12, "md": 6})]),
            gunler_satiri, slot_alani,
        ], spacing=14, scroll=ft.ScrollMode.AUTO, expand=True)


class RandevularimGorunumu(Gorunum):
    baslik = "Randevularım"
    roller = (Rol.HASTA,)

    def olustur(self) -> ft.Control:
        randevular = self.app.k.randevu.randevularim(self.aktor)
        simdi = datetime.now()
        gelecek = sorted([r for r in randevular if r.baslangic >= simdi and r.durum.aktif_mi], key=lambda r: r.baslangic)
        diger = [r for r in randevular if r not in gelecek]
        return ft.Column([
            baslik("Randevularım"),
            ft.Text("Yaklaşan", size=16, weight=ft.FontWeight.BOLD),
            *([self._kart(r, iptal_edilebilir=True) for r in gelecek] or
              [bos_durum("Yaklaşan randevunuz yok.", ft.Icons.EVENT_AVAILABLE)]),
            ft.FilledTonalButton("Yeni randevu al", icon=ft.Icons.ADD, on_click=lambda e: self.app.git("/randevu-al")),
            ft.Text("Geçmiş ve iptal edilenler", size=16, weight=ft.FontWeight.BOLD),
            *([self._kart(r) for r in diger] or [bos_durum("Kayıt yok.")]),
        ], spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)

    def _kart(self, r: Randevu, iptal_edilebilir: bool = False) -> ft.Control:
        _, gecmis = self.app.k.randevu.detay(self.aktor, r.id)
        bildirimler = self.app.k.bildirim.randevu_bildirimleri(r.id)
        detaylar = [ft.Text(f"{g.zaman:%d.%m.%Y %H:%M} · {g.eski_durum or '—'} → {g.yeni_durum}"
                            + (f" ({g.aciklama})" if g.aciklama else ""), size=12) for g in gecmis]
        detaylar += [ft.Text(f"Bildirim: {b.tur.value} · {b.durum.value} · {b.planlanan_zaman:%d.%m %H:%M}", size=12,
                             color=ft.Colors.ON_SURFACE_VARIANT) for b in bildirimler]
        if r.iptal_nedeni:
            detaylar.append(ft.Text(f"İptal nedeni: {r.iptal_nedeni}", size=12))
        return kart(ft.Column([
            ft.Row([ft.Text(f"{tarih_metni(r.baslangic)} · {r.baslangic:%H:%M}", weight=ft.FontWeight.BOLD, expand=True),
                    rozet(r.durum.value)]),
            ft.Text(f"{r.bolum_adi} — {r.personel_adi}"),
            ft.Row([
                ft.TextButton("İptal et", icon=ft.Icons.CANCEL_OUTLINED, visible=iptal_edilebilir,
                              on_click=lambda e: self._iptal(r)),
            ]),
            ft.ExpansionTile(title=ft.Text("Ayrıntılar", size=13), controls=detaylar, dense=True),
        ], spacing=4), padding=12)

    def _iptal(self, r: Randevu):
        def iptal():
            if self.app.guvenli(self.app.k.randevu.iptal_et, self.aktor, r.id, basari="Randevu iptal edildi."):
                self.app.yenile()
        self.app.onayla("Randevuyu iptal et", f"{tarih_metni(r.baslangic)} {r.baslangic:%H:%M} tarihli "
                                              f"{r.bolum_adi} randevunuz iptal edilsin mi?", iptal, "İptal et",
                        tehlikeli=True)
