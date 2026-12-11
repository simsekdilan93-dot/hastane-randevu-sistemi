"""Ana sayfa (role göre özet) ve profil."""
from __future__ import annotations

from datetime import date, datetime

import flet as ft

from app.data.migrator import Migrator
from app.models import Hasta, Personel, Yonetici
from app.ui.bilesenler import (ANA_ACIK, ANA_KOYU, ANA_RENK, ANA_SOLUK, KENARLIK, MARKA, MARKA_ACIK, MARKA_KOYU,
                                MARKA_SOLUK, METIN, SOLUK_METIN, YUZEY, baslik, bos_durum, kart, rozet, sayi_karti,
                                simge_dairesi)
from app.ui.gorunumler.ortak import secenekler, tarih_metni
from app.ui.gorunumler.randevu import iptal_dugmesi
from app.ui.uygulama import Gorunum, bas_harfler


AY_KISA = ["OCA", "ŞUB", "MAR", "NİS", "MAY", "HAZ", "TEM", "AĞU", "EYL", "EKİ", "KAS", "ARA"]


def _bolum_basligi(metin: str) -> ft.Control:
    return ft.Text(metin, size=17, weight=ft.FontWeight.W_600, color=METIN)


def _ustunde_vurgula(kutu: ft.Container, normal: str, vurgu: str) -> None:
    def degisti(e):
        kutu.border = ft.Border.all(1, vurgu if e.data in (True, "true") else normal)
        kutu.update()
    kutu.on_hover = degisti


