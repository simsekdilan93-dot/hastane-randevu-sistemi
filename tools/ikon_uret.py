"""Uygulama simgesini üretir (assets/icon.png ve assets/icon.ico) — yalnızca standart kütüphane.

Yeşil yuvarlatılmış kare üzerinde beyaz artı (giriş ekranındaki logo ile aynı).
flet build (APK) assets/icon.png'yi, PyInstaller (exe) assets/icon.ico'yu kullanır.
Kullanım:  python tools/ikon_uret.py
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ANA = (0x00, 0x96, 0x88)  # teal (ANA_RENK ile uyumlu)


def piksel(x: float, y: float, n: int) -> tuple[int, int, int, int]:
    r = n * 0.18                       # köşe yarıçapı
    k = min(x, n - 1 - x), min(y, n - 1 - y)
    if k[0] < r and k[1] < r and (r - k[0]) ** 2 + (r - k[1]) ** 2 > r * r:
        return (0, 0, 0, 0)            # yuvarlatılmış köşe dışı: saydam
    kol, uzun = n * 0.14, n * 0.30     # artının kalınlığı (yarı) ve uzunluğu (yarı)
    m = (n - 1) / 2
    if (abs(x - m) <= kol and abs(y - m) <= uzun) or (abs(y - m) <= kol and abs(x - m) <= uzun):
        return (255, 255, 255, 255)
    return (*ANA, 255)


def png(n: int) -> bytes:
    satirlar = bytearray()
    for y in range(n):
        satirlar.append(0)
        for x in range(n):
            satirlar.extend(piksel(x, y, n))

    def parca(tur: bytes, veri: bytes) -> bytes:
        return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(bytes(satirlar), 9)) + parca(b"IEND", b""))


def ico(boyutlar=(16, 32, 48, 256)) -> bytes:
    """PNG gömülü ICO (Windows Vista+)."""
    resimler = [png(b) for b in boyutlar]
    basl = struct.pack("<HHH", 0, 1, len(boyutlar))
    ofset = 6 + 16 * len(boyutlar)
    dizin = b""
    for b, veri in zip(boyutlar, resimler):
        dizin += struct.pack("<BBBBHHII", b % 256, b % 256, 0, 0, 1, 32, len(veri), ofset)
        ofset += len(veri)
    return basl + dizin + b"".join(resimler)


if __name__ == "__main__":
    hedef = KOK / "assets"
    hedef.mkdir(exist_ok=True)
    (hedef / "icon.png").write_bytes(png(512))
    (hedef / "icon.ico").write_bytes(ico())
    print("assets/icon.png ve assets/icon.ico üretildi")
