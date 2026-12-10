"""Arayüz duman testi + ekran görüntüsü üretici.

Gerçek Flet masaüstü istemcisini açar, her rolle giriş yapıp tüm sayfaları gezer,
bazı formları programla doldurur ve her adımın ekran görüntüsünü docs/ekranlar/
klasörüne kaydeder. Bir sayfa oluşturulurken hata çıkarsa raporlar ve 1 ile çıkar.

Kullanım:  python tools/ekran_goruntusu.py
(Ayrı, geçici bir veritabanı kullanır; asıl veritabanınıza dokunmaz.)
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
os.environ.setdefault("HRYS_DB", str(Path(tempfile.mkdtemp()) / "ekran.db"))
os.environ.setdefault("HRYS_PAROLA_ITERASYON", "1000")
os.environ.setdefault("HRYS_AI_ETKIN", "0")

import flet as ft  # noqa: E402

from app.data.seed import DEMO_HESAPLAR  # noqa: E402
from main import ROTALAR, konteyner_hazirla  # noqa: E402
from app.ui.uygulama import Uygulama  # noqa: E402

CIKTI = KOK / "docs" / "ekranlar"
HATALAR: list[str] = []


class HataToplayici(logging.Handler):
    def emit(self, kayit):
        if kayit.levelno >= logging.ERROR:
            HATALAR.append(self.format(kayit))


def bul(kok, kosul):
    """Kontrol ağacında koşula uyan ilk kontrolü bulur."""
    yigin = [kok]
    while yigin:
        c = yigin.pop(0)
        if c is None:
            continue
        if kosul(c):
            return c
        for alan in ("controls", "content", "destinations"):
            alt = getattr(c, alan, None)
            if isinstance(alt, list):
                yigin.extend(alt)
            elif isinstance(alt, ft.Control):
                yigin.append(alt)
    return None


class Olay:
    def __init__(self, control):
        self.control = control


async def main(page: ft.Page):
    CIKTI.mkdir(parents=True, exist_ok=True)
    # Görüntüler sırayla numaralanır; araya ekran eklenince eski numaralı dosyalar kalmasın.
    # Yalnızca bu aracın ürettiği "NN_ad.png" biçimindeki dosyalar silinir.
    for eski in CIKTI.glob("[0-9][0-9]_*.png"):
        eski.unlink()
    page.window.width, page.window.height = 1280, 860
    k = konteyner_hazirla()
    # Tek ve kalıcı bir Screenshot denetimi: her rota değişiminde yalnızca içindeki kök
    # değişir. (Her seferinde yeni Screenshot oluşturmak eski bir kareyi yakalatıyordu.)
    tasiyici = ft.Container(expand=True)
    kapsayici = {"ss": ft.Screenshot(tasiyici, expand=True)}
    asil_add = page.add

    def sarmalayarak_ekle(*kontroller):
        # Uygulama her rota değişiminde page.controls.clear() + page.add(kok) yapar
        tasiyici.content = kontroller[0]
        return asil_add(kapsayici["ss"], *kontroller[1:])

    page.add = sarmalayarak_ekle
    app = Uygulama(page, k, ROTALAR)
    sayac = {"n": 0}

    async def cek(ad: str, bekle: float = 1.2):
        await asyncio.sleep(bekle)
        try:
            # page.take_screenshot() masaüstü istemcisinde boş döndüğü için sayfanın kökü
            # ft.Screenshot ile sarmalanır (yalnızca uygulamanın kendi içeriği yakalanır).
            png = await asyncio.wait_for(kapsayici["ss"].capture(pixel_ratio=1), timeout=10)
            if not png:
                raise RuntimeError("boş görüntü")
            sayac["n"] += 1
            (CIKTI / f"{sayac['n']:02d}_{ad}.png").write_bytes(png)
            print("ekran:", ad, flush=True)
        except Exception as e:  # noqa: BLE001
            HATALAR.append(f"{ad}: ekran görüntüsü alınamadı: {e}")

    def git(rota, **p):
        try:
            app.git(rota, **p)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("hrys.test").exception("%s açılamadı", rota)
            HATALAR.append(f"{rota}: {e!r}")

    def giris(rol):
        token, kullanici = k.auth.giris(*DEMO_HESAPLAR[rol])
        app.giris_yapildi(token, kullanici)

    git("/giris"); await cek("giris")
    git("/kayit"); await cek("kayit")

    # --- Hasta ---------------------------------------------------------------
    giris("hasta"); await cek("hasta_ana")
    git("/belirti")
    alan = bul(page, lambda c: isinstance(c, ft.TextField) and "Şikâyet" in str(c.label or ""))
    alan.value = "İki gündür boğazım ağrıyor, yutkunurken zorlanıyorum ve ateşim var."
    dugme = bul(page, lambda c: isinstance(c, ft.FilledButton) and c.content == "Değerlendir")
    dugme.on_click(Olay(dugme)); await cek("hasta_belirti_sonuc", 1.5)
    alan.value = "Göğsümde sıkışma var, nefes alamıyorum"
    dugme.on_click(Olay(dugme)); await cek("hasta_belirti_acil", 1.5)
    kbb = next(b for b in k.randevu.bolumler() if b.kod == "KBB")
    git("/randevu-al", bolum_id=kbb.id); await cek("hasta_randevu_al")
    git("/randevularim"); await cek("hasta_randevularim")
    # Not: açılır pencereler (iptal onayı vb.) Screenshot kökünün dışında çizildiği için burada
    # yakalanamaz; kurulumları tests/test_arayuz_duman.py ile denetlenir.
    git("/gecmis"); await cek("hasta_gecmis")
    git("/istatistik"); await cek("hasta_yetkisiz_sayfa_engellendi", 0.8)
    git("/profil"); await cek("hasta_profil")

    page.window.width, page.window.height = 400, 820   # mobil görünüm
    page.window.update()
    await asyncio.sleep(1.5)                           # on_resize olayı gelsin
    print("mobil genislik:", page.width, flush=True)
    git("/ana"); await cek("mobil_hasta_ana", 1.5)
    git("/belirti"); await cek("mobil_belirti", 1.2)
    page.window.width, page.window.height = 1280, 860
    page.window.update()
    await asyncio.sleep(1.5)
    app.cikis()

    # --- Doktor --------------------------------------------------------------
    giris("personel"); await cek("doktor_ana")
    git("/personel"); await cek("doktor_gunluk")
    git("/sira"); await cek("doktor_sira")
    git("/istatistik"); await cek("doktor_istatistik", 1.5)
    hastalar = k.gecmis.hasta_listesi(app.aktor())
    git("/gecmis", hasta_id=hastalar[0].hasta_id if hastalar else None); await cek("doktor_hasta_gecmisi")
    app.cikis()

    # --- Yönetici ------------------------------------------------------------
    giris("yonetici"); await cek("yonetici_ana")
    git("/istatistik"); await cek("yonetici_istatistik", 1.5)
    git("/bildirimler"); await cek("yonetici_bildirimler")
    app.cikis()

    # --- Şifremi unuttum (sona eklendi: önceki dosya numaraları değişmesin) ----------
    git("/sifremi-unuttum", eposta=DEMO_HESAPLAR["hasta"][0])
    dugme = bul(page, lambda c: isinstance(c, ft.FilledButton) and c.content == "Kod gönder")
    dugme.on_click(None)
    await cek("sifremi_unuttum_kod_gonderildi")

    # --- Sürüm 1.2 ekranları (sona eklendi) -------------------------------------------
    from app.ui.gorunumler.giris import eposta_dogrulamaya_git
    k.auth.kayit_ol(eposta="ekran.kayit@ornek.test", parola="Ekran1234", parola_tekrar="Ekran1234", ad="Ekran",
                    soyad="Görüntüsü", dogum_tarihi="1995-05-05")
    eposta_dogrulamaya_git(app, "ekran.kayit@ornek.test"); await cek("eposta_dogrulama")

    giris("hasta")
    hasta = app.aktor()
    r = next((x for x in k.randevu.randevularim(hasta) if x.durum.aktif_mi
              and x.baslangic > k.randevu.saat() + timedelta(hours=3)), None)
    kard = next(b for b in k.randevu.bolumler() if b.kod != "KBB")
    try:
        k.bekleme.ekle(hasta, kard.id, hasta.sehir_id)
    except Exception as e:  # noqa: BLE001 - kayıt zaten varsa sorun değil
        print("bekleme:", e, flush=True)
    git("/randevularim"); await cek("hasta_randevularim_bekleme")
    if r:
        git("/randevu-al", tasinan_id=r.id, doktor_id=r.personel_id); await cek("hasta_saat_degistir")
    else:
        HATALAR.append("saat değiştirme: uygun randevu bulunamadı")
    git("/profil")
    app.tema_degistir(); await cek("koyu_hasta_profil", 1.5)
    git("/ana"); await cek("koyu_hasta_ana")
    git("/randevu-al", bolum_id=kbb.id); await cek("koyu_hasta_randevu_al")
    app.cikis(); await cek("koyu_giris")
    giris("yonetici")
    git("/doktorlar"); await cek("koyu_yonetici_doktorlar")
    app.tema_degistir()
    git("/doktorlar", yeni=True); await cek("yonetici_doktor_ekle")
    ilk = k.personel_yonetimi.doktorlar(app.aktor(), 6, kbb.id)
    if ilk:
        git("/doktorlar", sehir_id=6, bolum_id=kbb.id, duzenlenen=ilk[0].personel_id)
        await cek("yonetici_plan_duzenle")
    app.cikis()

    sonuc = KOK / "docs" / "ekranlar" / "_sonuc.txt"
    sonuc.write_text("\n".join(HATALAR) or "HATA YOK", encoding="utf-8")
    print("SONUC:", "HATA YOK" if not HATALAR else f"{len(HATALAR)} hata", flush=True)
    for h in HATALAR:
        print(h, flush=True)
    await asyncio.sleep(0.5)
    os._exit(1 if HATALAR else 0)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, stream=sys.stdout)
    logging.getLogger().addHandler(HataToplayici())
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ft.run(main)
