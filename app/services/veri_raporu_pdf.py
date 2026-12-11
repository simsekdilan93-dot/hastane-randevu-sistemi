"""KVKK veri dökümünü okunaklı bir PDF'e çevirir (Profil > "Verilerimi indir").

Girdi `KvkkServisi.veri_disa_aktar()` sözlüğüdür; bu modül yalnızca biçimlendirir, veritabanına dokunmaz.
Türkçe karakterler için sistemdeki bir TrueType yazı tipi gömülür (Windows: Arial / Segoe UI,
Linux: DejaVu, Android: Roboto). Hiçbiri yoksa PDF'in yerleşik yazı tipine düşülür ve Türkçe harfler
en yakın Latin harfiyle yazılır; dosya yine de üretilir.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.models import RandevuDurumu

_WIN_FONTLAR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
YAZI_TIPI_ADAYLARI: list[tuple[Path, Path]] = [
    (_WIN_FONTLAR / "arial.ttf", _WIN_FONTLAR / "arialbd.ttf"),
    (_WIN_FONTLAR / "segoeui.ttf", _WIN_FONTLAR / "segoeuib.ttf"),
    (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
     Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    (Path("/system/fonts/Roboto-Regular.ttf"), Path("/system/fonts/Roboto-Bold.ttf")),
]
_LATIN = str.maketrans("çğıİöşüÇĞÖŞÜâÂîÎûÛ—–·’“”", "cgiIosuCGOSUaAiIuU--.'\"\"")

MARKA = (15, 118, 110)        # uygulamanın ana rengi (#0F766E)
SOLUK = (100, 116, 139)
CIZGI = (226, 232, 240)

DURUM_ADI = {d.value: d.etiket for d in RandevuDurumu}
BEKLEME_DURUMU = {"bekliyor": "Sırada", "bildirildi": "Yer açıldı", "tamamlandi": "Randevu alındı",
                  "cikti": "Listeden çıkıldı"}
BILDIRIM_TURU = {"onay": "Onay", "hatirlatma": "Hatırlatma", "iptal": "İptal"}
BILDIRIM_DURUMU = {"bekliyor": "Bekliyor", "gonderildi": "Gönderildi", "basarisiz": "Gönderilemedi",
                   "iptal": "İptal"}


def _tarih(deger: str | None, saatli: bool = True) -> str:
    """'2026-12-22 15:40' -> '22.12.2026 15:40' (çözülemezse olduğu gibi)."""
    if not deger:
        return "—"
    for bicim in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            t = datetime.strptime(str(deger)[:19], bicim)
            return t.strftime("%d.%m.%Y %H:%M" if saatli and bicim != "%Y-%m-%d" else "%d.%m.%Y")
        except ValueError:
            continue
    return str(deger)


class _Rapor(FPDF):
    def __init__(self, olusturma: str):
        super().__init__(format="A4")
        self.olusturma = olusturma
        self.unicode = False
        for duz, kalin in YAZI_TIPI_ADAYLARI:
            if duz.is_file() and kalin.is_file():
                self.add_font("Govde", "", str(duz))
                self.add_font("Govde", "B", str(kalin))
                self.unicode = True
                break
        self.yazi_tipi = "Govde" if self.unicode else "Helvetica"
        self.set_margins(18, 18, 18)
        self.set_auto_page_break(True, margin=18)
        self.set_title("HRYS kişisel veri dökümü" if self.unicode else "HRYS kisisel veri dokumu")
        self.set_creator("HRYS")

    def metin(self, s) -> str:
        s = "—" if s is None or s == "" else str(s)
        return s if self.unicode else s.translate(_LATIN).encode("latin-1", "replace").decode("latin-1")

    def footer(self):
        self.set_y(-12)
        self.set_font(self.yazi_tipi, "", 8)
        self.set_text_color(*SOLUK)
        self.cell(0, 5, self.metin(f"HRYS · KVKK md. 11 veri dökümü · {self.olusturma} · Sayfa {self.page_no()}"),
                  align="C")

    # ---------------------------------------------------------------- yapı taşları
    def bolum(self, baslik: str, adet: int | None = None) -> None:
        if self.get_y() > self.h - 50:
            self.add_page()
        self.ln(4)
        self.set_font(self.yazi_tipi, "B", 13)
        self.set_text_color(*MARKA)
        self.cell(0, 8, self.metin(baslik + (f" ({adet})" if adet is not None else "")),
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*MARKA)
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(2)
        self.set_text_color(0, 0, 0)

    def satir(self, etiket: str, deger, genislik: float = 42) -> None:
        self.set_font(self.yazi_tipi, "B", 9.5)
        self.set_text_color(*SOLUK)
        y = self.get_y()
        self.cell(genislik, 5.5, self.metin(etiket))
        self.set_font(self.yazi_tipi, "", 9.5)
        self.set_text_color(0, 0, 0)
        self.set_xy(self.l_margin + genislik, y)
        self.multi_cell(0, 5.5, self.metin(deger), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def kayit_basligi(self, metin: str) -> None:
        if self.get_y() > self.h - 40:
            self.add_page()
        self.ln(1.5)
        self.set_font(self.yazi_tipi, "B", 10.5)
        self.multi_cell(0, 6, self.metin(metin), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def ayrac(self) -> None:
        self.ln(1.5)
        self.set_draw_color(*CIZGI)
        self.set_line_width(0.2)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())

    def bos(self, metin: str) -> None:
        self.set_font(self.yazi_tipi, "", 9.5)
        self.set_text_color(*SOLUK)
        self.multi_cell(0, 6, self.metin(metin), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)


def pdf_olustur(veri: dict, yol: Path) -> Path:
    """`veri_disa_aktar()` çıktısını `yol` konumuna PDF olarak yazar."""
    olusturma = _tarih(veri.get("olusturma"))
    pdf = _Rapor(olusturma)
    pdf.add_page()

    # Başlık
    pdf.set_font(pdf.yazi_tipi, "B", 20)
    pdf.set_text_color(*MARKA)
    pdf.cell(0, 11, pdf.metin("Kişisel Veri Dökümü"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font(pdf.yazi_tipi, "", 10)
    pdf.set_text_color(*SOLUK)
    pdf.multi_cell(0, 5.5, pdf.metin(
        "HRYS — Hastane Randevu ve Yönlendirme Sistemi. Bu belge, 6698 sayılı KVKK'nın 11. maddesi uyarınca "
        f"sistemde size ait kayıtlı bilgileri içerir. Oluşturma: {olusturma}."),
        new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    p = veri.get("profil", {})
    pdf.bolum("Profil")
    for etiket, deger in (("Ad Soyad", f"{p.get('ad') or ''} {p.get('soyad') or ''}".strip()),
                          ("E-posta", p.get("eposta")), ("Telefon", p.get("telefon")),
                          ("Doğum tarihi", _tarih(p.get("dogum_tarihi"), saatli=False)),
                          ("Cinsiyet", {"K": "Kadın", "E": "Erkek", "D": "Belirtmek istemiyor"}.get(
                              p.get("cinsiyet") or "", p.get("cinsiyet"))),
                          ("İl", p.get("il"))):
        pdf.satir(etiket, deger)

    randevular = veri.get("randevular", [])
    pdf.bolum("Randevular", len(randevular))
    if not randevular:
        pdf.bos("Kayıtlı randevunuz yok.")
    for r in randevular:
        pdf.kayit_basligi(f"#{r.get('no')} · {_tarih(r.get('baslangic'))} · {r.get('bolum') or '—'}")
        pdf.satir("Doktor", r.get("doktor"))
        pdf.satir("Hastane", r.get("hastane"))
        pdf.satir("Durum", DURUM_ADI.get(r.get("durum"), r.get("durum")))
        if r.get("iptal_nedeni"):
            pdf.satir("İptal nedeni", r["iptal_nedeni"])
        if r.get("hekim_notu"):
            pdf.satir("Hekim notu", r["hekim_notu"])
        gecmis = r.get("durum_gecmisi") or []
        if gecmis:
            pdf.satir("Durum geçmişi", "\n".join(
                f"{_tarih(g.get('zaman'))}  {DURUM_ADI.get(g.get('eski'), g.get('eski') or 'başlangıç')} → "
                f"{DURUM_ADI.get(g.get('yeni'), g.get('yeni'))}" + (f"  ({g['aciklama']})" if g.get("aciklama") else "")
                for g in gecmis))
        pdf.ayrac()

    kayitlar = veri.get("sikayet_kayitlari", [])
    pdf.bolum("Şikâyet kayıtları", len(kayitlar))
    if not kayitlar:
        pdf.bos("Şikâyet kaydınız yok.")
    for k in kayitlar:
        pdf.kayit_basligi(f"{_tarih(k.get('zaman'))} · Önerilen bölüm: {k.get('onerilen_bolum') or '—'}")
        pdf.satir("Yazdığınız metin", k.get("metin"))
        pdf.satir("Şiddet / süre", f"{k.get('siddet')}/10 · {k.get('sure_gun')} gün")
        if k.get("belirtiler"):
            pdf.satir("Belirtiler", ", ".join(k["belirtiler"]))
        pdf.satir("Yöntem", {"kural": "Kural tabanlı", "yapay_zeka": "Yapay zekâ"}.get(
            k.get("yontem"), k.get("yontem")))
        if k.get("acil_uyari"):
            pdf.satir("Acil uyarı", "Evet (112 önerildi)")
        pdf.ayrac()

    bildirimler = veri.get("bildirimler", [])
    pdf.bolum("Bildirimler", len(bildirimler))
    if not bildirimler:
        pdf.bos("Size gönderilmiş ya da gönderilecek bildirim yok.")
    for b in bildirimler:
        pdf.kayit_basligi(f"{_tarih(b.get('planlanan_zaman'))} · {BILDIRIM_TURU.get(b.get('tur'), b.get('tur'))} · "
                          f"{BILDIRIM_DURUMU.get(b.get('durum'), b.get('durum'))}")
        pdf.satir("Kanal / alıcı", f"{b.get('kanal') or '—'} · {b.get('alici') or '—'}")
        pdf.satir("Mesaj", b.get("mesaj"))
        pdf.ayrac()

    bekleme = veri.get("bekleme_listesi", [])
    pdf.bolum("Bekleme listesi", len(bekleme))
    if not bekleme:
        pdf.bos("Bekleme listesi kaydınız yok.")
    for b in bekleme:
        pdf.satir(b.get("bolum") or "—", f"{b.get('il') or '—'} · {BEKLEME_DURUMU.get(b.get('durum'), b.get('durum'))}"
                  f" · {_tarih(b.get('olusturma'))} tarihinden beri", genislik=60)

    pdf.ln(6)
    pdf.set_font(pdf.yazi_tipi, "", 8.5)
    pdf.set_text_color(*SOLUK)
    pdf.multi_cell(0, 4.5, pdf.metin(
        "Parolanız, oturum bilgileriniz ve doğrulama kodları güvenlik nedeniyle bu belgeye konmaz. "
        "Hesabınızın silinmesini Profil sayfasındaki \"Hesabımı sil\" düğmesiyle isteyebilirsiniz."),
        new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    yol.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(yol))
    return yol
