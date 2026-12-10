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
