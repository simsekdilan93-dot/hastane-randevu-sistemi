"""Randevu alma ve hastanın randevuları (Hafta 6)."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import flet as ft

from app.models import Randevu, Rol
from app.ui.bilesenler import adim, baslik, bilgi_kutusu, bos_durum, kart, rozet
from app.ui.gorunumler.ortak import GUN_KISA, secenekler, tarih_metni
from app.ui.uygulama import Gorunum


class RandevuAlGorunumu(Gorunum):
    """Adım adım: 1) il ve bölüm  2) gün (yalnızca boş saati olanlar)  3) saat."""
    baslik = "Randevu Al"
    roller = (Rol.HASTA,)
    GUN_SAYISI = 14

    def olustur(self) -> ft.Control:
        rs = self.app.k.randevu
        bolumler = rs.bolumler()
        durum = {"sehir_id": self.aktor.sehir_id, "bolum_id": self.parametreler.get("bolum_id"),
                 "doktor_id": None, "gun": None}
        kayit_id = self.parametreler.get("belirti_kaydi_id")
        takvim: dict[date, list] = {}   # gün -> [(doktor, [boş slotlar])]

        doktor_dd = ft.Dropdown(label="Doktor (isteğe bağlı)", options=[], value="", width=320)
        gun_bolumu = ft.Column(spacing=10)
        saat_bolumu = ft.Column(spacing=10)

        def takvimi_hesapla():
            takvim.clear()
            if not (durum["bolum_id"] and durum["sehir_id"]):
                return
            doktorlar = [d for d in rs.bolum_doktorlari(durum["bolum_id"], durum["sehir_id"])
                         if not durum["doktor_id"] or d.personel_id == durum["doktor_id"]]
            for i in range(self.GUN_SAYISI):
                g = date.today() + timedelta(days=i)
                satir = []
                for d in doktorlar:
                    bos = [s for s in rs.musait_slotlar(d.personel_id, g) if not s.dolu]
                    if bos:
                        satir.append((d, bos))
                if satir:
                    takvim[g] = satir
            if durum["gun"] not in takvim:
                durum["gun"] = next(iter(takvim), None)

        def gunleri_ciz():
            gun_bolumu.controls.clear()
            if not (durum["bolum_id"] and durum["sehir_id"]):
                return
            gun_bolumu.controls.append(adim(2, "Gün seçin", "Yalnızca boş saati olan günler gösterilir."))
            if not takvim:
                gun_bolumu.controls.append(bos_durum("Önümüzdeki iki hafta bu bölümde boş saat yok.",
                                                     ft.Icons.EVENT_BUSY))
                return
            kutular = []
            for g, satir in takvim.items():
                secili = g == durum["gun"]
                renk = ft.Colors.ON_PRIMARY if secili else None
                bos = sum(len(b) for _, b in satir)
                kutular.append(ft.Container(
                    ft.Column([ft.Text(GUN_KISA[g.weekday()], size=12, color=renk),
                               ft.Text(str(g.day), size=20, weight=ft.FontWeight.BOLD, color=renk),
                               ft.Text(f"{bos} boş", size=11, color=renk or ft.Colors.ON_SURFACE_VARIANT)],
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0),
                    width=66, padding=8, border_radius=10, ink=True,
                    bgcolor=ft.Colors.PRIMARY if secili else ft.Colors.SURFACE_CONTAINER_HIGH,
                    on_click=lambda e, g=g: gun_sec(g), tooltip=tarih_metni(g)))
            gun_bolumu.controls.append(ft.Row(kutular, scroll=ft.ScrollMode.AUTO, spacing=6))

        def saatleri_ciz():
            saat_bolumu.controls.clear()
            g = durum["gun"]
            if not g:
                return
            saat_bolumu.controls.append(adim(3, "Saat seçin", tarih_metni(g)))
            # Aynı saatte birden çok doktor boşsa tek düğme gösterilir (ilk boş doktor atanır;
            # belirli bir doktor isteyen yukarıdan seçer). Doktor adı onay penceresinde yazar.
            saatler: dict = {}
            for d, slotlar in takvim[g]:
                for s in slotlar:
                    saatler.setdefault(s.baslangic, (s, d))
            for ad, kosul in (("Sabah", lambda t: t.hour < 12), ("Öğleden sonra", lambda t: t.hour >= 12)):
                dugmeler = [ft.OutlinedButton(t.strftime("%H:%M"), on_click=lambda e, s=s, d=d: sec(s, d))
                            for t, (s, d) in sorted(saatler.items()) if kosul(t)]
                if dugmeler:
                    saat_bolumu.controls.append(ft.Text(ad, weight=ft.FontWeight.W_600))
                    saat_bolumu.controls.append(ft.Row(dugmeler, wrap=True, spacing=6, run_spacing=6))

        def ciz():
            takvimi_hesapla()
            gunleri_ciz()
            saatleri_ciz()
            self.app.page.update()

        def gun_sec(g):
            durum["gun"] = g
            gunleri_ciz()
            saatleri_ciz()
            self.app.page.update()

        def bolum_sec(e):
            durum["bolum_id"] = int(e.control.value) if e.control.value else None
            doktorlari_yukle()
            durum["gun"] = None
            ciz()

        def sehir_sec(e):
            durum["sehir_id"] = int(e.control.value) if e.control.value else None
            # Seçilen il bir sonraki randevu ve "en erken boş saat" için hatırlanır
            self.app.guvenli(self.app.k.auth.sehir_sec, self.aktor, durum["sehir_id"])
            doktorlari_yukle()
            durum["gun"] = None
            ciz()

        def doktor_sec(e):
            durum["doktor_id"] = int(e.control.value) if e.control.value else None
            ciz()

        def doktorlari_yukle():
            doktorlar = (rs.bolum_doktorlari(durum["bolum_id"], durum["sehir_id"])
                         if durum["bolum_id"] and durum["sehir_id"] else [])
            doktor_dd.options = secenekler([(d.personel_id, d.tam_ad) for d in doktorlar], bos="Fark etmez")
            doktor_dd.value, durum["doktor_id"] = "", None
            doktor_dd.visible = len(doktorlar) > 1

        def sec(slot, doktor):
            def al():
                r = self.app.guvenli(rs.randevu_al, self.aktor, personel_id=doktor.personel_id,
                                     baslangic=slot.baslangic, belirti_kaydi_id=kayit_id)
                if r:
                    self.app.mesaj(f"Randevunuz oluşturuldu (#{r.id}). Onay bildirimi gönderilecek.")
                    self.app.git("/randevularim")
                else:
                    ciz()
            self.app.onayla("Randevuyu onayla",
                            f"{doktor.hastane_adi or ''}\n{doktor.bolum_adi}\n{doktor.tam_ad}\n"
                            f"{tarih_metni(slot.baslangic)} saat "
                            f"{slot.baslangic:%H:%M}", al, "Randevu al")

        bolum_dd = ft.Dropdown(label="Bölüm (poliklinik)", options=secenekler([(b.id, b.ad) for b in bolumler]),
                               value=str(durum["bolum_id"]) if durum["bolum_id"] else None, on_select=bolum_sec,
                               width=320, enable_filter=True)
        sehir_dd = ft.Dropdown(label="İl", options=secenekler([(s.id, s.ad) for s in rs.sehirler()]),
                               value=str(durum["sehir_id"]) if durum["sehir_id"] else None, on_select=sehir_sec,
                               width=220, enable_filter=True, menu_height=400)
        bolum_dd.menu_height = 400
        doktor_dd.on_select = doktor_sec
        doktorlari_yukle()
        takvimi_hesapla()
        gunleri_ciz()
        saatleri_ciz()

        ust = [baslik("Randevu Al", "Üç adımda randevunuzu alın.")]
        if kayit_id:
            ust.append(bilgi_kutusu("Şikâyetinize göre önerilen bölüm seçildi.", "basari"))
        return ft.Column([
            *ust,
            kart(ft.Column([
                adim(1, "İl ve bölüm seçin", "Hangi bölüme gideceğinizi bilmiyorsanız önce \"Şikâyetimi Yaz\" "
                                             "sayfasını kullanın."),
                ft.Row([sehir_dd, bolum_dd, doktor_dd], wrap=True, spacing=12, run_spacing=12),
                gun_bolumu,
                saat_bolumu,
            ], spacing=16)),
        ], spacing=14, scroll=ft.ScrollMode.AUTO, expand=True)


IPTAL_NEDENLERI = ["Randevuya gelemeyeceğim", "Başka bir gün randevu alacağım", "Şikâyetim geçti",
                   "Başka bir hastaneye gideceğim"]


def iptal_edilebilir_mi(app, r: Randevu) -> bool:
    """Hasta, randevuya belirli bir süreden az kala iptal edemez (servis de aynı kuralı uygular)."""
    return r.baslangic - datetime.now() >= timedelta(hours=app.k.ayarlar.hasta_iptal_min_saat)


def iptal_dugmesi(app, aktor, r: Randevu) -> ft.Control:
    """'Gelemeyeceğim' düğmesi: ana sayfa ve Randevularım'da ortak."""
    if not iptal_edilebilir_mi(app, r):
        return ft.Text(f"Randevuya {app.k.ayarlar.hasta_iptal_min_saat} saatten az kaldığı için uygulamadan iptal "
                       "edilemez. Gelemeyecekseniz lütfen hastaneyi arayın.", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
    return ft.OutlinedButton(
        "Gelemeyeceğim, iptal et", icon=ft.Icons.EVENT_BUSY, on_click=lambda e: iptal_penceresi(app, aktor, r),
        style=ft.ButtonStyle(color=ft.Colors.RED_700, side=ft.BorderSide(1, ft.Colors.RED_700)))


def iptal_penceresi(app, aktor, r: Randevu) -> None:
    """İptal nedenini sorar ve randevuyu iptal eder; boşalan saat başka hastaların alabilmesi için açılır."""
    neden = ft.RadioGroup(value=IPTAL_NEDENLERI[0],
                          content=ft.Column([ft.Radio(value=n, label=n) for n in IPTAL_NEDENLERI], spacing=0))

    def iptal(_):
        app.page.pop_dialog()
        if app.guvenli(app.k.randevu.iptal_et, aktor, r.id, neden.value,
                       basari="Randevunuz iptal edildi. Saat başka hastalar için açıldı."):
            app.yenile()

    app.page.show_dialog(ft.AlertDialog(
        modal=True, title=ft.Text("Randevuyu iptal et"),
        content=ft.Column([
            ft.Text(f"{tarih_metni(r.baslangic)} saat {r.baslangic:%H:%M}", weight=ft.FontWeight.BOLD),
            ft.Text(f"{r.bolum_adi} — {r.personel_adi}"),
            *([ft.Text(r.hastane_adi, color=ft.Colors.ON_SURFACE_VARIANT)] if r.hastane_adi else []),
            ft.Divider(),
            ft.Text("İptal nedeniniz:"),
            neden,
        ], tight=True, spacing=6, width=380),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: app.page.pop_dialog()),
                 ft.FilledButton("Randevuyu iptal et", on_click=iptal,
                                 style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700))]))


