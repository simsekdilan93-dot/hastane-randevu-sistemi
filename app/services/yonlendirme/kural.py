"""Kural tabanlı önyönlendirme (Çekirdek Modül B).

Algoritma:
  1. Serbest metin normalleştirilir; katalogdaki her belirtinin anahtar
     kelimeleri metinde aranır. Seçilen belirtilerle birleştirilir.
  2. Kırmızı bayraklı (acil) bir belirti varsa ya da şiddet 9-10 ise acil uyarısı verilir.
  3. Her bölüm için, eşleşen belirtilerin `bolum_belirti` tablosundaki ağırlıkları toplanır.
  4. En yüksek puanlı bölüm önerilir. Güven = (en yüksek puan / toplam puan) x kapsama.
  5. 16 yaş altı hastalar Çocuk Sağlığı ve Hastalıkları'na yönlendirilir.
  6. Hiç eşleşme yoksa genel değerlendirme için Dahiliye önerilir (düşük güven).
"""
from __future__ import annotations

import re
from collections import defaultdict

from app.core.metin import normallestir
from app.models import Belirti, YonlendirmeSonucu, YonlendirmeYontemi
from app.services.yonlendirme.temel import YonlendirmeBaglami, YonlendirmeGirdisi, Yonlendirici

VARSAYILAN_BOLUM = "DAHILIYE"
COCUK_BOLUMU = "PEDIATRI"
COCUK_YAS_SINIRI = 16


def metinde_belirtiler(metin: str, belirtiler: list[Belirti]) -> list[Belirti]:
    """Serbest metinde geçen belirtileri bulur (kelime sınırına duyarlı)."""
    norm = f" {normallestir(metin)} "
    bulunan = []
    for b in belirtiler:
        for kelime in [b.ad, *b.anahtar_kelimeler]:
            k = normallestir(kelime)
            # 'agri' kökü 'agrisi', 'agriyor' ile de eşleşsin diye kelime BAŞI sınırı yeterli
            if k and re.search(rf"\s{re.escape(k)}", norm):
                bulunan.append(b)
                break
    return bulunan


class KuralTabanliYonlendirici(Yonlendirici):
    ad = "kural"

    def yonlendir(self, girdi: YonlendirmeGirdisi, baglam: YonlendirmeBaglami) -> YonlendirmeSonucu:
        idden = {b.id: b for b in baglam.belirtiler}
        eslesen: dict[int, Belirti] = {b.id: b for b in metinde_belirtiler(girdi.metin, baglam.belirtiler)}
        for bid in girdi.secili_belirti_idleri:
            if bid in idden:
                eslesen[bid] = idden[bid]

        acil = any(b.kirmizi_bayrak for b in eslesen.values()) or girdi.siddet >= 9
        adlar = [b.ad for b in eslesen.values()]

        puanlar: dict[int, int] = defaultdict(int)
        katkilar: dict[int, list[str]] = defaultdict(list)
        for belirti_id, bolum_id, agirlik in baglam.kurallar:
            if belirti_id in eslesen:
                puanlar[bolum_id] += agirlik
                katkilar[bolum_id].append(eslesen[belirti_id].ad)

        # Çocuk hasta kuralı
        if girdi.yas is not None and girdi.yas < COCUK_YAS_SINIRI:
            cocuk = baglam.bolum_kod_ile(COCUK_BOLUMU)
            if cocuk:
                return YonlendirmeSonucu(
                    bolum_id=cocuk.id, bolum_adi=cocuk.ad, guven=0.8 if eslesen else 0.6,
                    gerekce=f"{COCUK_YAS_SINIRI} yaş altındaki hastaların ilk değerlendirmesi Çocuk Sağlığı "
                            f"polikliniğinde yapılır." + (f" Belirtiler: {', '.join(adlar)}." if adlar else ""),
                    yontem=YonlendirmeYontemi.KURAL, acil_uyari=acil, eslesen_belirtiler=adlar)

        if not puanlar:
            varsayilan = baglam.bolum_kod_ile(VARSAYILAN_BOLUM)
            return YonlendirmeSonucu(
                bolum_id=varsayilan.id if varsayilan else None,
                bolum_adi=varsayilan.ad if varsayilan else "Dahiliye",
                guven=0.2,
                gerekce="Metinde katalogdaki belirtilerle belirgin bir eşleşme bulunamadı. "
                        "Genel değerlendirme için Dahiliye (İç Hastalıkları) önerilir.",
                yontem=YonlendirmeYontemi.KURAL, acil_uyari=acil, eslesen_belirtiler=adlar)

        sirali = sorted(puanlar.items(), key=lambda x: (-x[1], x[0]))
        toplam = sum(puanlar.values())
        en_iyi_id, en_iyi_puan = sirali[0]
        bolum = baglam.bolum_id_ile(en_iyi_id)
        pay = en_iyi_puan / toplam
        kapsama = min(1.0, len(eslesen) / 2)     # tek belirtiyle verilen öneriye daha az güven
        guven = round(min(0.95, pay * (0.5 + 0.5 * kapsama)), 2)

        alternatifler = [(baglam.bolum_id_ile(bid).ad, round(p / toplam, 2)) for bid, p in sirali[1:3]]
        gerekce = (f"Eşleşen belirtiler ({', '.join(katkilar[en_iyi_id])}) en çok {bolum.ad} ile ilişkili "
                   f"(puan {en_iyi_puan}/{toplam}).")
        return YonlendirmeSonucu(bolum_id=bolum.id, bolum_adi=bolum.ad, guven=guven, gerekce=gerekce,
                                 yontem=YonlendirmeYontemi.KURAL, acil_uyari=acil, eslesen_belirtiler=adlar,
                                 alternatifler=alternatifler)
