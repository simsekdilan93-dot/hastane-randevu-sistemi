# Arayüz (ekranlar)

Flet ile yazılmış ekranlar ve ortak arayüz parçaları.

11 dosya · 2462 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`app/ui/bilesenler.py`](#appuibilesenlerpy) — Tekrar kullanılan arayüz parçaları (renkler, kartlar, rozetler, basit grafikler).
- [`app/ui/gorunumler/ana.py`](#appuigorunumleranapy) — Ana sayfa (role göre özet) ve profil.
- [`app/ui/gorunumler/belirti.py`](#appuigorunumlerbelirtipy) — Belirti girişi ve bölüm yönlendirme ekranı (Hafta 7 + 10).
- [`app/ui/gorunumler/doktorlar.py`](#appuigorunumlerdoktorlarpy) — Yönetici: doktor ekleme, çalışma planı düzenleme, pasif/aktif yapma (sürüm 1.2, kurallar P1-P4).
- [`app/ui/gorunumler/gecmis.py`](#appuigorunumlergecmispy) — Hasta geçmişi ekranı (Hafta 11).
- [`app/ui/gorunumler/giris.py`](#appuigorunumlergirispy) — Giriş ve kayıt ekranları (Hafta 5).
- [`app/ui/gorunumler/ortak.py`](#appuigorunumlerortakpy) — Sayfalarda ortak kullanılan küçük yardımcılar.
- [`app/ui/gorunumler/personel.py`](#appuigorunumlerpersonelpy) — Personel ekranları: günlük randevu listesi ve sıra panosu (Hafta 6 + 12).
- [`app/ui/gorunumler/randevu.py`](#appuigorunumlerrandevupy) — Randevu alma ve hastanın randevuları (Hafta 6).
- [`app/ui/gorunumler/yonetim.py`](#appuigorunumleryonetimpy) — İstatistik panosu (Hafta 12) ve bildirim/AI günlüğü izleme (Hafta 9-10).
- [`app/ui/uygulama.py`](#appuiuygulamapy) — Arayüz kabuğu: yönlendirme (router), oturum koruması, menü, mesajlar.

---

## `app/ui/bilesenler.py`

**Ne işe yarar:** Tekrar kullanılan arayüz parçaları (renkler, kartlar, rozetler, basit grafikler).

**İçinde:** Fonksiyonlar: `baslik`, `kart`, `simge_dairesi`, `rozet`, `bilgi_kutusu`, `bos_durum`, `sayi_karti`, `yatay_cubuk_grafik`, `dikey_cubuk_grafik`, `adim`

**Dosya:** [`app/ui/bilesenler.py`](../../app/ui/bilesenler.py) · 158 satır

````python
"""Tekrar kullanılan arayüz parçaları (renkler, kartlar, rozetler, basit grafikler)."""
from __future__ import annotations

import flet as ft

# --- Palet ------------------------------------------------------------------------------
# Marka renkleri sabittir (renk geçişli tanıtım alanları her iki temada aynı görünür).
MARKA = "#0F766E"
MARKA_ACIK = "#14B8A6"
MARKA_KOYU = "#134E4A"
MARKA_SOLUK = "#CCFBF1"     # renk geçişi üstündeki ikincil yazı
# Arayüzün geri kalanı tema rollerini kullanır: açık/koyu temada değerleri uygulama.py'deki
# AÇIK_RENKLER / KOYU_RENKLER belirler, böylece aynı kod iki temada da okunaklı kalır.
ANA_RENK = ft.Colors.PRIMARY                  # düğmeler, seçili menü, vurgular
ANA_ACIK = MARKA_ACIK                         # üzerine gelince vurgulanan kenarlık
ANA_KOYU = ft.Colors.ON_PRIMARY_CONTAINER     # açık zemin üstündeki ana renkli yazı
ANA_SOLUK = ft.Colors.PRIMARY_CONTAINER       # seçili öğe zemini, simge daireleri
ZEMIN = ft.Colors.SURFACE_CONTAINER_LOW       # sayfa zemini (kartlar bunun üstünde durur)
YUZEY = ft.Colors.SURFACE                     # kart zemini
YUZEY_VURGU = ft.Colors.SURFACE_CONTAINER_HIGH
KENARLIK = ft.Colors.OUTLINE_VARIANT
METIN = ft.Colors.ON_SURFACE
SOLUK_METIN = ft.Colors.ON_SURFACE_VARIANT

# Durum renkleri: (açık zemin, koyu yazı) çifti; rozetler dolu değil "yumuşak" görünür
DURUM_TONLARI = {
    "mavi": ("#DBEAFE", "#1E40AF"), "mor": ("#E0E7FF", "#3730A3"), "turuncu": ("#FFEDD5", "#9A3412"),
    "yesil": ("#DCFCE7", "#166534"), "gri": ("#F1F5F9", "#475569"), "kirmizi": ("#FEE2E2", "#991B1B"),
}
_DURUM_TONU = {
    "planlandi": "mavi", "onaylandi": "mor", "geldi": "turuncu", "tamamlandi": "yesil", "iptal": "gri",
    "gelmedi": "kirmizi", "bekliyor": "mavi", "gonderildi": "yesil", "basarisiz": "kirmizi", "acil": "kirmizi",
}
DURUM_RENKLERI = {d: DURUM_TONLARI[t][1] for d, t in _DURUM_TONU.items()}
DURUM_ETIKETLERI = {
    "planlandi": "Planlandı", "onaylandi": "Onaylandı", "geldi": "Geldi (Sırada)", "tamamlandi": "Tamamlandı",
    "iptal": "İptal", "gelmedi": "Gelmedi", "bekliyor": "Bekliyor", "gonderildi": "Gönderildi",
    "basarisiz": "Başarısız", "acil": "Acil uyarı",
}


def baslik(metin: str, alt: str | None = None) -> ft.Control:
    ogeler: list[ft.Control] = [ft.Text(metin, size=26, weight=ft.FontWeight.BOLD, color=METIN)]
    if alt:
        ogeler.append(ft.Text(alt, size=14, color=SOLUK_METIN))
    return ft.Column(ogeler, spacing=2)


def kart(icerik: ft.Control, padding: int = 20, renk=None) -> ft.Container:
    """Beyaz, ince kenarlıklı, yumuşak gölgeli kart (Material Card yerine: daha sade görünür)."""
    return ft.Container(
        icerik, padding=padding, bgcolor=renk or YUZEY, border_radius=16,
        border=ft.Border.all(1, KENARLIK),
        shadow=ft.BoxShadow(blur_radius=12, spread_radius=0, color="#0A0F172A", offset=ft.Offset(0, 2)))


def simge_dairesi(ikon, renk=ANA_RENK, zemin=ANA_SOLUK, boyut: int = 44) -> ft.Container:
    """Açık renkli daire içinde simge (kartların ve seçeneklerin solunda)."""
    return ft.Container(ft.Icon(ikon, color=renk, size=boyut // 2), width=boyut, height=boyut,
                        border_radius=boyut // 2 if boyut < 48 else 14, bgcolor=zemin,
                        alignment=ft.Alignment.CENTER)


def rozet(durum: str) -> ft.Container:
    zemin, yazi = DURUM_TONLARI[_DURUM_TONU.get(durum, "gri")]
    etiket = DURUM_ETIKETLERI.get(durum, durum)
    return ft.Container(
        ft.Row([ft.Container(width=7, height=7, border_radius=4, bgcolor=yazi),
                ft.Text(etiket, size=12, color=yazi, weight=ft.FontWeight.W_600)],
               spacing=6, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor=zemin, padding=ft.Padding.symmetric(horizontal=10, vertical=4), border_radius=20,
        tooltip=f"Durum: {etiket}")


def bilgi_kutusu(metin: str, tur: str = "bilgi") -> ft.Container:
    renkler = {
        "bilgi": ("#EFF6FF", "#1E3A8A", "#BFDBFE", ft.Icons.INFO_OUTLINE),
        "uyari": ("#FFFBEB", "#78350F", "#FDE68A", ft.Icons.WARNING_AMBER),
        "hata": ("#FEF2F2", "#7F1D1D", "#FECACA", ft.Icons.ERROR_OUTLINE),
        "basari": ("#F0FDF4", "#14532D", "#BBF7D0", ft.Icons.CHECK_CIRCLE_OUTLINE),
    }
    arka, yazi, cizgi, ikon = renkler[tur]
    return ft.Container(
        ft.Row([ft.Icon(ikon, color=yazi, size=20), ft.Text(metin, color=yazi, expand=True, selectable=True)],
               vertical_alignment=ft.CrossAxisAlignment.START, spacing=10),
        bgcolor=arka, padding=ft.Padding.symmetric(horizontal=14, vertical=12), border_radius=12,
        border=ft.Border.all(1, cizgi))


def bos_durum(metin: str, ikon=ft.Icons.INBOX_OUTLINED) -> ft.Control:
    return ft.Container(
        ft.Column([simge_dairesi(ikon, SOLUK_METIN, YUZEY_VURGU, 64), ft.Text(metin, color=SOLUK_METIN)],
                  horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12),
        padding=30, alignment=ft.Alignment.CENTER)


def sayi_karti(etiket: str, deger: str, ikon, renk=ANA_RENK, aciklama: str | None = None) -> ft.Control:
    return ft.Container(
        kart(ft.Row([
            ft.Column([
                ft.Text(etiket, size=13, color=SOLUK_METIN, weight=ft.FontWeight.W_500),
                ft.Text(deger, size=28, weight=ft.FontWeight.BOLD, color=METIN),
                *([ft.Text(aciklama, size=11, color=SOLUK_METIN)] if aciklama else []),
            ], spacing=2, expand=True),
            simge_dairesi(ikon, renk, ft.Colors.with_opacity(0.12, renk)),
        ], vertical_alignment=ft.CrossAxisAlignment.START), padding=18),
        col={"xs": 6, "md": 3})


def yatay_cubuk_grafik(veriler: list[tuple[str, float, str]], renk=ANA_RENK, maks: float | None = None) -> ft.Control:
    """(etiket, değer, gösterilecek metin) listesinden yatay çubuk grafik.

    Çubuk uzunluğu değerle doğru orantılıdır ve eksen 0'dan başlar (yanıltıcı görsel olmaması için).
    """
    if not veriler:
        return bos_durum("Gösterilecek veri yok.", ft.Icons.BAR_CHART)
    maks = maks or max((d for _, d, _ in veriler), default=0) or 1
    satirlar = []
    for etiket, deger, metin in veriler:
        oran = max(0.0, min(1.0, deger / maks))
        satirlar.append(ft.Row([
            ft.Text(etiket, width=170, size=13, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, tooltip=etiket),
            # ProgressBar her ekran genişliğinde doğru oranda dolar
            ft.Container(ft.ProgressBar(value=oran, color=renk, bar_height=18,
                                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, border_radius=6),
                         expand=True, tooltip=f"{etiket}: {metin}"),
            ft.Text(metin, width=90, size=13, text_align=ft.TextAlign.RIGHT),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER))
    return ft.Column(satirlar, spacing=8)


def dikey_cubuk_grafik(veriler: list[tuple[str, int]], renk=ANA_RENK, yukseklik: int = 140) -> ft.Control:
    if not veriler or not any(d for _, d in veriler):
        return bos_durum("Gösterilecek veri yok.", ft.Icons.BAR_CHART)
    maks = max(d for _, d in veriler) or 1
    sutunlar = []
    for etiket, deger in veriler:
        h = int(yukseklik * deger / maks)
        sutunlar.append(ft.Column([
            ft.Text(str(deger), size=11),
            ft.Container(width=26, height=max(h, 2), bgcolor=renk, border_radius=ft.BorderRadius.only(top_left=4, top_right=4),
                         tooltip=f"{etiket}: {deger}"),
            ft.Text(etiket, size=11),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.END, spacing=2))
    return ft.Row(sutunlar, alignment=ft.MainAxisAlignment.SPACE_AROUND,
                  vertical_alignment=ft.CrossAxisAlignment.END, scroll=ft.ScrollMode.AUTO)


def adim(numara: int, metin: str, alt: str | None = None) -> ft.Control:
    """Adım adım akışlarda numaralı başlık (ör. "1  Bölüm seçin")."""
    yazi: list[ft.Control] = [ft.Text(metin, size=17, weight=ft.FontWeight.BOLD)]
    if alt:
        yazi.append(ft.Text(alt, size=13, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Row([
        ft.Container(ft.Text(str(numara), color=ft.Colors.ON_PRIMARY, weight=ft.FontWeight.BOLD),
                     width=30, height=30, border_radius=15, bgcolor=ft.Colors.PRIMARY, alignment=ft.Alignment.CENTER),
        ft.Column(yazi, spacing=0, expand=True),
    ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER)
````

---

## `app/ui/gorunumler/ana.py`

**Ne işe yarar:** Ana sayfa (role göre özet) ve profil.

**İçinde:** Sınıflar: `AnaSayfaGorunumu`, `ProfilGorunumu` · Fonksiyonlar: `_bolum_basligi`, `_ustunde_vurgula`, `_bilgi_satiri`

**Dosya:** [`app/ui/gorunumler/ana.py`](../../app/ui/gorunumler/ana.py) · 301 satır

````python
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
````

---

## `app/ui/gorunumler/belirti.py`

**Ne işe yarar:** Belirti girişi ve bölüm yönlendirme ekranı (Hafta 7 + 10).

**İçinde:** Sınıflar: `BelirtiGorunumu`

**Dosya:** [`app/ui/gorunumler/belirti.py`](../../app/ui/gorunumler/belirti.py) · 152 satır

````python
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
````

---

## `app/ui/gorunumler/doktorlar.py`

**Ne işe yarar:** Yönetici: doktor ekleme, çalışma planı düzenleme, pasif/aktif yapma (sürüm 1.2, kurallar P1-P4).

**İçinde:** Sınıflar: `DoktorYonetimiGorunumu` · Fonksiyonlar: `plan_duzenleyici`, `plandan_girdi`

**Dosya:** [`app/ui/gorunumler/doktorlar.py`](../../app/ui/gorunumler/doktorlar.py) · 183 satır

````python
"""Yönetici: doktor ekleme, çalışma planı düzenleme, pasif/aktif yapma (sürüm 1.2, kurallar P1-P4)."""
from __future__ import annotations

from typing import Callable

import flet as ft

from app.models import Personel, Rol
from app.services.personel_yonetimi import SLOT_SURELERI, UNVANLAR, PlanGirdisi
from app.ui.bilesenler import (ANA_KOYU, ANA_SOLUK, METIN, SOLUK_METIN, baslik, bilgi_kutusu, bos_durum, kart,
                               simge_dairesi)
from app.ui.gorunumler.ortak import GUN_KISA, plan_ozeti, secenekler
from app.ui.uygulama import Gorunum, bas_harfler

SAATLER = [f"{s:02d}:{d:02d}" for s in range(7, 21) for d in (0, 30)] + ["21:00"]


def plan_duzenleyici(plan: PlanGirdisi) -> tuple[ft.Control, Callable[[], PlanGirdisi]]:
    """Gün kutucukları + başlangıç/bitiş + randevu süresi. İkinci değer formdaki planı okur."""
    gunler = [ft.Checkbox(label=ad, value=i in plan.gunler) for i, ad in enumerate(GUN_KISA)]
    bas = ft.Dropdown(label="Başlangıç", width=130, menu_height=300, value=plan.baslangic,
                      options=secenekler([(s, s) for s in SAATLER]))
    bit = ft.Dropdown(label="Bitiş", width=130, menu_height=300, value=plan.bitis,
                      options=secenekler([(s, s) for s in SAATLER]))
    slot = ft.Dropdown(label="Randevu süresi", width=160, value=str(plan.slot_dakika),
                       options=secenekler([(s, f"{s} dakika") for s in SLOT_SURELERI]))

    def oku() -> PlanGirdisi:
        return PlanGirdisi([i for i, c in enumerate(gunler) if c.value], bas.value or "", bit.value or "",
                           int(slot.value or 0))

    return ft.Column([
        ft.Text("Çalışma günleri", size=13, color=SOLUK_METIN),
        # Sabit genişlikli kutular: Checkbox kendi başına satırı kaplayıp alt alta dizilmesin
        ft.Row([ft.Container(c, width=86) for c in gunler], wrap=True, spacing=0, run_spacing=0),
        ft.Row([bas, bit, slot], wrap=True, spacing=12, run_spacing=12),
    ], spacing=8), oku


def plandan_girdi(plan) -> PlanGirdisi:
    if not plan:
        return PlanGirdisi()
    return PlanGirdisi([p.haftanin_gunu for p in plan], plan[0].baslangic, plan[0].bitis, plan[0].slot_dakika)


class DoktorYonetimiGorunumu(Gorunum):
    baslik = "Doktorlar"
    roller = (Rol.YONETICI,)

    def olustur(self) -> ft.Control:
        k, a = self.app.k, self.aktor
        sehirler = k.randevu.sehirler()
        bolumler = k.randevu.bolumler()
        varsayilan = next((s.id for s in sehirler if s.ad == "Ankara"), sehirler[0].id if sehirler else None)
        sehir_id = self.parametreler.get("sehir_id", varsayilan)
        bolum_id = self.parametreler.get("bolum_id")
        yeni = self.parametreler.get("yeni", False)
        duzenlenen = self.parametreler.get("duzenlenen")

        def git(**degisen):
            p = {"sehir_id": sehir_id, "bolum_id": bolum_id, **degisen}
            self.app.git("/doktorlar", **p)

        il = ft.Dropdown(label="İl", width=220, enable_filter=True, menu_height=400,
                         value=str(sehir_id) if sehir_id else None,
                         options=secenekler([(s.id, s.ad) for s in sehirler]),
                         on_select=lambda e: git(sehir_id=int(e.control.value) if e.control.value else None))
        bolum = ft.Dropdown(label="Bölüm", width=260, enable_filter=True, menu_height=400,
                            value=str(bolum_id) if bolum_id else "",
                            options=secenekler([(b.id, b.ad) for b in bolumler], bos="Tüm bölümler"),
                            on_select=lambda e: git(bolum_id=int(e.control.value) if e.control.value else None))
        doktorlar = self.app.guvenli(k.personel_yonetimi.doktorlar, a, sehir_id, bolum_id) or []
        ogeler: list[ft.Control] = [
            baslik("Doktorlar", "Doktor ekleyin, çalışma saatlerini düzenleyin ya da pasif yapın."),
            ft.Row([il, bolum, ft.FilledButton("Yeni doktor", icon=ft.Icons.PERSON_ADD_ALT,
                                               on_click=lambda e: git(yeni=True))],
                   wrap=True, spacing=12, run_spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ]
        if yeni:
            ogeler.append(self._yeni_form(sehirler, bolumler, sehir_id, bolum_id, git))
        aktif_sayi = sum(1 for d in doktorlar if d.aktif)
        ogeler.append(ft.Text(f"{len(doktorlar)} doktor · {aktif_sayi} aktif", size=13, color=SOLUK_METIN))
        if not doktorlar:
            ogeler.append(kart(bos_durum("Bu seçimde doktor yok.", ft.Icons.PERSON_OFF)))
        ogeler.extend(self._doktor_karti(d, d.personel_id == duzenlenen, git) for d in doktorlar)
        return ft.Column(ogeler, spacing=16, scroll=ft.ScrollMode.AUTO, expand=True)

    # ------------------------------------------------------------------
    def _doktor_karti(self, d: Personel, duzenleniyor: bool, git) -> ft.Control:
        k, a = self.app.k, self.aktor
        plan = k.personel_yonetimi.plan(d.personel_id)

        def aktiflik(_):
            hedef = not d.aktif

            def uygula():
                self.app.guvenli(k.personel_yonetimi.aktiflik_degistir, a, d.personel_id, hedef,
                                 basari=f"{d.tam_ad} {'aktif' if hedef else 'pasif'} yapıldı.")
                git()
            if hedef:
                uygula()
            else:
                self.app.onayla("Doktoru pasif yap",
                                f"{d.tam_ad} giriş yapamaz ve hastalar ondan randevu alamaz. "
                                "Gelecek randevusu varsa işlem yapılmaz.", uygula, "Pasif yap", tehlikeli=True)

        ust = ft.Row([
            ft.CircleAvatar(content=ft.Text(bas_harfler(d.tam_ad), weight=ft.FontWeight.BOLD, color=ANA_KOYU),
                            bgcolor=ANA_SOLUK, radius=22),
            ft.Column([
                ft.Text(d.tam_ad, size=16, weight=ft.FontWeight.BOLD, color=METIN),
                ft.Text(f"{d.bolum_adi or '—'} · {d.hastane_adi or '—'}", size=13, color=SOLUK_METIN),
                ft.Row([ft.Icon(ft.Icons.SCHEDULE, size=14, color=SOLUK_METIN),
                        ft.Text(f"{plan_ozeti(plan)}" + (f" · {plan[0].slot_dakika} dk" if plan else ""),
                                size=13, color=SOLUK_METIN)], spacing=4),
            ], spacing=2, expand=True),
            ft.Container(
                ft.Text("Aktif" if d.aktif else "Pasif", size=12, weight=ft.FontWeight.W_600,
                        color=ANA_KOYU if d.aktif else SOLUK_METIN),
                bgcolor=ANA_SOLUK if d.aktif else ft.Colors.SURFACE_CONTAINER_HIGHEST, border_radius=20,
                padding=ft.Padding.symmetric(horizontal=10, vertical=3)),
        ], spacing=14, vertical_alignment=ft.CrossAxisAlignment.START)
        dugmeler = ft.Row([
            ft.OutlinedButton("Planı düzenle", icon=ft.Icons.EDIT_CALENDAR_OUTLINED,
                              on_click=lambda e: git(duzenlenen=None if duzenleniyor else d.personel_id)),
            ft.TextButton("Pasif yap" if d.aktif else "Aktif yap",
                          icon=ft.Icons.PERSON_OFF_OUTLINED if d.aktif else ft.Icons.PERSON_OUTLINE,
                          on_click=aktiflik),
        ], wrap=True, spacing=8)
        satirlar: list[ft.Control] = [ust, dugmeler]
        if duzenleniyor:
            duzenleyici, oku = plan_duzenleyici(plandan_girdi(plan))

            def kaydet(_):
                if self.app.guvenli(lambda: k.personel_yonetimi.plan_guncelle(a, d.personel_id, oku()) or True,
                                    basari="Çalışma planı kaydedildi."):
                    git()
            satirlar += [ft.Divider(height=8), duzenleyici,
                         bilgi_kutusu("Gelecek randevuları plan dışında bırakan değişiklik kaydedilmez; "
                                      "önce o randevular taşınmalı ya da iptal edilmeli."),
                         ft.Row([ft.FilledButton("Planı kaydet", icon=ft.Icons.SAVE, on_click=kaydet),
                                 ft.TextButton("Vazgeç", on_click=lambda e: git())], spacing=8)]
        return kart(ft.Column(satirlar, spacing=10), padding=16)

    def _yeni_form(self, sehirler, bolumler, sehir_id, bolum_id, git) -> ft.Control:
        k, a = self.app.k, self.aktor
        ad = ft.TextField(label="Ad", width=200)
        soyad = ft.TextField(label="Soyad", width=200)
        unvan = ft.Dropdown(label="Unvan", width=160, value=UNVANLAR[0], options=secenekler([(u, u) for u in UNVANLAR]))
        eposta = ft.TextField(label="E-posta", width=300, keyboard_type=ft.KeyboardType.EMAIL)
        telefon = ft.TextField(label="Telefon (isteğe bağlı)", width=200, keyboard_type=ft.KeyboardType.PHONE)
        il = ft.Dropdown(label="İl", width=220, enable_filter=True, menu_height=400,
                         value=str(sehir_id) if sehir_id else None,
                         options=secenekler([(s.id, s.ad) for s in sehirler]))
        bolum = ft.Dropdown(label="Bölüm", width=260, enable_filter=True, menu_height=400,
                            value=str(bolum_id) if bolum_id else None,
                            options=secenekler([(b.id, b.ad) for b in bolumler]))
        sifre = ft.TextField(label="Geçici şifre", width=240, password=True, can_reveal_password=True,
                             helper="En az 8 karakter, harf ve rakam")
        duzenleyici, oku = plan_duzenleyici(PlanGirdisi())

        def ekle(_):
            p = self.app.guvenli(k.personel_yonetimi.doktor_ekle, a, ad=ad.value or "", soyad=soyad.value or "",
                                 unvan=unvan.value or "", eposta=eposta.value or "",
                                 sehir_id=int(il.value) if il.value else None,
                                 bolum_id=int(bolum.value) if bolum.value else None,
                                 gecici_sifre=sifre.value or "", plan=oku(), telefon=telefon.value or None)
            if p:
                self.app.mesaj(f"{p.tam_ad} eklendi. Geçici şifreyi doktora güvenli bir yoldan iletin.")
                git(sehir_id=p.sehir_id, bolum_id=p.bolum_id)

        return kart(ft.Column([
            ft.Row([simge_dairesi(ft.Icons.PERSON_ADD_ALT, boyut=40),
                    ft.Text("Yeni doktor", size=17, weight=ft.FontWeight.W_600, color=METIN)], spacing=12),
            ft.Row([unvan, ad, soyad], wrap=True, spacing=12, run_spacing=12),
            ft.Row([eposta, telefon], wrap=True, spacing=12, run_spacing=12),
            ft.Row([il, bolum], wrap=True, spacing=12, run_spacing=12),
            ft.Text("Doktor ilin ilk hastanesine atanır.", size=12, color=SOLUK_METIN),
            duzenleyici,
            ft.Row([sifre], wrap=True),
            ft.Row([ft.FilledButton("Doktoru ekle", icon=ft.Icons.CHECK, on_click=ekle),
                    ft.TextButton("Vazgeç", on_click=lambda e: git())], spacing=8),
        ], spacing=12))
````

---

## `app/ui/gorunumler/gecmis.py`

**Ne işe yarar:** Hasta geçmişi ekranı (Hafta 11).

**İçinde:** Sınıflar: `GecmisGorunumu`

**Dosya:** [`app/ui/gorunumler/gecmis.py`](../../app/ui/gorunumler/gecmis.py) · 98 satır

````python
"""Hasta geçmişi ekranı (Hafta 11)."""
from __future__ import annotations

import flet as ft

from app.models import Hasta, Personel, RandevuDurumu, Yonetici
from app.services.gecmis_servisi import GecmisFiltresi
from app.ui.bilesenler import DURUM_RENKLERI, baslik, bilgi_kutusu, bos_durum, kart, rozet
from app.ui.gorunumler.ortak import secenekler, tarih_secici
from app.ui.uygulama import Gorunum


class GecmisGorunumu(Gorunum):
    baslik = "Geçmiş"

    def olustur(self) -> ft.Control:
        a = self.aktor
        filtre = GecmisFiltresi()
        durum = {"hasta_id": self.parametreler.get("hasta_id")}
        sonuc = ft.Column(spacing=8)
        page = self.app.page

        def yukle():
            sonuc.controls.clear()
            if not isinstance(a, Hasta) and not durum["hasta_id"]:
                sonuc.controls.append(bilgi_kutusu("Geçmişini görmek istediğiniz hastayı listeden seçin."))
                return
            cevap = self.app.guvenli(self.app.k.gecmis.gecmis, self.aktor, durum["hasta_id"], filtre)
            if not cevap:
                return
            ogeler, ozet = cevap
            sonuc.controls.append(ft.Row([
                ft.Chip(label=ft.Text(f"Randevu: {ozet.toplam_randevu}")),
                ft.Chip(label=ft.Text(f"Tamamlanan: {ozet.tamamlanan}")),
                ft.Chip(label=ft.Text(f"İptal: {ozet.iptal}")),
                ft.Chip(label=ft.Text(f"Gelmedi: {ozet.gelmedi}")),
                ft.Chip(label=ft.Text(f"Yönlendirme: {ozet.yonlendirme}")),
            ], wrap=True))
            if not ogeler:
                sonuc.controls.append(bos_durum("Filtreye uyan kayıt yok."))
            for o in ogeler:
                ikon = ft.Icons.EVENT if o.tur == "randevu" else ft.Icons.HEALING
                renk = DURUM_RENKLERI.get(o.durum or "", ft.Colors.TEAL)
                sonuc.controls.append(kart(ft.Column([
                    ft.Row([ft.Icon(ikon, color=renk),
                            ft.Text(o.baslik, weight=ft.FontWeight.BOLD, expand=True),
                            *([rozet(o.durum)] if o.durum else [])]),
                    ft.Text(f"{o.zaman:%d.%m.%Y %H:%M}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Text(o.detay, size=13, selectable=True),
                    *([ft.ExpansionTile(title=ft.Text("Ayrıntı", size=12), dense=True,
                                        controls=[ft.Text(s, size=12, selectable=True) for s in o.alt_satirlar])]
                      if o.alt_satirlar else []),
                ], spacing=4), padding=12))

        def yenile(_=None):
            yukle()
            page.update()

        def ayarla(alan, deger):
            setattr(filtre, alan, deger)
            yenile()

        filtre_satiri = ft.Row([
            tarih_secici(page, "Başlangıç", None, lambda d: ayarla("bas", d), temizlenebilir=True),
            tarih_secici(page, "Bitiş", None, lambda d: ayarla("bit", d), temizlenebilir=True),
            ft.Dropdown(label="Tür", width=170, value="", options=secenekler(
                [("randevu", "Randevular"), ("yonlendirme", "Yönlendirmeler")], bos="Tümü"),
                on_select=lambda e: ayarla("tur", e.control.value or None)),
            ft.Dropdown(label="Durum", width=170, value="", options=secenekler(
                [(d.value, d.etiket) for d in RandevuDurumu], bos="Tümü"),
                on_select=lambda e: ayarla("durum", e.control.value or None)),
        ], wrap=True, spacing=8, run_spacing=8)
        if isinstance(a, Yonetici):
            filtre_satiri.controls.append(ft.Dropdown(
                label="Bölüm", width=220, value="", on_select=lambda e: ayarla("bolum_id", int(e.control.value) if e.control.value else None),
                options=secenekler([(b.id, b.ad) for b in self.app.k.randevu.bolumler()], bos="Tümü")))

        ust: list[ft.Control] = [baslik("Geçmişim" if isinstance(a, Hasta) else "Hasta Geçmişi")]
        if not isinstance(a, Hasta):
            if isinstance(a, Personel):
                ust.append(bilgi_kutusu(f"Yalnızca {a.bolum_adi} bölümünde kaydı olan hastaları ve bu "
                                        "bölümle ilgili kayıtlarını görebilirsiniz.", "bilgi"))
            hasta_dd = ft.Dropdown(label="Hasta", expand=True, enable_filter=True, enable_search=True,
                                   value=str(durum["hasta_id"]) if durum["hasta_id"] else None)

            def ara(_=None):
                hastalar = self.app.guvenli(self.app.k.gecmis.hasta_listesi, self.aktor) or []
                hasta_dd.options = secenekler([(h.hasta_id, f"{h.tam_ad} ({h.eposta})") for h in hastalar])

            def hasta_sec(e):
                durum["hasta_id"] = int(e.control.value) if e.control.value else None
                yenile()

            hasta_dd.on_select = hasta_sec
            ara()
            ust.append(hasta_dd)
        yukle()
        return ft.Column([*ust, filtre_satiri, sonuc], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
````

---

## `app/ui/gorunumler/giris.py`

**Ne işe yarar:** Giriş ve kayıt ekranları (Hafta 5).

**İçinde:** Sınıflar: `GirisGorunumu`, `KayitGorunumu`, `SifremiUnuttumGorunumu`, `EpostaDogrulaGorunumu` · Fonksiyonlar: `eposta_dogrulamaya_git`, `_tanitim_paneli`, `_form_basligi`, `_ekran`

**Dosya:** [`app/ui/gorunumler/giris.py`](../../app/ui/gorunumler/giris.py) · 346 satır

````python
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
````

---

## `app/ui/gorunumler/ortak.py`

**Ne işe yarar:** Sayfalarda ortak kullanılan küçük yardımcılar.

**İçinde:** Fonksiyonlar: `tarih_metni`, `_yerel_tarih`, `tarih_secici`, `secenekler`, `yukleniyor`, `plan_ozeti`

**Dosya:** [`app/ui/gorunumler/ortak.py`](../../app/ui/gorunumler/ortak.py) · 80 satır

````python
"""Sayfalarda ortak kullanılan küçük yardımcılar."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Callable

import flet as ft

GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
# İlk 3 harf belirsizdir (Pazartesi/Pazar = "Paz", Cuma/Cumartesi = "Cum"): standart kısaltmalar
GUN_KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık"]


def tarih_metni(g: date | datetime, gun_adi: bool = True) -> str:
    metin = f"{g.day} {AYLAR[g.month - 1]} {g.year}"
    return f"{metin}, {GUNLER[g.weekday()]}" if gun_adi else metin


def _yerel_tarih(deger) -> date | None:
    if deger is None:
        return None
    if isinstance(deger, datetime):
        if deger.tzinfo is not None:      # DatePicker UTC dönebilir: yerel saate çevir
            deger = deger.astimezone()
        return deger.date()
    return deger


def tarih_secici(page: ft.Page, etiket: str, deger: date | None, degisti: Callable[[date | None], None],
                 ilk: date | None = None, son: date | None = None, temizlenebilir: bool = False) -> ft.Control:
    """Tıklanınca takvim açan düğme. Mobilde de klavyesiz tarih seçimi sağlar."""
    dugme = ft.OutlinedButton(f"{etiket}: {deger.strftime('%d.%m.%Y') if deger else '—'}",
                              icon=ft.Icons.CALENDAR_TODAY)

    def secildi(e):
        yeni = _yerel_tarih(e.control.value)
        dugme.content = f"{etiket}: {yeni.strftime('%d.%m.%Y') if yeni else '—'}"
        dugme.update()
        degisti(yeni)

    def ac(_):
        page.show_dialog(ft.DatePicker(
            value=datetime.combine(deger or date.today(), datetime.min.time()),
            first_date=datetime.combine(ilk or date(1900, 1, 1), datetime.min.time()),
            last_date=datetime.combine(son or date.today() + timedelta(days=365), datetime.min.time()),
            help_text=etiket, cancel_text="Vazgeç", confirm_text="Seç", on_change=secildi))

    dugme.on_click = ac
    if not temizlenebilir:
        return dugme

    def temizle(_):
        dugme.content = f"{etiket}: —"
        dugme.update()
        degisti(None)

    return ft.Row([dugme, ft.IconButton(ft.Icons.CLEAR, tooltip=f"{etiket} filtresini kaldır", on_click=temizle)],
                  spacing=0, tight=True)


def secenekler(ogeler: list[tuple], bos: str | None = None) -> list[ft.DropdownOption]:
    """[(anahtar, metin)] -> Dropdown seçenekleri. bos verilirse başa 'hepsi' seçeneği eklenir."""
    liste = [ft.DropdownOption(key="", text=bos)] if bos else []
    return liste + [ft.DropdownOption(key=str(a), text=m) for a, m in ogeler]


def yukleniyor(metin: str = "Yükleniyor...") -> ft.Control:
    return ft.Row([ft.ProgressRing(width=20, height=20, stroke_width=2), ft.Text(metin)])


def plan_ozeti(plan) -> str:
    """Çalışma planından 'Pzt, Çar, Cum · 08:30–12:30' gibi kısa bilgi."""
    plan = sorted(plan, key=lambda x: x.haftanin_gunu)
    if not plan:
        return "Çalışma planı yok"
    gunler = ("Hafta içi her gün" if [x.haftanin_gunu for x in plan] == [0, 1, 2, 3, 4]
              else ", ".join(GUN_KISA[x.haftanin_gunu] for x in plan))
    return f"{gunler} · {plan[0].baslangic}–{plan[0].bitis}"
````

---

## `app/ui/gorunumler/personel.py`

**Ne işe yarar:** Personel ekranları: günlük randevu listesi ve sıra panosu (Hafta 6 + 12).

**İçinde:** Sınıflar: `PersonelGorunumu`, `SiraPanosuGorunumu`

**Dosya:** [`app/ui/gorunumler/personel.py`](../../app/ui/gorunumler/personel.py) · 168 satır

````python
"""Personel ekranları: günlük randevu listesi ve sıra panosu (Hafta 6 + 12)."""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta

import flet as ft

from app.models import Personel, Randevu, RandevuDurumu, Rol, Yonetici
from app.ui.bilesenler import baslik, bos_durum, kart, rozet
from app.ui.gorunumler.ortak import secenekler, tarih_metni, tarih_secici
from app.ui.uygulama import Gorunum

AKSIYONLAR = [
    (RandevuDurumu.ONAYLANDI, "Onayla", ft.Icons.THUMB_UP_OUTLINED),
    (RandevuDurumu.GELDI, "Geldi", ft.Icons.LOGIN),
    (RandevuDurumu.TAMAMLANDI, "Tamamlandı", ft.Icons.CHECK),
    (RandevuDurumu.GELMEDI, "Gelmedi", ft.Icons.PERSON_OFF),
    (RandevuDurumu.IPTAL, "İptal", ft.Icons.CANCEL_OUTLINED),
]


class PersonelGorunumu(Gorunum):
    baslik = "Günlük Randevular"
    roller = (Rol.PERSONEL, Rol.YONETICI)

    def olustur(self) -> ft.Control:
        a = self.aktor
        gun = self.parametreler.get("gun") or date.today()
        bolum_id = self.parametreler.get("bolum_id")
        liste = self.app.k.randevu.gunluk_liste(a, gun, bolum_id=bolum_id)

        def git(yeni_gun=None, yeni_bolum=bolum_id):
            self.app.git("/personel", gun=yeni_gun or gun, bolum_id=yeni_bolum)

        ust = ft.Row([
            ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Önceki gün", on_click=lambda e: git(gun - timedelta(days=1))),
            tarih_secici(self.app.page, "Gün", gun, lambda d: git(d), ilk=date.today() - timedelta(days=365)),
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Sonraki gün", on_click=lambda e: git(gun + timedelta(days=1))),
            ft.TextButton("Bugün", on_click=lambda e: git(date.today())),
        ], wrap=True)
        if isinstance(a, Yonetici):
            ust.controls.append(ft.Dropdown(
                label="Bölüm", width=230, value=str(bolum_id) if bolum_id else "",
                options=secenekler([(b.id, b.ad) for b in self.app.k.randevu.bolumler()], bos="Tüm bölümler"),
                on_select=lambda e: git(gun, int(e.control.value) if e.control.value else None)))

        aktif = [r for r in liste if r.durum is not RandevuDurumu.IPTAL]
        govde: list[ft.Control] = [
            baslik("Günlük Randevular", f"{tarih_metni(gun)} · {len(aktif)} randevu"
                   + (f" · {a.bolum_adi}" if isinstance(a, Personel) else "")),
            ust,
        ]
        if not liste:
            govde.append(bos_durum("Bu gün için randevu yok.", ft.Icons.EVENT_BUSY))
        bugun_mu = gun <= date.today()
        for r in liste:
            dugmeler = [ft.OutlinedButton(etiket, icon=ikon, on_click=lambda e, r=r, y=y: self._degistir(r, y))
                        for y, etiket, ikon in AKSIYONLAR
                        if r.durum.gecebilir_mi(y) and (bugun_mu or y in (RandevuDurumu.ONAYLANDI, RandevuDurumu.IPTAL))]
            govde.append(kart(ft.Column([
                ft.Row([ft.Text(f"{r.baslangic:%H:%M}", size=18, weight=ft.FontWeight.BOLD),
                        ft.Column([ft.Text(r.hasta_adi, weight=ft.FontWeight.W_600),
                                   ft.Text(f"{r.personel_adi} · {r.bolum_adi}", size=12,
                                           color=ft.Colors.ON_SURFACE_VARIANT)], spacing=0, expand=True),
                        rozet(r.durum.value)]),
                *([ft.Text(f"Not: {r.notlar}", size=12)] if r.notlar else []),
                ft.Row([*dugmeler,
                        ft.TextButton("Geçmiş", icon=ft.Icons.HISTORY,
                                      on_click=lambda e, r=r: self.app.git("/gecmis", hasta_id=r.hasta_id)),
                        ft.TextButton("Not", icon=ft.Icons.EDIT_NOTE, on_click=lambda e, r=r: self._not(r))],
                       wrap=True, spacing=4),
            ], spacing=6), padding=12))
        return ft.Column(govde, spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)

    def _degistir(self, r: Randevu, yeni: RandevuDurumu):
        if yeni is RandevuDurumu.IPTAL:
            neden = ft.TextField(label="İptal nedeni (zorunlu)", autofocus=True)

            def iptal(_):
                self.app.page.pop_dialog()
                if self.app.guvenli(self.app.k.randevu.iptal_et, self.aktor, r.id, neden.value,
                                    basari="Randevu iptal edildi; hastaya bildirim gönderilecek."):
                    self.app.yenile()
            self.app.page.show_dialog(ft.AlertDialog(
                title=ft.Text(f"{r.hasta_adi} — {r.baslangic:%H:%M}"), content=neden,
                actions=[ft.TextButton("Vazgeç", on_click=lambda e: self.app.page.pop_dialog()),
                         ft.FilledButton("İptal et", on_click=iptal)]))
            return
        if self.app.guvenli(self.app.k.randevu.durum_degistir, self.aktor, r.id, yeni,
                            basari=f"Durum: {yeni.etiket}"):
            self.app.yenile()

    def _not(self, r: Randevu):
        alan = ft.TextField(label="Not (hasta görmez)", value=r.notlar or "", multiline=True, min_lines=2)

        def kaydet(_):
            self.app.page.pop_dialog()
            self.app.guvenli(self.app.k.randevu.not_ekle, self.aktor, r.id, alan.value or "", basari="Not kaydedildi.")
            self.app.yenile()
        self.app.page.show_dialog(ft.AlertDialog(title=ft.Text("Randevu notu"), content=alan, actions=[
            ft.TextButton("Vazgeç", on_click=lambda e: self.app.page.pop_dialog()),
            ft.FilledButton("Kaydet", on_click=kaydet)]))


class SiraPanosuGorunumu(Gorunum):
    """Bugünün bekleme sırası. 20 saniyede bir otomatik yenilenir."""

    baslik = "Sıra Panosu"
    roller = (Rol.PERSONEL, Rol.YONETICI)
    YENILEME_SN = 20

    def __init__(self, app, **p):
        super().__init__(app, **p)
        self._aktif = True
        self._alan = ft.Column(spacing=12)
        self._zaman = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)

    def kapat(self) -> None:
        self._aktif = False

    def _doldur(self) -> None:
        siralar = self.app.k.istatistik.sira_panosu(self.aktor, self.parametreler.get("bolum_id"))
        self._zaman.value = f"Son güncelleme: {datetime.now():%H:%M:%S} · {self.YENILEME_SN} sn'de bir yenilenir"
        if not siralar:
            self._alan.controls = [bos_durum("Bugün için randevu yok.", ft.Icons.EVENT_BUSY)]
            return
        kartlar = []
        for s in siralar:
            siradaki = s.bekleyenler[0][0] if s.bekleyenler else None
            kartlar.append(ft.Container(kart(ft.Column([
                ft.Text(s.doktor, size=16, weight=ft.FontWeight.BOLD),
                ft.Text(s.bolum, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(ft.Column([
                    ft.Text("SIRADAKİ HASTA", size=11, color=ft.Colors.ON_PRIMARY_CONTAINER),
                    ft.Text(f"#{siradaki.id} · {siradaki.baslangic:%H:%M}" if siradaki else "Bekleyen yok",
                            size=22, weight=ft.FontWeight.BOLD),
                ], spacing=0), bgcolor=ft.Colors.PRIMARY_CONTAINER, padding=12, border_radius=10),
                ft.Text(f"Bekleyen: {len(s.bekleyenler)}  ·  Tamamlanan: {s.tamamlanan}  ·  Gelmedi: {s.gelmedi}",
                        size=13),
                *[ft.Text(f"{i + 1}. #{r.id} ({r.baslangic:%H:%M}) — tahmini {dk} dk", size=13)
                  for i, (r, dk) in enumerate(s.bekleyenler[1:6], start=1)],
                ft.Text("Sonraki randevular: " + (", ".join(f"{r.baslangic:%H:%M}" for r in s.sonraki) or "—"),
                        size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ], spacing=6)), col={"xs": 12, "md": 6, "lg": 4}))
        # Hasta adları panoda gösterilmez (KVKK: bekleme salonundaki ekranda yalnızca randevu numarası)
        self._alan.controls = [ft.ResponsiveRow(kartlar)]

    async def _otomatik_yenile(self):
        while self._aktif:
            await asyncio.sleep(self.YENILEME_SN)
            if not self._aktif or self.app.aktif_gorunum is not self:
                break
            try:
                self._doldur()
                self.app.page.update()
            except Exception:  # oturum düştüyse döngüyü bitir
                break

    def olustur(self) -> ft.Control:
        self._doldur()
        self.app.page.run_task(self._otomatik_yenile)
        return ft.Column([
            ft.Row([baslik("Sıra Panosu", "Bugün"), ft.IconButton(ft.Icons.REFRESH, tooltip="Şimdi yenile",
                                                                  on_click=lambda e: (self._doldur(), self.app.page.update()))],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            self._zaman, self._alan,
        ], spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
````

---

## `app/ui/gorunumler/randevu.py`

**Ne işe yarar:** Randevu alma ve hastanın randevuları (Hafta 6).

**İçinde:** Sınıflar: `RandevuAlGorunumu`, `RandevularimGorunumu` · Fonksiyonlar: `iptal_edilebilir_mi`, `iptal_dugmesi`, `saat_degistir_dugmesi`, `bekleme_karti`, `iptal_penceresi`

**Dosya:** [`app/ui/gorunumler/randevu.py`](../../app/ui/gorunumler/randevu.py) · 446 satır

````python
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
````

---

## `app/ui/gorunumler/yonetim.py`

**Ne işe yarar:** İstatistik panosu (Hafta 12) ve bildirim/AI günlüğü izleme (Hafta 9-10).

**İçinde:** Sınıflar: `IstatistikGorunumu`, `BildirimlerGorunumu` · Fonksiyonlar: `rapor_klasoru`, `otomatik_ozet`

**Dosya:** [`app/ui/gorunumler/yonetim.py`](../../app/ui/gorunumler/yonetim.py) · 182 satır

````python
"""İstatistik panosu (Hafta 12) ve bildirim/AI günlüğü izleme (Hafta 9-10)."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import flet as ft

from app.data.repositories import AiGunluguRepository
from app.models import Rol, Yonetici
from app.services.istatistik_servisi import IstatistikRaporu
from app.ui.bilesenler import (DURUM_ETIKETLERI, DURUM_RENKLERI, baslik, bilgi_kutusu, bos_durum, dikey_cubuk_grafik,
                               kart, rozet, sayi_karti, yatay_cubuk_grafik)
from app.ui.gorunumler.ortak import secenekler, tarih_secici
from app.ui.uygulama import Gorunum


def rapor_klasoru() -> Path:
    belgeler = Path.home() / "Documents"
    return (belgeler if belgeler.exists() else Path.home()) / "HRYS_Raporlar"


def otomatik_ozet(r: IstatistikRaporu) -> str:
    """Rapordan kural tabanlı kısa özet metni üretir (hesap mantığı koddadır, uydurma yoktur)."""
    if r.toplam == 0:
        return "Seçilen aralıkta randevu yok."
    dolu = [b for b in r.bolumler if b.kapasite]
    parcalar = [f"{r.bas:%d.%m.%Y}–{r.bit:%d.%m.%Y} arasında {r.toplam} randevu var; genel doluluk %{r.doluluk * 100:.0f}."]
    if dolu:
        en = max(dolu, key=lambda b: b.doluluk)
        parcalar.append(f"En yoğun bölüm {en.bolum} (%{en.doluluk * 100:.0f} doluluk, {en.dolu} randevu).")
    if r.saatler:
        saat = max(r.saatler, key=r.saatler.get)
        parcalar.append(f"En yoğun saat dilimi {saat:02d}:00–{saat + 1:02d}:00.")
    parcalar.append(f"İptal oranı %{r.iptal_orani * 100:.0f}, gelmeme oranı %{r.gelmeme_orani * 100:.0f}.")
    if r.guncellenmemis:
        parcalar.append(f"Dikkat: {r.guncellenmemis} geçmiş randevunun durumu güncellenmemiş; "
                        "gelmeme oranı gerçekte daha yüksek olabilir.")
    return " ".join(parcalar)


class IstatistikGorunumu(Gorunum):
    baslik = "İstatistikler"
    roller = (Rol.PERSONEL, Rol.YONETICI)

    def olustur(self) -> ft.Control:
        a = self.aktor
        bas = self.parametreler.get("bas") or date.today() - timedelta(days=29)
        bit = self.parametreler.get("bit") or date.today()
        bolum_id = self.parametreler.get("bolum_id")
        # Parametre hiç verilmemişse en yoğun il seçilir; "Tüm iller" seçimi None olarak gelir
        if "sehir_id" in self.parametreler:
            sehir_id = self.parametreler["sehir_id"]
        else:
            sehir_id = (self.app.guvenli(self.app.k.istatistik.en_yogun_sehir, a, bas, bit)
                        if isinstance(a, Yonetici) else None)
        rapor = self.app.guvenli(self.app.k.istatistik.rapor, a, bas, bit, bolum_id, sehir_id)

        def git(**degisen):
            p = {"bas": bas, "bit": bit, "bolum_id": bolum_id, "sehir_id": sehir_id, **degisen}
            self.app.git("/istatistik", **p)

        hazir = ft.SegmentedButton(
            selected=[], allow_empty_selection=True, show_selected_icon=False,
            segments=[ft.Segment(value=str(g), label=ft.Text(m)) for g, m in ((0, "Bugün"), (6, "7 gün"), (29, "30 gün"), (89, "90 gün"))],
            on_change=lambda e: git(bas=date.today() - timedelta(days=int(e.control.selected[0])), bit=date.today())
            if e.control.selected else None)
        filtreler = ft.Row([
            hazir,
            tarih_secici(self.app.page, "Başlangıç", bas, lambda d: d and git(bas=d), ilk=date.today() - timedelta(days=730)),
            tarih_secici(self.app.page, "Bitiş", bit, lambda d: d and git(bit=d), ilk=date.today() - timedelta(days=730)),
        ], wrap=True, spacing=8, run_spacing=8)
        if isinstance(a, Yonetici):
            filtreler.controls.append(ft.Dropdown(
                label="Bölüm", width=230, value=str(bolum_id) if bolum_id else "",
                options=secenekler([(b.id, b.ad) for b in self.app.k.randevu.bolumler()], bos="Tüm bölümler"),
                on_select=lambda e: git(bolum_id=int(e.control.value) if e.control.value else None)))
            filtreler.controls.append(ft.Dropdown(
                label="İl", width=200, value=str(sehir_id) if sehir_id else "", enable_filter=True, menu_height=400,
                options=secenekler([(s.id, s.ad) for s in self.app.k.randevu.sehirler()], bos="Tüm iller"),
                on_select=lambda e: git(sehir_id=int(e.control.value) if e.control.value else None)))

        if rapor is None:
            return ft.Column([baslik("İstatistikler"), filtreler])

        def disa_aktar(tur):
            klasor = rapor_klasoru()
            ad = f"{tur}_{bas:%Y%m%d}_{bit:%Y%m%d}.csv"
            if tur == "ozet":
                yol = self.app.guvenli(self.app.k.istatistik.rapor_csv, self.aktor, rapor, klasor / ad)
            else:
                yol = self.app.guvenli(self.app.k.istatistik.randevular_csv, self.aktor, bas, bit, klasor / ad, bolum_id)
            if yol:
                self.app.mesaj(f"Kaydedildi: {yol}")

        bolum_verisi = [(b.bolum, b.doluluk, f"%{b.doluluk * 100:.0f} ({b.dolu}/{b.kapasite})") for b in rapor.bolumler]
        durum_verisi = [(DURUM_ETIKETLERI.get(d, d), n, str(n)) for d, n in sorted(rapor.durumlar.items(), key=lambda x: -x[1])]
        saat_verisi = [(f"{s:02d}", rapor.saatler.get(s, 0)) for s in range(8, 18)]
        trend = list(rapor.trend.items())[-31:]

        return ft.Column([
            baslik("İstatistikler", f"{bas:%d.%m.%Y} – {bit:%d.%m.%Y}"),
            filtreler,
            ft.ResponsiveRow([
                sayi_karti("Toplam randevu", str(rapor.toplam), ft.Icons.EVENT, aciklama="iptaller dahil"),
                sayi_karti("Doluluk", f"%{rapor.doluluk * 100:.0f}", ft.Icons.DONUT_LARGE, aciklama="dolu / kapasite"),
                sayi_karti("İptal oranı", f"%{rapor.iptal_orani * 100:.0f}", ft.Icons.CANCEL, ft.Colors.GREY,
                           aciklama="iptal / toplam"),
                sayi_karti("Gelmeme oranı", f"%{rapor.gelmeme_orani * 100:.0f}", ft.Icons.PERSON_OFF, ft.Colors.RED,
                           aciklama="gelmedi / sonuçlanan"),
            ]),
            *([bilgi_kutusu(f"{rapor.guncellenmemis} geçmiş randevunun durumu hâlâ 'planlandı/onaylandı'. Bu eksik veri "
                            "gelmeme oranını olduğundan düşük gösterebilir.", "uyari")] if rapor.guncellenmemis else []),
            kart(ft.Column([ft.Text("Otomatik özet", weight=ft.FontWeight.BOLD), ft.Text(otomatik_ozet(rapor), selectable=True)])),
            kart(ft.Column([ft.Text("Bölüm doluluğu", weight=ft.FontWeight.BOLD),
                            ft.Text("Çubuk = iptal edilmemiş randevu / çalışma planındaki slot sayısı", size=12,
                                    color=ft.Colors.ON_SURFACE_VARIANT),
                            yatay_cubuk_grafik(bolum_verisi, maks=1.0)])),
            ft.ResponsiveRow([
                ft.Container(kart(ft.Column([ft.Text("Saatlere göre yoğunluk", weight=ft.FontWeight.BOLD),
                                             dikey_cubuk_grafik(saat_verisi)])), col={"xs": 12, "md": 6}),
                ft.Container(kart(ft.Column([ft.Text("Haftanın günlerine göre", weight=ft.FontWeight.BOLD),
                                             dikey_cubuk_grafik(list(rapor.gunler.items()), ft.Colors.INDIGO)])),
                             col={"xs": 12, "md": 6}),
            ]),
            kart(ft.Column([ft.Text("Durum dağılımı", weight=ft.FontWeight.BOLD),
                            yatay_cubuk_grafik(durum_verisi, ft.Colors.BLUE_GREY)])),
            kart(ft.Column([ft.Text("Günlük randevu sayısı (iptal hariç)", weight=ft.FontWeight.BOLD),
                            dikey_cubuk_grafik([(g[8:10], n) for g, n in trend], ft.Colors.TEAL_300, 100)])),
            ft.Row([ft.FilledTonalButton("Özeti CSV'ye aktar", icon=ft.Icons.DOWNLOAD, on_click=lambda e: disa_aktar("ozet")),
                    ft.FilledTonalButton("Randevu listesini CSV'ye aktar", icon=ft.Icons.TABLE_VIEW,
                                         on_click=lambda e: disa_aktar("randevular"))], wrap=True),
            ft.Text(f"Dosyalar şu klasöre kaydedilir: {rapor_klasoru()}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=14, scroll=ft.ScrollMode.AUTO, expand=True)


class BildirimlerGorunumu(Gorunum):
    baslik = "Bildirimler ve AI Günlüğü"
    roller = (Rol.YONETICI,)

    def olustur(self) -> ft.Control:
        k = self.app.k
        bildirimler = k.bildirim.son_bildirimler(self.aktor, 100)

        def simdi_gonder(_):
            sonuc = self.app.guvenli(k.bildirim.bekleyenleri_isle)
            if sonuc is not None:
                self.app.mesaj(f"Gönderildi: {sonuc['gonderildi']}, yeniden denenecek: {sonuc['yeniden']}, "
                               f"başarısız: {sonuc['basarisiz']}")
                self.app.yenile()

        satirlar = [ft.DataRow(cells=[
            ft.DataCell(ft.Text(f"{b.planlanan_zaman:%d.%m %H:%M}")), ft.DataCell(ft.Text(f"#{b.randevu_id}")),
            ft.DataCell(ft.Text(b.tur.value)), ft.DataCell(ft.Text(b.kanal)), ft.DataCell(rozet(b.durum.value)),
            ft.DataCell(ft.Text(str(b.deneme_sayisi))),
            ft.DataCell(ft.Text(b.son_hata or "—", tooltip=b.mesaj, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, width=220)),
        ]) for b in bildirimler]

        with k.db.islem(yazma=False) as bag:
            ai_kayitlari = AiGunluguRepository(bag).son_kayitlar(30)
        ai_satirlari = [ft.DataRow(cells=[
            ft.DataCell(ft.Text(g["zaman"][5:16])), ft.DataCell(ft.Text(g["model"])),
            ft.DataCell(ft.Text(g["istem_surumu"])),
            ft.DataCell(rozet("gonderildi" if g["gecerli"] else "basarisiz")),
            ft.DataCell(ft.Text(f"{g['sure_ms']} ms")),
            ft.DataCell(ft.Text(g["hata"] or (g["ham_cikti"] or "")[:80], max_lines=1, width=260,
                                overflow=ft.TextOverflow.ELLIPSIS, tooltip=g["ham_cikti"])),
        ]) for g in ai_kayitlari]

        return ft.Column([
            baslik("Bildirimler", f"Kanal: {k.bildirim.saglayici.kanal} · zamanlayıcı her 30 sn'de çalışır"),
            ft.FilledTonalButton("Bekleyenleri şimdi gönder", icon=ft.Icons.SEND, on_click=simdi_gonder),
            kart(ft.Row([ft.DataTable(columns=[ft.DataColumn(ft.Text(b)) for b in
                                               ("Zaman", "Randevu", "Tür", "Kanal", "Durum", "Deneme", "Son hata")],
                                      rows=satirlar)], scroll=ft.ScrollMode.AUTO)
                 if satirlar else bos_durum("Henüz bildirim yok.")),
            baslik("Yapay Zekâ Çağrı Günlüğü", "Her LLM çağrısının istem sürümü, ham çıktısı ve doğrulama sonucu"),
            kart(ft.Row([ft.DataTable(columns=[ft.DataColumn(ft.Text(b)) for b in
                                               ("Zaman", "Model", "İstem", "Geçerli", "Süre", "Hata / çıktı")],
                                      rows=ai_satirlari)], scroll=ft.ScrollMode.AUTO)
                 if ai_satirlari else bos_durum("Henüz yapay zekâ çağrısı yapılmadı.")),
        ], spacing=14, scroll=ft.ScrollMode.AUTO, expand=True)
````

---

## `app/ui/uygulama.py`

**Ne işe yarar:** Arayüz kabuğu: yönlendirme (router), oturum koruması, menü, mesajlar.

**İçinde:** Sınıflar: `Gorunum`, `Uygulama` · Fonksiyonlar: `tema`, `bas_harfler`

**Dosya:** [`app/ui/uygulama.py`](../../app/ui/uygulama.py) · 348 satır

````python
"""Arayüz kabuğu: yönlendirme (router), oturum koruması, menü, mesajlar.

Sunum katmanı iş kuralı içermez; yalnızca servisleri çağırır ve sonucu gösterir.
Her sayfa geçişinde ve işlemde token sunucu tarafında yeniden doğrulanır
(`aktor()`), böylece oturum süresi dolmuşsa kullanıcı giriş ekranına döner.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Callable

import flet as ft

from app.core.hatalar import KimlikDogrulamaHatasi, UygulamaHatasi, YetkisizErisimHatasi
from app.models import Kullanici, Rol
from app.services.konteyner import Konteyner
from app.ui.bilesenler import (ANA_ACIK, ANA_KOYU, ANA_RENK, ANA_SOLUK, KENARLIK, MARKA, MARKA_ACIK, MARKA_KOYU,
                                MARKA_SOLUK, METIN, SOLUK_METIN, YUZEY, YUZEY_VURGU, ZEMIN)

log = logging.getLogger("hrys.ui")
GENIS_EKRAN = 900

# Tema rollerinin iki temadaki değerleri (bilesenler.py'deki ANA_RENK, YUZEY... bu rolleri kullanır)
ACIK_RENKLER = dict(
    primary=MARKA, on_primary="#FFFFFF", primary_container=MARKA_SOLUK, on_primary_container=MARKA_KOYU,
    secondary_container=MARKA_SOLUK, on_secondary_container=MARKA_KOYU,
    surface="#FFFFFF", on_surface="#0F172A", on_surface_variant="#64748B", outline_variant="#E2E8F0",
    surface_container_low="#F3F6F8", surface_container_high="#EEF2F6", surface_container_highest="#E5EAF0")
KOYU_RENKLER = dict(
    primary="#2DD4BF", on_primary="#042F2E", primary_container="#134E4A", on_primary_container="#CCFBF1",
    secondary_container="#134E4A", on_secondary_container="#CCFBF1",
    surface="#151C23", on_surface="#E2E8F0", on_surface_variant="#94A3B8", outline_variant="#2B3642",
    surface_container_low="#0D1318", surface_container_high="#1E2731", surface_container_highest="#273240")


def tema(koyu: bool = False) -> ft.Theme:
    """Koyu teal ana renk, yuvarlak köşeli alanlar ve düğmeler. koyu=True: koyu tema."""
    r = KOYU_RENKLER if koyu else ACIK_RENKLER
    yuvarlak = ft.RoundedRectangleBorder(radius=12)
    dugme = ft.ButtonStyle(shape=yuvarlak, padding=ft.Padding.symmetric(horizontal=20, vertical=14),
                           text_style=ft.TextStyle(weight=ft.FontWeight.W_600))
    return ft.Theme(
        color_scheme_seed=MARKA, use_material3=True,
        color_scheme=ft.ColorScheme(**r),
        scaffold_bgcolor=r["surface_container_low"],
        input_decoration_theme=ft.InputDecorationTheme(
            filled=True, fill_color=r["surface"],
            border=ft.OutlineInputBorder(border_radius=12, side=ft.BorderSide(1, r["outline_variant"])),
            prefix_icon_color=r["on_surface_variant"]),
        filled_button_theme=ft.FilledButtonTheme(style=dugme),
        outlined_button_theme=ft.OutlinedButtonTheme(style=ft.ButtonStyle(
            shape=yuvarlak, padding=ft.Padding.symmetric(horizontal=18, vertical=14),
            side=ft.BorderSide(1, r["outline_variant"]))),
        text_button_theme=ft.TextButtonTheme(style=ft.ButtonStyle(shape=yuvarlak)),
        dialog_theme=ft.DialogTheme(bgcolor=r["surface"], shape=ft.RoundedRectangleBorder(radius=20)),
        snackbar_theme=ft.SnackBarTheme(behavior=ft.SnackBarBehavior.FLOATING,
                                        shape=ft.RoundedRectangleBorder(radius=12)),
        divider_theme=ft.DividerTheme(color=r["outline_variant"], thickness=1),
    )


def bas_harfler(ad: str) -> str:
    # "Uzm. Dr. Derya Toprak" -> "DT": noktayla biten unvanlar atlanır
    parcalar = [p for p in ad.split() if not p.endswith(".")] or ad.split()
    return "".join(p[0] for p in parcalar[:1] + parcalar[1:][-1:]).upper() or "?"

MENU_IKONLARI = {
    "/ana": ft.Icons.HOME_OUTLINED, "/belirti": ft.Icons.HEALING_OUTLINED, "/randevu-al": ft.Icons.EVENT_AVAILABLE,
    "/randevularim": ft.Icons.CALENDAR_MONTH_OUTLINED, "/gecmis": ft.Icons.HISTORY, "/personel": ft.Icons.LIST_ALT,
    "/sira": ft.Icons.PEOPLE_OUTLINE, "/istatistik": ft.Icons.INSIGHTS, "/bildirimler": ft.Icons.NOTIFICATIONS_OUTLINED,
    "/doktorlar": ft.Icons.MEDICAL_SERVICES_OUTLINED,
    "/profil": ft.Icons.PERSON_OUTLINE,
}


class Gorunum(ABC):
    """Tüm sayfaların atası. Alt sınıflar `olustur()` ile içeriği üretir."""

    baslik: str = ""
    roller: tuple[Rol, ...] | None = ()   # None: giriş gerektirmez, (): giriş yapan herkes

    def __init__(self, app: "Uygulama", **parametreler):
        self.app = app
        self.parametreler = parametreler

    @property
    def aktor(self) -> Kullanici:
        return self.app.aktor()

    @abstractmethod
    def olustur(self) -> ft.Control:
        ...

    def kapat(self) -> None:
        """Sayfadan çıkılırken (ör. otomatik yenilemeyi durdurmak için)."""


class Uygulama:
    def __init__(self, page: ft.Page, konteyner: Konteyner, rotalar: dict[str, type[Gorunum]]):
        self.page = page
        self.k = konteyner
        self.rotalar = rotalar
        self.token: str | None = None
        self._kullanici: Kullanici | None = None
        self.rota = "/giris"
        self.aktif_gorunum: Gorunum | None = None
        self._genis = None

        page.title = "Hastane Randevu ve Yönlendirme Sistemi"
        page.theme, page.dark_theme = tema(), tema(koyu=True)
        # Tercih (açık/koyu) veritabanının yanındaki küçük bir dosyada saklanır
        self.tercih_dosyasi = Path(self.k.ayarlar.veritabani_yolu).with_name("tercihler.json")
        page.theme_mode = ft.ThemeMode.DARK if self._tercih("koyu_tema") else ft.ThemeMode.LIGHT
        page.bgcolor = ZEMIN
        page.padding = 0
        page.on_resize = self._boyut_degisti

    # ------------------------------------------------------------ tercihler / tema
    def _tercih(self, anahtar: str, varsayilan=None):
        try:
            return json.loads(self.tercih_dosyasi.read_text(encoding="utf-8")).get(anahtar, varsayilan)
        except (OSError, ValueError):
            return varsayilan

    def _tercih_kaydet(self, anahtar: str, deger) -> None:
        try:
            veri = json.loads(self.tercih_dosyasi.read_text(encoding="utf-8")) if self.tercih_dosyasi.exists() else {}
            veri[anahtar] = deger
            self.tercih_dosyasi.parent.mkdir(parents=True, exist_ok=True)
            self.tercih_dosyasi.write_text(json.dumps(veri), encoding="utf-8")
        except (OSError, ValueError):
            log.warning("Tercih kaydedilemedi: %s", anahtar)

    @property
    def koyu_tema(self) -> bool:
        return self.page.theme_mode == ft.ThemeMode.DARK

    def tema_degistir(self, _=None) -> None:
        koyu = not self.koyu_tema
        self.page.theme_mode = ft.ThemeMode.DARK if koyu else ft.ThemeMode.LIGHT
        self._tercih_kaydet("koyu_tema", koyu)
        self._ciz()

    # ------------------------------------------------------------ oturum
    def aktor(self) -> Kullanici:
        """Token'ı her çağrıda doğrular (boşta kalma süresi de burada yenilenir)."""
        self._kullanici = self.k.auth.dogrula(self.token)
        return self._kullanici

    def giris_yapildi(self, token: str, kullanici: Kullanici) -> None:
        self.token, self._kullanici = token, kullanici
        self.git("/ana")

    def cikis(self, _=None) -> None:
        self.k.auth.cikis(self.token)
        self.token, self._kullanici = None, None
        self.git("/giris")

    # ------------------------------------------------------------ mesajlar
    def mesaj(self, metin: str, hata: bool = False) -> None:
        self.page.show_dialog(ft.SnackBar(
            ft.Text(metin, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_700 if hata else ft.Colors.GREEN_700, show_close_icon=True,
            duration=ft.Duration(seconds=5 if hata else 3)))

    def guvenli(self, islem: Callable, *args, basari: str | None = None, **kwargs):
        """Servis çağrısını sarar: iş kuralı hatasını kullanıcıya mesaj olarak gösterir.
        Oturum geçersizse giriş ekranına döner. Beklenmeyen hatayı günlüğe yazar."""
        try:
            sonuc = islem(*args, **kwargs)
            if basari:
                self.mesaj(basari)
            return sonuc
        except KimlikDogrulamaHatasi as e:
            self.token = None
            self.git("/giris")
            self.mesaj(e.mesaj, hata=True)
        except UygulamaHatasi as e:
            self.mesaj(e.mesaj, hata=True)
        except Exception as e:  # noqa: BLE001 - kullanıcıya teknik ayrıntı gösterme, günlüğe yaz
            log.exception("Beklenmeyen hata")
            self.mesaj(f"Beklenmeyen bir hata oluştu: {type(e).__name__}", hata=True)
        return None

    def onayla(self, baslik: str, metin: str, evet: Callable[[], None], evet_metni: str = "Evet",
               tehlikeli: bool = False) -> None:
        def kapat_ve(fonk=None):
            self.page.pop_dialog()
            if fonk:
                fonk()
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(baslik), content=ft.Text(metin),
            actions=[ft.TextButton("Vazgeç", on_click=lambda e: kapat_ve()),
                     ft.FilledButton(evet_metni, on_click=lambda e: kapat_ve(evet),
                                     style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700) if tehlikeli else None)]))

    # ------------------------------------------------------------ yönlendirme
    def git(self, rota: str, **parametreler) -> None:
        sinif = self.rotalar.get(rota)
        if sinif is None:
            rota, sinif = "/ana", self.rotalar["/ana"]
        if sinif.roller is not None:
            try:
                kullanici = self.aktor()
            except KimlikDogrulamaHatasi as e:
                if self.token:
                    self.mesaj(e.mesaj, hata=True)
                self.token = None
                rota, sinif, kullanici = "/giris", self.rotalar["/giris"], None
            if kullanici and sinif.roller and not kullanici.yetkili_mi(*sinif.roller):
                # Yetkisiz kullanıcı korumalı sayfaya giderse: ana sayfaya yönlendir ve uyar
                self.mesaj(YetkisizErisimHatasi("Bu sayfaya erişim yetkiniz yok.").mesaj, hata=True)
                rota, sinif = "/ana", self.rotalar["/ana"]
        if self.aktif_gorunum:
            self.aktif_gorunum.kapat()
        self.rota = rota
        self.aktif_gorunum = sinif(self, **parametreler)
        self._ciz()

    def yenile(self) -> None:
        self.git(self.rota, **(self.aktif_gorunum.parametreler if self.aktif_gorunum else {}))

    @property
    def genis_ekran(self) -> bool:
        return (self.page.width or 1000) >= GENIS_EKRAN

    def _boyut_degisti(self, _e=None) -> None:
        # Kırılma noktası (900 px) geçilince düzen değişir: kenar çubuğu <-> çekmece menü
        if self.genis_ekran != self._genis and self.aktif_gorunum:
            self._ciz()

    def _menu_ogeleri(self) -> list[tuple[str, str]]:
        return self._kullanici.menu_ogeleri() + [("/profil", "Profil")]

    # ------------------------------------------------------------ çizim
    @staticmethod
    def logo(acik_zemin: bool = True, boyut: int = 40) -> ft.Control:
        return ft.Container(
            ft.Icon(ft.Icons.LOCAL_HOSPITAL, color=ft.Colors.WHITE if acik_zemin else MARKA, size=boyut * 0.55),
            width=boyut, height=boyut, border_radius=boyut * 0.3, alignment=ft.Alignment.CENTER,
            gradient=ft.LinearGradient([MARKA_ACIK, MARKA], begin=ft.Alignment.TOP_LEFT,
                                       end=ft.Alignment.BOTTOM_RIGHT) if acik_zemin else None,
            bgcolor=None if acik_zemin else ft.Colors.WHITE)

    def _menu_ogesi(self, rota: str, metin: str, secili: bool) -> ft.Control:
        renk = ANA_RENK if secili else SOLUK_METIN
        ogesi = ft.Container(
            ft.Row([ft.Icon(MENU_IKONLARI.get(rota, ft.Icons.CIRCLE), color=renk, size=22),
                    ft.Text(metin, color=ANA_KOYU if secili else METIN, size=14,
                            weight=ft.FontWeight.W_600 if secili else ft.FontWeight.W_500)], spacing=14),
            padding=ft.Padding.symmetric(horizontal=14, vertical=11), border_radius=12,
            bgcolor=ANA_SOLUK if secili else None, ink=True, tooltip=metin,
            on_click=lambda e: self.git(rota))
        if not secili:
            def ustunde(e):
                ogesi.bgcolor = YUZEY_VURGU if e.data in (True, "true") else None
                ogesi.update()
            ogesi.on_hover = ustunde
        return ogesi

    def tema_dugmesi(self, renk=None) -> ft.Control:
        return ft.IconButton(ft.Icons.LIGHT_MODE_OUTLINED if self.koyu_tema else ft.Icons.DARK_MODE_OUTLINED,
                             tooltip="Açık temaya geç" if self.koyu_tema else "Koyu temaya geç",
                             icon_color=renk or SOLUK_METIN, on_click=self.tema_degistir)

    def _kullanici_karti(self) -> ft.Control:
        k = self._kullanici
        return ft.Container(ft.Row([
            ft.CircleAvatar(content=ft.Text(bas_harfler(k.tam_ad), size=14, weight=ft.FontWeight.BOLD,
                                            color=ANA_KOYU), bgcolor=ANA_SOLUK, radius=19),
            ft.Column([ft.Text(k.tam_ad, size=13, weight=ft.FontWeight.W_600, color=METIN, max_lines=1,
                               overflow=ft.TextOverflow.ELLIPSIS),
                       ft.Text(k.rol.etiket, size=12, color=SOLUK_METIN)], spacing=0, expand=True),
            ft.IconButton(ft.Icons.LOGOUT, tooltip="Çıkış yap", icon_color=SOLUK_METIN, icon_size=20,
                          on_click=self.cikis),
        ], spacing=10), padding=ft.Padding.only(left=10, top=10, bottom=10, right=2), border_radius=14,
            bgcolor=ZEMIN, border=ft.Border.all(1, KENARLIK))

    def _kenar_cubugu(self, ogeler: list[tuple[str, str]]) -> ft.Control:
        return ft.Container(ft.Column([
            ft.Row([self.logo(), ft.Column([
                ft.Text("HRYS", size=18, weight=ft.FontWeight.BOLD, color=ANA_KOYU),
                ft.Text("Randevu ve Yönlendirme", size=11, color=SOLUK_METIN)], spacing=0)], spacing=12),
            ft.Container(height=18),
            ft.Text("MENÜ", size=11, weight=ft.FontWeight.W_600, color=SOLUK_METIN),
            ft.Column([self._menu_ogesi(r, b, r == self.rota) for r, b in ogeler], spacing=4,
                      scroll=ft.ScrollMode.AUTO, expand=True),
            ft.Container(ft.Row([ft.Text("Koyu tema" if not self.koyu_tema else "Açık tema", size=13,
                                         color=SOLUK_METIN, expand=True), self.tema_dugmesi()]),
                         padding=ft.Padding.only(left=14)),
            self._kullanici_karti(),
        ], spacing=8), width=248, bgcolor=YUZEY, padding=ft.Padding.symmetric(horizontal=16, vertical=20),
            border=ft.Border.only(right=ft.BorderSide(1, KENARLIK)))

    def _ciz(self) -> None:
        page = self.page
        page.controls.clear()
        page.appbar, page.drawer = None, None
        self._genis = self.genis_ekran
        try:
            icerik = self.aktif_gorunum.olustur()
        except KimlikDogrulamaHatasi:
            self.token = None
            self.git("/giris")
            return

        if self.aktif_gorunum.roller is None or not self._kullanici:   # giriş/kayıt ekranı: kendi düzeni var
            page.add(ft.SafeArea(ft.Container(icerik, expand=True, bgcolor=ZEMIN), expand=True))
            page.update()
            return

        ogeler = self._menu_ogeleri()
        secili = next((i for i, (r, _) in enumerate(ogeler) if r == self.rota), None)

        if self._genis:
            govde = ft.Container(icerik, padding=ft.Padding.symmetric(horizontal=32, vertical=28), expand=True,
                                 bgcolor=ZEMIN)
            page.add(ft.Row([self._kenar_cubugu(ogeler), govde], expand=True, spacing=0,
                            vertical_alignment=ft.CrossAxisAlignment.STRETCH))
        else:
            def menuden_sec(e):
                rota = ogeler[e.control.selected_index][0]
                page.close_drawer()
                self.git(rota)

            page.appbar = ft.AppBar(
                title=ft.Text(self.aktif_gorunum.baslik or "HRYS", weight=ft.FontWeight.W_600),
                bgcolor=MARKA_KOYU, color=ft.Colors.WHITE, automatically_imply_leading=True,
                actions=[self.tema_dugmesi(ft.Colors.WHITE),
                         ft.IconButton(ft.Icons.LOGOUT, tooltip="Çıkış yap", icon_color=ft.Colors.WHITE,
                                       on_click=self.cikis)])
            ust = ft.Container(ft.Column([
                self.logo(acik_zemin=False, boyut=44),
                ft.Text(self._kullanici.tam_ad, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(self._kullanici.rol.etiket, size=12, color=MARKA_SOLUK),
            ], spacing=6), padding=20, margin=ft.Margin.only(bottom=8),
                gradient=ft.LinearGradient([MARKA_KOYU, MARKA], begin=ft.Alignment.TOP_LEFT,
                                           end=ft.Alignment.BOTTOM_RIGHT))
            page.drawer = ft.NavigationDrawer(
                selected_index=secili if secili is not None else -1, on_change=menuden_sec,
                bgcolor=YUZEY, indicator_color=ANA_SOLUK,
                controls=[ust, *[ft.NavigationDrawerDestination(icon=MENU_IKONLARI.get(r, ft.Icons.CIRCLE), label=b)
                                 for r, b in ogeler]])
            page.add(ft.SafeArea(ft.Container(icerik, padding=16, expand=True, bgcolor=ZEMIN), expand=True))
        page.update()
````
