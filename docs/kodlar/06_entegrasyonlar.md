# Dış servis bağlantıları

SMS, e-posta ve yapay zekâ (Claude API) istemcileri.

2 dosya · 262 satır · Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)

## Bu belgedeki dosyalar

- [`app/integrations/bildirim_saglayicilar.py`](#appintegrationsbildirim_saglayicilarpy) — Harici bildirim sağlayıcıları (SMS / e-posta).
- [`app/integrations/llm_istemci.py`](#appintegrationsllm_istemcipy) — Büyük dil modeli (LLM) istemcisi.

---

## `app/integrations/bildirim_saglayicilar.py`

**Ne işe yarar:** Harici bildirim sağlayıcıları (SMS / e-posta).

**İçinde:** Sınıflar: `YapilandirmaHatasi`, `BildirimSaglayici`, `KonsolSaglayici`, `HttpSmsSaglayici`, `SmtpEpostaSaglayici` · Fonksiyonlar: `_env`, `saglayici_olustur`

**Dosya:** [`app/integrations/bildirim_saglayicilar.py`](../../app/integrations/bildirim_saglayicilar.py) · 150 satır

````python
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
````

---

## `app/integrations/llm_istemci.py`

**Ne işe yarar:** Büyük dil modeli (LLM) istemcisi.

**İçinde:** Sınıflar: `LLMIstemcisi`, `AnthropicIstemcisi`, `SahteLLMIstemcisi`

**Dosya:** [`app/integrations/llm_istemci.py`](../../app/integrations/llm_istemci.py) · 112 satır

````python
"""Büyük dil modeli (LLM) istemcisi.

Soyut `LLMIstemcisi` sayesinde yönlendirici belirli bir sağlayıcıya bağlı
değildir; testlerde sahte (fake) bir istemci kullanılır.

Kimlik bilgisi koda yazılmaz: Anthropic SDK'sı ANTHROPIC_API_KEY ortam
değişkenini (ya da `ant auth login` profilini) kendisi okur.
"""
from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod

from app.core.hatalar import DisServisHatasi


class LLMIstemcisi(ABC):
    model: str = ""

    @abstractmethod
    def json_tamamla(self, sistem: str, kullanici: str, sema: dict) -> str:
        """Şemaya uyan JSON metni döndürür; hata durumunda DisServisHatasi fırlatır."""


class AnthropicIstemcisi(LLMIstemcisi):
    def __init__(self, model: str = "claude-opus-5-5", zaman_asimi_sn: float = 30.0):
        try:
            import anthropic  # isteğe bağlı bağımlılık: yoksa yapay zekâ devre dışı kalır
        except ImportError as e:
            raise DisServisHatasi("anthropic paketi kurulu değil.", tekrar_denenebilir=False) from e
        self._anthropic = anthropic
        self.model = model
        # SDK zaman aşımı ve 429/5xx için yeniden denemeyi kendisi yönetir (max_retries)
        self._istemci = anthropic.Anthropic(timeout=zaman_asimi_sn, max_retries=2)

    @staticmethod
    def kimlik_bilgisi_var_mi() -> bool:
        """Ortam değişkeni ya da `ant auth login` ile oluşturulmuş bir oturum var mı?

        Oturum dosyasının yalnızca VARLIĞINA bakılır; içeriği (token'lar) okunmaz —
        okuma ve yenileme işini SDK kendisi yapar.
        """
        if (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
                or os.environ.get("ANTHROPIC_PROFILE")):
            return True
        adaylar = [os.environ.get("ANTHROPIC_CONFIG_DIR")]
        if os.environ.get("APPDATA"):
            adaylar.append(os.path.join(os.environ["APPDATA"], "Anthropic"))
        adaylar.append(os.path.join(os.path.expanduser("~"), ".config", "anthropic"))
        for klasor in filter(None, adaylar):
            kimlik = os.path.join(klasor, "credentials")
            if os.path.isdir(kimlik) and any(f.endswith(".json") for f in os.listdir(kimlik)):
                return True
        return False

    def json_tamamla(self, sistem: str, kullanici: str, sema: dict) -> str:
        a = self._anthropic
        try:
            yanit = self._istemci.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                system=sistem,
                messages=[{"role": "user", "content": kullanici}],
                # Basit bir sınıflandırma: düşük efor yeterli ve hızlı
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": sema}},
                # Güvenlik sınıflandırıcısı isteği reddederse sunucu uygun modelle yeniden dener
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except a.AuthenticationError as e:
            raise DisServisHatasi("Yapay zekâ API anahtarı geçersiz.", tekrar_denenebilir=False) from e
        except a.PermissionDeniedError as e:
            raise DisServisHatasi("API anahtarının bu modele erişim izni yok.", tekrar_denenebilir=False) from e
        except a.BadRequestError as e:
            raise DisServisHatasi(f"Geçersiz istek: {e.message}", tekrar_denenebilir=False) from e
        except a.RateLimitError as e:
            raise DisServisHatasi("Yapay zekâ hız sınırına takıldı.", tekrar_denenebilir=True) from e
        except a.APITimeoutError as e:
            raise DisServisHatasi("Yapay zekâ yanıtı zaman aşımına uğradı.") from e
        except a.APIStatusError as e:
            raise DisServisHatasi(f"Yapay zekâ servisi hata döndürdü ({e.status_code}).") from e
        except a.APIConnectionError as e:
            raise DisServisHatasi("Yapay zekâ servisine bağlanılamadı (internet?).") from e
        except TypeError as e:  # kimlik bilgisi hiç bulunamadığında SDK istemci tarafında hata verir
            raise DisServisHatasi(f"Yapay zekâ kimlik bilgisi yok: {e}", tekrar_denenebilir=False) from e

        if yanit.stop_reason == "refusal":
            raise DisServisHatasi("Model bu isteği yanıtlamadı.", tekrar_denenebilir=False)
        if yanit.stop_reason == "max_tokens":
            raise DisServisHatasi("Model yanıtı yarıda kesildi.")
        metin = next((b.text for b in yanit.content if b.type == "text"), None)
        if not metin:
            raise DisServisHatasi("Model boş yanıt döndürdü.")
        return metin


class SahteLLMIstemcisi(LLMIstemcisi):
    """Testler ve çevrimdışı demo için: önceden verilen yanıtları sırayla döndürür."""

    model = "sahte-model"

    def __init__(self, yanitlar: list[str | dict | Exception]):
        self.yanitlar = list(yanitlar)
        self.cagrilar: list[tuple[str, str]] = []

    def json_tamamla(self, sistem: str, kullanici: str, sema: dict) -> str:
        self.cagrilar.append((sistem, kullanici))
        yanit = self.yanitlar.pop(0) if len(self.yanitlar) > 1 else self.yanitlar[0]
        if isinstance(yanit, Exception):
            raise yanit
        return json.dumps(yanit, ensure_ascii=False) if isinstance(yanit, dict) else yanit
````
