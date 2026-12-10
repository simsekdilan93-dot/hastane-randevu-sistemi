"""Giriş ve kayıt ekranları (Hafta 5)."""
from __future__ import annotations

from datetime import date

import flet as ft

from app.core.hatalar import EpostaDogrulanmamisHatasi, KimlikDogrulamaHatasi, UygulamaHatasi
from app.data.seed import DEMO_HESAPLAR
from app.ui.bilesenler import MARKA, MARKA_ACIK, MARKA_KOYU, MARKA_SOLUK, METIN, SOLUK_METIN, YUZEY, bilgi_kutusu
from app.ui.gorunumler.ortak import secenekler, tarih_secici
from app.ui.uygulama import Gorunum, Uygulama

OZELLIKLER = [
    (ft.Icons.HEALING, "Şikâyetinizi yazın", "Size uygun polikliniği önerelim."),
    (ft.Icons.LOCATION_CITY, "81 ilde hastane", "İlinizdeki hastane ve doktorlardan seçin."),
    (ft.Icons.EVENT_BUSY, "Kolay iptal", "Gelemeyecekseniz randevunuzu tek tıkla iptal edin."),
]


def eposta_dogrulamaya_git(app: Uygulama, eposta: str) -> None:
    """Doğrulama kodunu gönderir ve doğrulama ekranını açar (bekleme süresi dolmadıysa yalnızca ekranı açar)."""
    try:
        sonuc = app.k.eposta_dogrulama.kod_gonder(eposta)
        app.git("/eposta-dogrula", eposta=eposta, mesaj=sonuc.mesaj, demo_kodu=sonuc.demo_kodu)
    except UygulamaHatasi as e:
        app.git("/eposta-dogrula", eposta=eposta, mesaj=e.mesaj)


