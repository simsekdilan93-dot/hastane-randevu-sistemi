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
