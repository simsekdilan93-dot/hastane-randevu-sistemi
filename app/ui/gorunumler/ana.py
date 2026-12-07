"""Ana sayfa (role göre özet) ve profil."""
from __future__ import annotations

from datetime import date, datetime

import flet as ft

from app.data.migrator import Migrator
from app.models import Hasta, Personel, Yonetici
from app.ui.bilesenler import baslik, bilgi_kutusu, kart, rozet, sayi_karti
from app.ui.gorunumler.ortak import tarih_metni
from app.ui.uygulama import Gorunum


class AnaSayfaGorunumu(Gorunum):
    baslik = "Ana Sayfa"

    def _hizli(self, metin, ikon, rota) -> ft.Control:
        return ft.Container(kart(ft.ListTile(leading=ft.Icon(ikon, size=32), title=ft.Text(metin),
                                             trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                                             on_click=lambda e: self.app.git(rota)), padding=4),
                            col={"xs": 12, "md": 6})

    def olustur(self) -> ft.Control:
        a = self.aktor
        ogeler: list[ft.Control] = [baslik(f"Merhaba, {a.ad}", tarih_metni(date.today()))]
        if isinstance(a, Hasta):
            randevular = self.app.k.randevu.randevularim(a)
            simdi = datetime.now()
            yaklasan = sorted([r for r in randevular if r.durum.aktif_mi and r.baslangic >= simdi],
                              key=lambda r: r.baslangic)
            if yaklasan:
                r = yaklasan[0]
                ogeler.append(kart(ft.Column([
                    ft.Text("Yaklaşan randevunuz", color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(f"{tarih_metni(r.baslangic)} · {r.baslangic:%H:%M}", size=18, weight=ft.FontWeight.BOLD),
                    ft.Row([ft.Text(f"{r.bolum_adi} — {r.personel_adi}", expand=True), rozet(r.durum.value)]),
                ]), renk=ft.Colors.PRIMARY_CONTAINER))
            else:
                ogeler.append(bilgi_kutusu("Yaklaşan randevunuz yok. Şikâyetinizi yazarak size uygun "
                                           "polikliniği öğrenebilirsiniz."))
            ogeler.append(ft.ResponsiveRow([
                self._hizli("Belirti gir, bölüm önerisi al", ft.Icons.HEALING, "/belirti"),
                self._hizli("Randevu al", ft.Icons.EVENT_AVAILABLE, "/randevu-al"),
                self._hizli(f"Randevularım ({len(yaklasan)} aktif)", ft.Icons.CALENDAR_MONTH, "/randevularim"),
                self._hizli("Geçmişim", ft.Icons.HISTORY, "/gecmis"),
            ]))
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

    def olustur(self) -> ft.Control:
        a = self.aktor
        eski = ft.TextField(label="Mevcut parola", password=True, can_reveal_password=True)
        yeni = ft.TextField(label="Yeni parola", password=True, can_reveal_password=True,
                            helper="En az 8 karakter, harf ve rakam")

        def degistir(_):
            token = self.app.guvenli(self.app.k.auth.parola_degistir, self.app.token, eski.value or "", yeni.value or "",
                                     basari="Parola değiştirildi. Diğer cihazlardaki oturumlar kapatıldı.")
            if token:
                self.app.token = token
                eski.value = yeni.value = ""
                self.app.page.update()

        bilgiler = [("Ad Soyad", a.tam_ad), ("E-posta", a.eposta), ("Telefon", a.telefon or "—"),
                    ("Rol", a.rol.etiket)]
        if isinstance(a, Hasta):
            bilgiler.append(("Doğum tarihi", a.dogum_tarihi.strftime("%d.%m.%Y") if a.dogum_tarihi else "—"))
        if isinstance(a, Personel):
            bilgiler.append(("Bölüm", a.bolum_adi or "—"))
        return ft.Column([
            baslik("Profil"),
            kart(ft.Column([ft.Row([ft.Text(e, width=120, color=ft.Colors.ON_SURFACE_VARIANT), ft.Text(d)])
                            for e, d in bilgiler])),
            kart(ft.Column([ft.Text("Parola değiştir", weight=ft.FontWeight.BOLD), eski, yeni,
                            ft.FilledButton("Parolayı değiştir", icon=ft.Icons.KEY, on_click=degistir)], spacing=10)),
            ft.OutlinedButton("Çıkış yap", icon=ft.Icons.LOGOUT, on_click=self.app.cikis),
        ], spacing=16, scroll=ft.ScrollMode.AUTO, expand=True)
