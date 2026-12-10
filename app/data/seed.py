"""Sentetik örnek veri (KVKK uyumlu).

Tüm kişiler HAYALİDİR: adlar listelerden rastgele birleştirilir, e-postalar
ayrılmış `.test` alan adını, telefonlar 555 000 bloklarını kullanır.
Gerçek kişisel veri yoktur. Aynı tohum (seed) ile her çalıştırmada aynı veri üretilir.

Kullanım:  python -m app.data.seed            (veritabanı boşsa doldurur)
           python -m app.data.seed --sifirla  (veritabanını silip yeniden oluşturur)
"""
from __future__ import annotations

import random
import sys
from datetime import date, datetime, timedelta

from app.config import Ayarlar
from app.core.guvenlik import parola_hashle
from app.data.migrator import Migrator
from app.data.repositories import (BelirtiKaydiRepository, BelirtiRepository, BolumRepository,
                                   CalismaPlaniRepository, HastaneRepository, KullaniciRepository,
                                   RandevuRepository, SehirRepository)
from app.data.veritabani import Veritabani
from app.models import (Belirti, BelirtiKaydi, Bolum, CalismaPlani, DurumDegisikligi, Hasta, Hastane, Personel,
                        Randevu, RandevuDurumu, Yonetici)
from app.services.randevu_servisi import slotlari_uret

SENTETIK_PAROLA_ITERASYON = 10_000

DEMO_HESAPLAR = {
    "hasta": ("hasta@ornek.test", "Hasta123!"),
    "personel": ("doktor@ornek.test", "Doktor123!"),
    "yonetici": ("yonetici@ornek.test", "Yonetici123!"),
}

BOLUMLER = [
    ("DAHILIYE", "Dahiliye (İç Hastalıkları)", "Ateş, halsizlik, mide-bağırsak şikâyetleri, genel değerlendirme"),
    ("KARDIYOLOJI", "Kardiyoloji", "Kalp ve damar: göğüs ağrısı, çarpıntı, yüksek tansiyon"),
    ("NOROLOJI", "Nöroloji", "Sinir sistemi: baş ağrısı, baş dönmesi, uyuşma, nöbet"),
    ("KBB", "Kulak Burun Boğaz", "Boğaz, kulak, burun ve sinüs şikâyetleri"),
    ("ORTOPEDI", "Ortopedi ve Travmatoloji", "Kemik, eklem, bel-sırt ağrısı, düşme ve kırıklar"),
    ("DERMATOLOJI", "Dermatoloji", "Cilt: döküntü, kaşıntı, akne"),
    ("GOZ", "Göz Hastalıkları", "Görme bozukluğu, göz kızarıklığı ve sulanma"),
    ("GOGUS", "Göğüs Hastalıkları", "Akciğer ve solunum: öksürük, balgam, nefes darlığı"),
    ("UROLOJI", "Üroloji", "İdrar yolları: idrarda yanma, sık idrar, idrarda kan"),
    ("PSIKIYATRI", "Psikiyatri", "Ruh sağlığı: kaygı, uykusuzluk, mutsuzluk"),
    ("PEDIATRI", "Çocuk Sağlığı ve Hastalıkları", "16 yaş altı hastaların genel değerlendirmesi"),
    # Sürüm 1.1: hastanelerdeki diğer poliklinikler
    ("AGIZ_DIS", "Ağız ve Diş Sağlığı", "Diş ve diş eti ağrısı, çürük, ağız içi yaralar"),
    ("ALGOLOJI", "Algoloji (Ağrı)", "Geçmeyen kronik ağrıların tedavisi"),
    ("ALERJI", "İmmünoloji ve Alerji Hastalıkları", "Alerji, saman nezlesi, alerjik astım"),
    ("BEYIN_CERRAHI", "Beyin ve Sinir Cerrahisi", "Kafa travması, beyin ve omurilik cerrahisi"),
    ("COCUK_CERRAHI", "Çocuk Cerrahisi", "Çocuklarda cerrahi gerektiren durumlar"),
    ("COCUK_PSIKIYATRI", "Çocuk ve Ergen Ruh Sağlığı", "Çocuk ve gençlerde dikkat, davranış ve duygu sorunları"),
    ("ENDOKRIN", "Endokrinoloji ve Metabolizma", "Şeker hastalığı, tiroit ve hormon bozuklukları"),
    ("ENFEKSIYON", "Enfeksiyon Hastalıkları", "Uzun süren ateş, enfeksiyonlar, hepatit"),
    ("FTR", "Fiziksel Tıp ve Rehabilitasyon", "Kas-iskelet ağrıları, fizik tedavi"),
    ("GASTRO", "Gastroenteroloji", "Mide, bağırsak, karaciğer: reflü, kabızlık"),
    ("GENEL_CERRAHI", "Genel Cerrahi", "Fıtık, safra kesesi, meme ve karın cerrahisi"),
    ("GERIATRI", "Geriatri", "İleri yaş hastaların değerlendirmesi, unutkanlık"),
    ("GOGUS_CERRAHI", "Göğüs Cerrahisi", "Akciğer ve göğüs duvarı cerrahisi"),
    ("HEMATOLOJI", "Hematoloji", "Kan hastalıkları: kansızlık, kolay morarma"),
    ("KADIN_DOGUM", "Kadın Hastalıkları ve Doğum", "Gebelik takibi, adet düzensizliği"),
    ("KALP_DAMAR", "Kalp ve Damar Cerrahisi", "Varis ve damar hastalıkları cerrahisi"),
    ("NEFROLOJI", "Nefroloji", "Böbrek hastalıkları, ödem"),
    ("ONKOLOJI", "Tıbbi Onkoloji", "Kanser tanısı ve tedavisi"),
    ("PLASTIK", "Plastik, Rekonstrüktif ve Estetik Cerrahi", "Yanık, iyileşmeyen yara, onarım cerrahisi"),
    ("ROMATOLOJI", "Romatoloji", "Romatizmal hastalıklar: eklem şişliği, sabah tutukluğu"),
    ("SPOR", "Spor Hekimliği", "Spor yaralanmaları ve sporcu sağlığı"),
    ("TIBBI_GENETIK", "Tıbbi Genetik", "Kalıtsal hastalık şüphesi ve genetik danışmanlık"),
]

