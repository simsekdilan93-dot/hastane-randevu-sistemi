"""Türkiye resmi tatilleri (2394 sayılı Kanun). Tatil günlerinde poliklinik randevusu verilmez;
arife ve 28 Ekim öğleden sonra (13:00'ten sonra) yarım gün tatildir.

Dini bayramlar ay takvimine göre her yıl kayar: tarihler Diyanet takviminden alınmıştır.
Yeni yılın tarihleri açıklanınca DINI_BAYRAMLAR'a eklenmelidir (tabloda olmayan yıl için
yalnızca sabit tatiller uygulanır ve günlüğe uyarı yazılır).
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta

log = logging.getLogger("hrys.tatil")

SABIT_TATILLER = {
    (1, 1): "Yılbaşı",
    (4, 23): "Ulusal Egemenlik ve Çocuk Bayramı",
    (5, 1): "Emek ve Dayanışma Günü",
    (5, 19): "Atatürk'ü Anma, Gençlik ve Spor Bayramı",
    (7, 15): "Demokrasi ve Millî Birlik Günü",
    (8, 30): "Zafer Bayramı",
    (10, 29): "Cumhuriyet Bayramı",
}
SABIT_YARIM_GUNLER = {(10, 28): "Cumhuriyet Bayramı arifesi"}

# yıl -> [(bayram adı, 1. gün, gün sayısı)]; arife = 1. günden önceki gün (yarım gün)
DINI_BAYRAMLAR: dict[int, list[tuple[str, date, int]]] = {
    2025: [("Ramazan Bayramı", date(2025, 3, 30), 3), ("Kurban Bayramı", date(2025, 6, 6), 4)],
    2026: [("Ramazan Bayramı", date(2026, 3, 20), 3), ("Kurban Bayramı", date(2026, 5, 27), 4)],
    2027: [("Ramazan Bayramı", date(2027, 3, 9), 3), ("Kurban Bayramı", date(2027, 5, 16), 4)],
}
YARIM_GUN_SAATI = time(13, 0)
_uyarilan_yillar: set[int] = set()


def _dini(yil: int) -> list[tuple[str, date, int]]:
    if yil not in DINI_BAYRAMLAR and yil not in _uyarilan_yillar:
        _uyarilan_yillar.add(yil)
        log.warning("%s yılının dini bayram tarihleri tanımlı değil (app/core/tatiller.py)", yil)
    return DINI_BAYRAMLAR.get(yil, [])


def tatil_adi(gun: date) -> str | None:
    """Tam gün resmi tatilse adını döner."""
    if (gun.month, gun.day) in SABIT_TATILLER:
        return SABIT_TATILLER[(gun.month, gun.day)]
    for ad, ilk, sure in _dini(gun.year):
        if ilk <= gun < ilk + timedelta(days=sure):
            return ad
    return None


def yarim_gun_adi(gun: date) -> str | None:
    """Öğleden sonrası tatil olan gün (arife) ise adını döner."""
    if (gun.month, gun.day) in SABIT_YARIM_GUNLER:
        return SABIT_YARIM_GUNLER[(gun.month, gun.day)]
    for ad, ilk, _ in _dini(gun.year):
        if gun == ilk - timedelta(days=1):
            return f"{ad} arifesi"
    return None


def calisilir_mi(an: datetime) -> bool:
    """Bu saatte poliklinik açık mı (tatil ve arife öğleden sonrası hariç)?"""
    if tatil_adi(an.date()):
        return False
    return not (yarim_gun_adi(an.date()) and an.time() >= YARIM_GUN_SAATI)