class RandevularimGorunumu(Gorunum):
    baslik = "Randevularım"
    roller = (Rol.HASTA,)

    def olustur(self) -> ft.Control:
        randevular = self.app.k.randevu.randevularim(self.aktor)
        simdi = datetime.now()
        gelecek = sorted([r for r in randevular if r.baslangic >= simdi and r.durum.aktif_mi], key=lambda r: r.baslangic)
        diger = [r for r in randevular if r not in gelecek]
        return ft.Column([
            baslik("Randevularım", "Gelemeyeceğiniz randevuyu iptal edin; saat başka bir hastaya açılsın."),
            ft.Text("Yaklaşan randevular", size=16, weight=ft.FontWeight.BOLD),
            *([self._kart(r, yaklasan=True) for r in gelecek] or
              [bos_durum("Yaklaşan randevunuz yok.", ft.Icons.EVENT_AVAILABLE)]),
            ft.FilledTonalButton("Yeni randevu al", icon=ft.Icons.ADD, on_click=lambda e: self.app.git("/randevu-al")),
            ft.ExpansionTile(
                title=ft.Text(f"Geçmiş ve iptal edilen randevular ({len(diger)})", size=16, weight=ft.FontWeight.BOLD),
                controls=[self._kart(r) for r in diger] or [bos_durum("Kayıt yok.")],
                tile_padding=ft.Padding.symmetric(horizontal=4)),
        ], spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)

    def _kart(self, r: Randevu, yaklasan: bool = False) -> ft.Control:
        _, gecmis = self.app.k.randevu.detay(self.aktor, r.id)
        bildirimler = self.app.k.bildirim.randevu_bildirimleri(r.id)
        detaylar = [ft.Text(f"{g.zaman:%d.%m.%Y %H:%M} · {g.eski_durum or '—'} → {g.yeni_durum}"
                            + (f" ({g.aciklama})" if g.aciklama else ""), size=12) for g in gecmis]
        detaylar += [ft.Text(f"Bildirim: {b.tur.value} · {b.durum.value} · {b.planlanan_zaman:%d.%m %H:%M}", size=12,
                             color=ft.Colors.ON_SURFACE_VARIANT) for b in bildirimler]
        if r.iptal_nedeni:
            detaylar.append(ft.Text(f"İptal nedeni: {r.iptal_nedeni}", size=12))
        ogeler: list[ft.Control] = [
            ft.Row([ft.Text(f"{tarih_metni(r.baslangic)} · {r.baslangic:%H:%M}", weight=ft.FontWeight.BOLD, expand=True),
                    rozet(r.durum.value)]),
            ft.Text(f"{r.bolum_adi} — {r.personel_adi}"),
        ]
        if r.hastane_adi:
            ogeler.append(ft.Text(r.hastane_adi, size=13, color=ft.Colors.ON_SURFACE_VARIANT))
        if yaklasan:
            ogeler.append(ft.Container(iptal_dugmesi(self.app, self.aktor, r), padding=ft.Padding.only(top=6)))
        ogeler.append(ft.ExpansionTile(title=ft.Text("Ayrıntılar", size=13), controls=detaylar, dense=True,
                                       tile_padding=ft.Padding.symmetric(horizontal=4)))
        return kart(ft.Column(ogeler, spacing=4), padding=12)
