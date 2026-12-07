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