class AnaSayfaGorunumu(Gorunum):
    baslik = "Ana Sayfa"

    def _karsilama(self, a, alt: str) -> ft.Control:
        """Renk geçişli karşılama alanı (tüm roller). Row + expand: alan sayfa genişliğini kaplar."""
        return ft.Row([ft.Container(ft.Row([
            ft.Column([
                ft.Text(tarih_metni(date.today()).upper(), size=12, weight=ft.FontWeight.W_600, color=MARKA_SOLUK),
                ft.Text(f"Merhaba, {a.ad}", size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(alt, size=15, color=ft.Colors.with_opacity(0.9, ft.Colors.WHITE)),
            ], spacing=4, expand=True),
            ft.Icon(ft.Icons.LOCAL_HOSPITAL, size=84, color=ft.Colors.with_opacity(0.16, ft.Colors.WHITE)),
        ]), padding=ft.Padding.symmetric(horizontal=28, vertical=26), border_radius=20,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            gradient=ft.LinearGradient([MARKA_KOYU, MARKA, MARKA_ACIK], begin=ft.Alignment.TOP_LEFT,
                                       end=ft.Alignment.BOTTOM_RIGHT, stops=[0.0, 0.65, 1.0]), expand=True)])

    def _hizli(self, metin, alt, ikon, rota) -> ft.Control:
        icerik = kart(ft.Row([
            simge_dairesi(ikon),
            ft.Column([ft.Text(metin, size=15, weight=ft.FontWeight.W_600, color=METIN),
                       ft.Text(alt, size=12, color=SOLUK_METIN)], spacing=0, expand=True),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, color=SOLUK_METIN),
        ], spacing=14), padding=16)
        icerik.ink, icerik.on_click = True, lambda e: self.app.git(rota)
        _ustunde_vurgula(icerik, KENARLIK, ANA_ACIK)
        return ft.Container(icerik, col={"xs": 12, "md": 6})

    def _buyuk_secenek(self, metin, alt, ikon, rota, birincil=False) -> ft.Control:
        yazi = ft.Colors.WHITE if birincil else METIN
        kutu = ft.Container(ft.Row([
            ft.Container(ft.Icon(ikon, size=28, color=ft.Colors.WHITE if birincil else ANA_RENK), width=56, height=56,
                         border_radius=16, alignment=ft.Alignment.CENTER,
                         bgcolor=ft.Colors.with_opacity(0.18, ft.Colors.WHITE) if birincil else ANA_SOLUK),
            ft.Column([ft.Text(metin, size=16, weight=ft.FontWeight.BOLD, color=yazi),
                       ft.Text(alt, size=13, color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE) if birincil
                               else SOLUK_METIN)], spacing=2, expand=True),
            ft.Icon(ft.Icons.ARROW_FORWARD, color=yazi),
        ], spacing=16), padding=22, border_radius=18, ink=True, on_click=lambda e: self.app.git(rota),
            bgcolor=None if birincil else YUZEY, border=None if birincil else ft.Border.all(1, KENARLIK),
            gradient=ft.LinearGradient([MARKA, MARKA_ACIK], begin=ft.Alignment.CENTER_LEFT,
                                       end=ft.Alignment.CENTER_RIGHT) if birincil else None,
            shadow=ft.BoxShadow(blur_radius=18, color=ft.Colors.with_opacity(0.25, ANA_RENK),
                                offset=ft.Offset(0, 6)) if birincil else None)
        if not birincil:
            _ustunde_vurgula(kutu, KENARLIK, ANA_ACIK)
        return ft.Container(kutu, col={"xs": 12, "md": 6})

    def _takvim_yapragi(self, r) -> ft.Control:
        return ft.Container(ft.Column([
            ft.Container(ft.Text(AY_KISA[r.baslangic.month - 1], size=12, weight=ft.FontWeight.BOLD,
                                 color=ft.Colors.WHITE), bgcolor=MARKA, alignment=ft.Alignment.CENTER,
                         padding=ft.Padding.symmetric(vertical=4)),
            ft.Container(ft.Text(str(r.baslangic.day), size=28, weight=ft.FontWeight.BOLD, color=ANA_KOYU),
                         alignment=ft.Alignment.CENTER, expand=True),
        ], spacing=0), width=72, height=78, border_radius=14, bgcolor=YUZEY, border=ft.Border.all(1, KENARLIK),
            clip_behavior=ft.ClipBehavior.HARD_EDGE)

    def olustur(self) -> ft.Control:
        a = self.aktor
        ogeler: list[ft.Control] = []
        if isinstance(a, Hasta):
            randevular = self.app.k.randevu.randevularim(a)
            simdi = datetime.now()
            yaklasan = sorted([r for r in randevular if r.durum.aktif_mi and r.baslangic >= simdi],
                              key=lambda r: r.baslangic)
            ogeler.append(self._karsilama(a, "Bugün size nasıl yardımcı olabiliriz?"))
            acilan = [b for b in self.app.k.bekleme.listem(a) if b.durum.value == "bildirildi"]
            if acilan:
                b = acilan[0]
                ogeler.append(kart(ft.Row([
                    simge_dairesi(ft.Icons.NOTIFICATIONS_ACTIVE, ft.Colors.GREEN_700,
                                  ft.Colors.with_opacity(0.14, ft.Colors.GREEN)),
                    ft.Column([ft.Text("Bekleme listenizde yer açıldı", weight=ft.FontWeight.BOLD, color=METIN),
                               ft.Text(f"{b.bolum_adi} · {tarih_metni(b.acilan_baslangic)} "
                                       f"{b.acilan_baslangic:%H:%M}", size=13, color=SOLUK_METIN)],
                              spacing=2, expand=True),
                    ft.FilledButton("Görüntüle", on_click=lambda e: self.app.git("/randevularim")),
                ], spacing=14), padding=16))
            ogeler.append(_bolum_basligi("Ne yapmak istersiniz?"))
            ogeler.append(ft.ResponsiveRow([
                self._buyuk_secenek("Hangi bölüme gideceğimi bilmiyorum",
                                    "Şikâyetinizi yazın, size uygun bölümü önerelim.",
                                    ft.Icons.HEALING, "/belirti", birincil=True),
                self._buyuk_secenek("Bölümü biliyorum, randevu almak istiyorum",
                                    "Bölüm, gün ve saat seçerek randevu alın.",
                                    ft.Icons.EVENT_AVAILABLE, "/randevu-al"),
            ], spacing=14, run_spacing=14))
            ogeler.append(_bolum_basligi("Yaklaşan randevunuz"))
            if yaklasan:
                r = yaklasan[0]
                ayrinti = [
                    ft.Row([ft.Text(f"{r.bolum_adi}", size=17, weight=ft.FontWeight.BOLD, color=METIN),
                            rozet(r.durum.value)], spacing=10, wrap=True),
                    ft.Row([ft.Icon(ft.Icons.SCHEDULE, size=16, color=SOLUK_METIN),
                            ft.Text(f"{tarih_metni(r.baslangic)} · {r.baslangic:%H:%M}", color=METIN)], spacing=6),
                    ft.Row([ft.Icon(ft.Icons.PERSON_OUTLINE, size=16, color=SOLUK_METIN),
                            ft.Text(r.personel_adi or "—", color=SOLUK_METIN)], spacing=6),
                ]
                if r.hastane_adi:
                    ayrinti.append(ft.Row([ft.Icon(ft.Icons.LOCAL_HOSPITAL_OUTLINED, size=16, color=SOLUK_METIN),
                                           ft.Text(r.hastane_adi, color=SOLUK_METIN, expand=True)], spacing=6))
                ogeler.append(kart(ft.Column([
                    ft.Row([self._takvim_yapragi(r), ft.Column(ayrinti, spacing=4, expand=True)],
                           spacing=18, vertical_alignment=ft.CrossAxisAlignment.START),
                    ft.Divider(height=8),
                    ft.Row([iptal_dugmesi(self.app, a, r),
                            ft.TextButton(f"Tüm randevularım ({len(yaklasan)})", icon=ft.Icons.CHEVRON_RIGHT,
                                          on_click=lambda e: self.app.git("/randevularim"))],
                           wrap=True, spacing=8, run_spacing=4, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ], spacing=10)))
            else:
                ogeler.append(kart(bos_durum("Yaklaşan randevunuz yok. Yukarıdaki seçeneklerden randevu alabilirsiniz.",
                                             ft.Icons.EVENT_AVAILABLE)))
        else:
            liste = self.app.k.randevu.gunluk_liste(a, date.today())
            say = lambda *d: sum(1 for r in liste if r.durum.value in d)  # noqa: E731
            if isinstance(a, Personel):
                alt = f"{a.bolum_adi} · bugün {len(liste) - say('iptal')} randevunuz var"
            else:
                alt = "Sistemin bugünkü özeti"
            ogeler.append(self._karsilama(a, alt))
            ogeler.append(ft.ResponsiveRow([
                sayi_karti("Bugünkü randevu", str(len(liste) - say("iptal")), ft.Icons.EVENT),
                sayi_karti("Sırada bekleyen", str(say("geldi")), ft.Icons.PEOPLE, ft.Colors.ORANGE),
                sayi_karti("Tamamlanan", str(say("tamamlandi")), ft.Icons.CHECK_CIRCLE, ft.Colors.GREEN),
                sayi_karti("Gelmedi", str(say("gelmedi")), ft.Icons.PERSON_OFF, ft.Colors.RED),
            ], spacing=14, run_spacing=14))
            ogeler.append(_bolum_basligi("Hızlı erişim"))
            ogeler.append(ft.ResponsiveRow([
                self._hizli("Günlük randevu listesi", "Bugünkü hastalar ve durumları", ft.Icons.LIST_ALT, "/personel"),
                self._hizli("Sıra panosu", "Bekleme salonundaki sıra", ft.Icons.PEOPLE, "/sira"),
                self._hizli("Hasta geçmişi", "Önceki muayene ve randevular", ft.Icons.HISTORY, "/gecmis"),
                self._hizli("İstatistikler", "Doluluk, yoğunluk ve gelmeme oranı", ft.Icons.INSIGHTS, "/istatistik"),
            ], spacing=14, run_spacing=14))
            if isinstance(a, Yonetici):
                k = self.app.k
                ai = (f"açık ({k.ayarlar.ai_model})" if k.belirti.ai_kullanilabilir
                      else "kapalı (ANTHROPIC_API_KEY yok)")
                ogeler.append(_bolum_basligi("Sistem durumu"))
                ogeler.append(kart(ft.Column([
                    _bilgi_satiri(ft.Icons.STORAGE, "Veritabanı şema sürümü", str(Migrator(k.db).mevcut_surum())),
                    _bilgi_satiri(ft.Icons.NOTIFICATIONS_OUTLINED, "Bildirim kanalı", k.bildirim.saglayici.kanal),
                    _bilgi_satiri(ft.Icons.AUTO_AWESOME_OUTLINED, "Yapay zekâ yönlendirme", ai),
                ], spacing=12)))
        return ft.Column(ogeler, spacing=18, scroll=ft.ScrollMode.AUTO, expand=True)


def _bilgi_satiri(ikon, etiket: str, deger: str) -> ft.Control:
    return ft.Row([ft.Icon(ikon, size=20, color=SOLUK_METIN),
                   ft.Text(etiket, width=190, color=SOLUK_METIN),
                   ft.Text(deger, color=METIN, weight=ft.FontWeight.W_500, expand=True, selectable=True)],
                  spacing=12)


class ProfilGorunumu(Gorunum):
    baslik = "Profil"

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

        bilgiler = [(ft.Icons.EMAIL_OUTLINED, "E-posta", a.eposta), (ft.Icons.PHONE_OUTLINED, "Telefon", a.telefon or "—")]
        if isinstance(a, Hasta):
            bilgiler.append((ft.Icons.CAKE_OUTLINED, "Doğum tarihi",
                             a.dogum_tarihi.strftime("%d.%m.%Y") if a.dogum_tarihi else "—"))
            il = ft.Dropdown(label="İl (randevu için)", width=260, enable_filter=True, menu_height=400,
                             value=str(a.sehir_id) if a.sehir_id else None,
                             options=secenekler([(s.id, s.ad) for s in self.app.k.randevu.sehirler()]),
                             on_select=lambda e: self.app.guvenli(self.app.k.auth.sehir_sec, self.aktor,
                                                                  int(e.control.value) if e.control.value else None,
                                                                  basari="İl kaydedildi."))
        if isinstance(a, Personel):
            bilgiler.append((ft.Icons.MEDICAL_SERVICES_OUTLINED, "Bölüm", a.bolum_adi or "—"))
            bilgiler.append((ft.Icons.LOCAL_HOSPITAL_OUTLINED, "Hastane", a.hastane_adi or "—"))
        ust = kart(ft.Row([
            ft.CircleAvatar(content=ft.Text(bas_harfler(a.tam_ad), size=22, weight=ft.FontWeight.BOLD,
                                            color=ANA_KOYU), bgcolor=ANA_SOLUK, radius=34),
            ft.Column([ft.Text(a.tam_ad, size=20, weight=ft.FontWeight.BOLD, color=METIN),
                       ft.Container(ft.Text(a.rol.etiket, size=12, color=ANA_KOYU, weight=ft.FontWeight.W_600),
                                    bgcolor=ANA_SOLUK, border_radius=20,
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=3))],
                      spacing=6, expand=True),
        ], spacing=18))
        return ft.Column([
            baslik("Profil", "Hesap bilgileriniz ve güvenlik ayarları"),
            ust,
            kart(ft.Column([_bolum_basligi("Hesap bilgileri"),
                            *(_bilgi_satiri(i, e, d) for i, e, d in bilgiler),
                            *([il] if isinstance(a, Hasta) else [])], spacing=12)),
            kart(ft.Column([
                ft.Row([simge_dairesi(ft.Icons.LOCK_RESET, boyut=40), _bolum_basligi("Şifre değiştir")], spacing=12),
                ft.Text("Mevcut şifrenizi hatırlamıyorsanız çıkış yapıp giriş ekranındaki \"Şifremi unuttum\" "
                        "bağlantısını kullanın.", size=13, color=SOLUK_METIN),
                ft.Container(eski, width=420), ft.Container(yeni, width=420), ft.Container(tekrar, width=420),
                ft.Row([ft.FilledButton("Şifreyi değiştir", icon=ft.Icons.KEY, on_click=degistir)])],
                spacing=12)),
            kart(ft.Row([
                simge_dairesi(ft.Icons.DARK_MODE_OUTLINED, boyut=40),
                ft.Column([_bolum_basligi("Görünüm"),
                           ft.Text("Koyu tema gece kullanımında gözü daha az yorar. Tercih bu bilgisayarda saklanır.",
                                   size=13, color=SOLUK_METIN)], spacing=2, expand=True),
                ft.Switch(label="Koyu tema", value=self.app.koyu_tema, on_change=self.app.tema_degistir),
            ], spacing=12, wrap=False)),
            *([self._kvkk_karti(a)] if isinstance(a, Hasta) else []),
            ft.Row([ft.OutlinedButton("Çıkış yap", icon=ft.Icons.LOGOUT, on_click=self.app.cikis)]),
        ], spacing=18, scroll=ft.ScrollMode.AUTO, expand=True)

    def _kvkk_karti(self, a: Hasta) -> ft.Control:
        """KVKK m.11: verilerimi indir / hesabımı sil."""
        def indir(_):
            yol = self.app.guvenli(self.app.k.kvkk.dosyaya_yaz, a)
            if yol:
                self.app.mesaj(f"Verileriniz PDF olarak kaydedildi: {yol}")

        def sil(_):
            parola = ft.TextField(label="Şifreniz", password=True, can_reveal_password=True, autofocus=True)
            onay = ft.Checkbox(label="Hesabımın kalıcı olarak silineceğini anlıyorum.")
            dugme = ft.FilledButton("Hesabı sil", disabled=True, style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700))

            def isaretlendi(_):
                dugme.disabled = not onay.value
                dugme.update()

            def kapat(_=None):
                self.app.page.pop_dialog()

            def uygula(_):
                kapat()

                def islem():
                    self.app.k.kvkk.hesap_sil(a, parola.value or "")
                    return True
                if not self.app.guvenli(islem):
                    return
                self.app.token = None
                self.app.git("/giris")
                self.app.mesaj("Hesabınız silindi. Kişisel verileriniz anonimleştirildi.")

            onay.on_change = isaretlendi
            dugme.on_click = uygula
            self.app.page.show_dialog(ft.AlertDialog(
                modal=True, title=ft.Text("Hesabımı sil"),
                content=ft.Column([
                    ft.Text("Gelecek randevularınız iptal edilir, kişisel bilgileriniz silinir. Tıbbi kayıtlar "
                            "yasal saklama süresi boyunca kimliğinizden ayrılmış olarak kalır. Bu işlem geri alınamaz."),
                    parola, onay], tight=True, spacing=12, width=420),
                actions=[ft.TextButton("Vazgeç", on_click=kapat), dugme]))

        return kart(ft.Column([
            ft.Row([simge_dairesi(ft.Icons.PRIVACY_TIP_OUTLINED, boyut=40), _bolum_basligi("Kişisel verilerim (KVKK)")],
                   spacing=12),
            ft.Text("Sistemdeki tüm verilerinizin bir kopyasını PDF olarak masaüstünüze indirebilir ya da hesabınızı silebilirsiniz.",
                    size=13, color=SOLUK_METIN),
            ft.Row([ft.OutlinedButton("Verilerimi indir", icon=ft.Icons.DOWNLOAD, on_click=indir),
                    ft.TextButton("Hesabımı sil", icon=ft.Icons.DELETE_FOREVER_OUTLINED, on_click=sil,
                                  style=ft.ButtonStyle(color=ft.Colors.RED_700))], wrap=True, spacing=8),
        ], spacing=12))
