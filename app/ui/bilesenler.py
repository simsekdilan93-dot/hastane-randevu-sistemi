"""Tekrar kullanılan arayüz parçaları (renkler, kartlar, rozetler, basit grafikler)."""
from __future__ import annotations

import flet as ft

ANA_RENK = ft.Colors.TEAL

DURUM_RENKLERI = {
    "planlandi": ft.Colors.BLUE, "onaylandi": ft.Colors.INDIGO, "geldi": ft.Colors.ORANGE,
    "tamamlandi": ft.Colors.GREEN, "iptal": ft.Colors.GREY, "gelmedi": ft.Colors.RED,
    "bekliyor": ft.Colors.BLUE, "gonderildi": ft.Colors.GREEN, "basarisiz": ft.Colors.RED, "acil": ft.Colors.RED,
}
DURUM_ETIKETLERI = {
    "planlandi": "Planlandı", "onaylandi": "Onaylandı", "geldi": "Geldi (Sırada)", "tamamlandi": "Tamamlandı",
    "iptal": "İptal", "gelmedi": "Gelmedi", "bekliyor": "Bekliyor", "gonderildi": "Gönderildi",
    "basarisiz": "Başarısız", "acil": "Acil uyarı",
}


def baslik(metin: str, alt: str | None = None) -> ft.Control:
    ogeler: list[ft.Control] = [ft.Text(metin, size=24, weight=ft.FontWeight.BOLD)]
    if alt:
        ogeler.append(ft.Text(alt, size=14, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Column(ogeler, spacing=2)


def kart(icerik: ft.Control, padding: int = 16, renk=None) -> ft.Card:
    return ft.Card(content=ft.Container(icerik, padding=padding, bgcolor=renk, border_radius=12))


def rozet(durum: str) -> ft.Container:
    renk = DURUM_RENKLERI.get(durum, ft.Colors.GREY)
    return ft.Container(
        ft.Text(DURUM_ETIKETLERI.get(durum, durum), size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
        bgcolor=renk, padding=ft.Padding.symmetric(horizontal=10, vertical=4), border_radius=12,
        tooltip=f"Durum: {DURUM_ETIKETLERI.get(durum, durum)}")


def bilgi_kutusu(metin: str, tur: str = "bilgi") -> ft.Container:
    renkler = {
        "bilgi": (ft.Colors.BLUE_50, ft.Colors.BLUE_900, ft.Icons.INFO_OUTLINE),
        "uyari": (ft.Colors.AMBER_50, ft.Colors.BROWN_900, ft.Icons.WARNING_AMBER),
        "hata": (ft.Colors.RED_50, ft.Colors.RED_900, ft.Icons.ERROR_OUTLINE),
        "basari": (ft.Colors.GREEN_50, ft.Colors.GREEN_900, ft.Icons.CHECK_CIRCLE_OUTLINE),
    }
    arka, yazi, ikon = renkler[tur]
    return ft.Container(
        ft.Row([ft.Icon(ikon, color=yazi), ft.Text(metin, color=yazi, expand=True, selectable=True)],
               vertical_alignment=ft.CrossAxisAlignment.START),
        bgcolor=arka, padding=12, border_radius=10)


def bos_durum(metin: str, ikon=ft.Icons.INBOX_OUTLINED) -> ft.Control:
    return ft.Container(
        ft.Column([ft.Icon(ikon, size=48, color=ft.Colors.OUTLINE), ft.Text(metin, color=ft.Colors.OUTLINE)],
                  horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        padding=30, alignment=ft.Alignment.CENTER)


def sayi_karti(etiket: str, deger: str, ikon, renk=ANA_RENK, aciklama: str | None = None) -> ft.Control:
    return ft.Container(
        kart(ft.Column([
            ft.Row([ft.Icon(ikon, color=renk), ft.Text(etiket, size=13, color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Text(deger, size=26, weight=ft.FontWeight.BOLD),
            *( [ft.Text(aciklama, size=11, color=ft.Colors.OUTLINE)] if aciklama else [] ),
        ], spacing=4)),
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
