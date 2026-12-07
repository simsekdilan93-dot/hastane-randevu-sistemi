"""Harici bildirim sağlayıcıları (SMS / e-posta).

Tüm sağlayıcılar `BildirimSaglayici` soyut sınıfından türer; bildirim servisi
hangi kanalın kullanıldığını bilmez (Strateji deseni).

API anahtarları ve SMTP parolası ORTAM DEĞİŞKENİNDEN okunur, koda/depoya yazılmaz:
  SMS_API_URL, SMS_API_KEY, SMS_GONDEREN
  SMTP_HOST, SMTP_PORT, SMTP_KULLANICI, SMTP_PAROLA, SMTP_GONDEREN
"""
from __future__ import annotations

import json
import logging
import os
import smtplib
import socket
import urllib.error
import urllib.request
import uuid
from abc import ABC, abstractmethod
from email.message import EmailMessage

from app.core.hatalar import DisServisHatasi

log = logging.getLogger("hrys.bildirim")


class YapilandirmaHatasi(Exception):
    """Gerekli ortam değişkeni tanımlı değil."""


def _env(anahtar: str) -> str:
    deger = os.environ.get(anahtar)
    if not deger:
        raise YapilandirmaHatasi(f"{anahtar} ortam değişkeni tanımlı değil.")
    return deger


class BildirimSaglayici(ABC):
    kanal: str = ""

    @abstractmethod
    def gonder(self, alici: str, konu: str, mesaj: str) -> str:
        """Mesajı gönderir, sağlayıcının mesaj kimliğini döndürür.
        Başarısızlıkta DisServisHatasi fırlatır (tekrar_denenebilir bilgisiyle)."""


class KonsolSaglayici(BildirimSaglayici):
    """Geliştirme/demo sağlayıcısı: mesajı gerçekten göndermez, günlüğe yazar."""

    kanal = "konsol"

    def __init__(self):
        self.gonderilenler: list[tuple[str, str, str]] = []

    def gonder(self, alici: str, konu: str, mesaj: str) -> str:
        self.gonderilenler.append((alici, konu, mesaj))
        log.info("[KONSOL BİLDİRİM] %s | %s | %s", alici, konu, mesaj)
        return f"konsol-{uuid.uuid4().hex[:12]}"


class HttpSmsSaglayici(BildirimSaglayici):
    """Genel REST SMS sağlayıcısı.

    İstek:  POST {SMS_API_URL}
            Authorization: Bearer {SMS_API_KEY}
            {"to": "+90...", "from": "HASTANE", "text": "..."}
    Yanıt:  2xx {"id": "..."}   | 429 Retry-After | 4xx kalıcı hata | 5xx geçici hata
    """

    kanal = "sms"

    def __init__(self, url: str | None = None, api_anahtari: str | None = None, gonderen: str | None = None,
                 zaman_asimi_sn: float = 10.0):
        self.url = url or _env("SMS_API_URL")
        self._api_anahtari = api_anahtari or _env("SMS_API_KEY")
        self.gonderen = gonderen or os.environ.get("SMS_GONDEREN", "HASTANE")
        self.zaman_asimi_sn = zaman_asimi_sn

    def gonder(self, alici: str, konu: str, mesaj: str) -> str:
        govde = json.dumps({"to": alici, "from": self.gonderen, "text": mesaj}).encode("utf-8")
        istek = urllib.request.Request(self.url, data=govde, method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_anahtari}",
        })
        try:
            with urllib.request.urlopen(istek, timeout=self.zaman_asimi_sn) as yanit:
                icerik = yanit.read().decode("utf-8") or "{}"
        except urllib.error.HTTPError as e:
            if e.code == 429:
                bekle = e.headers.get("Retry-After")
                raise DisServisHatasi("SMS hız sınırı aşıldı (429).", True,
                                      float(bekle) if bekle and bekle.isdigit() else None) from e
            if e.code in (401, 403):
                raise DisServisHatasi("SMS API anahtarı geçersiz.", tekrar_denenebilir=False) from e
            if 400 <= e.code < 500:
                raise DisServisHatasi(f"SMS isteği reddedildi ({e.code}).", tekrar_denenebilir=False) from e
            raise DisServisHatasi(f"SMS servisi hata verdi ({e.code}).", tekrar_denenebilir=True) from e
        except (socket.timeout, TimeoutError) as e:
            raise DisServisHatasi("SMS servisi zaman aşımına uğradı.", tekrar_denenebilir=True) from e
        except urllib.error.URLError as e:
            raise DisServisHatasi(f"SMS servisine bağlanılamadı: {e.reason}", tekrar_denenebilir=True) from e
        try:
            veri = json.loads(icerik)
        except json.JSONDecodeError as e:
            raise DisServisHatasi("SMS servisinden geçersiz yanıt.", tekrar_denenebilir=True) from e
        return str(veri.get("id") or veri.get("message_id") or veri.get("sid") or "bilinmiyor")


class SmtpEpostaSaglayici(BildirimSaglayici):
    kanal = "eposta"

    def __init__(self, zaman_asimi_sn: float = 10.0):
        self.host = _env("SMTP_HOST")
        self.port = int(os.environ.get("SMTP_PORT", "587"))
        self.kullanici = _env("SMTP_KULLANICI")
        self._parola = _env("SMTP_PAROLA")
        self.gonderen = os.environ.get("SMTP_GONDEREN", self.kullanici)
        self.zaman_asimi_sn = zaman_asimi_sn

    def gonder(self, alici: str, konu: str, mesaj: str) -> str:
        e = EmailMessage()
        e["From"], e["To"], e["Subject"] = self.gonderen, alici, konu
        mesaj_id = f"<{uuid.uuid4().hex}@hrys>"
        e["Message-ID"] = mesaj_id
        e.set_content(mesaj)
        try:
            with smtplib.SMTP(self.host, self.port, timeout=self.zaman_asimi_sn) as smtp:
                smtp.starttls()
                smtp.login(self.kullanici, self._parola)
                smtp.send_message(e)
        except smtplib.SMTPAuthenticationError as ex:
            raise DisServisHatasi("SMTP kimlik doğrulaması başarısız.", tekrar_denenebilir=False) from ex
        except smtplib.SMTPRecipientsRefused as ex:
            raise DisServisHatasi("Alıcı adresi reddedildi.", tekrar_denenebilir=False) from ex
        except (smtplib.SMTPException, OSError) as ex:
            raise DisServisHatasi(f"E-posta gönderilemedi: {ex}", tekrar_denenebilir=True) from ex
        return mesaj_id


def saglayici_olustur(kanal: str) -> BildirimSaglayici:
    """Kanal adına göre sağlayıcı üretir (Fabrika). Yapılandırma eksikse konsola düşer."""
    try:
        if kanal == "sms":
            return HttpSmsSaglayici()
        if kanal == "eposta":
            return SmtpEpostaSaglayici()
    except YapilandirmaHatasi as e:
        log.warning("%s kanalı yapılandırılmamış (%s). Konsol sağlayıcısı kullanılacak.", kanal, e)
    return KonsolSaglayici()