# (kod, ad, anahtar kelimeler, kırmızı bayrak, [(bölüm kodu, ağırlık)])
BELIRTILER = [
    ("GOGUS_AGRISI", "Göğüs ağrısı", "göğüs ağrı,göğsüm ağrı,göğsümde ağrı,göğüste baskı,göğsümde sıkışma,göğüs sıkışma", True,
     [("KARDIYOLOJI", 9), ("GOGUS", 4)]),
    ("CARPINTI", "Çarpıntı", "çarpıntı,kalbim hızlı,kalbim çarpıyor,kalp çarpıntı", False, [("KARDIYOLOJI", 9)]),
    ("NEFES_DARLIGI", "Nefes darlığı", "nefes alamıyorum,nefesim daralıyor,nefes darlığı,soluk", False,
     [("GOGUS", 8), ("KARDIYOLOJI", 6)]),
    ("OKSURUK", "Öksürük", "öksürük,öksürüyorum,öksürme", False, [("GOGUS", 7), ("KBB", 3), ("DAHILIYE", 2)]),
    ("BALGAM", "Balgam", "balgam", False, [("GOGUS", 7)]),
    ("TANSIYON", "Yüksek tansiyon", "tansiyon,tansiyonum yüksek", False, [("KARDIYOLOJI", 7), ("DAHILIYE", 4)]),
    ("BAS_AGRISI", "Baş ağrısı", "başım ağrı,baş ağrı,migren,başımın ağrı", False,
     [("NOROLOJI", 8), ("DAHILIYE", 2), ("GOZ", 1)]),
    ("BAS_DONMESI", "Baş dönmesi", "başım dönüyor,baş dönme,vertigo", False,
     [("NOROLOJI", 6), ("KBB", 5), ("DAHILIYE", 2)]),
    ("UYUSMA", "Uyuşma / karıncalanma", "uyuşma,uyuşuyor,karıncalanma", False, [("NOROLOJI", 8), ("ORTOPEDI", 3)]),
    ("FELC_BELIRTISI", "Konuşma bozukluğu / yüzde kayma", "konuşamıyorum,ağzım kaydı,yüzüm kaydı,felç,konuşmam bozuldu",
     True, [("NOROLOJI", 10)]),
    ("BILINC_KAYBI", "Bayılma / bilinç kaybı", "bayıldım,bayılma,bilincimi kaybettim,kendimden geçtim", True,
     [("NOROLOJI", 6), ("KARDIYOLOJI", 6)]),
    ("NOBET", "Nöbet / kasılma", "nöbet,sara,epilepsi,kasılma", True, [("NOROLOJI", 9)]),
    ("BOGAZ_AGRISI", "Boğaz ağrısı", "boğazım ağrı,boğaz ağrı,yutkunurken,bademcik", False, [("KBB", 9), ("DAHILIYE", 2)]),
    ("KULAK_AGRISI", "Kulak ağrısı", "kulağım ağrı,kulak ağrı,kulak akıntı", False, [("KBB", 9)]),
    ("ISITME", "İşitme azalması / çınlama", "duyamıyorum,çınlama,işitme,az duyuyorum", False, [("KBB", 9)]),
    ("BURUN", "Burun tıkanıklığı / akıntı", "burnum tıkalı,burun tıkanık,sinüzit,burun akıntı,burnum akıyor", False,
     [("KBB", 8)]),
    ("ATES", "Ateş", "ateş,ateşim,ateşlendim,titreme", False, [("DAHILIYE", 6), ("KBB", 2), ("GOGUS", 2)]),
    ("HALSIZLIK", "Halsizlik / yorgunluk", "halsiz,yorgun,bitkin,güçsüz", False, [("DAHILIYE", 7)]),
    ("KARIN_AGRISI", "Karın / mide ağrısı", "karnım ağrı,karın ağrı,mide ağrı,midem ağrı,midem yanıyor", False,
     [("DAHILIYE", 8)]),
    ("BULANTI", "Bulantı / kusma", "bulantı,midem bulanıyor,kustum,kusma,kusuyorum", False,
     [("DAHILIYE", 7), ("NOROLOJI", 1)]),
    ("ISHAL", "İshal", "ishal,sulu dışkı", False, [("DAHILIYE", 8)]),
    ("IDRAR_YANMASI", "İdrarda yanma / sık idrar", "idrar yaparken yanma,idrarda yanma,sık idrar,idrar yolu", False,
     [("UROLOJI", 9), ("DAHILIYE", 3)]),
    ("IDRARDA_KAN", "İdrarda kan", "idrarımda kan,idrarda kan", False, [("UROLOJI", 10)]),
    ("BEL_AGRISI", "Bel / sırt ağrısı", "belim ağrı,bel ağrı,sırtım ağrı,sırt ağrı,bel fıtığı", False,
     [("ORTOPEDI", 8), ("NOROLOJI", 3), ("UROLOJI", 2)]),
    ("EKLEM_AGRISI", "Eklem ağrısı", "eklem,dizim ağrı,diz ağrı,omzum ağrı,omuz ağrı,bileğim ağrı", False,
     [("ORTOPEDI", 9)]),
    ("KIRIK", "Düşme / kırık şüphesi", "düştüm,kırık,burkuldu,burkulma,çıkık", False, [("ORTOPEDI", 10)]),
    ("DOKUNTU", "Döküntü / ciltte kızarıklık", "döküntü,ciltte kızarıklık,lekeler,kurdeşen", False, [("DERMATOLOJI", 9)]),
    ("KASINTI", "Kaşıntı", "kaşıntı,kaşınıyor", False, [("DERMATOLOJI", 8)]),
    ("AKNE", "Sivilce / akne", "sivilce,akne", False, [("DERMATOLOJI", 9)]),
    ("GORME", "Görme bulanıklığı", "bulanık görüyorum,görme,göremiyorum,net göremiyorum", False,
     [("GOZ", 9), ("NOROLOJI", 2)]),
    ("GOZ_KIZARIKLIGI", "Göz kızarıklığı / sulanma", "gözüm kızar,göz kızarık,gözüm sulanıyor,gözüm yanıyor,göz yanma",
     False, [("GOZ", 9)]),
    ("KAYGI", "Kaygı / panik", "kaygı,endişe,panik,anksiyete", False, [("PSIKIYATRI", 8), ("KARDIYOLOJI", 1)]),
    ("UYKUSUZLUK", "Uykusuzluk", "uyuyamıyorum,uykusuzluk,uykum kaçıyor", False, [("PSIKIYATRI", 6), ("NOROLOJI", 2)]),
    ("DEPRESIF", "Mutsuzluk / isteksizlik", "depresyon,mutsuzum,isteksizim,hiçbir şey yapmak istemiyorum", False,
     [("PSIKIYATRI", 9)]),
    ("KENDINE_ZARAR", "Kendine zarar verme düşüncesi", "intihar,kendime zarar,ölmek istiyorum", True,
     [("PSIKIYATRI", 10)]),
    ("KANAMA", "Şiddetli kanama", "kanama durmuyor,çok kan kaybı,şiddetli kanama", True, [("DAHILIYE", 3)]),
    # Sürüm 1.1: yeni poliklinikler için. Anahtar kelimeler kelime BAŞINDAN eşleşir; bu yüzden başka
    # sözcüklerin başı olabilecek kısa kökler ('diş' -> 'dışarı', 'fıtık') yerine ifadeler kullanıldı.
    ("DIS_AGRISI", "Diş / diş eti ağrısı", "diş ağrı,dişim ağrı,dişim,dişlerim,diş eti,dişetim,çürük diş,apse",
     False, [("AGIZ_DIS", 10)]),
    ("SEKER", "Yüksek kan şekeri / çok su içme", "şekerim,kan şekeri,diyabet,çok su içiyorum,ağzım kuruyor",
     False, [("ENDOKRIN", 9), ("DAHILIYE", 3)]),
    ("TIROIT", "Tiroit / guatr", "tiroit,tiroid,guatr,boynumda şişlik", False, [("ENDOKRIN", 9)]),
    ("KILO", "Açıklanamayan kilo değişimi", "kilo kaybı,kilo veriyorum,kilo aldım,kilo alıyorum", False,
     [("ENDOKRIN", 6), ("DAHILIYE", 4), ("ONKOLOJI", 2)]),
    ("REFLU", "Reflü / mide ekşimesi", "reflü,mide ekşime,ekşime,geğirme", False, [("GASTRO", 9), ("DAHILIYE", 2)]),
    ("KABIZLIK", "Kabızlık / makatta kanama", "kabız,kabızlık,makat,hemoroit,hemoroid,basur", False,
     [("GASTRO", 7), ("GENEL_CERRAHI", 6)]),
    ("FITIK", "Kasık / göbek fıtığı", "kasık fıtığı,göbek fıtığı,karnımda şişlik,kasığımda şişlik,safra kesesi", False,
     [("GENEL_CERRAHI", 9)]),
    ("MEME", "Memede kitle / ağrı", "memede,memem", False, [("GENEL_CERRAHI", 8), ("KADIN_DOGUM", 3)]),
    ("ADET", "Adet düzensizliği / kasık ağrısı", "adet,adetim,regl,kasık ağrı,vajinal akıntı", False,
     [("KADIN_DOGUM", 9)]),
    ("GEBELIK", "Gebelik / gebelik takibi", "hamile,hamileyim,gebe,gebelik", False, [("KADIN_DOGUM", 10)]),
    ("EKLEM_SISLIGI", "Eklem şişliği / sabah tutukluğu", "eklemlerim şiş,eklemlerimde şişlik,sabah tutukluğu,romatizma",
     False, [("ROMATOLOJI", 10), ("FTR", 3)]),
    ("KAS_AGRISI", "Kas ağrısı / tutulma", "kas ağrı,kaslarım ağrı,boynum tutul,boyun tutul,fizik tedavi", False,
     [("FTR", 8), ("ORTOPEDI", 3)]),
    ("ODEM", "Ayaklarda şişlik / idrar azalması", "ayaklarım şiş,ayaklarımda şişlik,ödem,idrarım azaldı,böbrek",
     False, [("NEFROLOJI", 8), ("KARDIYOLOJI", 3)]),
    ("KANSIZLIK", "Kansızlık / kolay morarma", "kansızlık,anemi,morarma,morluk,solgun", False,
     [("HEMATOLOJI", 8), ("DAHILIYE", 4)]),
    ("KITLE", "Vücutta ele gelen kitle", "kitle,tümör,kanser,ele gelen", False, [("ONKOLOJI", 7), ("GENEL_CERRAHI", 5)]),
    ("YANIK", "Yanık / iyileşmeyen yara", "yanık,yandı,iyileşmeyen yara,yara izi", False,
     [("PLASTIK", 8), ("DERMATOLOJI", 3)]),
    ("ALERJI", "Alerji / saman nezlesi", "alerji,saman nezlesi,polen,hapşırık,hapşırıyorum", False,
     [("ALERJI", 9), ("KBB", 3)]),
    ("ENFEKSIYON", "Enfeksiyon şüphesi / sarılık", "enfeksiyon,mikrop kaptım,uzun süren ateş,hepatit,sarılık", False,
     [("ENFEKSIYON", 9), ("DAHILIYE", 3)]),
    ("UNUTKANLIK", "Unutkanlık (ileri yaş)", "unutkanlık,unutuyorum,hafızam,bunama", False,
     [("GERIATRI", 7), ("NOROLOJI", 6)]),
    ("SPOR_YARALANMASI", "Spor yaralanması", "spor yaralanma,sporcu,antrenman", False, [("SPOR", 8), ("ORTOPEDI", 5)]),
    ("GENETIK", "Kalıtsal hastalık şüphesi", "genetik,kalıtsal,akraba evliliği", False, [("TIBBI_GENETIK", 9)]),
    ("KRONIK_AGRI", "Geçmeyen (kronik) ağrı", "kronik ağrı,geçmeyen ağrı,ağrı kesici işe yaramıyor", False,
     [("ALGOLOJI", 8), ("FTR", 3)]),
    ("DIKKAT", "Çocukta dikkat / davranış sorunu", "dikkat eksikliği,hiperaktif,otizm", False,
     [("COCUK_PSIKIYATRI", 9)]),
    ("KAFA_TRAVMASI", "Başa darbe", "başımı çarptım,kafamı çarptım,kafa travması", False,
     [("BEYIN_CERRAHI", 7), ("NOROLOJI", 4)]),
    ("VARIS", "Varis / bacak damarlarında şişlik", "varis,bacağımda damar,damar tıkanıklığı", False,
     [("KALP_DAMAR", 9)]),
    ("AKCIGER_KITLE", "Akciğerde kitle", "akciğerde kitle,akciğerimde kitle,pnömotoraks", False,
     [("GOGUS_CERRAHI", 9)]),
    ("COCUK_CERRAHI", "Çocukta cerrahi durum", "sünnet,inmemiş testis", False, [("COCUK_CERRAHI", 9)]),
]

