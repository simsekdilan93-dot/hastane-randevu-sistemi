"""Yetkilendirme katmanı.

Yetki kontrolü YALNIZCA arayüzde (butonu gizleyerek) yapılmaz; her servis
metodu çağrıldığında burada tekrar kontrol edilir. Böylece arayüz atlansa
bile (ör. başka bir istemci) yetkisiz işlem yapılamaz.
"""
from __future__ import annotations

import functools
import inspect
from typing import Callable

from app.core.hatalar import YetkisizErisimHatasi
from app.models import Kullanici, Rol


def rol_kontrol(aktor: Kullanici | None, *roller: Rol) -> Kullanici:
    if aktor is None:
        raise YetkisizErisimHatasi("Bu işlem için giriş yapmalısınız.")
    if not aktor.aktif:
        raise YetkisizErisimHatasi("Hesabınız pasif durumda.")
    if roller and not aktor.yetkili_mi(*roller):
        raise YetkisizErisimHatasi("Bu işlem için yetkiniz yok.")
    return aktor


def yetki(*roller: Rol) -> Callable:
    """Servis metodlarını koruyan dekoratör. Metodun `aktor` parametresini kontrol eder.

    Örnek:
        @yetki(Rol.PERSONEL, Rol.YONETICI)
        def durum_degistir(self, aktor, randevu_id, yeni_durum): ...
    """

    def dekorator(fonk: Callable) -> Callable:
        imza = inspect.signature(fonk)

        @functools.wraps(fonk)
        def sarmalayici(*args, **kwargs):
            baglanmis = imza.bind_partial(*args, **kwargs)
            rol_kontrol(baglanmis.arguments.get("aktor"), *roller)
            return fonk(*args, **kwargs)

        sarmalayici.gerekli_roller = roller  # belgeleme/test için
        return sarmalayici

    return dekorator
