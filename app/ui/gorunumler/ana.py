"""Ana sayfa (role göre özet) ve profil."""
from __future__ import annotations

from datetime import date, datetime

import flet as ft

from app.data.migrator import Migrator
from app.models import Hasta, Personel, Yonetici
from app.ui.bilesenler import baslik, bilgi_kutusu, kart, rozet, sayi_karti
from app.ui.gorunumler.ortak import secenekler, tarih_metni
from app.ui.gorunumler.randevu import iptal_dugmesi
from app.ui.uygulama import Gorunum


class AnaSayfaGorunumu(Gorunum):
    baslik = "Ana Sayfa"

    def _hizli(self, metin, ikon, rota) -> ft.Control:
        return ft.Container(kart(ft.ListTile(leading=ft.Icon(ikon, size=32), title=ft.Text(metin),
                                             trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                                             on_click=lambda e: self.app.git(rota)), padding=4),
                            col={"xs": 12, "md": 6})

    def _buyuk_secenek(self, metin, alt, ikon, rota, birincil=False) -> ft.Control:
        renk = ft.Colors.ON_PRIMARY if birincil else None
        return ft.Container(
            ft.Container(ft.Row([
                ft.Icon(ikon, size=40, color=renk or ft.Colors.PRIMARY),
                ft.Column([ft.Text(metin, size=16, weight=ft.FontWeight.BOLD, color=renk),
                           ft.Text(alt, size=13, color=renk or ft.Colors.ON_SURFACE_VARIANT)], spacing=2, expand=True),
                ft.Icon(ft.Icons.ARROW_FORWARD, color=renk),
            ], spacing=16), padding=20, border_radius=16, ink=True, on_click=lambda e: self.app.git(rota),
                bgcolor=ft.Colors.PRIMARY if birincil else ft.Colors.SURFACE_CONTAINER_HIGH),
            col={"xs": 12, "md": 6})

    def olustur(self) -> ft.Control:
        a = self.aktor
        ogeler: list[ft.Control] = [baslik(f"Merhaba, {a.ad}", tarih_metni(date.today()))]
        if isinstance(a, Hasta):
            randevular = self.app.k.randevu.randevularim(a)
            simdi = datetime.now()
            yaklasan = sorted([r for r in randevular if r.durum.aktif_mi and r.baslangic >= simdi],
                              key=lambda r: r.baslangic)
            ogeler.append(ft.Text("Ne yapmak istersiniz?", size=18, weight=ft.FontWeight.W_600))
            ogeler.append(ft.ResponsiveRow([
                self._buyuk_secenek("Hangi bölüme gideceğimi bilmiyorum",
                                    "Şikâyetinizi yazın, size uygun bölümü önerelim.",
                                    ft.Icons.HEALING, "/belirti", birincil=True),
                self._buyuk_secenek("Bölümü biliyorum, randevu almak istiyorum",
                                    "Bölüm, gün ve saat seçerek randevu alın.",
                                    ft.Icons.EVENT_AVAILABLE, "/randevu-al"),
            ], spacing=12, run_spacing=12))
            ogeler.append(ft.Text("Yaklaşan randevunuz", size=18, weight=ft.FontWeight.W_600))
            if yaklasan:
                r = yaklasan[0]
                ogeler.append(kart(ft.Column([
                    ft.Text(f"{tarih_metni(r.baslangic)} · {r.baslangic:%H:%M}", size=18, weight=ft.FontWeight.BOLD),
                    ft.Row([ft.Text(f"{r.bolum_adi} — {r.personel_adi}", expand=True), rozet(r.durum.value)]),
                    *([ft.Text(r.hastane_adi, size=13)] if r.hastane_adi else []),
                    ft.Row([iptal_dugmesi(self.app, a, r),
                            ft.TextButton(f"Tüm randevularım ({len(yaklasan)})", icon=ft.Icons.CHEVRON_RIGHT,
                                          on_click=lambda e: self.app.git("/randevularim"))],
                           wrap=True, spacing=8, run_spacing=4),
                ], spacing=6), renk=ft.Colors.PRIMARY_CONTAINER))
            else:
                ogeler.append(bilgi_kutusu("Yaklaşan randevunuz yok."))
        else:
            liste = self.app.k.randevu.gunluk_liste(a, date.today())
            say = lambda *d: sum(1 for r in liste if r.durum.value in d)  # noqa: E731
            if isinstance(a, Personel):
                ogeler.append(ft.Text(f"{a.bolum_adi} bölümü — bugünün özeti", size=16))
            ogeler.append(ft.ResponsiveRow([
                sayi_karti("Bugünkü randevu", str(len(liste) - say("iptal")), ft.Icons.EVENT),
                sayi_karti("Sırada bekleyen", str(say("geldi")), ft.Icons.PEOPLE, ft.Colors.ORANGE),
                sayi_karti("Tamamlanan", str(say("tamamlandi")), ft.Icons.CHECK_CIRCLE, ft.Colors.GREEN),
                sayi_karti("Gelmedi", str(say("gelmedi")), ft.Icons.PERSON_OFF, ft.Colors.RED),
            ]))
            ogeler.append(ft.ResponsiveRow([
                self._hizli("Günlük randevu listesi", ft.Icons.LIST_ALT, "/personel"),
                self._hizli("Sıra panosu", ft.Icons.PEOPLE, "/sira"),
                self._hizli("Hasta geçmişi", ft.Icons.HISTORY, "/gecmis"),
                self._hizli("İstatistikler", ft.Icons.INSIGHTS, "/istatistik"),
            ]))
            if isinstance(a, Yonetici):
                k = self.app.k
                ogeler.append(kart(ft.Column([
                    ft.Text("Sistem durumu", weight=ft.FontWeight.BOLD),
                    ft.Text(f"Veritabanı şema sürümü: {Migrator(k.db).mevcut_surum()}"),
                    ft.Text(f"Bildirim kanalı: {k.bildirim.saglayici.kanal}"),
                    ft.Text(f"Yapay zekâ yönlendirme: {'açık (' + k.ayarlar.ai_model + ')' if k.belirti.ai_kullanilabilir else 'kapalı (ANTHROPIC_API_KEY yok)'}"),
                ])))
        return ft.Column(ogeler, spacing=16, scroll=ft.ScrollMode.AUTO, expand=True)