# Sürüm 1.1: her ilde bir (sentetik) hastane. Adlar şablondan üretilir, gerçek kurum verisi değildir.
HASTANE_SABLONU = "{il} Devlet Hastanesi"
VARSAYILAN_SEHIR = 6   # Ankara: ilk sürümün doktorları, örnek randevular ve demo hasta burada
# Hasta doktor seçebilsin diye her il ve poliklinikte en az bu kadar doktor olur.
BOLUM_DOKTOR_SAYISI = 3
# Doktorların çalışma günü/saatleri farklı: (günler 0=Pzt, başlangıç, bitiş). Doktor seçimi takvimi değiştirir.
DOKTOR_PLANLARI = [
    ((0, 1, 2, 3, 4), "09:00", "16:00"),
    ((0, 2, 4), "08:30", "12:30"),
    ((1, 3), "13:00", "17:00"),
]

ADLAR = ["Deniz", "Ece", "Mert", "Zeynep", "Can", "Elif", "Kaan", "Derya", "Emre", "Selin", "Burak", "İrem",
         "Onur", "Gizem", "Tolga", "Nehir", "Umut", "Damla", "Barış", "Ceren", "Arda", "Yağmur", "Kerem", "Aslı"]
SOYADLAR = ["Yıldırım", "Aksoy", "Kaplan", "Çetin", "Korkmaz", "Erdem", "Aydın", "Özkan", "Kara", "Şahin",
            "Polat", "Tekin", "Güneş", "Bulut", "Toprak", "Ateş", "Demirci", "Uçar"]
