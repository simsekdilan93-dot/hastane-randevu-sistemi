"""İstatistik panosu (Hafta 12) ve bildirim/AI günlüğü izleme (Hafta 9-10)."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import flet as ft

from app.data.repositories import AiGunluguRepository
from app.models import Rol, Yonetici
from app.services.istatistik_servisi import IstatistikRaporu
from app.ui.bilesenler import (DURUM_ETIKETLERI, DURUM_RENKLERI, baslik, bilgi_kutusu, bos_durum, dikey_cubuk_grafik,
                               kart, rozet, sayi_karti, yatay_cubuk_grafik)
from app.ui.gorunumler.ortak import secenekler, tarih_secici
from app.ui.uygulama import Gorunum


def rapor_klasoru() -> Path:
    belgeler = Path.home() / "Documents"
    return (belgeler if belgeler.exists() else Path.home()) / "HRYS_Raporlar"


def otomatik_ozet(r: IstatistikRaporu) -> str:
    """Rapordan kural tabanlı kısa özet metni üretir (hesap mantığı koddadır, uydurma yoktur)."""
    if r.toplam == 0:
        return "Seçilen aralıkta randevu yok."
    dolu = [b for b in r.bolumler if b.kapasite]
    parcalar = [f"{r.bas:%d.%m.%Y}–{r.bit:%d.%m.%Y} arasında {r.toplam} randevu var; genel doluluk %{r.doluluk * 100:.0f}."]
    if dolu:
        en = max(dolu, key=lambda b: b.doluluk)
        parcalar.append(f"En yoğun bölüm {en.bolum} (%{en.doluluk * 100:.0f} doluluk, {en.dolu} randevu).")
    if r.saatler:
        saat = max(r.saatler, key=r.saatler.get)
        parcalar.append(f"En yoğun saat dilimi {saat:02d}:00–{saat + 1:02d}:00.")
    parcalar.append(f"İptal oranı %{r.iptal_orani * 100:.0f}, gelmeme oranı %{r.gelmeme_orani * 100:.0f}.")
    if r.guncellenmemis:
        parcalar.append(f"Dikkat: {r.guncellenmemis} geçmiş randevunun durumu güncellenmemiş; "
                        "gelmeme oranı gerçekte daha yüksek olabilir.")
    return " ".join(parcalar)


class IstatistikGorunumu(Gorunum):
    baslik = "İstatistikler"
    roller = (Rol.PERSONEL, Rol.YONETICI)

    def olustur(self) -> ft.Control:
        a = self.aktor
        bas = self.parametreler.get("bas") or date.today() - timedelta(days=29)
        bit = self.parametreler.get("bit") or date.today()
        bolum_id = self.parametreler.get("bolum_id")
        # Parametre hiç verilmemişse en yoğun il seçilir; "Tüm iller" seçimi None olarak gelir
        if "sehir_id" in self.parametreler:
            sehir_id = self.parametreler["sehir_id"]
        else:
            sehir_id = (self.app.guvenli(self.app.k.istatistik.en_yogun_sehir, a, bas, bit)
                        if isinstance(a, Yonetici) else None)
        rapor = self.app.guvenli(self.app.k.istatistik.rapor, a, bas, bit, bolum_id, sehir_id)

        def git(**degisen):
            p = {"bas": bas, "bit": bit, "bolum_id": bolum_id, "sehir_id": sehir_id, **degisen}
            self.app.git("/istatistik", **p)

        hazir = ft.SegmentedButton(
            selected=[], allow_empty_selection=True, show_selected_icon=False,
            segments=[ft.Segment(value=str(g), label=ft.Text(m)) for g, m in ((0, "Bugün"), (6, "7 gün"), (29, "30 gün"), (89, "90 gün"))],
            on_change=lambda e: git(bas=date.today() - timedelta(days=int(e.control.selected[0])), bit=date.today())
            if e.control.selected else None)
        filtreler = ft.Row([
            hazir,
            tarih_secici(self.app.page, "Başlangıç", bas, lambda d: d and git(bas=d), ilk=date.today() - timedelta(days=730)),
            tarih_secici(self.app.page, "Bitiş", bit, lambda d: d and git(bit=d), ilk=date.today() - timedelta(days=730)),
        ], wrap=True, spacing=8, run_spacing=8)
        if isinstance(a, Yonetici):
            filtreler.controls.append(ft.Dropdown(
                label="Bölüm", width=230, value=str(bolum_id) if bolum_id else "",
                options=secenekler([(b.id, b.ad) for b in self.app.k.randevu.bolumler()], bos="Tüm bölümler"),
                on_select=lambda e: git(bolum_id=int(e.control.value) if e.control.value else None)))
            filtreler.controls.append(ft.Dropdown(
                label="İl", width=200, value=str(sehir_id) if sehir_id else "", enable_filter=True, menu_height=400,
                options=secenekler([(s.id, s.ad) for s in self.app.k.randevu.sehirler()], bos="Tüm iller"),
                on_select=lambda e: git(sehir_id=int(e.control.value) if e.control.value else None)))

        if rapor is None:
            return ft.Column([baslik("İstatistikler"), filtreler])

        def disa_aktar(tur):
            klasor = rapor_klasoru()
            ad = f"{tur}_{bas:%Y%m%d}_{bit:%Y%m%d}.csv"
            if tur == "ozet":
                yol = self.app.guvenli(self.app.k.istatistik.rapor_csv, self.aktor, rapor, klasor / ad)
            else:
                yol = self.app.guvenli(self.app.k.istatistik.randevular_csv, self.aktor, bas, bit, klasor / ad, bolum_id)
            if yol:
                self.app.mesaj(f"Kaydedildi: {yol}")

        bolum_verisi = [(b.bolum, b.doluluk, f"%{b.doluluk * 100:.0f} ({b.dolu}/{b.kapasite})") for b in rapor.bolumler]
        durum_verisi = [(DURUM_ETIKETLERI.get(d, d), n, str(n)) for d, n in sorted(rapor.durumlar.items(), key=lambda x: -x[1])]
        saat_verisi = [(f"{s:02d}", rapor.saatler.get(s, 0)) for s in range(8, 18)]
        trend = list(rapor.trend.items())[-31:]

        return ft.Column([
            baslik("İstatistikler", f"{bas:%d.%m.%Y} – {bit:%d.%m.%Y}"),
            filtreler,
            ft.ResponsiveRow([
                sayi_karti("Toplam randevu", str(rapor.toplam), ft.Icons.EVENT, aciklama="iptaller dahil"),
                sayi_karti("Doluluk", f"%{rapor.doluluk * 100:.0f}", ft.Icons.DONUT_LARGE, aciklama="dolu / kapasite"),
                sayi_karti("İptal oranı", f"%{rapor.iptal_orani * 100:.0f}", ft.Icons.CANCEL, ft.Colors.GREY,
                           aciklama="iptal / toplam"),
                sayi_karti("Gelmeme oranı", f"%{rapor.gelmeme_orani * 100:.0f}", ft.Icons.PERSON_OFF, ft.Colors.RED,
                           aciklama="gelmedi / sonuçlanan"),
            ]),
            *([bilgi_kutusu(f"{rapor.guncellenmemis} geçmiş randevunun durumu hâlâ 'planlandı/onaylandı'. Bu eksik veri "
                            "gelmeme oranını olduğundan düşük gösterebilir.", "uyari")] if rapor.guncellenmemis else []),
            kart(ft.Column([ft.Text("Otomatik özet", weight=ft.FontWeight.BOLD), ft.Text(otomatik_ozet(rapor), selectable=True)])),
            kart(ft.Column([ft.Text("Bölüm doluluğu", weight=ft.FontWeight.BOLD),
                            ft.Text("Çubuk = iptal edilmemiş randevu / çalışma planındaki slot sayısı", size=12,
                                    color=ft.Colors.ON_SURFACE_VARIANT),
                            yatay_cubuk_grafik(bolum_verisi, maks=1.0)])),
            ft.ResponsiveRow([
                ft.Container(kart(ft.Column([ft.Text("Saatlere göre yoğunluk", weight=ft.FontWeight.BOLD),
                                             dikey_cubuk_grafik(saat_verisi)])), col={"xs": 12, "md": 6}),
                ft.Container(kart(ft.Column([ft.Text("Haftanın günlerine göre", weight=ft.FontWeight.BOLD),
                                             dikey_cubuk_grafik(list(rapor.gunler.items()), ft.Colors.INDIGO)])),
                             col={"xs": 12, "md": 6}),
            ]),
            kart(ft.Column([ft.Text("Durum dağılımı", weight=ft.FontWeight.BOLD),
                            yatay_cubuk_grafik(durum_verisi, ft.Colors.BLUE_GREY)])),
            kart(ft.Column([ft.Text("Günlük randevu sayısı (iptal hariç)", weight=ft.FontWeight.BOLD),
                            dikey_cubuk_grafik([(g[8:10], n) for g, n in trend], ft.Colors.TEAL_300, 100)])),
            ft.Row([ft.FilledTonalButton("Özeti CSV'ye aktar", icon=ft.Icons.DOWNLOAD, on_click=lambda e: disa_aktar("ozet")),
                    ft.FilledTonalButton("Randevu listesini CSV'ye aktar", icon=ft.Icons.TABLE_VIEW,
                                         on_click=lambda e: disa_aktar("randevular"))], wrap=True),
            ft.Text(f"Dosyalar şu klasöre kaydedilir: {rapor_klasoru()}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=14, scroll=ft.ScrollMode.AUTO, expand=True)


class BildirimlerGorunumu(Gorunum):
    baslik = "Bildirimler ve AI Günlüğü"
    roller = (Rol.YONETICI,)

    def olustur(self) -> ft.Control:
        k = self.app.k
        bildirimler = k.bildirim.son_bildirimler(self.aktor, 100)

        def simdi_gonder(_):
            sonuc = self.app.guvenli(k.bildirim.bekleyenleri_isle)
            if sonuc is not None:
                self.app.mesaj(f"Gönderildi: {sonuc['gonderildi']}, yeniden denenecek: {sonuc['yeniden']}, "
                               f"başarısız: {sonuc['basarisiz']}")
                self.app.yenile()

        satirlar = [ft.DataRow(cells=[
            ft.DataCell(ft.Text(f"{b.planlanan_zaman:%d.%m %H:%M}")), ft.DataCell(ft.Text(f"#{b.randevu_id}")),
            ft.DataCell(ft.Text(b.tur.value)), ft.DataCell(ft.Text(b.kanal)), ft.DataCell(rozet(b.durum.value)),
            ft.DataCell(ft.Text(str(b.deneme_sayisi))),
            ft.DataCell(ft.Text(b.son_hata or "—", tooltip=b.mesaj, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, width=220)),
        ]) for b in bildirimler]

        with k.db.islem(yazma=False) as bag:
            ai_kayitlari = AiGunluguRepository(bag).son_kayitlar(30)
        ai_satirlari = [ft.DataRow(cells=[
            ft.DataCell(ft.Text(g["zaman"][5:16])), ft.DataCell(ft.Text(g["model"])),
            ft.DataCell(ft.Text(g["istem_surumu"])),
            ft.DataCell(rozet("gonderildi" if g["gecerli"] else "basarisiz")),
            ft.DataCell(ft.Text(f"{g['sure_ms']} ms")),
            ft.DataCell(ft.Text(g["hata"] or (g["ham_cikti"] or "")[:80], max_lines=1, width=260,
                                overflow=ft.TextOverflow.ELLIPSIS, tooltip=g["ham_cikti"])),
        ]) for g in ai_kayitlari]

        return ft.Column([
            baslik("Bildirimler", f"Kanal: {k.bildirim.saglayici.kanal} · zamanlayıcı her 30 sn'de çalışır"),
            ft.FilledTonalButton("Bekleyenleri şimdi gönder", icon=ft.Icons.SEND, on_click=simdi_gonder),
            kart(ft.Row([ft.DataTable(columns=[ft.DataColumn(ft.Text(b)) for b in
                                               ("Zaman", "Randevu", "Tür", "Kanal", "Durum", "Deneme", "Son hata")],
                                      rows=satirlar)], scroll=ft.ScrollMode.AUTO)
                 if satirlar else bos_durum("Henüz bildirim yok.")),
            baslik("Yapay Zekâ Çağrı Günlüğü", "Her LLM çağrısının istem sürümü, ham çıktısı ve doğrulama sonucu"),
            kart(ft.Row([ft.DataTable(columns=[ft.DataColumn(ft.Text(b)) for b in
                                               ("Zaman", "Model", "İstem", "Geçerli", "Süre", "Hata / çıktı")],
                                      rows=ai_satirlari)], scroll=ft.ScrollMode.AUTO)
                 if ai_satirlari else bos_durum("Henüz yapay zekâ çağrısı yapılmadı.")),
        ], spacing=14, scroll=ft.ScrollMode.AUTO, expand=True)
