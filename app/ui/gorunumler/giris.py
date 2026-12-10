"""Giriş ve kayıt ekranları (Hafta 5)."""
from __future__ import annotations

from datetime import date

import flet as ft

from app.data.seed import DEMO_HESAPLAR
from app.ui.bilesenler import ANA_RENK, bilgi_kutusu, kart
from app.ui.gorunumler.ortak import secenekler, tarih_secici
from app.ui.uygulama import Gorunum


def _ortala(icerik: ft.Control) -> ft.Control:
    # Row tam genişliği kaplar ve içeriği yatayda ortalar; dar ekranda kart ekran genişliğine sığar.
    return ft.Column([ft.Row([ft.Container(icerik, width=440)], alignment=ft.MainAxisAlignment.CENTER)],
                     scroll=ft.ScrollMode.AUTO, expand=True)


class GirisGorunumu(Gorunum):
    baslik = "Giriş"
    roller = None

    def olustur(self) -> ft.Control:
        eposta = ft.TextField(label="E-posta", keyboard_type=ft.KeyboardType.EMAIL, autofocus=True,
                              prefix_icon=ft.Icons.EMAIL_OUTLINED)
        parola = ft.TextField(label="Parola", password=True, can_reveal_password=True,
                              prefix_icon=ft.Icons.LOCK_OUTLINE)
        hata = ft.Text("", color=ft.Colors.RED_700, visible=False)

        def giris(_=None):
            hata.visible = False
            from app.core.hatalar import KimlikDogrulamaHatasi
            try:
                token, kullanici = self.app.k.auth.giris(eposta.value or "", parola.value or "")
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

        return _ortala(ft.Column([
            ft.Container(height=30),
            ft.Icon(ft.Icons.LOCAL_HOSPITAL, size=64, color=ANA_RENK),
            ft.Text("Hastane Randevu ve\nYönlendirme Sistemi", size=24, weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER),
            ft.Text("Belirtinizi yazın, doğru polikliniğe randevu alın.", color=ft.Colors.ON_SURFACE_VARIANT,
                    text_align=ft.TextAlign.CENTER),
            kart(ft.Column([eposta, parola, hata,
                            ft.FilledButton("Giriş Yap", icon=ft.Icons.LOGIN, on_click=giris, height=44),
                            ft.TextButton("Hesabınız yok mu? Hasta kaydı oluşturun",
                                          on_click=lambda e: self.app.git("/kayit"))],
                           spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)),
            ft.ExpansionTile(title=ft.Text("Demo hesapları (sentetik veri)", size=13), controls=[
                ft.Row([ft.OutlinedButton("Hasta", on_click=lambda e: demo("hasta")),
                        ft.OutlinedButton("Doktor", on_click=lambda e: demo("personel")),
                        ft.OutlinedButton("Yönetici", on_click=lambda e: demo("yonetici"))],
                       wrap=True, alignment=ft.MainAxisAlignment.CENTER)]),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12))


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
        parola = ft.TextField(label="Parola", password=True, can_reveal_password=True,
                              helper="En az 8 karakter, harf ve rakam")
        tekrar = ft.TextField(label="Parola (tekrar)", password=True, can_reveal_password=True)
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
                self.app.mesaj("Kayıt başarılı. Şimdi giriş yapabilirsiniz.")
                self.app.git("/giris")

        return _ortala(ft.Column([
            ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Girişe dön", on_click=lambda e: self.app.git("/giris")),
                    ft.Text("Hasta Kaydı", size=22, weight=ft.FontWeight.BOLD)]),
            kart(ft.Column([
                ft.Row([ad, soyad]), eposta, telefon,
                # Ayrı satırlarda: wrap=True satırda expand'li öğe Flutter'da hata verip gri kutu çiziyordu
                ft.Row([tarih_secici(self.app.page, "Doğum tarihi", None,
                                     lambda d: secilen.__setitem__("dogum", d), son=date.today())]),
                cinsiyet, il,
                parola, tekrar, kvkk_satiri,
                ft.FilledButton("Kayıt Ol", icon=ft.Icons.PERSON_ADD, on_click=kaydet, height=44),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)),
            bilgi_kutusu("Personel hesapları yönetici tarafından açılır. Bu form yalnızca hasta kaydı içindir."),
        ], spacing=12))