UNVANLAR = ["Uzm. Dr.", "Doç. Dr.", "Prof. Dr.", "Op. Dr."]

ORNEK_SIKAYETLER = {
    "KARDIYOLOJI": "Merdiven çıkarken çarpıntı oluyor, tansiyonum da yüksek çıktı.",
    "NOROLOJI": "Bir haftadır başım ağrıyor ve ara ara başım dönüyor.",
    "KBB": "Boğazım ağrıyor, yutkunurken zorlanıyorum, burnum tıkalı.",
    "ORTOPEDI": "Spor yaparken dizim burkuldu, dizim ağrıyor.",
    "DERMATOLOJI": "Kollarımda döküntü ve kaşıntı var.",
    "GOZ": "Gözüm kızardı ve sulanıyor, biraz bulanık görüyorum.",
    "GOGUS": "Üç haftadır öksürüyorum, balgam var.",
    "UROLOJI": "İdrar yaparken yanma ve sık idrara çıkma şikâyetim var.",
    "PSIKIYATRI": "Son aylarda uyuyamıyorum, sürekli endişe ve kaygı hissediyorum.",
    "DAHILIYE": "Halsizlik ve mide ağrısı var, ara ara midem bulanıyor.",
}


def _telefon(i: int) -> str:
    return f"+90 555 000 {i // 100:02d} {i % 100:02d}"


