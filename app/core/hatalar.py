"""Uygulamaya özgü hata sınıfları.

Hepsi `UygulamaHatasi`ndan türer; arayüz katmanı bu tek tipi yakalayıp
kullanıcıya anlaşılır mesaj gösterir.
"""


class UygulamaHatasi(Exception):
    """Tüm iş kuralı hatalarının temel sınıfı."""

    def __init__(self, mesaj: str):
        super().__init__(mesaj)
        self.mesaj = mesaj


class DogrulamaHatasi(UygulamaHatasi):
    """Girdi geçersiz (boş alan, hatalı biçim vb.)."""


class KimlikDogrulamaHatasi(UygulamaHatasi):
    """Giriş başarısız ya da oturum geçersiz/süresi dolmuş."""


class YetkisizErisimHatasi(UygulamaHatasi):
    """Kullanıcının rolü/sahipliği bu işleme izin vermiyor."""


class BulunamadiHatasi(UygulamaHatasi):
    """İstenen kayıt yok."""


class CakismaHatasi(UygulamaHatasi):
    """Randevu çakışması gibi tutarlılık ihlali."""


class IsKuraliHatasi(UygulamaHatasi):
    """Genel iş kuralı ihlali (geçersiz durum geçişi, limit aşımı...)."""


class DisServisHatasi(UygulamaHatasi):
    """SMS/e-posta/LLM gibi harici servis hatası."""

    def __init__(self, mesaj: str, tekrar_denenebilir: bool = True, bekle_sn: float | None = None):
        super().__init__(mesaj)
        self.tekrar_denenebilir = tekrar_denenebilir
        self.bekle_sn = bekle_sn


class EpostaDogrulanmamisHatasi(KimlikDogrulamaHatasi):
    """Şifre doğru ama e-posta adresi henüz doğrulanmamış (yalnızca doğru şifreden sonra söylenir)."""

    def __init__(self, mesaj: str, eposta: str):
        super().__init__(mesaj)
        self.eposta = eposta
