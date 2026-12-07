"""Türkçe metin normalleştirme (belirti eşleştirmesi için)."""
from __future__ import annotations

import re

_TR_KUCUK = str.maketrans({"I": "ı", "İ": "i"})
_ASCII = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "â": "a", "î": "i", "û": "u"})


def normallestir(metin: str) -> str:
    """Küçük harfe çevirir (Türkçe I/İ kuralıyla), Türkçe karakterleri sadeleştirir,
    noktalama işaretlerini atar. 'Göğüs Ağrısı!' -> 'gogus agrisi'"""
    metin = metin.translate(_TR_KUCUK).lower().translate(_ASCII)
    metin = re.sub(r"[^a-z0-9\s]", " ", metin)
    return re.sub(r"\s+", " ", metin).strip()