def doldur(db: Veritabani, ayarlar: Ayarlar, simdi: datetime | None = None, hasta_sayisi: int = 40,
           tohum: int = 42) -> dict[str, int]:
    """Boş veritabanını sentetik veriyle doldurur. Zaten veri varsa dokunmaz."""
    rnd = random.Random(tohum)
    simdi = simdi or datetime.now()
    bugun = simdi.date()
    # Sentetik hesapların parolaları README'de açıktır; 600 000 tur burada güvenlik sağlamaz,
    # yalnızca ilk açılışı ~13 sn (telefonda çok daha fazla) yavaşlatır. Her hesap yine kendi
    # rastgele tuzunu alır; demo hesabıyla giriş yapılınca hash güncel tura yükseltilir
    # (AuthServisi.giris -> yeniden_hashlenmeli).
    it = min(ayarlar.parola_iterasyon, SENTETIK_PAROLA_ITERASYON)

    with db.islem() as bag:
        brepo, krepo = BolumRepository(bag), KullaniciRepository(bag)
        if brepo.sayi() > 0:
            return {"atlandi": 1}

        bolumler = {kod: brepo.ekle(Bolum(kod=kod, ad=ad, aciklama=acik)) for kod, ad, acik in BOLUMLER}

        belirti_repo = BelirtiRepository(bag)
        for kod, ad, kelimeler, kirmizi, kurallar in BELIRTILER:
            b = belirti_repo.ekle(Belirti(kod=kod, ad=ad, anahtar_kelimeler=kelimeler.split(","), kirmizi_bayrak=kirmizi))
            for bolum_kodu, agirlik in kurallar:
                belirti_repo.kural_ekle(bolumler[bolum_kodu].id, b.id, agirlik)

        krepo.yonetici_ekle(Yonetici(eposta=DEMO_HESAPLAR["yonetici"][0], ad="Sistem", soyad="Yöneticisi"),
                            parola_hashle(DEMO_HESAPLAR["yonetici"][1], it))

        # Personel: her bölüme 1, yoğun bölümlere 2 doktor
        plan_repo = CalismaPlaniRepository(bag)
        doktorlar: list[Personel] = []
        sayac = 0
        for kod, bolum in bolumler.items():
            adet = 2 if kod in ("DAHILIYE", "KARDIYOLOJI", "KBB") else 1
            for j in range(adet):
                sayac += 1
                demo = kod == "KARDIYOLOJI" and j == 0
                eposta, parola = DEMO_HESAPLAR["personel"] if demo else (f"doktor{sayac:02d}@ornek.test", "Doktor123!")
                p = krepo.personel_ekle(
                    Personel(eposta=eposta, ad=rnd.choice(ADLAR), soyad=rnd.choice(SOYADLAR),
                             telefon=_telefon(900 + sayac), bolum_id=bolum.id, unvan=rnd.choice(UNVANLAR)),
                    parola_hashle(parola, it))
                p.bolum_adi = bolum.ad
                doktorlar.append(p)
                for gun in range(5):  # Pazartesi-Cuma
                    plan_repo.ekle(CalismaPlani(personel_id=p.personel_id, haftanin_gunu=gun,
                                                baslangic="09:00", bitis="16:00", slot_dakika=20))
                if j == 0 and kod in ("DAHILIYE", "PEDIATRI"):  # cumartesi yarım gün
                    plan_repo.ekle(CalismaPlani(personel_id=p.personel_id, haftanin_gunu=5,
                                                baslangic="09:00", bitis="13:00", slot_dakika=20))

        hastalar: list[Hasta] = []
        for i in range(hasta_sayisi):
            demo = i == 0
            eposta, parola = DEMO_HESAPLAR["hasta"] if demo else (f"hasta{i:02d}@ornek.test", "Hasta123!")
            dogum = date(rnd.randint(1950, 2005), rnd.randint(1, 12), rnd.randint(1, 28))
            if i == hasta_sayisi - 1:
                dogum = date(bugun.year - 10, 5, 14)  # çocuk hasta (pediatri kuralı demosu)
            h = krepo.hasta_ekle(Hasta(eposta=eposta, ad="Deniz" if demo else rnd.choice(ADLAR),
                                       soyad="Örnek" if demo else rnd.choice(SOYADLAR), telefon=_telefon(i + 1),
                                       dogum_tarihi=dogum, cinsiyet=rnd.choice(["K", "E", "D"]),
                                       sehir_id=VARSAYILAN_SEHIR),
                                 parola_hashle(parola, it))
            hastalar.append(h)

        # Randevular: son 30 gün + önümüzdeki 14 gün
        rrepo, kayit_repo = RandevuRepository(bag), BelirtiKaydiRepository(bag)
        tum_belirtiler = {b.kod: b for b in belirti_repo.tumu()}
        dolu_slotlar: set[tuple[int, datetime]] = set()
        hasta_gun_bolum: set[tuple[int, date, int]] = set()
        randevu_sayisi = 0
        for h in hastalar:
            for _ in range(rnd.randint(4, 10)):
                doktor = rnd.choice(doktorlar)
                gun = bugun + timedelta(days=rnd.randint(-30, 14))
                plan = plan_repo.personel_gunu(doktor.personel_id, gun.weekday())
                if not plan:
                    continue
                bas, bit = rnd.choice(slotlari_uret(plan, gun))
                if (doktor.personel_id, bas) in dolu_slotlar or (h.hasta_id, gun, doktor.bolum_id) in hasta_gun_bolum:
                    continue
                dolu_slotlar.add((doktor.personel_id, bas))
                hasta_gun_bolum.add((h.hasta_id, gun, doktor.bolum_id))

                if bit <= simdi:
                    durum = rnd.choices([RandevuDurumu.TAMAMLANDI, RandevuDurumu.GELMEDI, RandevuDurumu.IPTAL,
                                         RandevuDurumu.PLANLANDI], [70, 10, 15, 5])[0]
                elif gun == bugun:
                    durum = rnd.choice([RandevuDurumu.GELDI, RandevuDurumu.ONAYLANDI, RandevuDurumu.PLANLANDI])
                else:
                    durum = rnd.choices([RandevuDurumu.PLANLANDI, RandevuDurumu.ONAYLANDI, RandevuDurumu.IPTAL],
                                        [70, 20, 10])[0]

                bolum_kodu = next(k for k, b in bolumler.items() if b.id == doktor.bolum_id)
                kayit_id = None
                if rnd.random() < 0.5 and bolum_kodu in ORNEK_SIKAYETLER:
                    ilgili = [b for b in tum_belirtiler.values()
                              if any(kod == bolum_kodu for kod, _ in next(x[4] for x in BELIRTILER if x[0] == b.kod))]
                    secili = [b.id for b in rnd.sample(ilgili, k=min(2, len(ilgili)))]
                    kayit = kayit_repo.ekle(BelirtiKaydi(
                        hasta_id=h.hasta_id, serbest_metin=ORNEK_SIKAYETLER[bolum_kodu], siddet=rnd.randint(3, 7),
                        sure_gun=rnd.randint(1, 30), secili_belirti_idleri=secili, onerilen_bolum_id=doktor.bolum_id,
                        yontem="kural", guven=round(rnd.uniform(0.55, 0.9), 2),
                        gerekce=f"Belirtiler en çok {doktor.bolum_adi} ile ilişkili."))
                    bag.execute("UPDATE belirti_kaydi SET olusturma = ? WHERE id = ?",
                                ((bas - timedelta(days=rnd.randint(1, 3))).strftime("%Y-%m-%d %H:%M:%S"), kayit.id))
                    kayit_id = kayit.id

                r = rrepo.ekle(Randevu(hasta_id=h.hasta_id, personel_id=doktor.personel_id, bolum_id=doktor.bolum_id,
                                       baslangic=bas, bitis=bit, durum=durum, belirti_kaydi_id=kayit_id,
                                       iptal_nedeni="Hasta tarafından iptal edildi" if durum is RandevuDurumu.IPTAL else None))
                olusma = bas - timedelta(days=rnd.randint(1, 10))
                bag.execute("UPDATE randevu SET olusturma = ? WHERE id = ?", (olusma.strftime("%Y-%m-%d %H:%M:%S"), r.id))
                rrepo.durum_gecmisi_ekle(DurumDegisikligi(randevu_id=r.id, yeni_durum="planlandi",
                                                          degistiren_id=h.id, aciklama="Randevu oluşturuldu", zaman=olusma))
                if durum is not RandevuDurumu.PLANLANDI:
                    rrepo.durum_gecmisi_ekle(DurumDegisikligi(randevu_id=r.id, eski_durum="planlandi",
                                                              yeni_durum=durum.value, degistiren_id=doktor.id,
                                                              aciklama="Örnek veri", zaman=min(bit, simdi)))
                randevu_sayisi += 1

    return {"bolum": len(BOLUMLER), "belirti": len(BELIRTILER), "doktor": len(doktorlar),
            "hasta": len(hastalar), "randevu": randevu_sayisi}


