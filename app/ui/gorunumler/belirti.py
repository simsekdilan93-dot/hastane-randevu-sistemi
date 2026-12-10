"""Belirti girişi ve bölüm yönlendirme ekranı (Hafta 7 + 10).

Sade akış: 1) şikâyeti yaz  2) birkaç kısa soru  3) önerilen bölümü gör ve tek tıkla randevu al.
Belirti listesi ve teknik ayrıntılar (güven, yöntem, alternatifler) katlanır bölümlerde durur.
"""
from __future__ import annotations

import flet as ft

from app.models import Rol, YonlendirmeSonucu, YonlendirmeYontemi
from app.services.yonlendirme import ACIL_METNI, BILGILENDIRME_METNI
from app.ui.bilesenler import adim, baslik, bilgi_kutusu, kart
from app.ui.gorunumler.ortak import tarih_metni, yukleniyor
from app.ui.uygulama import Gorunum

# Kullanıcıya sayı yerine anlaşılır seçenekler gösterilir; servis yine 1-10 şiddet ve gün sayısı alır.
SIDDETLER = [("3", "Hafif"), ("5", "Orta"), ("8", "Şiddetli")]
SURELER = [("0", "Bugün başladı"), ("2", "1–3 gündür"), ("7", "Yaklaşık 1 haftadır"), ("14", "Daha uzun süredir")]


class BelirtiGorunumu(Gorunum):
    baslik = "Şikâyetimi Yaz"
    roller = (Rol.HASTA,)

    def olustur(self) -> ft.Control:
        servis = self.app.k.belirti
        belirtiler = servis.belirtiler()
        secili: set[int] = set()

        metin = ft.TextField(label="Şikâyetinizi kendi cümlelerinizle yazın", multiline=True, min_lines=3,
                             max_lines=6, max_length=1000, autofocus=True,
                             hint_text="Örn: İki gündür boğazım ağrıyor, yutkunurken zorlanıyorum, ateşim var.")
        siddet = ft.RadioGroup(value="5", content=ft.Row(
            [ft.Radio(value=d, label=e) for d, e in SIDDETLER], spacing=24, tight=True))
        sure = ft.Dropdown(label="Ne zamandır var?", value="2", width=260,
                           options=[ft.DropdownOption(key=d, text=e) for d, e in SURELER])
        # Yapay zekâ yalnızca kullanılabiliyorsa gösterilir; kullanılamayan bir anahtar kafa karıştırır.
        ai = ft.Switch(label="Yapay zekâ ile değerlendir", value=servis.ai_kullanilabilir,
                       visible=servis.ai_kullanilabilir)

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
                                         secili_belirti_idleri=sorted(secili), siddet=int(siddet.value or 5),
                                         sure_gun=int(sure.value or 0), yapay_zeka=bool(ai.value))
            finally:
                dugme.disabled = False
            sonuc_alani.controls = [self._sonuc(*cevap)] if cevap else []
            self.app.page.update()
            if cevap:
                self.app.page.run_task(sayfa.scroll_to, scroll_key="sonuc", duration=400)

        dugme = ft.FilledButton("Değerlendir", icon=ft.Icons.SEARCH, on_click=degerlendir, height=48)
        sayfa = ft.Column([
            baslik("Hangi bölüme gitmeliyim?", "Şikâyetinizi yazın, size uygun polikliniği önerelim."),
            kart(ft.Column([
                adim(1, "Şikâyetinizi yazın"),
                metin,
                ft.ExpansionTile(
                    title=ft.Text("Yazmak yerine listeden seçmek ister misiniz?", size=14),
                    subtitle=ft.Text("İsteğe bağlı", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    controls=[ft.Container(cipler, padding=ft.Padding.only(bottom=8))],
                    tile_padding=ft.Padding.symmetric(horizontal=4), dense=True),
                ft.Divider(height=8),
                adim(2, "Birkaç kısa soru"),
                ft.Text("Ne kadar rahatsız ediyor?", color=ft.Colors.ON_SURFACE_VARIANT),
                siddet,
                sure,
                ai,
                ft.Divider(height=8),
                dugme,
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)),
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

        icerik: list[ft.Control] = [
            adim(3, "Önerilen bölüm"),
            ft.Text(s.bolum_adi, size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
            ft.Text(s.gerekce),
        ]
        if s.uyari_notu:
            icerik.append(bilgi_kutusu(s.uyari_notu, "uyari"))
        if s.bolum_id:
            sehir_id = self.aktor.sehir_id
            # "En erken boş saat" yalnızca hastanın ilinde aranır; il seçilmemişse randevu ekranında seçilir
            ilk = self.app.k.randevu.ilk_musait_slot(s.bolum_id, sehir_id=sehir_id) if sehir_id else None
            icerik.append(ft.FilledButton(
                "Bu bölümden randevu al", icon=ft.Icons.EVENT_AVAILABLE, height=48,
                on_click=lambda e: self.app.git("/randevu-al", bolum_id=s.bolum_id, belirti_kaydi_id=kayit.id)))
            if ilk:
                icerik.append(ft.TextButton(
                    f"ya da {self.aktor.sehir_adi} içinde en erken boş saati hemen al: "
                    f"{tarih_metni(ilk.baslangic)} {ilk.baslangic:%H:%M}",
                    icon=ft.Icons.BOLT, on_click=lambda e: self._ilk_slotu_al(ilk, kayit.id)))
            elif sehir_id:
                icerik.append(ft.Text(f"Önümüzdeki iki hafta {self.aktor.sehir_adi} içinde bu bölümde boş saat yok.",
                                      color=ft.Colors.ON_SURFACE_VARIANT))

        # Teknik ayrıntılar isteyen için katlanır bölümde
        yontem = "Yapay zekâ" if s.yontem is YonlendirmeYontemi.YAPAY_ZEKA else "Kural tabanlı"
        guven_rengi = ft.Colors.GREEN if s.guven >= 0.7 else ft.Colors.AMBER if s.guven >= 0.45 else ft.Colors.RED
        detay: list[ft.Control] = [
            ft.Row([ft.Text(f"Eminlik: %{s.guven * 100:.0f}", width=110),
                    ft.Container(ft.ProgressBar(value=s.guven, color=guven_rengi, bar_height=8), expand=True)]),
            ft.Text(f"Değerlendirme yöntemi: {yontem}", size=13),
        ]
        if s.eslesen_belirtiler:
            detay.append(ft.Text(f"Tanınan belirtiler: {', '.join(s.eslesen_belirtiler)}", size=13))
        if s.alternatifler:
            detay.append(ft.Text("Diğer olası bölümler: " + ", ".join(f"{a} (%{g * 100:.0f})" for a, g in s.alternatifler),
                                 size=13))
        icerik.append(ft.ExpansionTile(title=ft.Text("Ayrıntılar", size=14), controls=detay, dense=True,
                                       tile_padding=ft.Padding.symmetric(horizontal=4),
                                       expanded_cross_axis_alignment=ft.CrossAxisAlignment.START))

        ogeler.append(kart(ft.Column(icerik, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)))
        ogeler.append(ft.Text(BILGILENDIRME_METNI, size=12, color=ft.Colors.ON_SURFACE_VARIANT))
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
