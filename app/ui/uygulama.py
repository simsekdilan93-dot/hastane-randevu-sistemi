"""Arayüz kabuğu: yönlendirme (router), oturum koruması, menü, mesajlar.

Sunum katmanı iş kuralı içermez; yalnızca servisleri çağırır ve sonucu gösterir.
Her sayfa geçişinde ve işlemde token sunucu tarafında yeniden doğrulanır
(`aktor()`), böylece oturum süresi dolmuşsa kullanıcı giriş ekranına döner.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Callable

import flet as ft

from app.core.hatalar import KimlikDogrulamaHatasi, UygulamaHatasi, YetkisizErisimHatasi
from app.models import Kullanici, Rol
from app.services.konteyner import Konteyner
from app.ui.bilesenler import ANA_RENK

log = logging.getLogger("hrys.ui")
GENIS_EKRAN = 900

MENU_IKONLARI = {
    "/ana": ft.Icons.HOME_OUTLINED, "/belirti": ft.Icons.HEALING_OUTLINED, "/randevu-al": ft.Icons.EVENT_AVAILABLE,
    "/randevularim": ft.Icons.CALENDAR_MONTH_OUTLINED, "/gecmis": ft.Icons.HISTORY, "/personel": ft.Icons.LIST_ALT,
    "/sira": ft.Icons.PEOPLE_OUTLINE, "/istatistik": ft.Icons.INSIGHTS, "/bildirimler": ft.Icons.NOTIFICATIONS_OUTLINED,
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
        page.theme = ft.Theme(color_scheme_seed=ANA_RENK, use_material3=True)
        page.theme_mode = ft.ThemeMode.LIGHT
        page.padding = 0
        page.on_resize = self._boyut_degisti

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

    def _boyut_degisti(self, _e=None) -> None:
        genis = (self.page.width or 0) >= GENIS_EKRAN
        if genis != self._genis and self.aktif_gorunum and self._kullanici:
            self._ciz()

    def _menu_ogeleri(self) -> list[tuple[str, str]]:
        return self._kullanici.menu_ogeleri() + [("/profil", "Profil")]

    def _ciz(self) -> None:
        page = self.page
        page.controls.clear()
        page.appbar, page.drawer = None, None
        try:
            icerik = self.aktif_gorunum.olustur()
        except KimlikDogrulamaHatasi:
            self.token = None
            self.git("/giris")
            return
        govde = ft.Container(icerik, padding=16, expand=True)

        if self.aktif_gorunum.roller is None or not self._kullanici:   # giriş/kayıt ekranı
            page.add(ft.SafeArea(govde, expand=True))
            page.update()
            return

        self._genis = (page.width or 1000) >= GENIS_EKRAN
        ogeler = self._menu_ogeleri()
        secili = next((i for i, (r, _) in enumerate(ogeler) if r == self.rota), None)

        page.appbar = ft.AppBar(
            title=ft.Text(self.aktif_gorunum.baslik or "HRYS"),
            bgcolor=ft.Colors.PRIMARY_CONTAINER,
            automatically_imply_leading=not self._genis,
            actions=[ft.Container(ft.Text(f"{self._kullanici.tam_ad} · {self._kullanici.rol.etiket}", size=13),
                                  padding=ft.Padding.only(right=8), visible=self._genis),
                     ft.IconButton(ft.Icons.LOGOUT, tooltip="Çıkış yap", on_click=self.cikis)])

        def menuden_sec(e):
            rota = ogeler[e.control.selected_index][0]
            if page.drawer:
                page.close_drawer()
            self.git(rota)

        if self._genis:
            menu = ft.NavigationRail(
                selected_index=secili, label_type=ft.NavigationRailLabelType.ALL, min_width=96,
                destinations=[ft.NavigationRailDestination(icon=MENU_IKONLARI.get(r, ft.Icons.CIRCLE), label=b)
                              for r, b in ogeler],
                on_change=menuden_sec)
            page.add(ft.Row([menu, ft.VerticalDivider(width=1), govde], expand=True, spacing=0))
        else:
            page.drawer = ft.NavigationDrawer(
                selected_index=secili if secili is not None else -1, on_change=menuden_sec,
                controls=[ft.Container(ft.Text(self._kullanici.tam_ad, weight=ft.FontWeight.BOLD), padding=16),
                          *[ft.NavigationDrawerDestination(icon=MENU_IKONLARI.get(r, ft.Icons.CIRCLE), label=b)
                            for r, b in ogeler]])
            page.add(ft.SafeArea(govde, expand=True))
        page.update()
