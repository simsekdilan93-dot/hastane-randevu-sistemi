"""Projenin tüm kodunu okunabilir belgelerde toplar: "ne nerede?"

Kullanım:  python tools/kodlari_topla.py              (docs/ altındaki belgeler)
           python tools/kodlari_topla.py --masaustu  (ayrıca masaüstüne "nesne kodlar" klasörü)

Üretilenler:
  docs/KOD_HARITASI.md   Tek sayfalık harita: her dosyanın katmanı, ne işe yaradığı, içindeki sınıf ve
                         fonksiyonlar, satır sayısı ve koduna bağlantı.
  docs/kodlar/NN_*.md    Katman başına bir belge: her dosyanın başlığı, açıklaması ve kodunun tamamı.
  --masaustu ile:        Masaüstü/nesne kodlar/KODLARIM.html (tarayıcıda açılan tek sayfa: soldaki listeden
                         tıklanan dosyanın koduna gidilir) ve kaynak/ (kod dosyalarının kopyası).

Açıklamalar dosyanın kendi başındaki açıklama metninden (docstring / SQL yorumu) alınır; olmayanlar için
aşağıdaki EK_ACIKLAMALAR kullanılır. Bir dosya hiçbir gruba girmezse program hata verir (hiçbir kod dışarıda
kalmasın diye). Kod değişince programı yeniden çalıştırmak yeterlidir.
"""
from __future__ import annotations

import ast
import html
import json
import shutil
import sys
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
DOCS = KOK / "docs"
CIKTI = DOCS / "kodlar"

# (dosya adı, başlık, kısa açıklama, kapsadığı yollar)
GRUPLAR = [
    ("01_giris_ve_ayarlar", "Giriş noktası ve ayarlar",
     "Uygulamanın başladığı yer ve ayarlar.", ["main.py", "app/config.py", "app/__init__.py"]),
    ("02_modeller", "Modeller (varlık sınıfları)",
     "Kullanıcı, randevu, bölüm gibi nesnelerin sınıfları. Kalıtım burada başlar.", ["app/models/"]),
    ("03_cekirdek", "Çekirdek yardımcılar",
     "Hata sınıfları, parola güvenliği, girdi doğrulama, Türkçe metin, resmî tatiller.", ["app/core/"]),
    ("04_veritabani", "Veritabanı",
     "SQLite bağlantısı, migration'lar (tablolar), repository'ler (SQL sorguları) ve örnek veri.", ["app/data/"]),
    ("05_servisler", "Servisler (iş kuralları)",
     "Randevu, giriş, bildirim, belirti yönlendirme, KVKK... Uygulamanın asıl mantığı.", ["app/services/"]),
    ("06_entegrasyonlar", "Dış servis bağlantıları",
     "SMS, e-posta ve yapay zekâ (Claude API) istemcileri.", ["app/integrations/"]),
    ("07_arayuz", "Arayüz (ekranlar)",
     "Flet ile yazılmış ekranlar ve ortak arayüz parçaları.", ["app/ui/"]),
    ("08_testler", "Testler", "pytest testleri.", ["tests/"]),
    ("09_araclar", "Araçlar", "Exe derleme, ekran görüntüsü, simge üretimi, OOP gösterimi.", ["tools/", "hrys.spec"]),
]

EK_ACIKLAMALAR = {
    "app/models/__init__.py": "Model sınıflarını tek yerden dışa açar (`from app.models import Hasta`).",
    "app/models/bekleme.py": "Bekleme listesi kaydı ve durumları (bekliyor, bildirildi, tamamlandı, çıktı).",
    "app/models/belirti.py": "Belirti, şikâyet kaydı ve yönlendirme sonucu sınıfları.",
    "app/models/bildirim.py": "Bildirim (onay, hatırlatma, iptal) ve gönderim durumları.",
    "app/models/bolum.py": "Bölüm (poliklinik), şehir, hastane ve doktor çalışma planı.",
    "app/models/randevu.py": "Randevu, randevu durumları ve durum makinesi (hangi durumdan hangisine geçilebilir).",
    "app/data/repositories/__init__.py": "Repository sınıflarını tek yerden dışa açar.",
    "app/data/repositories/bekleme_repo.py": "Bekleme listesi tablosunun SQL sorguları.",
    "app/data/repositories/belirti_repo.py": "Belirtiler, belirti-bölüm kuralları ve şikâyet kayıtlarının SQL sorguları.",
    "app/data/repositories/bolum_repo.py": "Bölüm, çalışma planı, şehir ve hastane tablolarının SQL sorguları.",
    "app/data/repositories/dogrulama_repo.py": "E-posta doğrulama kodlarının SQL sorguları.",
    "app/data/repositories/kullanici_repo.py": "Kullanıcı, hasta ve personel tablolarının SQL sorguları.",
    "app/data/repositories/randevu_repo.py": "Randevu ve randevu durum geçmişinin SQL sorguları.",
    "app/data/repositories/sifirlama_repo.py": "\"Şifremi unuttum\" kodlarının SQL sorguları.",
    "app/services/yonlendirme/__init__.py": "Yönlendirici sınıflarını tek yerden dışa açar.",
    "hrys.spec": "PyInstaller derleme ayarı: exe'ye hangi dosyaların gireceği.",
}


