"""Belirti girişi ve bölüm yönlendirme ekranı (Hafta 7 + 10)."""
from __future__ import annotations

import flet as ft

from app.models import Rol, YonlendirmeSonucu, YonlendirmeYontemi
from app.services.yonlendirme import ACIL_METNI, BILGILENDIRME_METNI
from app.ui.bilesenler import baslik, bilgi_kutusu, kart
from app.ui.gorunumler.ortak import tarih_metni, yukleniyor
from app.ui.uygulama import Gorunum


class BelirtiGorunumu(Gorunum):
    baslik = "Belirti Girişi"
    roller = (Rol.HASTA,)

    def olustur(self) -> ft.Control:
        servis = self.app.k.belirti
        belirtiler = servis.belirtiler()
        secili: set[int] = set()

        metin = ft.TextField(label="Şikâyetinizi kendi cümlelerinizle yazın", multiline=True, min_lines=3,
                             max_lines=6, max_length=1000,
                             hint_text="Örn: İki gündür boğazım ağrıyor, yutkunurken zorlanıyorum, ateşim var.")
        siddet_etiket = ft.Text("Şiddet: 5 / 10")
        siddet = ft.Slider(min=1, max=10, divisions=9, value=5, label="{value}",
                           on_change=lambda e: (setattr(siddet_etiket, "value", f"Şiddet: {int(e.control.value)} / 10"),
                                                siddet_etiket.update()))
        sure = ft.TextField(label="Kaç gündür?", value="1", width=150, keyboard_type=ft.KeyboardType.NUMBER,
                            input_filter=ft.NumbersOnlyInputFilter())
        ai = ft.Switch(label="Yapay zekâ ile değerlendir", value=servis.ai_kullanilabilir,
                       disabled=not servis.ai_kullanilabilir,
                       tooltip=None if servis.ai_kullanilabilir else "Yapay zekâ yapılandırılmamış (API anahtarı yok); "
                                                                     "kural tabanlı yönlendirme kullanılır.")

        def cip_sec(e):
            bid = e.control.data
            secili.symmetric_difference_update({bid})
            e.control.selected = bid in secili
            e.control.update()

        cipler = ft.Row([ft.Chip(label=ft.Text(b.ad), data=b.id, on_select=cip_sec, selected=False,
                                 tooltip="Acil belirti" if b.kirmizi_bayrak else None) for b in belirtiler],
                        wrap=True, spacing=6, run_spacing=6)
        # key: değerlendirme sonrası sayfa sonuca kaydırılır (sonuç formun altında, görünmeyebilir)
        sonuc_alani = ft.Column(spacing=12, key=ft.ScrollKey("sonuc"))

        def degerlendir(_):
            sonuc_alani.controls = [yukleniyor("Değerlendiriliyor...")]
            dugme.disabled = True
            self.app.page.update()
            try:
                cevap = self.app.guvenli(servis.degerlendir, self.aktor, metin=metin.value or "",
                                         secili_belirti_idleri=sorted(secili), siddet=int(siddet.value),
                                         sure_gun=int(sure.value or 0), yapay_zeka=bool(ai.value))
            finally:
                dugme.disabled = False
            sonuc_alani.controls = [self._sonuc(*cevap)] if cevap else []
            self.app.page.update()
            if cevap:
                self.app.page.run_task(sayfa.scroll_to, scroll_key="sonuc", duration=400)

        dugme = ft.FilledButton("Değerlendir", icon=ft.Icons.SEARCH, on_click=degerlendir, height=44)
        sayfa = ft.Column([
            baslik("Belirti Girişi", "Şikâyetinize göre başvurabileceğiniz polikliniği önerelim."),
            kart(ft.Column([
                metin,
                ft.Text("veya listeden seçin:", color=ft.Colors.ON_SURFACE_VARIANT), cipler,
                ft.Divider(),
                siddet_etiket, siddet,
                ft.Row([sure, ai], wrap=True, spacing=20, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([dugme]),
            ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)),
            sonuc_alani,
        ], spacing=16, scroll=ft.ScrollMode.AUTO, expand=True)
        return sayfa

    def _sonuc(self, kayit, s: YonlendirmeSonucu) -> ft.Control:
        ogeler: list[ft.Control] = []
        if s.acil_uyari:
            ogeler.append(ft.Container(ft.Row([ft.Icon(ft.Icons.EMERGENCY, color=ft.Colors.WHITE, size=32),
                                               ft.Text(ACIL_METNI, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD,
                                                       expand=True)]),
                                       bgcolor=ft.Colors.RED_700, padding=16, border_radius=12))
        yontem = "Yapay zekâ" if s.yontem is YonlendirmeYontemi.YAPAY_ZEKA else "Kural tabanlı"
        guven_rengi = ft.Colors.GREEN if s.guven >= 0.7 else ft.Colors.AMBER if s.guven >= 0.45 else ft.Colors.RED
        icerik: list[ft.Control] = [
            ft.Text("Önerilen poliklinik", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(s.bolum_adi, size=24, weight=ft.FontWeight.BOLD),
            ft.Row([ft.Text(f"Güven: %{s.guven * 100:.0f}"),
                    ft.Container(ft.ProgressBar(value=s.guven, color=guven_rengi, bar_height=8), expand=True),
                    ft.Text(f"Yöntem: {yontem}", size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Text(f"Gerekçe: {s.gerekce}"),
        ]
        if s.eslesen_belirtiler:
            icerik.append(ft.Text(f"Tanınan belirtiler: {', '.join(s.eslesen_belirtiler)}", size=13))
        if s.alternatifler:
            icerik.append(ft.Text("Diğer olası bölümler: " + ", ".join(f"{a} (%{g * 100:.0f})" for a, g in s.alternatifler),
                                  size=13, color=ft.Colors.ON_SURFACE_VARIANT))
        if s.uyari_notu:
            icerik.append(bilgi_kutusu(s.uyari_notu, "uyari"))
        if s.bolum_id:
            ilk = self.app.k.randevu.ilk_musait_slot(s.bolum_id)
            icerik.append(ft.Row([
                ft.FilledButton("Bu bölümden randevu al", icon=ft.Icons.EVENT_AVAILABLE,
                                on_click=lambda e: self.app.git("/randevu-al", bolum_id=s.bolum_id,
                                                                belirti_kaydi_id=kayit.id)),
                ft.OutlinedButton(f"İlk boş: {ilk.baslangic:%d.%m %H:%M}" if ilk else "Yakında boş slot yok",
                                  disabled=ilk is None,
                                  on_click=(lambda e: self._ilk_slotu_al(ilk, kayit.id)) if ilk else None),
            ], wrap=True))
        ogeler.append(kart(ft.Column(icerik, spacing=8)))
        ogeler.append(bilgi_kutusu(BILGILENDIRME_METNI))
        return ft.Column(ogeler, spacing=12)

    def _ilk_slotu_al(self, slot, kayit_id):
        def al():
            r = self.app.guvenli(self.app.k.randevu.randevu_al, self.aktor, personel_id=slot.personel_id,
                                 baslangic=slot.baslangic, belirti_kaydi_id=kayit_id)
            if r:
                self.app.mesaj(f"Randevunuz oluşturuldu: {tarih_metni(r.baslangic)} {r.baslangic:%H:%M}")
                self.app.git("/randevularim")
        self.app.onayla("Randevuyu onayla", f"{tarih_metni(slot.baslangic)} saat {slot.baslangic:%H:%M} "
                                            "için randevu alınsın mı?", al, "Randevu al")
