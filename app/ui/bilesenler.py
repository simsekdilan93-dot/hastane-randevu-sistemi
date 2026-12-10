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
