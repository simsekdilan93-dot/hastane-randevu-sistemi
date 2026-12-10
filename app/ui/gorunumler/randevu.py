"""Randevu alma ve hastanın randevuları (Hafta 6)."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import flet as ft

from app.core.tatiller import tatil_adi, yarim_gun_adi
from app.models import Randevu, Rol
from app.ui.bilesenler import (ANA_KOYU, ANA_RENK, ANA_SOLUK, KENARLIK, METIN, SOLUK_METIN, YUZEY, adim, baslik,
                                bilgi_kutusu, bos_durum, kart, rozet)
from app.ui.gorunumler.ortak import GUN_KISA, plan_ozeti, secenekler, tarih_metni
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
        # Saat değiştirme modu (Randevularım > "Saatini değiştir"): bölüm sabit, seçilen saate taşınır (K11)
        tasinan = None
        if self.parametreler.get("tasinan_id"):
            tasinan = next((r for r in rs.randevularim(self.aktor) if r.id == self.parametreler["tasinan_id"]), None)
            if tasinan:
                durum["bolum_id"] = tasinan.bolum_id
        bekleme_bolumu = ft.Column(spacing=8)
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
                bgcolor=ft.Colors.with_opacity(0.08, ANA_RENK) if secili else YUZEY,
                border=ft.Border.all(2 if secili else 1, ANA_RENK if secili else KENARLIK),
                on_click=lambda e, pid=(d.personel_id if d else None): doktor_sec(pid),
                tooltip=f"{ad} · {ilk_metin}")
            return ft.Container(kutu, col={"xs": 12, "md": 6, "xl": 4})

        def calisma_ozeti(personel_id: int) -> str:
            return plan_ozeti(rs.calisma_plani(personel_id))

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
            tatiller = [(g, tatil_adi(g) or yarim_gun_adi(g)) for g in
                        (date.today() + timedelta(days=i) for i in range(self.GUN_SAYISI))
                        if tatil_adi(g) or yarim_gun_adi(g)]
            if tatiller:
                gun_bolumu.controls.append(bilgi_kutusu("Resmi tatil: " + "; ".join(
                    f"{g:%d.%m} {ad}" + (" (öğleden sonra)" if not tatil_adi(g) else "") for g, ad in tatiller)
                    + ". Bu saatlerde randevu verilmez."))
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

        def bekleme_ciz():
            """Uygun saat bulamayan hasta bekleme listesine yazılabilir (taşıma modunda gösterilmez)."""
            bekleme_bolumu.controls.clear()
            if tasinan or not doktorlar:
                return
            mevcut = next((b for b in self.app.k.bekleme.listem(self.aktor) if b.bolum_id == durum["bolum_id"]), None)
            if mevcut:
                bekleme_bolumu.controls.append(bilgi_kutusu(
                    f"Bu bölüm için bekleme listesindesiniz ({mevcut.sehir_adi}"
                    + (f", sıranız: {mevcut.sira}" if mevcut.sira else "") + "). Yer açılınca size haber verilir.",
                    "basari"))
                return
            secili = next((d for d in doktorlar if d.personel_id == durum["doktor_id"]), None)
            bekleme_bolumu.controls.append(ft.Row([
                ft.Icon(ft.Icons.HOURGLASS_EMPTY, color=SOLUK_METIN, size=20),
                ft.Text("Size uygun saat yok mu? Bekleme listesine yazılın; bu bölümde bir randevu iptal "
                        "edilince size haber verelim." + (f" (Yalnızca {secili.tam_ad})" if secili else ""),
                        size=13, color=SOLUK_METIN, expand=True),
                ft.OutlinedButton("Bekleme listesine yazıl", icon=ft.Icons.NOTIFICATIONS_ACTIVE_OUTLINED,
                                  on_click=bekleme_ekle),
            ], spacing=10, wrap=False))

        def bekleme_ekle(_=None):
            if self.app.guvenli(self.app.k.bekleme.ekle, self.aktor, durum["bolum_id"], durum["sehir_id"],
                                durum["doktor_id"], basari="Bekleme listesine yazıldınız. Yer açılınca haber vereceğiz."):
                bekleme_ciz()
                self.app.page.update()

        def ciz(yeniden_yukle: bool = False):
            if yeniden_yukle:
                doktorlari_yukle()
                durum["gun"] = None
            takvimi_hesapla()
            doktorlari_ciz()
            gunleri_ciz()
            saatleri_ciz()
            bekleme_ciz()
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
            yeni_metin = (f"{doktor.hastane_adi or ''}\n{doktor.bolum_adi}\n{doktor.tam_ad}\n"
                          f"{tarih_metni(slot.baslangic)} saat {slot.baslangic:%H:%M}")
            if tasinan:
                def tasi():
                    r = self.app.guvenli(rs.randevu_tasi, self.aktor, tasinan.id, personel_id=doktor.personel_id,
                                         baslangic=slot.baslangic)
                    if r:
                        self.app.mesaj(f"Randevunuz yeni saate alındı (#{r.id}). Eski saat başka hastalara açıldı.")
                        self.app.git("/randevularim")
                    else:
                        ciz()
                self.app.onayla("Randevu saatini değiştir",
                                f"Eski: {tarih_metni(tasinan.baslangic)} saat {tasinan.baslangic:%H:%M} "
                                f"({tasinan.personel_adi})\n\nYeni:\n{yeni_metin}", tasi, "Saati değiştir")
                return

            def al():
                r = self.app.guvenli(rs.randevu_al, self.aktor, personel_id=doktor.personel_id,
                                     baslangic=slot.baslangic, belirti_kaydi_id=kayit_id)
                if r:
                    self.app.mesaj(f"Randevunuz oluşturuldu (#{r.id}). Onay bildirimi gönderilecek.")
                    self.app.git("/randevularim")
                else:
                    ciz()
            self.app.onayla("Randevuyu onayla", yeni_metin, al, "Randevu al")

        bolum_dd = ft.Dropdown(label="Bölüm (poliklinik)", options=secenekler([(b.id, b.ad) for b in bolumler]),
                               value=str(durum["bolum_id"]) if durum["bolum_id"] else None, on_select=bolum_sec,
                               width=320, enable_filter=True)
        sehir_dd = ft.Dropdown(label="İl", options=secenekler([(s.id, s.ad) for s in rs.sehirler()]),
                               value=str(durum["sehir_id"]) if durum["sehir_id"] else None, on_select=sehir_sec,
                               width=220, enable_filter=True, menu_height=400)
        bolum_dd.menu_height = 400
        bolum_dd.disabled = tasinan is not None          # taşıma yalnızca aynı bölümde (K11)
        doktorlari_yukle()
        takvimi_hesapla()
        doktorlari_ciz()
        gunleri_ciz()
        saatleri_ciz()
        bekleme_ciz()

        if tasinan:
            ust = [baslik("Saati Değiştir", "Yeni bir gün ve saat seçin; eski randevunuz yenisi alınınca bırakılır."),
                   ft.Container(ft.Row([
                       ft.Icon(ft.Icons.SWAP_HORIZ, color=ANA_RENK),
                       ft.Text(f"Değiştirilen randevu: {tarih_metni(tasinan.baslangic)} saat "
                               f"{tasinan.baslangic:%H:%M} · {tasinan.bolum_adi} — {tasinan.personel_adi}",
                               expand=True, color=METIN),
                       ft.TextButton("Vazgeç", on_click=lambda e: self.app.git("/randevularim")),
                   ], spacing=10), padding=ft.Padding.symmetric(horizontal=14, vertical=8), border_radius=12,
                       bgcolor=ANA_SOLUK)]
        else:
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
                bekleme_bolumu,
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


def saat_degistir_dugmesi(app, r: Randevu) -> ft.Control | None:
    """'Saatini değiştir': Randevu Al ekranını taşıma modunda açar (iptal süresi kuralı burada da geçerli)."""
    if not iptal_edilebilir_mi(app, r):
        return None
    return ft.OutlinedButton("Saatini değiştir", icon=ft.Icons.EDIT_CALENDAR_OUTLINED,
                             on_click=lambda e: app.git("/randevu-al", tasinan_id=r.id, doktor_id=r.personel_id))


def bekleme_karti(app, aktor, b) -> ft.Control:
    """Bekleme listesi kaydı; yer açıldıysa 'Bu saati al' düğmesiyle."""
    def cik(_):
        app.guvenli(app.k.bekleme.cik, aktor, b.id, basari="Bekleme listesinden çıktınız.")
        app.yenile()

    def al(_):
        def onay():
            r = app.guvenli(app.k.randevu.randevu_al, aktor, personel_id=b.acilan_personel_id,
                            baslangic=b.acilan_baslangic)
            if r:
                app.mesaj(f"Randevunuz oluşturuldu (#{r.id}).")
            app.yenile()
        app.onayla("Açılan saati al",
                   "\n".join([b.bolum_adi, b.acilan_doktor_adi or "",
                              f"{tarih_metni(b.acilan_baslangic)} saat {b.acilan_baslangic:%H:%M}"]),
                   onay, "Randevu al")

    acildi = b.durum.value == "bildirildi"
    satirlar: list[ft.Control] = [
        ft.Row([ft.Text(b.bolum_adi, weight=ft.FontWeight.BOLD, color=METIN, expand=True),
                ft.Container(ft.Text("Yer açıldı" if acildi else f"Sıranız: {b.sira}", size=12,
                                     weight=ft.FontWeight.W_600, color=ANA_KOYU),
                             bgcolor=ANA_SOLUK, border_radius=20, padding=ft.Padding.symmetric(horizontal=10, vertical=3))]),
        ft.Text(f"{b.sehir_adi}" + (f" · yalnızca {b.doktor_adi}" if b.doktor_adi else " · doktor fark etmez")
                + f" · {b.olusturma:%d.%m.%Y} tarihinden beri", size=12, color=SOLUK_METIN),
    ]
    if acildi:
        satirlar.append(bilgi_kutusu(f"{tarih_metni(b.acilan_baslangic)} saat {b.acilan_baslangic:%H:%M} — "
                                     f"{b.acilan_doktor_adi}. Saat ayrılmadı; ilk alan alır.", "basari"))
    satirlar.append(ft.Row([
        *([ft.FilledButton("Bu saati al", icon=ft.Icons.EVENT_AVAILABLE, on_click=al)] if acildi else []),
        ft.TextButton("Listeden çık", icon=ft.Icons.CLOSE, on_click=cik),
    ], spacing=8, wrap=True))
    return kart(ft.Column(satirlar, spacing=6), padding=14)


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
        bekleme = self.app.k.bekleme.listem(self.aktor)
        return ft.Column([
            baslik("Randevularım", "Saatini değiştirin ya da gelemeyeceğiniz randevuyu iptal edin."),
            ft.Text("Yaklaşan randevular", size=16, weight=ft.FontWeight.BOLD),
            *([self._kart(r, yaklasan=True) for r in gelecek] or
              [bos_durum("Yaklaşan randevunuz yok.", ft.Icons.EVENT_AVAILABLE)]),
            ft.FilledTonalButton("Yeni randevu al", icon=ft.Icons.ADD, on_click=lambda e: self.app.git("/randevu-al")),
            *([ft.Text("Bekleme listem", size=16, weight=ft.FontWeight.BOLD),
               *[bekleme_karti(self.app, self.aktor, b) for b in bekleme]] if bekleme else []),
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
            degistir = saat_degistir_dugmesi(self.app, r)
            ogeler.append(ft.Container(ft.Row([*([degistir] if degistir else []), iptal_dugmesi(self.app, self.aktor, r)],
                                              wrap=True, spacing=8, run_spacing=6), padding=ft.Padding.only(top=6)))
        ogeler.append(ft.ExpansionTile(title=ft.Text("Ayrıntılar", size=13), controls=detaylar, dense=True,
                                       tile_padding=ft.Padding.symmetric(horizontal=4)))
        return kart(ft.Column(ogeler, spacing=4), padding=12)