def tamamla(db: Veritabani, ayarlar: Ayarlar, tohum: int = 7) -> dict[str, int]:
    """Var olan bir veritabanını güncel örnek veriye tamamlar; tekrar çalıştırılabilir (idempotent).

    - Eksik bölüm ve belirtileri (kurallarıyla) ekler.
    - Her ile bir hastane açar; hastanesi olmayan eski doktorları Ankara'daki hastaneye bağlar.
    - Her hastane x bölüm için doktor yoksa bir doktor ve hafta içi çalışma planı ekler.
    Kullanıcıların kendi kayıtlarına (hasta, randevu) dokunmaz.
    """
    rnd = random.Random(tohum)
    sayac = {"bolum": 0, "belirti": 0, "hastane": 0, "doktor": 0}
    with db.islem() as bag:
        brepo = BolumRepository(bag)
        if brepo.sayi() == 0:
            return {"atlandi": 1}   # boş veritabanı: önce doldur() çalışmalı
        bolumler = {b.kod: b for b in BolumRepository(bag).tumu()}
        for kod, ad, acik in BOLUMLER:
            if kod not in bolumler:
                bolumler[kod] = brepo.ekle(Bolum(kod=kod, ad=ad, aciklama=acik))
                sayac["bolum"] += 1

        belirti_repo = BelirtiRepository(bag)
        mevcut = {b.kod for b in belirti_repo.tumu()}
        for kod, ad, kelimeler, kirmizi, kurallar in BELIRTILER:
            if kod in mevcut:
                continue
            b = belirti_repo.ekle(Belirti(kod=kod, ad=ad, anahtar_kelimeler=kelimeler.split(","), kirmizi_bayrak=kirmizi))
            for bolum_kodu, agirlik in kurallar:
                belirti_repo.kural_ekle(bolumler[bolum_kodu].id, b.id, agirlik)
            sayac["belirti"] += 1

        hrepo = HastaneRepository(bag)
        hastaneler = {h.sehir_id: h for h in hrepo.tumu()}
        for s in SehirRepository(bag).tumu():
            if s.id not in hastaneler:
                hastaneler[s.id] = hrepo.ekle(Hastane(sehir_id=s.id, ad=HASTANE_SABLONU.format(il=s.ad)))
                sayac["hastane"] += 1
        bag.execute("UPDATE personel SET hastane_id = ? WHERE hastane_id IS NULL", (hastaneler[VARSAYILAN_SEHIR].id,))
        bag.execute("UPDATE hasta SET sehir_id = ? WHERE sehir_id IS NULL AND kullanici_id IN"
                    " (SELECT id FROM kullanici WHERE eposta LIKE '%@ornek.test')", (VARSAYILAN_SEHIR,))

        mevcut_sayi: dict[tuple[int, int], int] = {}
        mevcut_adlar: dict[tuple[int, int], set[str]] = {}
        for hid, bid, ad, soyad in bag.execute(
                "SELECT p.hastane_id, p.bolum_id, k.ad, k.soyad FROM personel p JOIN kullanici k ON k.id = p.kullanici_id"):
            mevcut_sayi[(hid, bid)] = mevcut_sayi.get((hid, bid), 0) + 1
            mevcut_adlar.setdefault((hid, bid), set()).add(f"{ad} {soyad}")
        eksik = [(sid, h, kod, b, sira) for sid, h in sorted(hastaneler.items()) for kod, b in bolumler.items()
                 for sira in range(mevcut_sayi.get((h.id, b.id), 0), BOLUM_DOKTOR_SAYISI)]
        if eksik:
            # Binlerce sentetik doktor için PBKDF2 tek tek hesaplansa ilk açılış dakikalar sürerdi.
            # Bu hesaplar giriş için değil, randevu takvimi içindir; parolaları README'deki örnek parola
            # ile aynıdır. Ortak hash, girişte AuthServisi tarafından hesaba özel tuzla yenilenir.
            ortak_hash = parola_hashle("Doktor123!", min(ayarlar.parola_iterasyon, SENTETIK_PAROLA_ITERASYON))
            krepo, plan_repo = KullaniciRepository(bag), CalismaPlaniRepository(bag)
            for sid, h, kod, b, sira in eksik:
                adlar = mevcut_adlar.setdefault((h.id, b.id), set())
                ad, soyad = rnd.choice(ADLAR), rnd.choice(SOYADLAR)
                while f"{ad} {soyad}" in adlar:       # aynı poliklinikte iki aynı isimli doktor olmasın
                    ad, soyad = rnd.choice(ADLAR), rnd.choice(SOYADLAR)
                adlar.add(f"{ad} {soyad}")
                ek = "" if sira == 0 else f".{sira + 1}"   # ilk doktorun adresi eski sürümle aynı kalır
                p = krepo.personel_ekle(
                    Personel(eposta=f"dr{sid:02d}.{kod.lower()}{ek}@ornek.test", ad=ad, soyad=soyad,
                             bolum_id=b.id, unvan=rnd.choice(UNVANLAR), hastane_id=h.id),
                    ortak_hash)
                gunler, bas, bit = DOKTOR_PLANLARI[sira % len(DOKTOR_PLANLARI)]
                for gun in gunler:
                    plan_repo.ekle(CalismaPlani(personel_id=p.personel_id, haftanin_gunu=gun,
                                                baslangic=bas, bitis=bit, slot_dakika=20))
                sayac["doktor"] += 1
    return sayac


def main(argv: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows konsolunda Türkçe karakterler için
    ayarlar = Ayarlar.ortamdan()
    if "--sifirla" in argv and ayarlar.veritabani_yolu.exists():
        for ek in ("", "-wal", "-shm"):
            yol = ayarlar.veritabani_yolu.with_name(ayarlar.veritabani_yolu.name + ek)
            if yol.exists():
                yol.unlink()
    db = Veritabani(ayarlar.veritabani_yolu)
    print("Uygulanan migration'lar:", Migrator(db).guncelle() or "yok (güncel)")
    print("Örnek veri:", doldur(db, ayarlar))
    print("Tamamlanan:", tamamla(db, ayarlar))
    print("Veritabanı:", ayarlar.veritabani_yolu)


if __name__ == "__main__":
    main(sys.argv[1:])
