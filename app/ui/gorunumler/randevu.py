"""Randevu alma ve hastanın randevuları (Hafta 6)."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import flet as ft

from app.models import Randevu, Rol
from app.ui.bilesenler import (ANA_KOYU, ANA_RENK, ANA_SOLUK, KENARLIK, METIN, SOLUK_METIN, YUZEY, adim, baslik,
                                bilgi_kutusu, bos_durum, kart, rozet)
from app.ui.gorunumler.ortak import GUN_KISA, secenekler, tarih_metni
from app.ui.uygulama import Gorunum, bas_harfler


class RandevuAlGorunumu(Gorunum):
    """Adım adım: 1) il ve bölüm  2) doktor (ya da "fark etmez")  3) gün (yalnızca boş saati olanlar)  4) saat."""
    baslik = "Randevu Al"
    roller = (Rol.HASTA,)
    GUN_SAYISI = 14

    def olustur(self) -> ft.Control:
        rs = self.app.k.randevu
        bolumler = rs.bolumler()
        durum = {"sehir_id": self.aktor.sehir_id, "bolum_id": self.parametreler.get("bolum_id"),
                 "doktor_id": self.parametreler.get("doktor_id"), "gun": None}
        kayit_id = self.parametreler.get("belirti_kaydi_id")
        doktorlar: list = []                       # seçili il + bölümdeki doktorlar
        bos_slotlar: dict[int, dict[date, list]] = {}   # doktor -> gün -> boş slotlar (14 gün)
        takvim: dict[date, list] = {}              # gün -> [(doktor, [boş slotlar])] (doktor seçimine göre)

        doktor_bolumu = ft.Column(spacing=10)
        gun_bolumu = ft.Column(spacing=10)
        saat_bolumu = ft.Column(spacing=10)

        def doktorlari_yukle():
            """İl ya da bölüm değişince: doktorları ve 14 günlük boş saatlerini bir kez hesaplar."""
            doktorlar.clear()
            bos_slotlar.clear()
            if not (durum["bolum_id"] and durum["sehir_id"]):
                return
            doktorlar.extend(rs.bolum_doktorlari(durum["bolum_id"], durum["sehir_id"]))
            for d in doktorlar:
                gunler = {}
                for i in range(self.GUN_SAYISI):
                    g = date.today() + timedelta(days=i)
                    bos = [s for s in rs.musait_slotlar(d.personel_id, g) if not s.dolu]
                    if bos:
                        gunler[g] = bos
                bos_slotlar[d.personel_id] = gunler
            if durum["doktor_id"] not in bos_slotlar:
                durum["doktor_id"] = None

        def takvimi_hesapla():
            takvim.clear()
            secilen = [d for d in doktorlar if not durum["doktor_id"] or d.personel_id == durum["doktor_id"]]
            for i in range(self.GUN_SAYISI):
                g = date.today() + timedelta(days=i)
                satir = [(d, bos_slotlar[d.personel_id][g]) for d in secilen if g in bos_slotlar[d.personel_id]]
                if satir:
                    takvim[g] = satir
            if durum["gun"] not in takvim:
                durum["gun"] = next(iter(takvim), None)

        def ilk_bos(personel_id: int | None):
            adaylar = [s[0].baslangic for pid, gunler in bos_slotlar.items()
                       if personel_id in (None, pid) for s in gunler.values()]
            return min(adaylar, default=None)

        def doktor_karti(d, secili: bool) -> ft.Control:
            """d=None: 'Fark etmez' seçeneği."""
            ilk = ilk_bos(d.personel_id if d else None)
            ilk_metin = (f"İlk boş: {ilk:%d.%m} {GUN_KISA[ilk.weekday()]} {ilk:%H:%M}" if ilk
                         else "14 gün içinde boş saat yok")
            if d is None:
                simge = ft.Container(ft.Icon(ft.Icons.BOLT, color=ANA_RENK), width=44, height=44, border_radius=22,
                                     bgcolor=ANA_SOLUK, alignment=ft.Alignment.CENTER)
                ad, alt = "Fark etmez", f"En erken boş saati gösterir · {len(doktorlar)} doktor"
            else:
                simge = ft.CircleAvatar(content=ft.Text(bas_harfler(d.tam_ad), weight=ft.FontWeight.BOLD,
                                                        color=ANA_KOYU), bgcolor=ANA_SOLUK, radius=22)
                ad, alt = d.tam_ad, calisma_ozeti(d.personel_id)
            kutu = ft.Container(ft.Row([
                simge,
                ft.Column([ft.Text(ad, weight=ft.FontWeight.W_600, color=METIN, max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                           ft.Text(alt, size=12, color=SOLUK_METIN),
                           ft.Text(ilk_metin, size=12, weight=ft.FontWeight.W_500,
                                   color=ANA_RENK if ilk else ft.Colors.RED_700)], spacing=1, expand=True),
                ft.Icon(ft.Icons.CHECK_CIRCLE if secili else ft.Icons.RADIO_BUTTON_UNCHECKED,
                        color=ANA_RENK if secili else KENARLIK),
            ], spacing=12), padding=14, border_radius=14, ink=True,
                bgcolor="#F0FDFA" if secili else YUZEY,
                border=ft.Border.all(2 if secili else 1, ANA_RENK if secili else KENARLIK),
                on_click=lambda e, pid=(d.personel_id if d else None): doktor_sec(pid),
                tooltip=f"{ad} · {ilk_metin}")
            return ft.Container(kutu, col={"xs": 12, "md": 6, "xl": 4})

        def calisma_ozeti(personel_id: int) -> str:
            """'Pzt, Çar, Cum · 08:30–12:30' gibi kısa çalışma bilgisi."""
            plan = sorted(rs.calisma_plani(personel_id), key=lambda x: x.haftanin_gunu)
            if not plan:
                return "Çalışma planı yok"
            gunler = "Hafta içi her gün" if len(plan) == 5 else ", ".join(GUN_KISA[x.haftanin_gunu] for x in plan)
            return f"{gunler} · {plan[0].baslangic}–{plan[0].bitis}"

        def doktorlari_ciz():
            doktor_bolumu.controls.clear()
            if not (durum["bolum_id"] and durum["sehir_id"]):
                return
            hastane = next((d.hastane_adi for d in doktorlar if d.hastane_adi), None)
            aciklama = "Belirli bir doktor istemiyorsanız \"Fark etmez\" seçili kalsın."
            doktor_bolumu.controls.append(adim(2, "Doktor seçin", f"{hastane} · {aciklama}" if hastane else aciklama))
            if not doktorlar:
                doktor_bolumu.controls.append(bos_durum("Bu ilde bu bölümde doktor yok.", ft.Icons.PERSON_OFF))
                return
            kartlar = [doktor_karti(None, durum["doktor_id"] is None)]
            kartlar += [doktor_karti(d, d.personel_id == durum["doktor_id"]) for d in doktorlar]
            doktor_bolumu.controls.append(ft.ResponsiveRow(kartlar, spacing=10, run_spacing=10))

        def gunleri_ciz():
            gun_bolumu.controls.clear()
            if not doktorlar:
                return
            gun_bolumu.controls.append(adim(3, "Gün seçin", "Yalnızca boş saati olan günler gösterilir."))
            if not takvim:
                gun_bolumu.controls.append(bos_durum("Önümüzdeki iki hafta bu seçimde boş saat yok.",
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
            secili_doktor = next((d for d in doktorlar if d.personel_id == durum["doktor_id"]), None)
            alt = tarih_metni(g) + (f" · {secili_doktor.tam_ad}" if secili_doktor else "")
            saat_bolumu.controls.append(adim(4, "Saat seçin", alt))
            # "Fark etmez" seçiliyse aynı saatte boş olan ilk doktor atanır; doktor adı düğmenin
            # ipucunda ve onay penceresinde yazar.
            saatler: dict = {}
            for d, slotlar in takvim[g]:
                for s in slotlar:
                    saatler.setdefault(s.baslangic, (s, d))
            for ad, kosul in (("Sabah", lambda t: t.hour < 12), ("Öğleden sonra", lambda t: t.hour >= 12)):
                dugmeler = [ft.OutlinedButton(t.strftime("%H:%M"), tooltip=d.tam_ad,
                                              on_click=lambda e, s=s, d=d: sec(s, d))
                            for t, (s, d) in sorted(saatler.items()) if kosul(t)]
                if dugmeler:
                    saat_bolumu.controls.append(ft.Text(ad, weight=ft.FontWeight.W_600))
                    saat_bolumu.controls.append(ft.Row(dugmeler, wrap=True, spacing=6, run_spacing=6))

        def ciz(yeniden_yukle: bool = False):
            if yeniden_yukle:
                doktorlari_yukle()
                durum["gun"] = None
            takvimi_hesapla()
            doktorlari_ciz()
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
            durum["doktor_id"] = None
            ciz(yeniden_yukle=True)

        def sehir_sec(e):
            durum["sehir_id"] = int(e.control.value) if e.control.value else None
            # Seçilen il bir sonraki randevu ve "en erken boş saat" için hatırlanır
            self.app.guvenli(self.app.k.auth.sehir_sec, self.aktor, durum["sehir_id"])
            durum["doktor_id"] = None
            ciz(yeniden_yukle=True)

        def doktor_sec(personel_id: int | None):
            durum["doktor_id"] = personel_id
            durum["gun"] = None          # seçilen doktorun ilk boş günü gösterilsin
            ciz()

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
        doktorlari_yukle()
        takvimi_hesapla()
        doktorlari_ciz()
        gunleri_ciz()
        saatleri_ciz()

        ust = [baslik("Randevu Al", "Dört adımda randevunuzu alın: il ve bölüm, doktor, gün, saat.")]
        if kayit_id:
            ust.append(bilgi_kutusu("Şikâyetinize göre önerilen bölüm seçildi.", "basari"))
        return ft.Column([
            *ust,
            kart(ft.Column([
                adim(1, "İl ve bölüm seçin", "Hangi bölüme gideceğinizi bilmiyorsanız önce \"Şikâyetimi Yaz\" "
                                             "sayfasını kullanın."),
                ft.Row([sehir_dd, bolum_dd], wrap=True, spacing=12, run_spacing=12),
                ft.Divider(height=8),
                doktor_bolumu,
                ft.Divider(height=8),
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