def _goreli(p: Path) -> str:
    return p.relative_to(KOK).as_posix()


def _dosyalar() -> list[Path]:
    adaylar = [KOK / "main.py", KOK / "hrys.spec"]
    for klasor in ("app", "tests", "tools"):
        adaylar += [p for p in (KOK / klasor).rglob("*") if p.suffix in (".py", ".sql") and "__pycache__" not in p.parts]
    # Boş __init__.py dosyaları (yalnızca klasörü paket yapar) listelenmez
    return sorted((p for p in adaylar if p.read_text(encoding="utf-8").strip()), key=_goreli)


def _grup(yol: str) -> str:
    for ad, _, _, yollar in GRUPLAR:
        if any(yol == y or (y.endswith("/") and yol.startswith(y)) for y in yollar):
            return ad
    raise SystemExit(f"HATA: {yol} hiçbir gruba girmiyor; GRUPLAR listesine ekleyin.")


def _bilgi(p: Path) -> dict:
    yol, metin = _goreli(p), p.read_text(encoding="utf-8")
    aciklama, siniflar, fonksiyonlar, tanimlar, metotlar = "", [], [], [], []
    if p.suffix == ".py" and p.name != "hrys.spec":
        agac = ast.parse(metin)
        doc = ast.get_docstring(agac)
        if doc:
            aciklama = doc.strip().split("\n\n")[0].replace("\n", " ")
        siniflar = [d.name for d in agac.body if isinstance(d, ast.ClassDef)]
        fonksiyonlar = [d.name for d in agac.body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef))]
        # (tür, ad, satır): HTML'de ada tıklanınca tanımın satırına gidilir (dekoratör varsa onun satırı)
        tanimlar = [("sinif" if isinstance(d, ast.ClassDef) else "fonksiyon", d.name,
                     min([d.lineno] + [x.lineno for x in d.decorator_list]))
                    for d in agac.body if isinstance(d, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        # Sınıfların metotları (yalnızca aramada: "iptal_et" yazınca RandevuServisi.iptal_et bulunsun)
        metotlar = [("metot", f"{s.name}.{m.name}", min([m.lineno] + [x.lineno for x in m.decorator_list]))
                    for s in agac.body if isinstance(s, ast.ClassDef)
                    for m in s.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    elif p.suffix == ".sql":
        ilk = metin.splitlines()[0]
        aciklama = ilk.lstrip("- ").strip() if ilk.startswith("--") else ""
    return {"yol": yol, "metin": metin, "satir": len(metin.splitlines()), "aciklama": aciklama or EK_ACIKLAMALAR.get(yol, ""),
            "siniflar": siniflar, "fonksiyonlar": fonksiyonlar, "tanimlar": tanimlar, "metotlar": metotlar, "dil": "sql" if p.suffix == ".sql" else "python"}


def _capa(yol: str) -> str:
    """GitHub ve VS Code'un başlıktan ürettiği bağlantı adı: küçük harf, boşluk -> tire, noktalama silinir
    ("app/models/x.py" -> "appmodelsxpy", "Modeller (varlık sınıfları)" -> "modeller-varlık-sınıfları")."""
    return "".join(c for c in yol.lower().replace(" ", "-") if c.isalnum() or c in "-_")


def _icindekiler(b: dict) -> str:
    parcalar = []
    if b["siniflar"]:
        parcalar.append("Sınıflar: " + ", ".join(f"`{s}`" for s in b["siniflar"]))
    if b["fonksiyonlar"]:
        parcalar.append("Fonksiyonlar: " + ", ".join(f"`{f}`" for f in b["fonksiyonlar"]))
    return " · ".join(parcalar)


HTML_STIL = """
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", system-ui, sans-serif; color: #0f172a; background: #f8fafc; }
a { color: #0f766e; text-decoration: none; } a:hover { text-decoration: underline; }
#menu { position: fixed; top: 0; left: 0; bottom: 0; width: 330px; overflow-y: auto; background: #fff;
        border-right: 1px solid #e2e8f0; padding: 16px 14px 40px; }
#menu h1 { font-size: 18px; margin: 0 0 2px; color: #0f766e; }
#menu .alt { font-size: 12px; color: #64748b; margin-bottom: 10px; }
#ara { width: 100%; padding: 8px 10px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 14px; margin-bottom: 8px; }
#menu h3 { font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: #64748b; margin: 16px 0 4px; }
#menu a.dosya { display: block; padding: 4px 8px; border-radius: 6px; font-size: 13px; color: #0f172a; }
#menu a.dosya:hover { background: #ccfbf1; text-decoration: none; }
#menu a.dosya small { display: block; color: #64748b; font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
main { margin-left: 330px; padding: 28px 36px 80px; max-width: 1250px; }
main h1 { color: #0f766e; margin-top: 0; }
.kutu { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 18px 22px; margin: 18px 0; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
th { color: #64748b; font-weight: 600; }
td.sayi, th.sayi { text-align: right; white-space: nowrap; }
pre.sema { background: #f1f5f9; padding: 14px; border-radius: 10px; font-size: 13px; }
section.dosya { scroll-margin-top: 10px; }
section.dosya h2 { font-family: Consolas, monospace; font-size: 19px; margin: 0 0 8px; }
.bilgi { font-size: 14px; margin: 4px 0; } .bilgi b { color: #475569; }
.ust { float: right; font-size: 13px; }
.etiket { display: inline-block; background: #ccfbf1; color: #134e4a; border-radius: 12px; padding: 1px 9px; margin: 2px 2px 2px 0;
          font-family: Consolas, monospace; font-size: 12.5px; }
.etiket.f { background: #e0e7ff; color: #3730a3; }
.kod { overflow-x: auto; border: 1px solid #e2e8f0; border-radius: 10px; margin-top: 12px; font-size: 13px; background: #fff; }
.kod pre { margin: 0; padding: 12px 0; line-height: 1.45; font-family: Consolas, "Cascadia Mono", monospace; }
.kod .linenos { color: #94a3b8; padding: 0 12px 0 10px; user-select: none; }
.kod pre > span[id] { scroll-margin-top: 120px; }
.kod pre > span[id]:target, .kod pre > span.vurgu { background: #fde68a; box-shadow: -4px 0 0 #f59e0b; }
#arama { position: sticky; top: 0; z-index: 10; background: #f8fafc; padding: 12px 0 10px; margin: -28px 0 8px; }
#kodara { width: 100%; padding: 12px 16px; font-size: 16px; border: 2px solid #0f766e; border-radius: 12px; outline: none;
          background: #fff; }
#kodara:focus { box-shadow: 0 0 0 4px #ccfbf1; }
#sonuclar { display: none; position: absolute; left: 0; right: 0; top: 64px; max-height: 65vh; overflow-y: auto;
            background: #fff; border: 1px solid #cbd5e1; border-radius: 12px; box-shadow: 0 12px 30px rgba(15,23,42,.18); }
#sonuclar.acik { display: block; }
#sonuclar .baslik { padding: 8px 14px; font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase;
                    background: #f8fafc; border-bottom: 1px solid #e2e8f0; position: sticky; top: 0; }
#sonuclar a { display: block; padding: 7px 14px; border-bottom: 1px solid #f1f5f9; color: #0f172a; font-size: 13.5px; }
#sonuclar a:hover, #sonuclar a.secili { background: #ccfbf1; text-decoration: none; }
#sonuclar .yol { color: #0f766e; font-family: Consolas, monospace; font-size: 12.5px; }
#sonuclar code { font-family: Consolas, monospace; font-size: 12.5px; white-space: pre; color: #334155; }
#sonuclar mark { background: #fde68a; color: inherit; border-radius: 3px; }
#sonuclar .bos { padding: 14px; color: #64748b; }
.ipucu { font-size: 12.5px; color: #64748b; margin-top: 5px; }
"""

HTML_BETIK = r"""
// Türkçe harfleri sadeleştirir (her harf tek harfe döner, böylece eşleşme konumu korunur): "Şifre" -> "sifre"
var TR = {'ı':'i','ş':'s','ğ':'g','ü':'u','ö':'o','ç':'c','â':'a','î':'i','û':'u'};
function sade(s) { return s.toLocaleLowerCase('tr').replace(/[ışğüöçâîû]/g, function (c) { return TR[c]; }); }
function kac(s) { return s.replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function isaretle(metin, q) {
  var i = sade(metin).indexOf(q);
  return i < 0 ? kac(metin) : kac(metin.slice(0, i)) + '<mark>' + kac(metin.slice(i, i + q.length)) + '</mark>' + kac(metin.slice(i + q.length));
}
var VERI = JSON.parse(document.getElementById('veri').textContent);
VERI.forEach(function (d) { d.sade = d.satirlar.map(sade); d.yolSade = sade(d.yol + ' ' + d.aciklama); });

// Soldaki listeyi süzme
document.getElementById('ara').addEventListener('input', function () {
  var q = sade(this.value);
  document.querySelectorAll('#menu a.dosya').forEach(function (a) {
    a.style.display = sade(a.textContent).indexOf(q) >= 0 ? '' : 'none';
  });
});

// Satıra git ve sarıyla işaretle
function satiraGit(kimlik) {
  var el = document.getElementById(kimlik);
  if (!el) return;
  document.querySelectorAll('.vurgu').forEach(function (x) { x.classList.remove('vurgu'); });
  el.classList.add('vurgu');
  el.scrollIntoView({block: 'center'});
  history.replaceState(null, '', '#' + kimlik);
  kapat();
}

var kutu = document.getElementById('kodara'), panel = document.getElementById('sonuclar');
var sonuclar = [], secili = 0;
function kapat() { panel.classList.remove('acik'); }
function ara(metin) {
  var q = sade(metin.trim());
  sonuclar = []; secili = 0;
  if (q.length < 2) { panel.innerHTML = ''; kapat(); return; }
  var tanim = [], dosya = [], satir = [];
  var TUR = {sinif: 'Sınıf ', fonksiyon: 'Fonksiyon ', metot: 'Metot '};
  VERI.forEach(function (d) {
    d.tanimlar.forEach(function (t) {
      var ad = sade(t[0]), kisa = ad.slice(ad.lastIndexOf('.') + 1);
      if (ad.indexOf(q) < 0) return;
      // puan: 0 tam ad, 1 adla başlıyor, 2 içinde geçiyor; sınıf ve üst düzey fonksiyon metottan önce
      var puan = (kisa === q || ad === q ? 0 : kisa.indexOf(q) === 0 ? 1 : 2) * 2 + (t[2] === 'metot' ? 1 : 0);
      tanim.push({p: puan, k: d.k + '-L-' + t[1],
        h: '<span class="yol">' + kac(d.yol) + ':' + t[1] + '</span><br>' + TUR[t[2]] + '<b>' + isaretle(t[0], q) + '</b>'});
    });
    if (d.yolSade.indexOf(q) >= 0) dosya.push({p: 0, k: d.k, h: '<span class="yol">' + isaretle(d.yol, q) + '</span><br>' + kac(d.aciklama)});
    d.sade.forEach(function (s, i) {
      var j = s.indexOf(q);
      if (j < 0) return;
      // puan: aranan kelimenin hemen arkasında harf/rakam/_ yoksa (tam kelime) önce gelir
      var sonra = s.charAt(j + q.length), tam = !/[a-z0-9_]/.test(sonra) && !/[a-z0-9_]/.test(s.charAt(j - 1) || ' ');
      satir.push({p: tam ? 0 : 1, k: d.k + '-L-' + (i + 1),
        h: '<span class="yol">' + kac(d.yol) + ':' + (i + 1) + '</span><br><code>' + isaretle(d.satirlar[i].trim(), q) + '</code>'});
    });
  });
  function sirala(l) { return l.map(function (x, i) { x.i = i; return x; }).sort(function (a, b) { return a.p - b.p || a.i - b.i; }); }
  tanim = sirala(tanim); satir = sirala(satir);
  var fazla = Math.max(0, satir.length - 300); satir = satir.slice(0, 300);
  var h = '';
  function bolum(ad, liste) {
    if (!liste.length) return;
    h += '<div class="baslik">' + ad + ' (' + liste.length + ')</div>';
    liste.forEach(function (s) { h += '<a href="#' + s.k + '" data-i="' + sonuclar.length + '">' + s.h + '</a>'; sonuclar.push(s); });
  }
  bolum('Sınıf ve fonksiyon tanımları', tanim);
  bolum('Dosyalar', dosya);
  bolum('Kod satırları' + (fazla ? ' — ilk 300 gösteriliyor, ' + fazla + ' tane daha var; aramayı daraltın' : ''), satir);
  panel.innerHTML = h || '<div class="bos">"' + kac(metin) + '" hiçbir yerde bulunamadı.</div>';
  panel.classList.add('acik');
  isaretleSecili();
}
function isaretleSecili() {
  panel.querySelectorAll('a').forEach(function (a) { a.classList.toggle('secili', +a.dataset.i === secili); });
  var a = panel.querySelector('a.secili'); if (a) a.scrollIntoView({block: 'nearest'});
}
kutu.addEventListener('input', function () { ara(kutu.value); });
kutu.addEventListener('focus', function () { if (panel.innerHTML) panel.classList.add('acik'); });
kutu.addEventListener('keydown', function (e) {
  if (e.key === 'Enter' && sonuclar.length) { e.preventDefault(); satiraGit(sonuclar[secili].k); }
  else if (e.key === 'ArrowDown') { e.preventDefault(); secili = Math.min(secili + 1, sonuclar.length - 1); isaretleSecili(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); secili = Math.max(secili - 1, 0); isaretleSecili(); }
  else if (e.key === 'Escape') { kapat(); }
});
panel.addEventListener('click', function (e) {
  var a = e.target.closest('a'); if (!a) return;
  e.preventDefault(); satiraGit(sonuclar[+a.dataset.i].k);
});
document.addEventListener('click', function (e) { if (!e.target.closest('#arama')) kapat(); });
// Ctrl+K ya da "/" ile aramaya geç
document.addEventListener('keydown', function (e) {
  if ((e.ctrlKey && e.key.toLowerCase() === 'k') || (e.key === '/' && document.activeElement !== kutu && document.activeElement.tagName !== 'INPUT')) {
    e.preventDefault(); kutu.focus(); kutu.select();
  }
});
// Etiket ve satır bağlantılarına tıklanınca da satırı işaretle
document.addEventListener('click', function (e) {
  var a = e.target.closest('a[href*="-L-"]');
  if (a && !a.closest('#sonuclar')) { e.preventDefault(); satiraGit(a.getAttribute('href').slice(1)); }
});

// Adresle açılış: KODLARIM.html#ara=parola  -> aramayı yapar ve ilk sonuca gider
//                 KODLARIM.html#d-...-L-35   -> o satırı işaretler
function adrestenAc() {
  var h = decodeURIComponent(location.hash.slice(1));
  if (h.indexOf('ara=') === 0) {
    kutu.value = h.slice(4); ara(kutu.value);
    if (sonuclar.length) satiraGit(sonuclar[0].k);
    kutu.value = h.slice(4);
  } else if (h.indexOf('-L-') > 0) { satiraGit(h); }
}
window.addEventListener('hashchange', function () { if (location.hash.indexOf('#ara=') === 0) adrestenAc(); });
adrestenAc();
"""


def _kimlik(yol: str) -> str:
    return "d-" + "".join(c if c.isalnum() else "-" for c in yol)


def _renkli_kod(b: dict) -> str:
    """Kodu satır numaralı ve renkli HTML'e çevirir; her satırın bir çapası olur (#<kimlik>-L-<n>)."""
    try:
        from pygments import highlight
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import PythonLexer, SqlLexer
    except ImportError:                                  # Pygments yoksa düz metin
        satirlar = b["metin"].rstrip("\n").split("\n")
        return "<pre>" + "".join(f'<span id="{_kimlik(b["yol"])}-L-{i}"><span class="linenos">{i:4}</span>'
                                 f"{html.escape(s)}\n</span>" for i, s in enumerate(satirlar, 1)) + "</pre>"
    # Her satır <span id="<önek>-<n>"> içine alınır: önek "<kimlik>-L" olunca satır kimliği "<kimlik>-L-<n>" olur
    bicim = HtmlFormatter(linenos="inline", linespans=f"{_kimlik(b['yol'])}-L", style="friendly", nowrap=False)
    return highlight(b["metin"], SqlLexer() if b["dil"] == "sql" else PythonLexer(), bicim)


def html_yaz(gruplar: dict[str, list[dict]], hedef: Path, toplam_dosya: int, toplam_satir: int, bugun: str) -> Path:
    """Tek sayfalık KODLARIM.html ve kod dosyalarının kopyasını (kaynak/) `hedef` klasörüne yazar."""
    try:
        from pygments.formatters import HtmlFormatter
        renk_stili = HtmlFormatter(style="friendly").get_style_defs(".kod")
    except ImportError:
        renk_stili = ""
    e = html.escape
    menu, govde = [], []
    for ad, baslik, aciklama, _ in GRUPLAR:
        menu.append(f"<h3>{e(baslik)}</h3>")
        satirlar = []
        for b in gruplar[ad]:
            k = _kimlik(b["yol"])
            menu.append(f'<a class="dosya" href="#{k}" title="{e(b["aciklama"])}">{e(b["yol"])}'
                        f'<small>{e(b["aciklama"]) or "&nbsp;"}</small></a>')
            ic = "".join(f'<a class="etiket{" f" if t == "fonksiyon" else ""}" href="#{k}-L-{s}" '
                         f'title="{"Sınıf" if t == "sinif" else "Fonksiyon"} · satır {s}">{e(n)}</a>'
                         for t, n, s in b["tanimlar"])
            satirlar.append(f'<tr><td><a href="#{k}"><code>{e(b["yol"])}</code></a></td><td>{e(b["aciklama"]) or "—"}</td>'
                            f'<td>{ic or "—"}</td><td class="sayi">{b["satir"]}</td></tr>')
        govde.append(f'<div class="kutu" id="g-{ad}"><h2>{e(baslik)}</h2><p>{e(aciklama)}</p><table>'
                     f'<tr><th>Dosya</th><th>Ne işe yarar</th><th>İçinde (tıkla: satırına git)</th>'
                     f'<th class="sayi">Satır</th></tr>{"".join(satirlar)}</table></div>')
    for ad, baslik, _, _ in GRUPLAR:
        for b in gruplar[ad]:
            k = _kimlik(b["yol"])
            ic = "".join(f'<a class="etiket{" f" if t == "fonksiyon" else ""}" href="#{k}-L-{s}">{e(n)}</a>'
                         for t, n, s in b["tanimlar"])
            govde.append(
                f'<section class="dosya kutu" id="{k}"><a class="ust" href="#g-{ad}">↑ {e(baslik)} listesine dön</a>'
                f"<h2>{e(b['yol'])}</h2>"
                f'<p class="bilgi"><b>Bölüm:</b> {e(baslik)} · <b>Satır:</b> {b["satir"]} · '
                f'<b>Kopyası:</b> <code>kaynak/{e(b["yol"])}</code></p>'
                + (f'<p class="bilgi"><b>Ne işe yarar:</b> {e(b["aciklama"])}</p>' if b["aciklama"] else "")
                + (f'<p class="bilgi"><b>İçinde:</b> {ic}</p>' if ic else "")
                + f'<div class="kod">{_renkli_kod(b)}</div></section>')
    ozet = "".join(f'<tr><td><a href="#g-{ad}">{e(baslik)}</a></td><td class="sayi">{len(gruplar[ad])}</td>'
                   f'<td class="sayi">{sum(b["satir"] for b in gruplar[ad])}</td></tr>' for ad, baslik, *_ in GRUPLAR)
    veri = json.dumps([{"k": _kimlik(b["yol"]), "yol": b["yol"], "aciklama": b["aciklama"],
                        "tanimlar": [[n, s, t] for t, n, s in b["tanimlar"] + b["metotlar"]],
                        "satirlar": b["metin"].rstrip("\n").split("\n")}
                       for liste in gruplar.values() for b in liste], ensure_ascii=False)
    veri = veri.replace("</", "<\\/")         # kod içindeki "</script>" sayfayı bozmasın
    sayfa = f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><title>HRYS — Kodlarım</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{HTML_STIL}{renk_stili}</style></head><body>
<nav id="menu"><h1>HRYS — Kodlarım</h1><div class="alt">{toplam_dosya} dosya · {toplam_satir} satır · {bugun}</div>
<input id="ara" type="search" placeholder="Dosya listesini süz (ör. randevu)">
<a class="dosya" href="#bas"><b>Kod haritası (başa dön)</b></a>{"".join(menu)}</nav>
<main><div id="arama"><input id="kodara" type="search" autocomplete="off" autofocus
placeholder="Kodda ara: sınıf, fonksiyon ya da herhangi bir kelime (ör. Hasta, parola_hash, iptal_et)">
<div id="sonuclar"></div><div class="ipucu">Enter: ilk sonuca git · ↑↓: sonuçlar arasında gez · Esc: kapat ·
Ctrl+K: aramaya dön · Türkçe harf yazmasanız da bulur (sifre → şifre)</div></div>
<div id="bas"></div><h1>Kod Haritası — Ne Nerede?</h1>
<p>Soldaki listeden ya da aşağıdaki tablolardan bir dosyaya tıklayınca o dosyanın koduna gidilir.
Sınıf ve fonksiyon adlarına (renkli etiketler) tıklayınca tanımlandıkları satıra gidilir.</p>
<div class="kutu"><h2>Katmanlar</h2><pre class="sema">Arayüz (app/ui)            ekranlar: kullanıcı burada tıklar
   │ çağırır
   ▼
Servisler (app/services)   iş kuralları: randevu, giriş, bildirim, yönlendirme...
   │ çağırır                     │ kullanır
   ▼                             ▼
Veritabanı (app/data)      Dış servisler (app/integrations): SMS, e-posta, Claude API
   │
   ▼
SQLite dosyası (~/.hrys/hrys.db)

Modeller (app/models) ve Çekirdek (app/core) tüm katmanlarca kullanılır.</pre>
<table><tr><th>Bölüm</th><th class="sayi">Dosya</th><th class="sayi">Satır</th></tr>{ozet}</table></div>
{"".join(govde)}
<p class="bilgi">Bu sayfa <code>python tools/kodlari_topla.py --masaustu</code> ile üretildi.</p></main>
<script type="application/json" id="veri">{veri}</script>
<script>{HTML_BETIK}</script></body></html>
"""
    hedef.mkdir(parents=True, exist_ok=True)
    kaynak = hedef / "kaynak"
    if kaynak.exists():
        shutil.rmtree(kaynak)               # yalnızca bu programın ürettiği kopya klasörü yenilenir
    for liste in gruplar.values():
        for b in liste:
            (kaynak / b["yol"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(KOK / b["yol"], kaynak / b["yol"])
    sayfa_yolu = hedef / "KODLARIM.html"
    sayfa_yolu.write_text(sayfa, encoding="utf-8")
    return sayfa_yolu


def main() -> None:
    gruplar: dict[str, list[dict]] = {ad: [] for ad, *_ in GRUPLAR}
    for p in _dosyalar():
        b = _bilgi(p)
        gruplar[_grup(b["yol"])].append(b)
    CIKTI.mkdir(parents=True, exist_ok=True)
    for eski in CIKTI.glob("*.md"):
        eski.unlink()

    toplam_dosya = sum(len(v) for v in gruplar.values())
    toplam_satir = sum(b["satir"] for v in gruplar.values() for b in v)
    bugun = date.today().strftime("%d.%m.%Y")

    # ---------------------------------------------------------------- katman belgeleri
    for ad, baslik, aciklama, _ in GRUPLAR:
        dosyalar = gruplar[ad]
        s = [f"# {baslik}", "", aciklama, "",
             f"{len(dosyalar)} dosya · {sum(b['satir'] for b in dosyalar)} satır · "
             f"Tüm dosyaların listesi: [KOD_HARITASI.md](../KOD_HARITASI.md)", "",
             "## Bu belgedeki dosyalar", ""]
        s += [f"- [`{b['yol']}`](#{_capa(b['yol'])}) — {b['aciklama'] or '—'}" for b in dosyalar]
        for b in dosyalar:
            s += ["", "---", "", f"## `{b['yol']}`", ""]
            if b["aciklama"]:
                s += [f"**Ne işe yarar:** {b['aciklama']}", ""]
            ic = _icindekiler(b)
            if ic:
                s += [f"**İçinde:** {ic}", ""]
            s += [f"**Dosya:** [`{b['yol']}`](../../{b['yol']}) · {b['satir']} satır", "",
                  f"````{b['dil']}", b["metin"].rstrip("\n"), "````"]
        (CIKTI / f"{ad}.md").write_text("\n".join(s) + "\n", encoding="utf-8")

    # ---------------------------------------------------------------- harita
    s = ["# Kod Haritası — Ne Nerede?", "",
         f"HRYS projesinin **tüm kodu**: {toplam_dosya} dosya, {toplam_satir} satır ({bugun}).",
         "Her satırda dosyanın ne işe yaradığı ve içindeki sınıflar var; **Kodu** sütunundaki bağlantı, kodun "
         "tamamının açıklamasıyla birlikte durduğu belgeye gider.", "",
         "> Bu belge `python tools/kodlari_topla.py` ile üretilir; elle düzenlemeyin, kod değişince programı "
         "yeniden çalıştırın. OOP kavramlarının (kalıtım, kapsülleme...) yerleri: "
         "[NESNE_KAVRAMLARI.md](NESNE_KAVRAMLARI.md).", "",
         "## Katmanlar", "",
         "```", "Arayüz (app/ui)            ekranlar: kullanıcı burada tıklar",
         "   │ çağırır", "   ▼",
         "Servisler (app/services)   iş kuralları: randevu, giriş, bildirim, yönlendirme...",
         "   │ çağırır                     │ kullanır", "   ▼                             ▼",
         "Veritabanı (app/data)      Dış servisler (app/integrations): SMS, e-posta, Claude API",
         "   │", "   ▼", "SQLite dosyası (~/.hrys/hrys.db)", "",
         "Modeller (app/models) ve Çekirdek (app/core) tüm katmanlarca kullanılır.", "```", "",
         "## Özet", "", "| Bölüm | Dosya | Satır | Tüm kodu |", "|---|---:|---:|---|"]
    for ad, baslik, _, _ in GRUPLAR:
        d = gruplar[ad]
        s.append(f"| [{baslik}](#{_capa(baslik)}) | {len(d)} | {sum(b['satir'] for b in d)} | [kodlar/{ad}.md](kodlar/{ad}.md) |")
    for ad, baslik, aciklama, _ in GRUPLAR:
        s += ["", f"## {baslik}", "", aciklama, "", "| Dosya | Ne işe yarar | İçinde | Satır | Kodu |", "|---|---|---|---:|---|"]
        for b in gruplar[ad]:
            ic = _icindekiler(b).replace("|", "\\|")
            s.append(f"| [`{b['yol']}`](../{b['yol']}) | {b['aciklama'].replace('|', chr(92) + '|') or '—'} | {ic or '—'} "
                     f"| {b['satir']} | [göster](kodlar/{ad}.md#{_capa(b['yol'])}) |")
    (DOCS / "KOD_HARITASI.md").write_text("\n".join(s) + "\n", encoding="utf-8")

    print(f"{toplam_dosya} dosya, {toplam_satir} satır toplandı:")
    print(f"  {_goreli(DOCS / 'KOD_HARITASI.md')}")
    for ad, *_ in GRUPLAR:
        p = CIKTI / f"{ad}.md"
        print(f"  {_goreli(p)}  ({p.stat().st_size // 1024} KB)")

    if "--masaustu" in sys.argv:
        sys.path.insert(0, str(KOK))
        from app.services.kvkk_servisi import masaustu_klasoru   # OneDrive'a taşınmış masaüstünü de bulur
        masaustu = masaustu_klasoru()
        if masaustu is None:
            raise SystemExit("HATA: masaüstü klasörü bulunamadı.")
        yol = html_yaz(gruplar, masaustu / "nesne kodlar", toplam_dosya, toplam_satir, bugun)
        print(f"Masaüstü: {yol}  ({yol.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