class ProfilGorunumu(Gorunum):
    baslik = "Profil"

    def _buyuk_secenek(self, metin, alt, ikon, rota, birincil=False) -> ft.Control:
        renk = ft.Colors.ON_PRIMARY if birincil else None
        return ft.Container(
            ft.Container(ft.Row([
                ft.Icon(ikon, size=40, color=renk or ft.Colors.PRIMARY),
                ft.Column([ft.Text(metin, size=16, weight=ft.FontWeight.BOLD, color=renk),
                           ft.Text(alt, size=13, color=renk or ft.Colors.ON_SURFACE_VARIANT)], spacing=2, expand=True),
                ft.Icon(ft.Icons.ARROW_FORWARD, color=renk),
            ], spacing=16), padding=20, border_radius=16, ink=True, on_click=lambda e: self.app.git(rota),
                bgcolor=ft.Colors.PRIMARY if birincil else ft.Colors.SURFACE_CONTAINER_HIGH),
            col={"xs": 12, "md": 6})

    def olustur(self) -> ft.Control:
        a = self.aktor
        eski = ft.TextField(label="Mevcut şifre", password=True, can_reveal_password=True)
        yeni = ft.TextField(label="Yeni şifre", password=True, can_reveal_password=True,
                            helper="En az 8 karakter, harf ve rakam")
        tekrar = ft.TextField(label="Yeni şifre (tekrar)", password=True, can_reveal_password=True)

        def degistir(_):
            token = self.app.guvenli(self.app.k.auth.parola_degistir, self.app.token, eski.value or "",
                                     yeni.value or "", tekrar.value or "",
                                     basari="Şifreniz değiştirildi. Diğer cihazlardaki oturumlar kapatıldı.")
            if token:
                self.app.token = token
                eski.value = yeni.value = tekrar.value = ""
                self.app.page.update()

        bilgiler = [("Ad Soyad", a.tam_ad), ("E-posta", a.eposta), ("Telefon", a.telefon or "—"),
                    ("Rol", a.rol.etiket)]
        if isinstance(a, Hasta):
            bilgiler.append(("Doğum tarihi", a.dogum_tarihi.strftime("%d.%m.%Y") if a.dogum_tarihi else "—"))
            il = ft.Dropdown(label="İl (randevu için)", width=260, enable_filter=True, menu_height=400,
                             value=str(a.sehir_id) if a.sehir_id else None,
                             options=secenekler([(s.id, s.ad) for s in self.app.k.randevu.sehirler()]),
                             on_select=lambda e: self.app.guvenli(self.app.k.auth.sehir_sec, self.aktor,
                                                                  int(e.control.value) if e.control.value else None,
                                                                  basari="İl kaydedildi."))
        if isinstance(a, Personel):
            bilgiler.append(("Bölüm", a.bolum_adi or "—"))
            bilgiler.append(("Hastane", a.hastane_adi or "—"))
        return ft.Column([
            baslik("Profil"),
            kart(ft.Column([*(ft.Row([ft.Text(e, width=120, color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(d)])
                              for e, d in bilgiler), *([il] if isinstance(a, Hasta) else [])])),
            kart(ft.Column([
                ft.Row([ft.Icon(ft.Icons.LOCK_RESET, color=ft.Colors.PRIMARY),
                        ft.Text("Şifre değiştir", size=17, weight=ft.FontWeight.BOLD)]),
                ft.Text("Mevcut şifrenizi hatırlamıyorsanız çıkış yapıp giriş ekranındaki \"Şifremi unuttum\" "
                        "bağlantısını kullanın.", size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                eski, yeni, tekrar,
                ft.FilledButton("Şifreyi değiştir", icon=ft.Icons.KEY, on_click=degistir)],
                spacing=10, width=420)),
            ft.OutlinedButton("Çıkış yap", icon=ft.Icons.LOGOUT, on_click=self.app.cikis),
        ], spacing=16, scroll=ft.ScrollMode.AUTO, expand=True)
