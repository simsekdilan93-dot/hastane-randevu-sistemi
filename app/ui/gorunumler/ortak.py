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