def _tanitim_paneli() -> ft.Control:
    """Geniş ekranda giriş sayfalarının solundaki renk geçişli tanıtım alanı."""
    def ozellik(ikon, baslik, alt):
        return ft.Row([
            ft.Container(ft.Icon(ikon, color=ft.Colors.WHITE, size=22), width=46, height=46, border_radius=14,
                         bgcolor=ft.Colors.with_opacity(0.16, ft.Colors.WHITE), alignment=ft.Alignment.CENTER),
            ft.Column([ft.Text(baslik, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600, size=15),
                       ft.Text(alt, color=MARKA_SOLUK, size=13)], spacing=0, expand=True),
        ], spacing=14)

    def daire(boyut, **konum):
        return ft.Container(width=boyut, height=boyut, border_radius=boyut / 2,
                            bgcolor=ft.Colors.with_opacity(0.07, ft.Colors.WHITE), **konum)

    icerik = ft.Container(ft.Column([
        ft.Row([Uygulama.logo(acik_zemin=False, boyut=44),
                ft.Text("HRYS", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=12),
        ft.Container(expand=True),
        ft.Text("Doğru bölüme,\ndoğru zamanda.", size=38, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
        ft.Text("Hastane Randevu ve Yönlendirme Sistemi", size=16, color=MARKA_SOLUK),
        ft.Container(height=20),
        *[ozellik(*o) for o in OZELLIKLER],
        ft.Container(expand=True),
        ft.Text("Ders projesi · tüm veriler sentetiktir", size=12,
                color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE)),
    ], spacing=14), padding=48, left=0, top=0, right=0, bottom=0)
    return ft.Container(
        ft.Stack([daire(320, right=-120, top=-100), daire(220, left=-80, bottom=-60), icerik], expand=True),
        expand=5, clip_behavior=ft.ClipBehavior.HARD_EDGE,
        gradient=ft.LinearGradient([MARKA_KOYU, MARKA, MARKA_ACIK], begin=ft.Alignment.TOP_LEFT,
                                   end=ft.Alignment.BOTTOM_RIGHT, stops=[0.0, 0.6, 1.0]))


def _form_basligi(baslik: str, alt: str, geri=None) -> ft.Control:
    satir: list[ft.Control] = []
    if geri:
        satir.append(ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Girişe dön", on_click=geri))
    satir.append(ft.Text(baslik, size=26, weight=ft.FontWeight.BOLD, color=METIN))
    return ft.Column([ft.Row(satir, spacing=4), ft.Text(alt, size=14, color=SOLUK_METIN)], spacing=4)


def _ekran(app: Uygulama, form: ft.Control) -> ft.Control:
    """Geniş ekran: solda tanıtım paneli, sağda form. Dar ekran: üstte küçük marka şeridi + form."""
    if app.genis_ekran:
        sag = ft.Container(
            ft.Column([ft.Row([ft.Container(form, width=420, padding=ft.Padding.symmetric(vertical=40))],
                              alignment=ft.MainAxisAlignment.CENTER)],
                      scroll=ft.ScrollMode.AUTO, alignment=ft.MainAxisAlignment.CENTER, expand=True),
            expand=6, bgcolor=YUZEY)
        return ft.Row([_tanitim_paneli(), sag], spacing=0, expand=True,
                      vertical_alignment=ft.CrossAxisAlignment.STRETCH)
    serit = ft.Container(
        ft.Row([Uygulama.logo(acik_zemin=False, boyut=36),
                ft.Column([ft.Text("HRYS", size=17, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                           ft.Text("Randevu ve Yönlendirme", size=12, color=MARKA_SOLUK)], spacing=0)], spacing=12),
        padding=ft.Padding.symmetric(horizontal=20, vertical=18),
        gradient=ft.LinearGradient([MARKA_KOYU, MARKA], begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT))
    return ft.Column([serit, ft.Container(form, padding=20)], spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)


class GirisGorunumu(Gorunum):
    baslik = "Giriş"
    roller = None

    def olustur(self) -> ft.Control:
        eposta = ft.TextField(label="E-posta", keyboard_type=ft.KeyboardType.EMAIL, autofocus=True,
                              prefix_icon=ft.Icons.EMAIL_OUTLINED, value=self.parametreler.get("eposta", ""))
        parola = ft.TextField(label="Şifre", password=True, can_reveal_password=True,
                              prefix_icon=ft.Icons.LOCK_OUTLINE)
        hata = ft.Text("", color=ft.Colors.RED_700, visible=False)

        def giris(_=None):
            hata.visible = False
            try:
                token, kullanici = self.app.k.auth.giris(eposta.value or "", parola.value or "")
            except EpostaDogrulanmamisHatasi as e:
                # Şifre doğru ama adres doğrulanmamış: doğrulama ekranına geçilir, yeni kod gönderilir
                self.app.mesaj(e.mesaj, hata=True)
                eposta_dogrulamaya_git(self.app, e.eposta)
                return
            except KimlikDogrulamaHatasi as e:
                hata.value, hata.visible = e.mesaj, True
                parola.value = ""
                self.app.page.update()
                return
            self.app.giris_yapildi(token, kullanici)

        parola.on_submit = giris

        def demo(rol):
            eposta.value, parola.value = DEMO_HESAPLAR[rol]
            self.app.page.update()

        def demo_cipi(metin, rol, ikon):
            return ft.OutlinedButton(metin, icon=ikon, on_click=lambda e: demo(rol),
                                     style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=12, vertical=8)))

        return _ekran(self.app, ft.Column([
            _form_basligi("Hoş geldiniz", "Devam etmek için hesabınıza giriş yapın."),
            ft.Container(height=4),
            eposta, parola,
            ft.Row([ft.TextButton("Şifremi unuttum", on_click=lambda e: self.app.git(
                "/sifremi-unuttum", eposta=eposta.value or ""))], alignment=ft.MainAxisAlignment.END),
            hata,
            ft.FilledButton("Giriş Yap", icon=ft.Icons.LOGIN, on_click=giris, height=48),
            ft.Row([ft.Text("Hesabınız yok mu?", color=SOLUK_METIN),
                    ft.TextButton("Hasta kaydı oluşturun", on_click=lambda e: self.app.git("/kayit"))],
                   alignment=ft.MainAxisAlignment.CENTER, spacing=0, wrap=True),
            ft.Divider(height=24),
            ft.Text("Demo hesabıyla dene (sentetik veri)", size=12, color=SOLUK_METIN,
                    text_align=ft.TextAlign.CENTER),
            ft.Row([demo_cipi("Hasta", "hasta", ft.Icons.PERSON_OUTLINE),
                    demo_cipi("Doktor", "personel", ft.Icons.MEDICAL_SERVICES_OUTLINED),
                    demo_cipi("Yönetici", "yonetici", ft.Icons.ADMIN_PANEL_SETTINGS_OUTLINED)],
                   wrap=True, spacing=8, run_spacing=8, alignment=ft.MainAxisAlignment.CENTER),
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))


class KayitGorunumu(Gorunum):
    baslik = "Hasta Kaydı"
    roller = None

    def olustur(self) -> ft.Control:
        ad, soyad = ft.TextField(label="Ad", expand=True), ft.TextField(label="Soyad", expand=True)
        eposta = ft.TextField(label="E-posta", keyboard_type=ft.KeyboardType.EMAIL)
        telefon = ft.TextField(label="Telefon (isteğe bağlı)", keyboard_type=ft.KeyboardType.PHONE,
                               hint_text="+90 5xx xxx xx xx")
        cinsiyet = ft.Dropdown(label="Cinsiyet", options=secenekler(
            [("K", "Kadın"), ("E", "Erkek"), ("D", "Belirtmek istemiyorum")]), value="D")
        il = ft.Dropdown(label="Yaşadığınız il", enable_filter=True, menu_height=400, width=400,
                         options=secenekler([(s.id, s.ad) for s in self.app.k.randevu.sehirler()]),
                         helper_text="Randevular bu ile göre gösterilir")
        parola = ft.TextField(label="Şifre", password=True, can_reveal_password=True,
                              helper="En az 8 karakter, harf ve rakam")
        tekrar = ft.TextField(label="Şifre (tekrar)", password=True, can_reveal_password=True)
        kvkk = ft.Checkbox()
        # Checkbox etiketi satır kaydırmadığı için metin ayrı, genişleyen bir Text olarak verilir
        kvkk_satiri = ft.Row([kvkk, ft.Text("Kişisel verilerimin randevu hizmeti amacıyla işlenmesine ilişkin "
                                            "aydınlatma metnini okudum.", expand=True, size=13)],
                             vertical_alignment=ft.CrossAxisAlignment.START)
        secilen = {"dogum": None}

        def kaydet(_):
            if not kvkk.value:
                self.app.mesaj("Devam etmek için aydınlatma metnini onaylayın.", hata=True)
                return
            hasta = self.app.guvenli(
                self.app.k.auth.kayit_ol, eposta=eposta.value, parola=parola.value, parola_tekrar=tekrar.value,
                ad=ad.value, soyad=soyad.value, telefon=telefon.value, cinsiyet=cinsiyet.value or None,
                dogum_tarihi=secilen["dogum"].isoformat() if secilen["dogum"] else "",
                sehir_id=int(il.value) if il.value else None)
            if hasta:
                self.app.mesaj("Kayıt oluşturuldu. Son adım: e-posta adresinizi doğrulayın.")
                eposta_dogrulamaya_git(self.app, hasta.eposta)

        return _ekran(self.app, ft.Column([
            _form_basligi("Hasta Kaydı", "Birkaç bilgiyle hesabınızı oluşturun.", lambda e: self.app.git("/giris")),
            ft.Container(height=4),
            ft.Row([ad, soyad]), eposta, telefon,
            # Ayrı satırlarda: wrap=True satırda expand'li öğe Flutter'da hata verip gri kutu çiziyordu
            ft.Row([tarih_secici(self.app.page, "Doğum tarihi", None,
                                 lambda d: secilen.__setitem__("dogum", d), son=date.today())]),
            cinsiyet, il,
            parola, tekrar, kvkk_satiri,
            ft.FilledButton("Kayıt Ol", icon=ft.Icons.PERSON_ADD, on_click=kaydet, height=48),
            bilgi_kutusu("Personel hesapları yönetici tarafından açılır. Bu form yalnızca hasta kaydı içindir."),
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))


class SifremiUnuttumGorunumu(Gorunum):
    """1) E-posta -> doğrulama kodu  2) Kod + yeni şifre. Kurallar: app/services/parola_sifirlama.py"""

    baslik = "Şifremi Unuttum"
    roller = None

    def olustur(self) -> ft.Control:
        servis = self.app.k.sifirlama
        eposta = ft.TextField(label="E-posta", keyboard_type=ft.KeyboardType.EMAIL, autofocus=True,
                              value=self.parametreler.get("eposta", ""), prefix_icon=ft.Icons.EMAIL_OUTLINED)
        kod = ft.TextField(label="6 haneli kod", max_length=6, keyboard_type=ft.KeyboardType.NUMBER,
                           input_filter=ft.NumbersOnlyInputFilter(), prefix_icon=ft.Icons.PIN_OUTLINED)
        yeni = ft.TextField(label="Yeni şifre", password=True, can_reveal_password=True,
                            helper="En az 8 karakter, harf ve rakam")
        tekrar = ft.TextField(label="Yeni şifre (tekrar)", password=True, can_reveal_password=True)
        durum = ft.Column(spacing=8)
        adres_satiri = ft.Row(spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        hata = ft.Text("", color=ft.Colors.RED_700, visible=False)
        ikinci_adim = ft.Column(visible=False, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

        def hata_goster(metin: str | None):
            hata.value, hata.visible = metin or "", bool(metin)

        def kod_gonder(_=None):
            hata_goster(None)
            try:
                sonuc = servis.kod_gonder(eposta.value or "")
            except UygulamaHatasi as e:
                hata_goster(e.mesaj)
                self.app.page.update()
                return
            # Kod bu adrese bağlıdır: adres sonradan değişirse kod tutmaz. Bu yüzden alan kilitlenir.
            eposta.value = (eposta.value or "").strip().lower()
            eposta.read_only = True
            adres_satiri.controls = [
                ft.Icon(ft.Icons.MARK_EMAIL_READ_OUTLINED, size=18, color=SOLUK_METIN),
                ft.Text(f"Kod gönderilen adres: {eposta.value}", size=13, color=SOLUK_METIN, expand=True),
                ft.TextButton("Adresi değiştir", on_click=adresi_degistir)]
            durum.controls = [bilgi_kutusu(sonuc.mesaj, "basari")]
            if sonuc.demo_kodu:
                durum.controls.append(bilgi_kutusu(
                    f"Demo modu: bildirimler gerçekten gönderilmiyor (kanal: konsol). Kodunuz: {sonuc.demo_kodu}",
                    "uyari"))
            ikinci_adim.visible = True
            gonder_dugmesi.content = "Kodu yeniden gönder"
            self.app.page.update()

        def adresi_degistir(_=None):
            eposta.read_only = False
            adres_satiri.controls = []
            durum.controls = []
            ikinci_adim.visible = False
            kod.value = ""
            gonder_dugmesi.content = "Kod gönder"
            hata_goster(None)
            self.app.page.update()

        def sifirla(_=None):
            hata_goster(None)
            try:
                servis.sifirla(eposta.value or "", kod.value or "", yeni.value or "", tekrar.value or "")
            except UygulamaHatasi as e:
                hata_goster(e.mesaj)
                self.app.page.update()
                return
            self.app.mesaj("Şifreniz yenilendi. Yeni şifrenizle giriş yapabilirsiniz.")
            self.app.git("/giris")

        eposta.on_submit = kod_gonder
        tekrar.on_submit = sifirla
        gonder_dugmesi = ft.FilledButton("Kod gönder", icon=ft.Icons.SEND, on_click=kod_gonder, height=44)
        ikinci_adim.controls = [
            ft.Divider(),
            ft.Text("2. Kodu ve yeni şifrenizi girin", weight=ft.FontWeight.BOLD),
            kod, yeni, tekrar,
            ft.FilledButton("Şifremi yenile", icon=ft.Icons.LOCK_RESET, on_click=sifirla, height=44),
        ]
        return _ekran(self.app, ft.Column([
            _form_basligi("Şifremi Unuttum", "İki adımda yeni şifre belirleyin.", lambda e: self.app.git("/giris")),
            ft.Container(height=4),
            ft.Text("1. Kayıtlı e-posta adresinizi yazın", weight=ft.FontWeight.BOLD),
            ft.Text("Adresinize (SMS kanalı açıksa telefonunuza) 6 haneli bir doğrulama kodu gönderilir.",
                    size=13, color=SOLUK_METIN),
            eposta, adres_satiri, gonder_dugmesi, durum, ikinci_adim, hata,
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))


class EpostaDogrulaGorunumu(Gorunum):
    """Kayıttan sonra (ya da doğrulanmamış hesapla girişte) e-postaya gelen 6 haneli kod girilir."""

    baslik = "E-posta Doğrulama"
    roller = None

    def olustur(self) -> ft.Control:
        eposta = self.parametreler.get("eposta", "")
        servis = self.app.k.eposta_dogrulama
        kod = ft.TextField(label="6 haneli kod", max_length=6, keyboard_type=ft.KeyboardType.NUMBER, autofocus=True,
                           input_filter=ft.NumbersOnlyInputFilter(), prefix_icon=ft.Icons.PIN_OUTLINED)
        durum = ft.Column(spacing=8)
        hata = ft.Text("", color=ft.Colors.RED_700, visible=False)

        def durumu_goster(mesaj: str | None, demo_kodu: str | None):
            durum.controls = [bilgi_kutusu(mesaj, "basari")] if mesaj else []
            if demo_kodu:
                durum.controls.append(bilgi_kutusu(
                    f"Demo modu: bildirimler gerçekten gönderilmiyor (kanal: konsol). Kodunuz: {demo_kodu}", "uyari"))

        def dogrula(_=None):
            hata.visible = False
            try:
                servis.dogrula(eposta, kod.value or "")
            except UygulamaHatasi as e:
                hata.value, hata.visible = e.mesaj, True
                self.app.page.update()
                return
            self.app.mesaj("E-posta adresiniz doğrulandı. Şimdi giriş yapabilirsiniz.")
            self.app.git("/giris", eposta=eposta)

        def yeniden_gonder(_=None):
            hata.visible = False
            try:
                sonuc = servis.kod_gonder(eposta)
            except UygulamaHatasi as e:
                hata.value, hata.visible = e.mesaj, True
            else:
                durumu_goster(sonuc.mesaj, sonuc.demo_kodu)
            self.app.page.update()

        kod.on_submit = dogrula
        durumu_goster(self.parametreler.get("mesaj"), self.parametreler.get("demo_kodu"))
        return _ekran(self.app, ft.Column([
            _form_basligi("E-postanızı doğrulayın", "Hesabınızı kullanmaya başlamadan önce son adım.",
                          lambda e: self.app.git("/giris")),
            ft.Container(height=4),
            ft.Row([ft.Icon(ft.Icons.MARK_EMAIL_UNREAD_OUTLINED, color=SOLUK_METIN, size=18),
                    ft.Text(eposta, color=METIN, weight=ft.FontWeight.W_600, expand=True, selectable=True)],
                   spacing=8),
            durum, kod, hata,
            ft.FilledButton("Doğrula", icon=ft.Icons.VERIFIED_OUTLINED, on_click=dogrula, height=48),
            ft.Row([ft.TextButton("Kodu yeniden gönder", icon=ft.Icons.REFRESH, on_click=yeniden_gonder)],
                   alignment=ft.MainAxisAlignment.CENTER),
            ft.Divider(height=20),
            ft.Text("Adresi yanlış mı yazdınız? Doğrulanmamış hesap kullanılamaz; 24 saat sonra aynı adresle "
                    "yeniden kayıt olunabilir. Hemen doğru adresle yeni kayıt da oluşturabilirsiniz.",
                    size=12, color=SOLUK_METIN),
            ft.Row([ft.TextButton("Doğru adresle yeniden kayıt ol", on_click=lambda e: self.app.git("/kayit"))],
                   alignment=ft.MainAxisAlignment.CENTER),
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
