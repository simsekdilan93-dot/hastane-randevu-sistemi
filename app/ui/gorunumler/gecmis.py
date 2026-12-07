"""Hasta geçmişi ekranı (Hafta 11)."""
from __future__ import annotations

import flet as ft

from app.models import Hasta, Personel, RandevuDurumu, Yonetici
from app.services.gecmis_servisi import GecmisFiltresi
from app.ui.bilesenler import DURUM_RENKLERI, baslik, bilgi_kutusu, bos_durum, kart, rozet
from app.ui.gorunumler.ortak import secenekler, tarih_secici
from app.ui.uygulama import Gorunum


class GecmisGorunumu(Gorunum):
    baslik = "Geçmiş"

    def olustur(self) -> ft.Control:
        a = self.aktor
        filtre = GecmisFiltresi()
        durum = {"hasta_id": self.parametreler.get("hasta_id")}
        sonuc = ft.Column(spacing=8)
        page = self.app.page

        def yukle():
            sonuc.controls.clear()
            if not isinstance(a, Hasta) and not durum["hasta_id"]:
                sonuc.controls.append(bilgi_kutusu("Geçmişini görmek istediğiniz hastayı listeden seçin."))
                return
            cevap = self.app.guvenli(self.app.k.gecmis.gecmis, self.aktor, durum["hasta_id"], filtre)
            if not cevap:
                return
            ogeler, ozet = cevap
            sonuc.controls.append(ft.Row([
                ft.Chip(label=ft.Text(f"Randevu: {ozet.toplam_randevu}")),
                ft.Chip(label=ft.Text(f"Tamamlanan: {ozet.tamamlanan}")),
                ft.Chip(label=ft.Text(f"İptal: {ozet.iptal}")),
                ft.Chip(label=ft.Text(f"Gelmedi: {ozet.gelmedi}")),
                ft.Chip(label=ft.Text(f"Yönlendirme: {ozet.yonlendirme}")),
            ], wrap=True))
            if not ogeler:
                sonuc.controls.append(bos_durum("Filtreye uyan kayıt yok."))
            for o in ogeler:
                ikon = ft.Icons.EVENT if o.tur == "randevu" else ft.Icons.HEALING
                renk = DURUM_RENKLERI.get(o.durum or "", ft.Colors.TEAL)
                sonuc.controls.append(kart(ft.Column([
                    ft.Row([ft.Icon(ikon, color=renk),
                            ft.Text(o.baslik, weight=ft.FontWeight.BOLD, expand=True),
                            *([rozet(o.durum)] if o.durum else [])]),
                    ft.Text(f"{o.zaman:%d.%m.%Y %H:%M}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(o.detay, size=13, selectable=True),
                    *([ft.ExpansionTile(title=ft.Text("Ayrıntı", size=12), dense=True,
                                        controls=[ft.Text(s, size=12, selectable=True) for s in o.alt_satirlar])]
                      if o.alt_satirlar else []),
                ], spacing=4), padding=12))

        def yenile(_=None):
            yukle()
            page.update()

        def ayarla(alan, deger):
            setattr(filtre, alan, deger)
            yenile()

        filtre_satiri = ft.Row([
            tarih_secici(page, "Başlangıç", None, lambda d: ayarla("bas", d), temizlenebilir=True),
            tarih_secici(page, "Bitiş", None, lambda d: ayarla("bit", d), temizlenebilir=True),
            ft.Dropdown(label="Tür", width=170, value="", options=secenekler(
                [("randevu", "Randevular"), ("yonlendirme", "Yönlendirmeler")], bos="Tümü"),
                on_select=lambda e: ayarla("tur", e.control.value or None)),
            ft.Dropdown(label="Durum", width=170, value="", options=secenekler(
                [(d.value, d.etiket) for d in RandevuDurumu], bos="Tümü"),
                on_select=lambda e: ayarla("durum", e.control.value or None)),
        ], wrap=True, spacing=8, run_spacing=8)
        if isinstance(a, Yonetici):
            filtre_satiri.controls.append(ft.Dropdown(
                label="Bölüm", width=220, value="", on_select=lambda e: ayarla("bolum_id", int(e.control.value) if e.control.value else None),
                options=secenekler([(b.id, b.ad) for b in self.app.k.randevu.bolumler()], bos="Tümü")))

        ust: list[ft.Control] = [baslik("Geçmişim" if isinstance(a, Hasta) else "Hasta Geçmişi")]
        if not isinstance(a, Hasta):
            if isinstance(a, Personel):
                ust.append(bilgi_kutusu(f"Yalnızca {a.bolum_adi} bölümünde kaydı olan hastaları ve bu "
                                        "bölümle ilgili kayıtlarını görebilirsiniz.", "bilgi"))
            hasta_dd = ft.Dropdown(label="Hasta", expand=True, enable_filter=True, enable_search=True,
                                   value=str(durum["hasta_id"]) if durum["hasta_id"] else None)

            def ara(_=None):
                hastalar = self.app.guvenli(self.app.k.gecmis.hasta_listesi, self.aktor) or []
                hasta_dd.options = secenekler([(h.hasta_id, f"{h.tam_ad} ({h.eposta})") for h in hastalar])

            def hasta_sec(e):
                durum["hasta_id"] = int(e.control.value) if e.control.value else None
                yenile()

            hasta_dd.on_select = hasta_sec
            ara()
            ust.append(hasta_dd)
        yukle()
        return ft.Column([*ust, filtre_satiri, sonuc], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
